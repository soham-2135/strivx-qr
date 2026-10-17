import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cleanup import cleanup
from app.config import Settings, settings
from app.db import engine
from app.models import (
    Business,
    BusinessDailyQuota,
    GenerationKey,
    GlobalBudget,
    Subscription,
    UsageDaily,
    now,
)
from app.providers.ai.base import ProviderError
from app.providers.ai.factory import get_provider
from app.providers.ai.fake import FakeProvider


@pytest.fixture
def fake(monkeypatch):
    from app.main import app

    provider = FakeProvider(delay=0.02)
    app.dependency_overrides[get_provider] = lambda: provider
    monkeypatch.setattr(settings(), "generation_ip_limit", 1000)
    monkeypatch.setattr(settings(), "generation_slug_limit", 1000)
    yield provider
    app.dependency_overrides.pop(get_provider, None)


def submit(client, business):
    return client.post(
        f"/api/v1/public/r/{business['public_slug']}/drafts",
        json={"rating": 1},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )


def test_daily_fairness_and_global_concurrency(
    available_business, business_payload, admin_client, fake, monkeypatch
):
    from app.main import app

    monkeypatch.setattr(settings(), "global_daily_generation_limit", 3)
    monkeypatch.setattr(settings(), "business_daily_generation_limit", 2)
    second = admin_client.post(
        "/api/v1/admin/businesses",
        json={**business_payload, "name": "Other test business", "status": "active"},
    ).json()
    with Session(engine()) as session, session.begin():
        first_sub = session.scalar(select(Subscription))
        session.add(
            Subscription(
                business_id=uuid.UUID(second["id"]),
                plan_id=first_sub.plan_id,
                status="active",
                valid_from=now() - timedelta(days=1),
                valid_until=now() + timedelta(days=30),
                grace_days=0,
            )
        )
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: submit(client, available_business), range(8)))
        assert sum(r.status_code == 200 for r in results) == 2
        assert all(r.status_code in {200, 429} for r in results)
        assert (
            submit(client, available_business).json()["error"]["code"]
            == "business_daily_cap_reached"
        )
        results = list(pool.map(lambda _: submit(client, second), range(8)))
    assert sum(r.status_code == 200 for r in results) == 1
    assert fake.calls == 3
    with Session(engine()) as session:
        row = session.get(GlobalBudget, now().date())
        assert (row.successful_requests, row.pending_requests) == (3, 0)
        assert sum(session.scalars(select(BusinessDailyQuota.successful_requests))) == 3


def test_failed_attempt_releases_success_slot_not_monthly_attempt(
    available_business, admin_client, fake
):
    fake.responses = [ProviderError("credentials_invalid")]
    assert submit(admin_client, available_business).status_code == 503
    fake.responses = []
    assert submit(admin_client, available_business).status_code == 200
    with Session(engine()) as session:
        row = session.get(GlobalBudget, now().date())
        assert (row.successful_requests, row.pending_requests) == (1, 0)
        usage = session.scalar(select(UsageDaily))
        assert (
            usage.generation_attempts,
            usage.generation_successes,
            usage.generation_failures,
        ) == (2, 1, 1)


def test_cleanup_releases_once_and_does_not_return_late_success(
    available_business, admin_client, fake, monkeypatch
):
    original = fake.generate

    async def expired(request, *, timeout):
        with Session(engine()) as session, session.begin():
            key = session.scalar(select(GenerationKey))
            key.created_at = now() - timedelta(minutes=3)
        with Session(engine()) as session, session.begin():
            assert cleanup(session)["recovered_pending_generations"] == 1
        with Session(engine()) as session, session.begin():
            assert cleanup(session)["recovered_pending_generations"] == 0
        return await original(request, timeout=timeout)

    monkeypatch.setattr(fake, "generate", expired)
    result = submit(admin_client, available_business)
    assert result.status_code == 409 and "drafts" not in result.json()
    with Session(engine()) as session:
        row = session.get(GlobalBudget, now().date())
        assert (row.pending_requests, row.successful_requests) == (0, 0)


def test_inactive_never_reserves_or_calls(available_business, admin_client, fake):
    with Session(engine()) as session, session.begin():
        session.get(Business, uuid.UUID(available_business["id"])).status = "inactive"
    assert submit(admin_client, available_business).status_code == 410
    assert fake.calls == 0
    with Session(engine()) as session:
        assert session.scalar(select(GlobalBudget)) is None


@pytest.mark.parametrize("new_day_full", [False, True])
def test_midnight_settlement_transfers_or_releases(
    available_business, admin_client, fake, monkeypatch, new_day_full
):
    first = now()
    second = first + timedelta(days=1)
    original = fake.generate

    async def crossing(request, *, timeout):
        monkeypatch.setattr("app.quotas.now", lambda: second)
        if new_day_full:
            with Session(engine()) as session, session.begin():
                session.add(
                    GlobalBudget(
                        date=second.date(),
                        reserved_calls=0,
                        pending_requests=0,
                        successful_requests=settings().global_daily_generation_limit,
                    )
                )
        return await original(request, timeout=timeout)

    monkeypatch.setattr(fake, "generate", crossing)
    response = submit(admin_client, available_business)
    assert response.status_code == (429 if new_day_full else 200), response.text
    with Session(engine()) as session:
        old = session.get(GlobalBudget, first.date())
        new = session.get(GlobalBudget, second.date())
        assert (old.pending_requests, old.successful_requests) == (0, 0)
        assert new.pending_requests == 0
        assert new.successful_requests == (
            settings().global_daily_generation_limit if new_day_full else 1
        )


def test_concurrent_deactivation_before_admission_never_calls(
    available_business, fake, monkeypatch
):
    import app.draft_routes as routes
    from app.main import app

    resolved = threading.Event()
    original = routes.resolve

    def paused_resolve(session, slug):
        business = original(session, slug)
        resolved.set()
        return business

    monkeypatch.setattr(routes, "resolve", paused_resolve)
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as pool:
        with Session(engine()) as session, session.begin():
            business = session.scalars(
                select(Business)
                .where(Business.id == uuid.UUID(available_business["id"]))
                .with_for_update()
            ).one()
            future = pool.submit(submit, client, available_business)
            assert resolved.wait(5)
            business.status = "inactive"
        response = future.result(timeout=15)
    assert response.status_code == 410 and fake.calls == 0


def test_daily_dashboard_and_production_config(admin_client, available_business, fake):
    assert submit(admin_client, available_business).status_code == 200
    row = admin_client.get("/api/v1/admin/dashboard").json()["global_today"]
    assert row["successful_requests"] == 1 and row["pending_requests"] == 0
    assert row["limit"] == 100 and row["business_daily_limit"] == 50
    assert Settings(global_daily_generation_limit=None).global_daily_generation_limit == 100
    with pytest.raises(ValidationError):
        Settings(app_env="production", global_daily_generation_limit=None)
    with pytest.raises(ValidationError):
        Settings(global_daily_generation_limit=50, business_daily_generation_limit=50)


def test_reconciler_lifespan_stops_cleanly():
    from app.main import app

    with TestClient(app):
        task = app.state.reconciliation_task
        assert not task.done()
    assert task.done()


def test_daily_reset_and_calendar_month_attempts(
    available_business, admin_client, fake, monkeypatch
):
    today = now()
    with Session(engine()) as session, session.begin():
        session.add(
            GlobalBudget(
                date=today.date() - timedelta(days=1),
                reserved_calls=300,
                successful_requests=100,
                pending_requests=0,
            )
        )
        previous_month = today.date().replace(day=1) - timedelta(days=1)
        session.add(
            UsageDaily(
                business_id=uuid.UUID(available_business["id"]),
                date=previous_month,
                generation_attempts=100,
                generation_successes=100,
            )
        )
    assert submit(admin_client, available_business).status_code == 200
    assert (
        admin_client.get(
            f"/api/v1/admin/businesses/{available_business['id']}/subscription"
        ).json()["monthly_attempts"]
        == 1
    )
