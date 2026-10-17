from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from sqlalchemy import func, select

from app.config import settings
from app.models import Business, Category, GlobalBudget, Payment, Subscription, UsageDaily, now
from app.quotas import reset_seconds
from app.schemas import DateRange
from app.security import DB, Admin

router = APIRouter(prefix="/api/v1/admin")


@router.get("/dashboard")
def dashboard(user: Admin, session: DB, days: DateRange = DateRange.month) -> dict[str, Any]:
    current = now()
    budget = session.get(GlobalBudget, current.date())
    config = settings()
    status_counts = {
        status: count
        for status, count in session.execute(
            select(Business.status, func.count())
            .where(Business.archived_at.is_(None))
            .group_by(Business.status)
        )
    }
    categories = [
        {"category": label, "count": count}
        for label, count in session.execute(
            select(Category.label, func.count(Business.id))
            .join(Business, Business.category_id == Category.id)
            .where(Business.archived_at.is_(None))
            .group_by(Category.label)
        )
    ]
    totals = {}
    for counter in ["visits", "generation_attempts", "generation_successes", "generation_failures"]:
        totals[counter] = int(
            session.scalar(
                select(func.coalesce(func.sum(getattr(UsageDaily, counter)), 0)).where(
                    UsageDaily.date >= current.date() - timedelta(days=days - 1),
                    UsageDaily.date <= current.date(),
                )
            )
            or 0
        )
    # INTERVAL uses a bound integer expression, not request-controlled SQL text.
    expired = (
        session.scalar(
            select(func.count())
            .select_from(Subscription)
            .join(Business)
            .where(
                Business.archived_at.is_(None),
                Subscription.valid_until + func.make_interval(0, 0, 0, Subscription.grace_days)
                <= current,
            )
        )
        or 0
    )
    return {
        "security": {
            "ip_risk_configured": config.ip_risk_enabled and config.ip_risk_provider != "none",
            "ip_risk_provider": config.ip_risk_provider
            if config.ip_risk_enabled
            else "unconfigured",
            "risk_action": config.risk_action,
        },
        "global_today": {
            "date": current.date().isoformat(),
            "successful_requests": budget.successful_requests if budget else 0,
            "pending_requests": budget.pending_requests if budget else 0,
            "limit": config.global_daily_generation_limit,
            "business_daily_limit": config.business_daily_generation_limit,
            "provider_calls_reserved": budget.reserved_calls if budget else 0,
            "resets_in_seconds": int(reset_seconds(current)),
        },
        "days": days,
        "total_businesses": sum(status_counts.values()),
        "business_status": status_counts,
        "expired_subscriptions": expired,
        "businesses_by_category": categories,
        "usage": totals,
        "subscription_status": dict(
            session.execute(select(Subscription.status, func.count()).group_by(Subscription.status))
            .tuples()
            .all()
        ),
        "payment_status": dict(
            session.execute(select(Payment.status, func.count()).group_by(Payment.status))
            .tuples()
            .all()
        ),
    }
