import csv
import io
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.cleanup import cleanup
from app.db import engine
from app.models import Audit, GenerationKey, LoginAttempt, UsageDaily, User, now


def payment_payload():
    return {
        "amount_minor": 12000,
        "currency": "INR",
        "paid_at": now().isoformat(),
        "method": "upi",
        "external_reference": "bank-record-reference",
        "notes": "",
    }


def test_payment_verification_immutable_void_and_csv(admin_client, available_business):
    client = admin_client
    root = f"/api/v1/admin/businesses/{available_business['id']}"
    created = client.post(
        root + "/payments",
        json={**payment_payload(), "external_reference": '=HYPERLINK("https://example.test")'},
    )
    assert created.status_code == 201, created.text
    payment = created.json()
    assert payment["status"] == "pending_verification" and payment["verified_by"] is None
    assert (
        client.post(
            root + "/payments", json={**payment_payload(), "status": "verified"}
        ).status_code
        == 422
    )
    assert (
        client.post(root + "/payments", json={**payment_payload(), "amount_minor": 1.5}).status_code
        == 422
    )
    action = root + "/payments/" + payment["id"]
    verified = client.post(action + "/verify", json={"confirmed": True})
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "verified" and verified.json()["verified_by"]
    with pytest.raises(DBAPIError), engine().begin() as connection:
        connection.execute(
            text("UPDATE payments SET amount_minor=1 WHERE id=:id"), {"id": payment["id"]}
        )
    assert client.post(action + "/void", json={"confirmed": True}).status_code == 409
    voided = client.post(
        action + "/void",
        json={"confirmed": True, "reason": "Wrong external reference; replacement follows"},
    )
    assert voided.status_code == 200 and voided.json()["status"] == "void"
    assert voided.json()["amount_minor"] == 12000
    exported = client.get(root + "/payments.csv")
    assert exported.status_code == 200 and "text/csv" in exported.headers["content-type"]
    rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
    assert rows[0]["external_reference"].startswith("'")
    with Session(engine()) as session:
        entries = list(session.scalars(select(Audit).where(Audit.action == "payment.verify")))
        assert len(entries) == 1 and entries[0].changes["sole_super_admin_override"] is True


def test_recorder_cannot_verify_when_second_super_admin_exists(admin_client, available_business):
    root = f"/api/v1/admin/businesses/{available_business['id']}"
    payment = admin_client.post(root + "/payments", json=payment_payload()).json()
    result = admin_client.post(
        "/api/v1/admin/users",
        json={
            "email": "second@example.test",
            "password": "Test-Only-SecondPassphrase!",
            "role": "super_admin",
        },
    )
    assert result.status_code == 201
    result = admin_client.post(
        root + "/payments/" + payment["id"] + "/verify", json={"confirmed": True}
    )
    assert (
        result.status_code == 403 and result.json()["error"]["code"] == "cannot_verify_own_payment"
    )
    assert (
        admin_client.get(root + "/payments").json()["items"][0]["status"] == "pending_verification"
    )


def test_admin_cannot_verify_or_manage_billing_configuration(admin_client, available_business):
    with Session(engine()) as session, session.begin():
        user = session.scalar(select(User))
        user.role = "admin"
    root = f"/api/v1/admin/businesses/{available_business['id']}"
    payment = admin_client.post(root + "/payments", json=payment_payload())
    assert payment.status_code == 201
    assert (
        admin_client.post(
            root + "/payments/" + payment.json()["id"] + "/verify", json={"confirmed": True}
        ).status_code
        == 403
    )
    assert admin_client.get(root + "/payments.csv").status_code == 403
    assert admin_client.post("/api/v1/admin/plans", json={}).status_code == 403
    assert admin_client.put(root + "/subscription", json={}).status_code == 403


def test_plans_and_expired_subscription_block_drafting(admin_client, business_payload):
    plan = admin_client.post(
        "/api/v1/admin/plans",
        json={
            "name": "Actual configured test fixture",
            "price_minor": 10000,
            "currency": "INR",
            "billing_period": "month",
            "monthly_draft_cap": 50,
            "published": False,
        },
    )
    assert plan.status_code == 201
    business = admin_client.post(
        "/api/v1/admin/businesses", json={**business_payload, "status": "active"}
    ).json()
    root = f"/api/v1/admin/businesses/{business['id']}"
    subscription = {
        "plan_id": plan.json()["id"],
        "status": "active",
        "valid_from": (now() - timedelta(days=30)).isoformat(),
        "valid_until": (now() - timedelta(days=1)).isoformat(),
        "grace_days": 0,
    }
    result = admin_client.put(root + "/subscription", json=subscription)
    assert result.status_code == 200, result.text
    assert admin_client.get(root + "/subscription").json()["available"] is False
    response = admin_client.post(
        f"/api/v1/public/r/{business['public_slug']}/drafts",
        json={"rating": 5},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 410
    assert (
        admin_client.get("/api/v1/admin/businesses?subscription_status=active").json()["total"] == 1
    )
    assert admin_client.get("/api/v1/admin/dashboard").json()["expired_subscriptions"] == 1


def test_dashboard_and_usage_match_fixtures(admin_client, available_business):
    identifier = uuid.UUID(available_business["id"])
    with Session(engine()) as session, session.begin():
        session.add(
            UsageDaily(
                business_id=identifier,
                date=now().date(),
                visits=7,
                generation_attempts=3,
                generation_successes=2,
                generation_failures=1,
            )
        )
        session.add(
            UsageDaily(
                business_id=identifier,
                date=now().date() - timedelta(days=50),
                visits=99,
                generation_attempts=0,
                generation_successes=0,
                generation_failures=0,
            )
        )
    result = admin_client.get("/api/v1/admin/dashboard?days=7")
    assert result.status_code == 200, result.text
    assert result.json()["usage"] == {
        "visits": 7,
        "generation_attempts": 3,
        "generation_successes": 2,
        "generation_failures": 1,
    }
    usage = admin_client.get(f"/api/v1/admin/businesses/{identifier}/usage?days=7").json()
    assert usage["totals"] == result.json()["usage"]
    assert admin_client.get("/api/v1/admin/dashboard?days=8").status_code == 422


def test_retention_and_pending_recovery(available_business):
    identifier = uuid.UUID(available_business["id"])
    with Session(engine()) as session, session.begin():
        session.add(
            UsageDaily(
                business_id=identifier,
                date=now().date(),
                visits=0,
                generation_attempts=1,
                generation_successes=0,
                generation_failures=0,
            )
        )
        session.add(
            GenerationKey(
                business_id=identifier,
                key=uuid.uuid4(),
                request_hmac="a" * 64,
                state="pending",
                created_at=now() - timedelta(minutes=3),
                attempt_date=now().date(),
                expires_at=now() + timedelta(hours=1),
            )
        )
        session.add(
            LoginAttempt(
                email_hmac="b" * 64,
                ip_hmac="c" * 64,
                succeeded=False,
                created_at=now() - timedelta(days=31),
            )
        )
        session.add(
            Audit(
                action="old.fixture",
                entity_type="fixture",
                created_at=now() - timedelta(days=800),
                changes={},
            )
        )
        session.add(
            Audit(
                action="retained.fixture",
                entity_type="fixture",
                created_at=now() - timedelta(days=500),
                changes={},
            )
        )
    with Session(engine()) as session, session.begin():
        assert cleanup(session)["recovered_pending_generations"] == 1
    with Session(engine()) as session, session.begin():
        assert cleanup(session)["recovered_pending_generations"] == 0
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.generation_failures)) == 1
        assert (
            session.scalar(select(LoginAttempt).where(LoginAttempt.email_hmac == "b" * 64)) is None
        )
        assert session.scalar(select(Audit).where(Audit.action == "old.fixture")) is None
        assert session.scalar(select(Audit).where(Audit.action == "retained.fixture")) is not None
