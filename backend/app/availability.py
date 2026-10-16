from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Business, Subscription, now


def effective(
    business: Business, subscription: Subscription | None, at: datetime | None = None
) -> bool:
    at = at or now()
    return bool(
        business.status == "active"
        and business.archived_at is None
        and business.google_url_verified
        and subscription
        and subscription.status in {"trialing", "active"}
        and subscription.valid_from
        <= at
        < subscription.valid_until + timedelta(days=subscription.grace_days)
    )


def available(session: Session, business: Business) -> bool:
    return effective(
        business,
        session.scalar(select(Subscription).where(Subscription.business_id == business.id)),
    )
