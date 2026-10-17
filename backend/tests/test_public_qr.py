import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import cv2
import numpy as np
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.availability import effective
from app.db import engine
from app.limits import Limiter
from app.models import Business, Plan, Subscription, UsageDaily, now
from app.qr import generate, payload
from app.usage import increment


@pytest.fixture
def available_business(admin_client, business_payload):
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


def test_public_contract_and_unavailable(admin_client, available_business):
    from app.main import app

    path = "/api/v1/public/r/" + available_business["public_slug"]
    with TestClient(app) as public:
        response = public.get(path)
        assert response.status_code == 200, response.text
        assert set(response.json()) == {
            "name",
            "category",
            "logo_url",
            "accent_colour",
            "topics",
            "language",
            "google_review_url",
            "turnstile",
        }
        assert response.headers["cache-control"] == "no-store"
        with Session(engine()) as session:
            assert session.scalar(select(UsageDaily.visits)) == 1
        admin_client.post(
            f"/api/v1/admin/businesses/{available_business['id']}/status",
            json={"status": "suspended", "confirmed": True},
        )
        unavailable = public.get(path)
        assert unavailable.status_code == 410
        assert "google_review_url" not in unavailable.json()
        assert public.get("/api/v1/public/r/notvalid").status_code == 404
        assert public.get("/api/v1/public/r/23456789ab").json()["error"]["code"] == "not_found"


def test_bot_and_admin_visits_excluded(admin_client, available_business):
    from app.main import app

    path = "/api/v1/public/r/" + available_business["public_slug"]
    assert admin_client.get(path).status_code == 200
    with TestClient(app) as public:
        assert public.get(path, headers={"User-Agent": "ExampleBot"}).status_code == 200
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.visits)) is None


def test_qr_round_trip_and_unchanged_after_edits(admin_client, available_business):
    with Session(engine()) as session:
        business = session.get(Business, uuid.UUID(available_business["id"]))
        expected = payload(business)
        png = generate(business)
        image = Image.open(io.BytesIO(png))
        assert image.width >= 1024 and image.width == image.height
        gray = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
        assert cv2.QRCodeDetector().detectAndDecode(gray)[0] == expected
        assert np.all(gray[:4, :] == 255)
        business.name = "Changed"
        business.google_review_url = "https://g.page/r/Different/review"
        business.accent_colour = "#abcdef"
        business.language = "hi"
        business.status = "suspended"
        business.google_url_verified = False
        business.archived_at = now()
        business.logo_key = "changed.png"
        session.commit()
        assert payload(business) == expected
        assert generate(business) == png
        other = Business(public_slug="23456789ab")
        assert payload(other) != expected
    path = f"/api/v1/admin/businesses/{available_business['id']}/qr."
    assert admin_client.get(path + "png").headers["content-type"] == "image/png"
    svg = admin_client.get(path + "svg")
    assert svg.status_code == 200 and "image/svg+xml" in svg.headers["content-type"]
    assert b"<svg" in svg.content


def test_effective_boundaries_and_timezones():
    at = datetime(2026, 1, 1, tzinfo=UTC)
    business = Business(status="active", google_url_verified=True)
    subscription = Subscription(
        status="active", valid_from=at, valid_until=at + timedelta(days=1), grace_days=1
    )
    assert effective(business, subscription, at)
    assert not effective(business, subscription, at - timedelta(microseconds=1))
    assert effective(business, subscription, at + timedelta(days=2) - timedelta(microseconds=1))
    assert not effective(business, subscription, at + timedelta(days=2))
    assert not effective(business, None, at)
    subscription.status = "expired"
    assert not effective(business, subscription, at)


def test_atomic_aggregate_increments(available_business):
    identifier = uuid.UUID(available_business["id"])

    def one(_):
        with Session(engine()) as session, session.begin():
            increment(session, identifier, "visits")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(one, range(32)))
    with Session(engine()) as session:
        assert session.scalar(select(UsageDaily.visits)) == 32
    assert not {"name", "notes", "drafts", "ip"} & set(UsageDaily.__table__.columns.keys())


def test_limiter_bounds():
    limiter = Limiter()
    limiter.check("one", 2, 600)
    limiter.check("one", 2, 600)
    with pytest.raises(HTTPException) as exc:
        limiter.check("one", 2, 600)
    assert exc.value.status_code == 429 and int(exc.value.headers["Retry-After"]) > 0
