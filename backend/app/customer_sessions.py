"""Anonymous abuse signals, never authentication or proof of a unique person."""

import re
import secrets
import uuid
from datetime import timedelta

from fastapi import Request, Response
from sqlalchemy.orm import Session

from app.abuse import apply_action, bump
from app.config import settings
from app.models import CustomerSession, SecurityCounter, now
from app.security import client_ip, digest


def name() -> str:
    return (
        "__Host-customer_session" if settings().app_env == "production" else "customer_session_dev"
    )


def fresh_scope(business: uuid.UUID, request: Request) -> str:
    return f"fresh-session:{business}:{client_ip(request)}"


def ensure(session: Session, business: uuid.UUID, request: Request, response: Response) -> str:
    raw = request.cookies.get(name(), "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43,128}", raw):
        token = digest(f"customer-session:{business}:{raw}")
        row = session.get(CustomerSession, (business, token))
        if row and row.expires_at > now():
            session.commit()
            return token
    raw = secrets.token_urlsafe(36)
    token = digest(f"customer-session:{business}:{raw}")
    session.add(
        CustomerSession(
            business_id=business,
            token_hmac=token,
            expires_at=now() + timedelta(hours=settings().customer_session_hours),
        )
    )
    bump(session, fresh_scope(business, request), settings().customer_session_window_seconds)
    response.set_cookie(
        name(),
        raw,
        max_age=settings().customer_session_hours * 3600,
        httponly=True,
        secure=settings().app_env == "production",
        samesite="lax",
        path="/",
    )
    return token


def check(session: Session, business: uuid.UUID, request: Request, response: Response) -> bool:
    token = ensure(session, business, request, response)
    config = settings()
    key, count = bump(
        session, f"session-requests:{business}:{token}", config.customer_session_window_seconds
    )
    fresh_key = digest(fresh_scope(business, request))
    fresh = session.get(SecurityCounter, fresh_key)
    fresh_count = fresh.count if fresh and fresh.expires_at > now() else 0
    session.commit()
    challenge = False
    if fresh_count > config.customer_fresh_session_limit:
        challenge = apply_action(session, fresh_key, fresh_count, config.customer_session_action)
    if count > config.customer_session_request_limit:
        challenge = apply_action(session, key, count, config.customer_session_action) or challenge
    return challenge
