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
