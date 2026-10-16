import asyncio
import logging
import uuid
from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from starlette.concurrency import run_in_threadpool

from app.availability import available
from app.business_service import topic_labels
from app.config import settings
from app.draft_service import generate
from app.limits import limiter
from app.models import (
    Business,
    Category,
    GenerationKey,
    GlobalBudget,
    Plan,
    Subscription,
    UsageDaily,
    now,
)
from app.providers.ai.base import DraftProvider, DraftRequest, ProviderError
from app.providers.ai.factory import get_provider
from app.public_routes import resolve
from app.schemas import Input
from app.security import DB, client_ip, digest
from app.usage import increment

router = APIRouter(prefix="/api/v1/public")
log = logging.getLogger("strivx")


class GenerationInput(Input):
    rating: int = Field(ge=1, le=5, strict=True)
    topics: list[str] = Field(default_factory=list, max_length=12)
    notes: str = Field(default="", max_length=500)
    name: str = Field(default="", max_length=60)
    website: str = Field(default="", max_length=100)


def finish(session: DB, business: Business, key: GenerationKey, success: bool) -> bool | None:
    if success:
        session.expire_all()
        session.scalar(
            select(Business)
            .where(Business.id == business.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        success = available(session, business)
    locked = session.scalar(
        select(GenerationKey)
        .where(GenerationKey.business_id == business.id, GenerationKey.key == key.key)
        .with_for_update()
    )
    if locked is None or locked.state != "pending":
        session.commit()
        return None
    if locked.state == "pending":
        locked.state = "succeeded" if success else "failed"
        increment(
            session,
            business.id,
            "generation_successes" if success else "generation_failures",
            key.attempt_date,
        )
    session.commit()
    return success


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
        session.scalar(select(Business).where(Business.id == business.id).with_for_update())
        or business
    )
    if not available(session, business):
        raise HTTPException(410, "business_unavailable")
    fingerprint = digest(payload.model_dump_json())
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
        f"generation-ip:{digest(client_ip(request))}:{business.id}",
        config.generation_ip_limit,
        config.generation_window_seconds,
    )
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
    session.execute(
        insert(GlobalBudget).values(date=current.date(), reserved_calls=0).on_conflict_do_nothing()
    )
    budget = session.scalar(
        select(GlobalBudget).where(GlobalBudget.date == current.date()).with_for_update()
    )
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
    )
    session.commit()  # reserve/count once before network I/O; customer text never enters a table
    return business, key, provider_request


@router.post("/r/{slug}/drafts")
async def drafts(
    slug: str,
    payload: GenerationInput,
    request: Request,
    session: DB,
    idempotency_key: Annotated[uuid.UUID, Header()],
    provider: Annotated[DraftProvider, Depends(get_provider)],
) -> dict[str, Any]:
    # Synchronous database locks must not block the async loop that drives AI calls
    # and dependency rollback. Each session is used sequentially, never concurrently.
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
    if not outcome:
        raise HTTPException(410, "business_unavailable")
    return {**result.model_dump(), "development_provider": settings().ai_provider == "fake"}
