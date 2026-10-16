import hashlib
import hmac
import re
import secrets
from datetime import timedelta
from typing import Annotated, Any

from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import db
from app.models import Audit, User, UserSession, now

DB = Annotated[Session, Depends(db)]
password_hasher = PasswordHasher()
dummy_hash = password_hasher.hash(secrets.token_urlsafe(24))


def digest(value: str) -> str:
    return hmac.new(
        settings().session_secret.get_secret_value().encode(), value.encode(), hashlib.sha256
    ).hexdigest()


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    if peer in settings().trusted_proxies:
        # Only the configured immediate proxy may supply the client address.
        supplied = request.headers.get("x-real-ip", "")
        import ipaddress

        try:
            return str(ipaddress.ip_address(supplied))
        except ValueError:
            pass
    return peer


def cookie_name() -> str:
    return "__Host-admin_session" if settings().app_env == "production" else "admin_session_dev"


def origin_check(request: Request) -> None:
    if request.headers.get("origin") not in settings().allowed_origins:
        raise HTTPException(403, "origin_rejected")


def encrypt(value: str) -> str:
    return (
        Fernet(settings().totp_encryption_key.get_secret_value().encode())
        .encrypt(value.encode())
        .decode()
    )


def decrypt(value: str) -> str:
    return (
        Fernet(settings().totp_encryption_key.get_secret_value().encode())
        .decrypt(value.encode())
        .decode()
    )


def validate_password(value: str) -> str:
    common = {
        "password1234",
        "password12345",
        "123456789012",
        "qwerty123456",
        "administrator",
        "letmein123456",
        "welcome123456",
        "changeme12345",
    }
    weak_prefix = re.fullmatch(
        r"(?:password|welcome|qwerty|letmein|admin(?:istrator)?|changeme)[\d\W_]*", value.casefold()
    )
    if (
        len(value) < 12
        or len(value) > 128
        or value.lower() in common
        or weak_prefix
        or value.isdecimal()
        or len(set(value)) < 4
        or re.fullmatch(r"(.{1,4})\1+", value)
    ):
        raise ValueError("Use 12–128 characters and avoid common passwords")
    return value


def audit(
    session: Session,
    request: Request | None,
    user: User | None,
    action: str,
    entity_type: str,
    entity_id: Any = None,
    changes: dict[str, Any] | None = None,
) -> None:
    session.add(
        Audit(
            actor_id=user.id if user else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes or {},
            ip=client_ip(request) if request else None,
            user_agent=request.headers.get("user-agent", "")[:256] if request else None,
        )
    )


def session_auth(request: Request, session: DB) -> tuple[User, UserSession]:
    token = request.cookies.get(cookie_name(), "")
    record = (
        session.scalar(
            select(UserSession).where(UserSession.token_hash == digest(token)).with_for_update()
        )
        if token
        else None
    )
    current = now()
    if (
        record is None
        or record.expires_at <= current
        or record.last_seen_at + timedelta(minutes=settings().session_idle_minutes) <= current
    ):
        raise HTTPException(401, "authentication_required")
    user = session.get(User, record.user_id)
    if user is None or not user.active:
        raise HTTPException(401, "authentication_required")
    if not record.two_factor and record.created_at + timedelta(minutes=5) <= current:
        raise HTTPException(401, "challenge_expired")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin_check(request)
        if not hmac.compare_digest(request.headers.get("x-csrf-token", ""), record.csrf_token):
            raise HTTPException(403, "csrf_rejected")
    record.last_seen_at = current
    session.commit()  # release the auth-row lock before administrative row locks
    return user, record


def lock_accounts(session: Session) -> None:
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": 793826534})


Auth = Annotated[tuple[User, UserSession], Depends(session_auth)]


def admin(auth: Auth) -> User:
    user, record = auth
    if not record.two_factor or not user.totp_confirmed:
        raise HTTPException(403, "two_factor_required")
    return user


Admin = Annotated[User, Depends(admin)]


def super_admin(user: Admin) -> User:
    if user.role != "super_admin":
        raise HTTPException(403, "permission_denied")
    return user


SuperAdmin = Annotated[User, Depends(super_admin)]
