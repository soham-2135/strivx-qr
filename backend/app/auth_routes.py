import secrets
import time
from datetime import timedelta
from typing import Any

import pyotp
from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import delete, func, or_, select, text

from app.config import settings
from app.models import LoginAttempt, User, UserSession, now
from app.schemas import Login, TOTPCode
from app.security import (
    DB,
    Auth,
    audit,
    client_ip,
    cookie_name,
    decrypt,
    digest,
    dummy_hash,
    encrypt,
    origin_check,
    password_hasher,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


def totp_time() -> int:
    return int(time.time())


def issue(session: DB, user: User, response: Response, verified: bool) -> UserSession:
    token = secrets.token_urlsafe(48)
    record = UserSession(
        user_id=user.id,
        token_hash=digest(token),
        csrf_token=secrets.token_hex(32),
        two_factor=verified,
        expires_at=now() + timedelta(hours=settings().session_absolute_hours),
    )
    session.add(record)
    session.flush()
    response.set_cookie(
        cookie_name(),
        token,
        max_age=settings().session_absolute_hours * 3600,
        httponly=True,
        secure=settings().app_env == "production",
        samesite="lax",
        path="/",
    )
    return record


def identity(user: User, record: UserSession) -> dict[str, Any]:
    return {
        "email": user.email,
        "role": user.role,
        "authenticated": record.two_factor,
        "enrollment_required": not user.totp_confirmed,
        "csrf_token": record.csrf_token,
    }


@router.post("/login")
def login(payload: Login, request: Request, response: Response, session: DB) -> dict[str, Any]:
    origin_check(request)
    email = payload.email.strip().lower()
    email_key, ip_key = digest(email), digest(client_ip(request))
    for lock_key in sorted({email_key, ip_key}):
        session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": int(lock_key[:15], 16)})
    failures = (
        session.scalar(
            select(func.count())
            .select_from(LoginAttempt)
            .where(
                or_(LoginAttempt.email_hmac == email_key, LoginAttempt.ip_hmac == ip_key),
                LoginAttempt.succeeded.is_(False),
                LoginAttempt.created_at > now() - timedelta(minutes=15),
            )
        )
        or 0
    )
    if failures >= 5:
        raise HTTPException(429, "login_temporarily_locked", headers={"Retry-After": "900"})
    user = session.scalar(select(User).where(User.email == email))
    valid = False
    try:
        valid = password_hasher.verify(user.password_hash if user else dummy_hash, payload.password)
    except VerificationError:
        pass
    succeeded = bool(valid and user and user.active)
    session.add(LoginAttempt(email_hmac=email_key, ip_hmac=ip_key, succeeded=succeeded))
    audit(
        session,
        request,
        user,
        "login.password_success" if succeeded else "login.failure",
        "user",
        user.id if user else None,
    )
    if not succeeded or user is None:
        session.commit()  # failed authentication evidence must survive the HTTP exception
        raise HTTPException(401, "invalid_credentials")
    record = issue(session, user, response, False)
    return identity(user, record)


@router.get("/me")
def me(auth: Auth) -> dict[str, Any]:
    return identity(*auth)


@router.post("/totp/setup")
def setup(request: Request, auth: Auth, session: DB) -> dict[str, str]:
    user, _ = auth
    if user.totp_confirmed:
        raise HTTPException(409, "already_enrolled")
    if not user.totp_secret:
        user.totp_secret = encrypt(pyotp.random_base32())
        audit(session, request, user, "totp.enrollment_started", "user", user.id)
    secret = decrypt(user.totp_secret)
    return {
        "secret": secret,
        "uri": pyotp.TOTP(secret).provisioning_uri(user.email, issuer_name=settings().brand),
    }


@router.post("/totp/verify")
def verify(
    payload: TOTPCode, request: Request, response: Response, auth: Auth, session: DB
) -> dict[str, Any]:
    user, old = auth
    # Lock the user too, so parallel sessions cannot reuse the same time step.
    user = session.scalar(select(User).where(User.id == user.id).with_for_update()) or user
    attempts = (
        session.scalar(
            select(func.count())
            .select_from(LoginAttempt)
            .where(
                LoginAttempt.email_hmac == digest(user.email),
                LoginAttempt.succeeded.is_(False),
                LoginAttempt.created_at > now() - timedelta(minutes=15),
            )
        )
        or 0
    )
    if attempts >= 5:
        raise HTTPException(429, "login_temporarily_locked", headers={"Retry-After": "900"})
    step = totp_time() // 30
    if (
        not user.totp_secret
        or user.totp_last_step >= step
        or not secrets.compare_digest(
            pyotp.TOTP(decrypt(user.totp_secret)).at(step * 30), payload.code
        )
    ):
        session.add(
            LoginAttempt(
                email_hmac=digest(user.email), ip_hmac=digest(client_ip(request)), succeeded=False
            )
        )
        audit(session, request, user, "totp.failure", "user", user.id)
        session.commit()
        raise HTTPException(401, "invalid_credentials")
    user.totp_last_step = step
    user.totp_confirmed = True
    session.delete(old)
    record = issue(session, user, response, True)
    audit(session, request, user, "login.success", "user", user.id)
    return identity(user, record)


@router.post("/logout")
def logout(response: Response, auth: Auth, session: DB) -> dict[str, bool]:
    session.execute(delete(UserSession).where(UserSession.id == auth[1].id))
    response.delete_cookie(
        cookie_name(),
        path="/",
        secure=settings().app_env == "production",
        httponly=True,
        samesite="lax",
    )
    return {"logged_out": True}
