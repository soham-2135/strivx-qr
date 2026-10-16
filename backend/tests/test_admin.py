import io
import uuid
from datetime import timedelta

import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Audit, Category, DefaultTopic, User, UserSession, now
from app.schemas import google_url


def test_all_admin_routes_reject_anonymous(client):
    from app.main import app

    count = 0
    # FastAPI 0.143 includes routers lazily; OpenAPI flattens every included route.
    for route_path, operations in app.openapi()["paths"].items():
        if route_path.startswith("/api/v1/admin/"):
            path = route_path.replace("{identifier}", str(uuid.uuid4())).replace(
                "{action}", "deactivate"
            )
            path = path.replace("{format}", "png").replace("{payment_id}", str(uuid.uuid4()))
            for method in operations:
                response = client.request(method, path, json={})
                assert response.status_code == 401, (method, path, response.text)
                count += 1
    assert count >= 10


def test_business_lifecycle_topics_and_audit(admin_client, business_payload):
    client = admin_client
    created = client.post("/api/v1/admin/businesses", json=business_payload)
    assert created.status_code == 201, created.text
    business = created.json()
    assert len(business["topics"]) >= 5
    assert len(business["public_slug"]) == 10
    assert not set(business["public_slug"]) & set("01oli")
    path = f"/api/v1/admin/businesses/{business['id']}"
    update = {
        **business_payload,
        "name": "Edited",
        "topics": ["Second topic", "First topic"],
        "accent_colour": "#000000",
        "language": "hi",
    }
    response = client.put(path, json=update)
    assert response.status_code == 200, response.text
    assert response.json()["public_slug"] == business["public_slug"]
    assert response.json()["topics"] == ["Second topic", "First topic"]
    for bad in ({"id": str(uuid.uuid4())}, {"public_slug": "attacker"}, {"topics": ["x"] * 13}):
        assert (
            client.post("/api/v1/admin/businesses", json={**business_payload, **bad}).status_code
            == 422
        )
    assert (
        client.post(path + "/status", json={"status": "suspended", "confirmed": True}).status_code
        == 200
    )
    assert (
        client.post(path + "/status", json={"status": "archived", "confirmed": True}).status_code
        == 200
    )
    assert client.get("/api/v1/admin/businesses").json()["total"] == 0
    assert client.get("/api/v1/admin/businesses?status=archived").json()["total"] == 1
    actions = [entry["action"] for entry in client.get(path + "/audit").json()]
    assert (
        "business.create" in actions
        and "business.update" in actions
        and "business.status" in actions
    )


def test_sixth_category_requires_only_data(admin_client, business_payload):
    with Session(engine()) as session, session.begin():
        category = Category(key="sixth", label="Sixth category")
        session.add(category)
        session.flush()
        identifier = str(category.id)
        session.add(DefaultTopic(category_id=category.id, label="Experience", position=0))
    result = admin_client.post(
        "/api/v1/admin/businesses", json={**business_payload, "category_id": identifier}
    )
    assert result.status_code == 201
    assert result.json()["topics"] == ["Experience"]


@pytest.mark.parametrize(
    "url",
    [
        "http://google.com/maps",
        "javascript:alert(1)",
        "data:text/html,hi",
        "https://google.com.evil.com/maps",
        "https://127.0.0.1/maps",
        "https://user:pass@google.com/maps",
        "https://google.com./maps",
        "https://google.com:8443/maps",
        "https://search.google.com/local/writereview",
        "https://g.page/anything",
        "https://google.com/maps" + "x" * 2048,
        "https://google.com/maps\\evil",
    ],
)
def test_bad_urls(url):
    with pytest.raises(ValueError):
        google_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://g.page/r/SomePlace/review",
        "https://maps.app.goo.gl/SomePlace",
        "https://www.google.com/maps/place/Test",
        "https://search.google.com/local/writereview?placeid=AbCd",
        "https://g.co/kgs/SomePlace",
    ],
)
def test_good_urls(url):
    assert google_url(url) == url


def test_empty_userinfo_rejected():
    with pytest.raises(ValueError):
        google_url("https://@google.com/maps")


def test_password_challenge_cannot_access_admin(client):
    from app.security import password_hasher

    with Session(engine()) as session, session.begin():
        session.add(
            User(
                email="challenge@example.test",
                password_hash=password_hasher.hash("Test-Only-Passphrase!"),
                role="super_admin",
            )
        )
    client.headers["Origin"] = "http://localhost:5173"
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "challenge@example.test", "password": "Test-Only-Passphrase!"},
    )
    assert response.status_code == 200
    assert response.json()["authenticated"] is False
    assert client.get("/api/v1/admin/businesses").status_code == 403


def test_database_invariants(admin_client, business_payload):
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    created = admin_client.post("/api/v1/admin/businesses", json=business_payload).json()
    with pytest.raises(DBAPIError), engine().begin() as connection:
        connection.execute(
            text("UPDATE businesses SET public_slug='changed' WHERE id=:id"), {"id": created["id"]}
        )
    with pytest.raises(DBAPIError), engine().begin() as connection:
        connection.execute(text("DELETE FROM audit_logs"))


def test_csrf_logout_expiry_and_roles(admin_client, business_payload):
    client = admin_client
    token = client.headers.pop("X-CSRF-Token")
    assert client.post("/api/v1/admin/businesses", json=business_payload).status_code == 403
    client.headers["X-CSRF-Token"] = token
    with Session(engine()) as session, session.begin():
        user = session.scalar(select(User))
        user.role = "admin"
    assert client.get("/api/v1/admin/users").status_code == 403
    assert client.post("/api/v1/admin/businesses", json=business_payload).status_code == 201
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/admin/businesses").status_code == 401


def test_idle_and_absolute_expiry(admin_client):
    with Session(engine()) as session, session.begin():
        record = session.scalar(select(UserSession))
        record.last_seen_at = now() - timedelta(minutes=31)
    assert admin_client.get("/api/v1/admin/categories").status_code == 401
    with Session(engine()) as session, session.begin():
        record = session.scalar(select(UserSession))
        record.last_seen_at = now()
        record.expires_at = now() - timedelta(seconds=1)
    assert admin_client.get("/api/v1/admin/categories").status_code == 401


def test_login_lockout_survives_requests(client):
    client.headers["Origin"] = "http://localhost:5173"
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"email": "unknown@example.test", "password": "incorrect"},
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "unknown@example.test", "password": "incorrect"}
        ).status_code
        == 429
    )
    with Session(engine()) as session:
        assert len(list(session.scalars(select(Audit).where(Audit.action == "login.failure")))) == 5


def test_logo_reencoded_and_svg_rejected(admin_client, business_payload, tmp_path, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings(), "logo_directory", str(tmp_path))
    business = admin_client.post("/api/v1/admin/businesses", json=business_payload).json()
    path = f"/api/v1/admin/businesses/{business['id']}/logo"
    assert (
        admin_client.post(path, files={"file": ("bad.svg", b"<svg/>", "image/svg+xml")}).status_code
        == 422
    )
    output = io.BytesIO()
    from PIL.PngImagePlugin import PngInfo

    metadata = PngInfo()
    metadata.add_text("private_test_metadata", "must be stripped")
    Image.new("RGB", (100, 100), "red").save(output, format="PNG", pnginfo=metadata)
    response = admin_client.post(
        path, files={"file": ("image.png", output.getvalue(), "image/png")}
    )
    assert response.status_code == 200, response.text
    assert len(list(tmp_path.glob("*.png"))) == 1
    with Image.open(next(tmp_path.glob("*.png"))) as stored:
        assert "private_test_metadata" not in stored.info
