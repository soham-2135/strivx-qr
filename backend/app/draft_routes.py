import asyncio
import logging
import uuid
from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import Field
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.abuse import check as check_risk
from app.availability import available
from app.business_service import topic_labels
from app.config import settings
from app.customer_sessions import check as check_customer_session
from app.draft_service import generate
from app.ip_risk import IPRiskProvider, get_risk_provider
from app.limits import limiter
from app.models import (
    Business,
    Category,
    GenerationKey,
    Plan,
    Subscription,
    UsageDaily,
    now,
)
from app.providers.ai.base import DraftProvider, DraftRequest, ProviderError
from app.providers.ai.factory import get_provider
from app.public_routes import resolve
from app.quotas import reserve as reserve_daily
from app.quotas import reset_seconds, settle
from app.schemas import Input
from app.security import DB, client_ip, digest
from app.turnstile import verify as verify_challenge
from app.usage import increment

router = APIRouter(prefix="/api/v1/public")
log = logging.getLogger("strivx")


class GenerationInput(Input):
    rating: int = Field(ge=1, le=5, strict=True)
    topics: list[str] = Field(default_factory=list, max_length=12)
    notes: str = Field(default="", max_length=500)
    name: str = Field(default="", max_length=60)
    website: str = Field(default="", max_length=100)
    turnstile_token: str = Field(default="", max_length=2048)


def preflight(slug: str, payload: GenerationInput, session: DB, key: uuid.UUID) -> uuid.UUID:
    if payload.website:
        raise HTTPException(422, "invalid_input")
    business = resolve(session, slug)
    if not available(session, business):
        raise HTTPException(410, "business_unavailable")
    allowed = topic_labels(session, business.id)
    if len(payload.topics) != len(set(payload.topics)) or any(
        topic not in allowed for topic in payload.topics
    ):
        raise HTTPException(422, "invalid_input")
    previous = session.get(GenerationKey, (business.id, key))
    if previous:
        fingerprint = digest(payload.model_dump_json(exclude={"turnstile_token"}))
        if previous.request_hmac != fingerprint:
            raise HTTPException(409, "idempotency_conflict")
        raise HTTPException(
            409,
            "generation_in_progress"
            if previous.state == "pending"
            else "already_completed"
            if previous.state == "succeeded"
            else "generation_failed",
            headers={"Retry-After": "2"} if previous.state == "pending" else None,
        )
    session.commit()
    return business.id


def finish(session: DB, business: Business, key: GenerationKey, success: bool) -> str | None:
    session.expire_all()
    session.scalar(
        select(Business)
        .where(Business.id == business.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    eligible = available(session, business) if success else False
    locked = session.scalar(
        select(GenerationKey)
        .where(GenerationKey.business_id == business.id, GenerationKey.key == key.key)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None or locked.state != "pending":
        session.commit()
        return None
    outcome = (
        "succeeded" if success and eligible else "business_unavailable" if success else "failed"
    )
    success = settle(session, locked, success and eligible)
    if outcome == "succeeded" and not success:
        outcome = "quota_rollover_exhausted"
    if locked.state == "pending":
        locked.state = "succeeded" if success else "failed"
        increment(
            session,
            business.id,
            "generation_successes" if success else "generation_failures",
            key.attempt_date,
        )
    session.commit()
    return outcome


def reserve(
    slug: str,
    payload: GenerationInput,
    request: Request,
    session: DB,
    idempotency_key: uuid.UUID,
) -> tuple[Business, GenerationKey, DraftRequest]:
    if payload.website:
        raise HTTPException(422, "invalid_input")
    business = resolve(session, slug)
    business = (
        session.scalar(
            select(Business)
            .where(Business.id == business.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        or business
    )
    if not available(session, business):
        raise HTTPException(410, "business_unavailable")
    fingerprint = digest(payload.model_dump_json(exclude={"turnstile_token"}))
    previous = session.get(GenerationKey, (business.id, idempotency_key))
    if previous:
        if previous.request_hmac != fingerprint:
            raise HTTPException(409, "idempotency_conflict")
        if previous.state == "pending":
            raise HTTPException(409, "generation_in_progress", headers={"Retry-After": "2"})
        raise HTTPException(
            409, "already_completed" if previous.state == "succeeded" else "generation_failed"
        )
    allowed = topic_labels(session, business.id)
    if len(payload.topics) != len(set(payload.topics)) or any(
        topic not in allowed for topic in payload.topics
    ):
        raise HTTPException(422, "invalid_input")
    config = settings()
    limiter.check(
        f"generation-slug:{business.id}",
        config.generation_slug_limit,
        config.generation_window_seconds,
    )
    current = now()
    subscription = session.scalar(
        select(Subscription).where(Subscription.business_id == business.id)
    )
    plan = session.get(Plan, subscription.plan_id) if subscription else None
    attempts = (
        session.scalar(
            select(func.coalesce(func.sum(UsageDaily.generation_attempts), 0)).where(
                UsageDaily.business_id == business.id,
                UsageDaily.date >= current.date().replace(day=1),
                UsageDaily.date <= current.date(),
            )
        )
        or 0
    )
    if plan is None or attempts >= plan.monthly_draft_cap:
        raise HTTPException(429, "monthly_cap_reached", headers={"Retry-After": "3600"})
    budget = reserve_daily(session, business.id, current.date())
    if (
        budget is None
        or budget.reserved_calls + config.ai_max_attempts > config.global_daily_call_limit
    ):
        log.warning('{"event":"global_generation_circuit_open"}')
        raise HTTPException(503, "daily_capacity_reached", headers={"Retry-After": "3600"})
    budget.reserved_calls += config.ai_max_attempts
    key = GenerationKey(
        business_id=business.id,
        key=idempotency_key,
        request_hmac=fingerprint,
        state="pending",
        attempt_date=current.date(),
        quota_date=current.date(),
        expires_at=current + timedelta(hours=24),
    )
    session.add(key)
    increment(session, business.id, "generation_attempts", current.date())
    category = session.get(Category, business.category_id)
    provider_request = DraftRequest(
        business_name=business.name,
        category=category.label if category else "",
        rating=payload.rating,
        topics=payload.topics,
        notes=payload.notes,
        language=business.language,
        styles=[],
        avoid_openings=[],
        guidance=category.guidance if category else "",
    )
    session.commit()  # reserve/count once before network I/O; customer text never enters a table
    return business, key, provider_request


@router.post("/r/{slug}/drafts")
async def drafts(
    slug: str,
    payload: GenerationInput,
    request: Request,
    response: Response,
    session: DB,
    idempotency_key: Annotated[uuid.UUID, Header()],
    provider: Annotated[DraftProvider, Depends(get_provider)],
    risk_provider: Annotated[IPRiskProvider, Depends(get_risk_provider)],
) -> dict[str, Any]:
    # Synchronous database locks must not block the async loop that drives AI calls
    # and dependency rollback. Each session is used sequentially, never concurrently.
    identifier = await run_in_threadpool(preflight, slug, payload, session, idempotency_key)
    session_challenge = await run_in_threadpool(
        check_customer_session, session, identifier, request, response
    )
    challenge_needed = await check_risk(session, identifier, client_ip(request), risk_provider)
    if (
        session_challenge
        or challenge_needed
        or (settings().turnstile_enabled and settings().turnstile_mode == "always")
    ):
        await verify_challenge(payload.turnstile_token, session)
    business, key, provider_request = await run_in_threadpool(
        reserve, slug, payload, request, session, idempotency_key
    )
    try:
        result = await generate(provider, provider_request)
    except ProviderError:
        await run_in_threadpool(finish, session, business, key, False)
        raise HTTPException(503, "generation_unavailable") from None
    except asyncio.CancelledError:
        await run_in_threadpool(finish, session, business, key, False)
        raise
    except Exception:
        await run_in_threadpool(finish, session, business, key, False)
        raise HTTPException(503, "generation_unavailable") from None
    outcome = await run_in_threadpool(finish, session, business, key, True)
    if outcome is None:
        raise HTTPException(409, "generation_failed")
    if outcome == "business_unavailable":
        raise HTTPException(410, "business_unavailable")
    if outcome == "quota_rollover_exhausted":
        raise HTTPException(
            429, "global_daily_cap_reached", headers={"Retry-After": reset_seconds()}
        )
    return {**result.model_dump(), "development_provider": settings().ai_provider == "fake"}
