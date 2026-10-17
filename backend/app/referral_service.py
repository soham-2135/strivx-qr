"""No review-related eligibility; all credits require internal financial review."""

import uuid

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Business, Referral, ReferralCredit, Subscription, User, now
from app.security import audit


def subscriber(session: Session, identifier: uuid.UUID) -> bool:
    business = session.get(Business, identifier)
    sub = session.scalar(select(Subscription).where(Subscription.business_id == identifier))
    return bool(
        business
        and business.status == "active"
        and business.archived_at is None
        and sub
        and sub.status == "active"
        and sub.valid_from <= now() < sub.valid_until
    )


def credit(session: Session, referral: Referral, kind: str, user: User, reference: str) -> None:
    session.add(
        ReferralCredit(
            referral_id=referral.id,
            business_id=referral.referrer_id,
            kind=kind,
            amount_minor=referral.credit_minor if kind == "grant" else -referral.credit_minor,
            actor_id=user.id,
            reference=reference,
        )
    )


def cancel(session: Session, referral: Referral, user: User, request: Request, reason: str) -> None:
    before = referral.state
    if before in {"cancelled", "reversed"}:
        return
    if before in {"granted", "applied"}:
        credit(session, referral, "reverse", user, reason)
        referral.state = "reversed"
    else:
        referral.state = "cancelled"
    audit(
        session,
        request,
        user,
        "referral.cancel",
        "business",
        referral.referrer_id,
        {
            "referral_id": str(referral.id),
            "before": before,
            "after": referral.state,
            "reason": reason,
            "manual_recovery_required": before == "applied",
        },
    )


def reverse_payment(
    session: Session, payment: uuid.UUID, user: User, request: Request, reason: str
) -> None:
    # Billing already locks payment first; grant follows the same order.
    referral = session.scalar(
        select(Referral)
        .where(Referral.qualifying_payment_id == payment)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if referral:
        cancel(session, referral, user, request, "Payment void: " + reason[:270])
