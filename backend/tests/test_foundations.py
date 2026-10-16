import pytest
from pydantic import ValidationError

from app.config import Settings


def test_health_and_ready(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").status_code == 200
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_unsafe_settings_rejected():
    with pytest.raises(ValidationError):
        Settings(web_concurrency=2)
    with pytest.raises(ValidationError):
        Settings(app_env="production", ai_provider="fake")
    with pytest.raises(ValidationError):
        Settings(app_env="production", demo_data=True)
