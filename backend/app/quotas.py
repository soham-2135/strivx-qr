"""DB reservations. Caller locks the business first and commits before provider I/O."""

import math
import uuid
from datetime import UTC, date, datetime, time, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.models import BusinessDailyQuota, GenerationKey, GlobalBudget, now


def reset_seconds(at: datetime | None = None) -> str:
    at = at or now()
    end = datetime.combine(at.date() + timedelta(days=1), time(), tzinfo=UTC)
    return str(max(1, math.ceil((end - at).total_seconds())))


def rows(
    session: Session, business: uuid.UUID, day: date
) -> tuple[GlobalBudget, BusinessDailyQuota]:
    session.execute(
        insert(GlobalBudget)
        .values(date=day, reserved_calls=0, pending_requests=0, successful_requests=0)
        .on_conflict_do_nothing()
    )
    global_row = session.scalars(
        select(GlobalBudget)
        .where(GlobalBudget.date == day)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    session.execute(
        insert(BusinessDailyQuota)
        .values(business_id=business, date=day, pending_requests=0, successful_requests=0)
        .on_conflict_do_nothing()
    )
    business_row = session.scalars(
        select(BusinessDailyQuota)
        .where(BusinessDailyQuota.business_id == business, BusinessDailyQuota.date == day)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    return global_row, business_row


def full(global_row: GlobalBudget, business_row: BusinessDailyQuota) -> str | None:
    config = settings()
    if global_row.pending_requests + global_row.successful_requests >= int(
        config.global_daily_generation_limit or 0
    ):
        return "global_daily_cap_reached"
    if (
        business_row.pending_requests + business_row.successful_requests
        >= config.business_daily_generation_limit
    ):
        return "business_daily_cap_reached"
    return None


def reserve(session: Session, business: uuid.UUID, day: date) -> GlobalBudget:
    global_row, business_row = rows(session, business, day)
    code = full(global_row, business_row)
    if code:
        raise HTTPException(429, code, headers={"Retry-After": reset_seconds()})
    global_row.pending_requests += 1
    business_row.pending_requests += 1
    session.flush()
    return global_row


def settle(session: Session, key: GenerationKey, success: bool) -> bool:
    if key.quota_date is None:
        # Legacy records have no reservation. Deploy with old workers drained.
        return success
    original_day = key.quota_date
    global_row, business_row = rows(session, key.business_id, original_day)
    if global_row.pending_requests < 1 or business_row.pending_requests < 1:
        raise RuntimeError("Quota reservation invariant failed")
    global_row.pending_requests -= 1
    business_row.pending_requests -= 1
    session.flush()
    if success:
        completion_day = now().date()
        if completion_day != original_day:
            global_row, business_row = rows(session, key.business_id, completion_day)
            if full(global_row, business_row):
                return False
            key.quota_date = completion_day
        global_row.successful_requests += 1
        business_row.successful_requests += 1
    session.flush()
    return success
