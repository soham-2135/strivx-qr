"""Shared risk signals and configurable NAT-tolerant actions before AI."""

import json
import logging
import math
import uuid
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import case, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.ip_risk import IPRiskProvider, RiskUnavailable
from app.models import SecurityCounter, now
from app.security import digest

log = logging.getLogger("strivx.security")


def bump(session: Session, scope: str, window: int) -> tuple[str, int]:
    current = now()
    key = digest(scope)
    expired = SecurityCounter.expires_at <= current
    statement = insert(SecurityCounter).values(
        key=key, count=1, expires_at=current + timedelta(seconds=window), throttle_until=None
    )
    count = session.scalar(
        statement.on_conflict_do_update(
            index_elements=[SecurityCounter.key],
            set_={
                "count": case((expired, 1), else_=SecurityCounter.count + 1),
                "expires_at": case(
                    (expired, current + timedelta(seconds=window)), else_=SecurityCounter.expires_at
                ),
                "throttle_until": case((expired, None), else_=SecurityCounter.throttle_until),
            },
        ).returning(SecurityCounter.count)
    )
    session.commit()
    return key, int(count or 1)


def apply_action(session: Session, key: str, count: int, action: str) -> bool:
    config = settings()
    log.info(json.dumps({"event": "abuse_signal", "action": action, "count": count}))
    if action == "challenge":
        return True
    if action == "reject_repeated" and count >= config.risk_reject_threshold:
        raise HTTPException(
            403, "repeated_abuse", headers={"Retry-After": str(config.risk_throttle_seconds)}
        )
    if action in {"throttle", "reject_repeated"}:
        row = session.scalar(
            select(SecurityCounter)
            .where(SecurityCounter.key == key)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        current = now()
        if row and row.expires_at > current:
            if row.throttle_until is None:
                row.throttle_until = current + timedelta(seconds=config.risk_throttle_seconds)
            remaining = math.ceil((row.throttle_until - current).total_seconds())
            session.commit()
            if remaining > 0:
                raise HTTPException(429, "rate_limited", headers={"Retry-After": str(remaining)})
    return False


async def check(session: Session, business: uuid.UUID, ip: str, provider: IPRiskProvider) -> bool:
    config = settings()
    key, count = await run_in_threadpool(
        bump, session, f"generation:{business}:{ip}", config.generation_window_seconds
    )
    action = config.risk_action
    flagged = count > config.generation_ip_limit
    try:
        signals = await provider.assess(ip)
        flagged = flagged or signals.flagged
    except RiskUnavailable:
        flagged = True
        action = config.risk_outage_action
        log.warning('{"event":"risk_provider_unavailable"}')
    if flagged:
        return await run_in_threadpool(apply_action, session, key, count, action)
    return False
