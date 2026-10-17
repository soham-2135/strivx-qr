"""Server-authoritative Siteverify and shared token replay protection."""

from datetime import datetime, timedelta
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.models import ChallengeToken, now
from app.security import digest


def claim(session: Session, token: str) -> None:
    if not token or len(token) > 2048:
        raise HTTPException(403, "challenge_required")
    key = session.scalar(
        insert(ChallengeToken)
        .values(token_hmac=digest(token), expires_at=now() + timedelta(minutes=10))
        .on_conflict_do_nothing()
        .returning(ChallengeToken.token_hmac)
    )
    session.commit()  # never hold a database transaction during Siteverify
    if key is None:
        raise HTTPException(403, "challenge_failed")


async def verify(token: str, session: Session) -> None:
    config = settings()
    if not config.turnstile_enabled:
        return
    await run_in_threadpool(claim, session, token)
    try:
        async with httpx.AsyncClient(timeout=4, follow_redirects=False) as client:
            response = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                json={"secret": config.turnstile_secret_key.get_secret_value(), "response": token},
            )
        if response.status_code != 200:
            raise ValueError
        data = response.json()
        timestamp = datetime.fromisoformat(data["challenge_ts"].replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError
        age = (now() - timestamp).total_seconds()
        if (
            data.get("success") is not True
            or data.get("hostname") != urlsplit(config.public_base_url).hostname
            or data.get("action") != "draft"
            or not -30 <= age <= 300
        ):
            raise ValueError
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(403, "challenge_failed") from None
