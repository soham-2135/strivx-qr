import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.customer_sessions import name
from app.db import engine
from app.models import CustomerSession, GlobalBudget, UsageDaily
from app.providers.ai.factory import get_provider
from app.providers.ai.fake import FakeProvider


@pytest.fixture
def fake():
    from app.main import app

    provider = FakeProvider()
    app.dependency_overrides[get_provider] = lambda: provider
    yield provider
    app.dependency_overrides.pop(get_provider, None)


def submit(client, business):
    return client.post(
        f"/api/v1/public/r/{business['public_slug']}/drafts",
        json={"rating": 5},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )


def test_cookie_is_reused_and_cannot_authenticate_admin(available_business, fake):
    from app.main import app

    with TestClient(app) as client:
        response = client.get(f"/api/v1/public/r/{available_business['public_slug']}")
        raw = client.cookies.get(name())
        assert (
            raw
            and "HttpOnly" in response.headers["set-cookie"]
            and "SameSite=lax" in response.headers["set-cookie"]
        )
        assert submit(client, available_business).status_code == 200
        assert client.cookies.get(name()) == raw
        assert client.get("/api/v1/admin/businesses").status_code == 401
        assert submit(client, available_business).status_code == 200
    with Session(engine()) as session:
        assert session.scalar(select(func.count()).select_from(CustomerSession)) == 1
        assert session.scalar(select(CustomerSession.token_hmac)) != raw
    assert fake.calls == 2


def test_production_cookie_uses_host_secure_scope(available_business, fake, monkeypatch):
    from app.main import app

    monkeypatch.setattr(settings(), "app_env", "production")
    with TestClient(app, base_url="https://testserver") as client:
        response = client.get(f"/api/v1/public/r/{available_business['public_slug']}")
        cookie = response.headers["set-cookie"]
        assert cookie.startswith("__Host-customer_session=")
        assert "Secure" in cookie and "HttpOnly" in cookie and "Path=/" in cookie
        assert "Domain=" not in cookie and "SameSite=lax" in cookie
        raw = client.cookies.get(name())
        assert raw
        assert (
            client.get(f"/api/v1/public/r/{available_business['public_slug']}").status_code == 200
        )
        assert client.cookies.get(name()) == raw
    assert fake.calls == 0


def test_cookie_resets_trigger_soft_throttle_before_ai(available_business, fake, monkeypatch):
    from app.main import app

    monkeypatch.setattr(settings(), "customer_fresh_session_limit", 1)
    monkeypatch.setattr(settings(), "customer_session_action", "throttle")
    with TestClient(app) as client:
        assert submit(client, available_business).status_code == 200
        client.cookies.clear()
        response = submit(client, available_business)
        assert response.status_code == 429 and int(response.headers["Retry-After"]) <= 5
    assert fake.calls == 1
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.generation_attempts)) == 1
        assert session.scalar(select(GlobalBudget.pending_requests)) == 0


def test_many_fresh_shared_ip_sessions_default_log_only(available_business, fake, monkeypatch):
    from app.main import app

    monkeypatch.setattr(settings(), "customer_fresh_session_limit", 1)
    monkeypatch.setattr(settings(), "generation_ip_limit", 1)

    def call(_):
        with TestClient(app) as client:
            return submit(client, available_business).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(call, range(6))) == [200] * 6
    assert fake.calls == 6
    with Session(engine()) as session:
        assert session.scalar(select(func.count()).select_from(CustomerSession)) == 6
        assert session.scalar(select(GlobalBudget.successful_requests)) == 6


def test_session_burst_does_not_bypass_monthly_quota(
    available_business, admin_client, fake, monkeypatch
):
    from app.models import Plan

    monkeypatch.setattr(settings(), "customer_session_request_limit", 1)
    with Session(engine()) as session, session.begin():
        session.scalar(select(Plan)).monthly_draft_cap = 1
    assert submit(admin_client, available_business).status_code == 200
    response = submit(admin_client, available_business)
    assert response.status_code == 429 and response.json()["error"]["code"] == "monthly_cap_reached"
    assert fake.calls == 1
