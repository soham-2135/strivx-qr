"""Private E2E fixture server; never seeds the application database."""

# Set the isolated test environment before any application imports.
# ruff: noqa: E402
import os

import psycopg
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

base_url = os.environ.get("DATABASE_URL") or dotenv_values("../.env")["DATABASE_URL"]
assert base_url
url = make_url(base_url).set(database="strivx_e2e")
assert url.database == "strivx_e2e"
os.environ.update(
    APP_ENV="test",
    AI_PROVIDER="fake",
    DATABASE_URL=url.render_as_string(hide_password=False),
)
os.environ["ALLOWED_ORIGINS"] = '["http://127.0.0.1:5174"]'
os.environ["PUBLIC_BASE_URL"] = "http://127.0.0.1:5174"
with psycopg.connect(
    make_url(base_url)
    .set(database="postgres", drivername="postgresql")
    .render_as_string(hide_password=False),
    autocommit=True,
) as connection:
    if not connection.execute("SELECT 1 FROM pg_database WHERE datname='strivx_e2e'").fetchone():
        connection.execute("CREATE DATABASE strivx_e2e")
command.upgrade(Config("alembic.ini"), "head")

from app.cli import seed_categories
from app.db import engine
from app.models import Base, Business, Category, Plan, Subscription, User, now
from app.security import encrypt, password_hasher
from sqlalchemy import select, text
from sqlalchemy.orm import Session

with engine().begin() as connection:
    connection.execute(
        text(
            "TRUNCATE "
            + ",".join('"' + table.name + '"' for table in reversed(Base.metadata.sorted_tables))
            + " CASCADE"
        )
    )
with Session(engine()) as session, session.begin():
    seed_categories(session)
    session.add(
        User(
            email="e2e@example.test",
            password_hash=password_hasher.hash(os.environ["E2E_PASSWORD"]),
            role="super_admin",
            totp_secret=encrypt(os.environ["E2E_TOTP_SECRET"]),
            totp_confirmed=True,
        )
    )
    category = session.scalar(select(Category))
    assert category
    session.add(
        Business(
            public_slug="suspend234",
            name="E2E unavailable fixture",
            category_id=category.id,
            status="suspended",
            google_review_url="https://g.page/r/E2EUnavailable/review",
            google_url_verified=True,
        )
    )
    from datetime import timedelta

    plan = Plan(
        name="E2E fixture only",
        price_minor=10000,
        currency="INR",
        billing_period="month",
        monthly_draft_cap=100,
        published=False,
    )
    business = Business(
        public_slug="drafts2345",
        name="E2E review fixture",
        category_id=category.id,
        status="active",
        google_review_url="https://g.page/r/E2EReview/review",
        google_url_verified=True,
    )
    session.add_all([plan, business])
    session.flush()
    session.add(
        Subscription(
            business_id=business.id,
            plan_id=plan.id,
            status="active",
            valid_from=now() - timedelta(days=1),
            valid_until=now() + timedelta(days=30),
            grace_days=0,
        )
    )

import app.auth_routes
import uvicorn

# Deterministic E2E clock only: production code never reads these harness variables.
app.auth_routes.totp_time = lambda: int(os.environ["E2E_TOTP_TIME"])

uvicorn.run("app.main:app", host="127.0.0.1", port=8001, workers=1, access_log=False)
