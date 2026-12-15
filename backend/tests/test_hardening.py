import json
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.config import Settings, settings
from app.db import engine
from app.draft_validation import words
from app.models import GenerationKey, UsageDaily
from app.providers.ai.factory import get_provider
from app.providers.ai.fake import FakeProvider
from app.security import client_ip, validate_password


def test_production_configuration_fails_without_exposing_values():
    sentinel = "PRIVATE_SENTINEL_DO_NOT_EXPOSE"
    with pytest.raises(ValidationError) as failure:
        Settings(session_secret=sentinel)
    assert sentinel not in str(failure.value)
    valid = dict(
        app_env="production",
        ai_provider="openai",
        ai_model="configured-json-model",
        global_daily_generation_limit=100,
        public_base_url="https://reviews.business.co.in",
        allowed_origins=["https://reviews.business.co.in"],
        contact_email="team@business.co.in",
        session_secret="".join(str(uuid.uuid4()) for _ in range(2)),
        totp_encryption_key=Fernet.generate_key().decode(),
        openai_api_key="synthetic-test-value-no-network",
    )
    assert Settings(**valid).app_env == "production"
    for changes in [
        {"public_base_url": "https://127.0.0.1"},
        {"public_base_url": "https://reviews.invalid"},
        {"public_base_url": "https://reviews.business.co.in/path"},
        {"allowed_origins": ["http://localhost:5173"]},
        {"session_secret": "x" * 40},
        {"ai_model": ""},
        {"ai_model": " "},
        {"ai_model": "openai/groq-specific-name"},
        {"ai_provider": "groq"},
        {"openai_api_key": ""},
    ]:
        with pytest.raises(ValidationError):
            Settings(**(valid | changes))


def test_forwarded_ip_only_from_exact_trusted_peer(monkeypatch):
    def request(peer, value):
        return Request(
            {"type": "http", "client": (peer, 123), "headers": [(b"x-real-ip", value.encode())]}
        )

    monkeypatch.setattr(settings(), "trusted_proxies", ["172.30.71.3"])
    assert client_ip(request("198.51.100.8", "203.0.113.9")) == "198.51.100.8"
    assert client_ip(request("172.30.71.3", "203.0.113.9")) == "203.0.113.9"
    assert client_ip(request("172.30.71.3", "malformed")) == "172.30.71.3"


@pytest.mark.parametrize(
    "password", ["Password123!", "Welcome12345!", "12345678901234", "abcdabcdabcd"]
)
def test_common_password_patterns_blocked(password):
    with pytest.raises(ValueError):
        validate_password(password)


def test_password_whitespace_preserved():
    from app.auth_routes import Login
    from app.schemas import UserInput

    value = "  distinct passphrase  "
    assert Login(email="ADMIN@example.test ", password=value).password == value
    assert UserInput(email="user@example.test", password=value, role="admin").password == value
    assert words("अच्छी सफाई और सेवा") == ["अच्छी", "सफाई", "और", "सेवा"]


def test_cleanup_terminal_result_does_not_return_uncounted_drafts(
    admin_client, available_business, monkeypatch
):
    from app.main import app

    fake = FakeProvider()
    original = fake.generate

    async def reconciled(request, *, timeout):
        with Session(engine()) as session, session.begin():
            key = session.scalar(select(GenerationKey))
            key.state = "failed"
            usage = session.scalar(select(UsageDaily))
            usage.generation_failures += 1
        return await original(request, timeout=timeout)

    monkeypatch.setattr(fake, "generate", reconciled)
    app.dependency_overrides[get_provider] = lambda: fake
    try:
        response = admin_client.post(
            f"/api/v1/public/r/{available_business['public_slug']}/drafts",
            json={"rating": 3},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert response.status_code == 409 and "drafts" not in response.json()
        with Session(engine()) as session:
            usage = session.scalar(select(UsageDaily))
            assert (
                usage.generation_attempts,
                usage.generation_successes,
                usage.generation_failures,
            ) == (1, 0, 1)
    finally:
        app.dependency_overrides.pop(get_provider, None)


def test_public_generation_load_sanity(available_business, monkeypatch):
    """20 requests / 4 concurrent clients; an explicit single-worker sanity workload."""
    from app.main import app

    fake = FakeProvider(delay=0.05)
    app.dependency_overrides[get_provider] = lambda: fake
    monkeypatch.setattr(settings(), "generation_ip_limit", 100)
    monkeypatch.setattr(settings(), "generation_slug_limit", 100)
    elapsed = []

    def call(_):
        started = time.monotonic()
        with TestClient(app) as client:
            result = client.post(
                f"/api/v1/public/r/{available_business['public_slug']}/drafts",
                json={"rating": 3},
                headers={"Idempotency-Key": str(uuid.uuid4())},
            )
        elapsed.append(time.monotonic() - started)
        return result.status_code

    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(call, range(20)))
        assert statuses == [200] * 20
        assert fake.calls == 20
        with Session(engine()) as session:
            usage = session.scalar(select(UsageDaily))
            assert (
                usage.generation_attempts,
                usage.generation_successes,
                usage.generation_failures,
            ) == (20, 20, 0)
        print(
            "LOAD_SANITY "
            + json.dumps(
                {
                    "requests": 20,
                    "concurrency": 4,
                    "statuses": dict(Counter(statuses)),
                    "max_seconds": round(max(elapsed), 3),
                    "p95_seconds": round(sorted(elapsed)[18], 3),
                    "provider": "FakeProvider",
                }
            )
        )
    finally:
        app.dependency_overrides.pop(get_provider, None)
