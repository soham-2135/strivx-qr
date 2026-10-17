import asyncio
import uuid
from unittest.mock import AsyncMock

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.config import settings
from app.db import engine
from app.ip_risk import IPInfoPrivacy, RiskUnavailable, Signals, get_risk_provider
from app.models import SecurityCounter, UsageDaily
from app.providers.ai.factory import get_provider
from app.providers.ai.fake import FakeProvider
from app.security import client_ip, digest


class FakeRisk:
    def __init__(self, signal=None, fail=False):
        self.signal = signal or Signals()
        self.fail = fail

    async def assess(self, ip):
        if self.fail:
            raise RiskUnavailable()
        return self.signal


@pytest.fixture
def adapters():
    from app.main import app

    fake = FakeProvider()
    app.dependency_overrides[get_provider] = lambda: fake
    yield fake, app
    app.dependency_overrides.pop(get_provider, None)
    app.dependency_overrides.pop(get_risk_provider, None)


def submit(client, business):
    return client.post(
        f"/api/v1/public/r/{business['public_slug']}/drafts",
        json={"rating": 2},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )


def test_default_vpn_and_shared_ip_burst_log_only(
    admin_client, available_business, adapters, monkeypatch
):
    fake, app = adapters
    app.dependency_overrides[get_risk_provider] = lambda: FakeRisk(
        Signals(vpn=True, datacenter=True)
    )
    monkeypatch.setattr(settings(), "generation_ip_limit", 1)
    for _ in range(3):
        assert submit(admin_client, available_business).status_code == 200
    assert fake.calls == 3
    with Session(engine()) as session:
        row = session.get(
            SecurityCounter, digest(f"generation:{available_business['id']}:testclient")
        )
        assert row.count == 3 and len(row.key) == 64


def test_short_throttle_and_outage_policy_before_ai(
    admin_client, available_business, adapters, monkeypatch
):
    fake, app = adapters
    app.dependency_overrides[get_risk_provider] = lambda: FakeRisk(fail=True)
    assert submit(admin_client, available_business).status_code == 200
    monkeypatch.setattr(settings(), "risk_outage_action", "throttle")
    response = submit(admin_client, available_business)
    assert response.status_code == 429 and 1 <= int(response.headers["Retry-After"]) <= 5
    assert fake.calls == 1
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.generation_attempts)) == 1


def test_risk_only_challenge_before_provider(
    admin_client, available_business, adapters, monkeypatch
):
    fake, app = adapters
    app.dependency_overrides[get_risk_provider] = lambda: FakeRisk(Signals(proxy=True))
    monkeypatch.setattr(settings(), "turnstile_enabled", True)
    monkeypatch.setattr(settings(), "turnstile_mode", "risk")
    monkeypatch.setattr(settings(), "risk_action", "challenge")
    response = submit(admin_client, available_business)
    assert response.status_code == 403 and response.json()["error"]["code"] == "challenge_required"
    assert fake.calls == 0


def test_reject_requires_explicit_policy_and_repeated_evidence(
    admin_client, available_business, adapters, monkeypatch
):
    fake, app = adapters
    app.dependency_overrides[get_risk_provider] = lambda: FakeRisk(Signals(vpn=True))
    monkeypatch.setattr(settings(), "risk_action", "reject_repeated")
    monkeypatch.setattr(settings(), "risk_reject_threshold", 2)
    assert submit(admin_client, available_business).status_code == 429
    assert submit(admin_client, available_business).status_code == 403
    assert fake.calls == 0


def test_ipinfo_documented_adapter_and_spoofed_headers(monkeypatch, caplog):
    monkeypatch.setattr(settings(), "ipinfo_token", SecretStr("PRIVATE_TOKEN"))
    mock = AsyncMock(
        return_value=httpx.Response(
            200,
            json={"vpn": True, "proxy": False, "hosting": True, "tor": False, "relay": False},
            request=httpx.Request("GET", "https://ipinfo.io/8.8.8.8/privacy"),
        )
    )
    monkeypatch.setattr(httpx.AsyncClient, "get", mock)
    result = asyncio.run(IPInfoPrivacy().assess("8.8.8.8"))
    assert result.vpn and result.datacenter
    assert mock.call_args.args[0] == "https://ipinfo.io/8.8.8.8/privacy"
    assert mock.call_args.kwargs["headers"]["Authorization"] == "Bearer PRIVATE_TOKEN"
    assert not asyncio.run(IPInfoPrivacy().assess("127.0.0.1")).flagged
    request = Request(
        {
            "type": "http",
            "client": ("198.51.100.1", 1),
            "headers": [(b"x-forwarded-for", b"8.8.8.8"), (b"x-real-ip", b"8.8.8.8")],
        }
    )
    assert client_ip(request) == "198.51.100.1"
    assert "PRIVATE_TOKEN" not in caplog.text


@pytest.mark.parametrize("body,status", [({}, 200), ({"vpn": "false"}, 200), ({}, 403), ({}, 500)])
def test_risk_provider_bad_response_is_outage(body, status, monkeypatch):
    monkeypatch.setattr(
        httpx.AsyncClient,
        "get",
        AsyncMock(
            return_value=httpx.Response(
                status, json=body, request=httpx.Request("GET", "https://ipinfo.io")
            )
        ),
    )
    with pytest.raises(RiskUnavailable):
        asyncio.run(IPInfoPrivacy().assess("8.8.8.8"))
