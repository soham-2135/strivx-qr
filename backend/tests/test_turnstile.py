import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import AsyncMock
from urllib.parse import urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, settings
from app.db import engine
from app.models import Business, ChallengeToken, UsageDaily, now
from app.providers.ai.factory import get_provider
from app.providers.ai.fake import FakeProvider


@pytest.fixture
def protection(monkeypatch):
    from app.main import app

    fake = FakeProvider()
    app.dependency_overrides[get_provider] = lambda: fake
    monkeypatch.setattr(settings(), "turnstile_enabled", True)
    monkeypatch.setattr(settings(), "turnstile_site_key", "test-site-key")
    monkeypatch.setattr(settings(), "turnstile_secret_key", SecretStr("PRIVATE_TEST_SECRET"))
    yield fake
    app.dependency_overrides.pop(get_provider, None)


def good():
    return {
        "success": True,
        "hostname": urlsplit(settings().public_base_url).hostname,
        "action": "draft",
        "challenge_ts": now().isoformat(),
    }


def submit(client, business, token="", key=None):
    return client.post(
        f"/api/v1/public/r/{business['public_slug']}/drafts",
        json={"rating": 4, "turnstile_token": token},
        headers={"Idempotency-Key": str(key or uuid.uuid4())},
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"success": False},
        {"hostname": "evil.test"},
        {"action": "login"},
        {"challenge_ts": "invalid"},
        {"challenge_ts": "expired"},
        {"challenge_ts": "future"},
    ],
)
def test_invalid_expired_and_wrong_context_before_ai(
    admin_client, available_business, protection, monkeypatch, changes, caplog
):
    changes = dict(changes)
    if changes.get("challenge_ts") in {"expired", "future"}:
        changes["challenge_ts"] = (
            now() + timedelta(minutes=2 if changes["challenge_ts"] == "future" else -6)
        ).isoformat()
    monkeypatch.setattr(
        httpx.AsyncClient,
        "post",
        AsyncMock(return_value=httpx.Response(200, json=good() | changes)),
    )
    response = submit(admin_client, available_business, "PRIVATE_TOKEN")
    assert response.status_code == 403 and protection.calls == 0
    assert "PRIVATE_TOKEN" not in caplog.text and "PRIVATE_TEST_SECRET" not in caplog.text
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.generation_attempts)) is None


def test_success_replay_and_submission_idempotency(
    admin_client, available_business, protection, monkeypatch
):
    mock = AsyncMock(return_value=httpx.Response(200, json=good()))
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    key = uuid.uuid4()
    assert submit(admin_client, available_business, "token-one", key).status_code == 200
    assert submit(admin_client, available_business, "token-one").status_code == 403
    duplicate = submit(admin_client, available_business, "fresh-token", key)
    assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "already_completed"
    assert protection.calls == 1 and mock.call_count == 1
    with Session(engine()) as session:
        row = session.scalar(select(ChallengeToken))
        assert row.token_hmac != "token-one" and len(row.token_hmac) == 64


def test_missing_timeout_and_unavailable_fail_before_ai(
    admin_client, available_business, protection, monkeypatch
):
    mock = AsyncMock(side_effect=httpx.ReadTimeout("PRIVATE_TOKEN"))
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    assert submit(admin_client, available_business).status_code == 403
    assert submit(admin_client, available_business, "timeout-token").status_code == 403
    with Session(engine()) as session, session.begin():
        session.get(Business, uuid.UUID(available_business["id"])).status = "inactive"
    assert submit(admin_client, available_business, "valid-but-inactive").status_code == 410
    assert protection.calls == 0 and mock.call_count == 1


def test_concurrent_replay_only_one_verification(available_business, protection, monkeypatch):
    from app.main import app

    mock = AsyncMock(return_value=httpx.Response(200, json=good()))
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(lambda _: submit(client, available_business, "same-token"), range(4))
        )
    assert sum(r.status_code == 200 for r in responses) == 1
    assert protection.calls == 1 and mock.call_count == 1


def test_configuration_and_public_secret_exclusion(admin_client, available_business, protection):
    response = admin_client.get("/api/v1/public/config")
    assert response.json()["turnstile_site_key"] == "test-site-key"
    assert "PRIVATE_TEST_SECRET" not in response.text
    with pytest.raises(ValidationError):
        Settings(turnstile_enabled=True, turnstile_site_key="", turnstile_secret_key="")
