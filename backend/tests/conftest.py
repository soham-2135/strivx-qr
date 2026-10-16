import os

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER"] = "fake"
if "DATABASE_URL" not in os.environ:
    from dotenv import dotenv_values

    configured_url = dotenv_values("../.env")["DATABASE_URL"]
    assert configured_url
    os.environ["DATABASE_URL"] = configured_url.rsplit("/", 1)[0] + "/strivx_test"
assert os.environ["DATABASE_URL"].endswith("/strivx_test"), (
    "Tests require a separate strivx_test database"
)


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_database():
    from sqlalchemy import text

    from app.db import engine
    from app.limits import limiter
    from app.models import Base

    limiter.buckets.clear()

    assert engine().url.database == "strivx_test"
    with engine().begin() as connection:
        table_names = ",".join(
            '"' + table.name + '"' for table in reversed(Base.metadata.sorted_tables)
        )
        connection.execute(text(f"TRUNCATE {table_names} CASCADE"))


@pytest.fixture
def admin_client(client, monkeypatch):
    import pyotp
    from sqlalchemy.orm import Session

    from app.cli import seed_categories
    from app.db import engine
    from app.models import User
    from app.security import password_hasher

    monkeypatch.setattr("app.auth_routes.totp_time", lambda: 1_800_000_000)

    # Ephemeral test-only account, never part of application seed data.
    with Session(engine()) as session, session.begin():
        seed_categories(session)
        session.add(
            User(
                email="admin@example.test",
                password_hash=password_hasher.hash("Testing-Only!Passphrase"),
                role="super_admin",
            )
        )
    client.headers["Origin"] = "http://localhost:5173"
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.test", "password": "Testing-Only!Passphrase"},
    )
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    setup = client.post("/api/v1/auth/totp/setup")
    assert setup.status_code == 200, setup.text
    response = client.post(
        "/api/v1/auth/totp/verify",
        json={"code": pyotp.TOTP(setup.json()["secret"]).at(1_800_000_000)},
    )
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return client


@pytest.fixture
def business_payload(admin_client):
    category = admin_client.get("/api/v1/admin/categories").json()[0]
    return {
        "name": "Test business",
        "category_id": category["id"],
        "google_review_url": "https://search.google.com/local/writereview?placeid=TestPlace",
        "google_url_verified": True,
    }


@pytest.fixture
def available_business(admin_client, business_payload):
    import uuid
    from datetime import timedelta

    from sqlalchemy.orm import Session

    from app.db import engine
    from app.models import Plan, Subscription, now

    result = admin_client.post(
        "/api/v1/admin/businesses", json={**business_payload, "status": "active"}
    )
    assert result.status_code == 201
    value = result.json()
    with Session(engine()) as session, session.begin():
        plan = Plan(
            name="Test fixture only",
            price_minor=10000,
            currency="INR",
            monthly_draft_cap=100,
            billing_period="month",
            published=False,
        )
        session.add(plan)
        session.flush()
        session.add(
            Subscription(
                business_id=uuid.UUID(value["id"]),
                plan_id=plan.id,
                status="active",
                valid_from=now() - timedelta(days=1),
                valid_until=now() + timedelta(days=30),
                grace_days=0,
            )
        )
    return value
