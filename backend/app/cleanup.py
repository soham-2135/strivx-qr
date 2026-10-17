from datetime import timedelta

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import TextClause

from app.models import (
    Audit,
    Business,
    BusinessDailyQuota,
    ChallengeToken,
    CustomerSession,
    GenerationKey,
    GlobalBudget,
    LoginAttempt,
    SectorSuggestionUsage,
    SecurityCounter,
    UsageDaily,
    UserSession,
    now,
)
from app.quotas import settle
from app.usage import increment


def cleanup(session: Session) -> dict[str, int]:
    current = now()
    recovered = 0
    stale = list(
        session.execute(
            select(GenerationKey.business_id, GenerationKey.key).where(
                GenerationKey.state == "pending",
                GenerationKey.created_at < current - timedelta(minutes=2),
            )
        )
    )
    for business_id, identifier in stale:
        if (
            session.scalar(
                select(Business).where(Business.id == business_id).with_for_update(skip_locked=True)
            )
            is None
        ):
            continue
        key = session.scalar(
            select(GenerationKey)
            .where(GenerationKey.business_id == business_id, GenerationKey.key == identifier)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
        if key is None or key.state != "pending":
            continue
        settle(session, key, False)
        key.state = "failed"
        increment(session, key.business_id, "generation_failures", key.attempt_date)
        recovered += 1
    session.flush()
    session.execute(delete(ChallengeToken).where(ChallengeToken.expires_at <= current))
    session.execute(delete(CustomerSession).where(CustomerSession.expires_at <= current))
    session.execute(delete(SecurityCounter).where(SecurityCounter.expires_at <= current))
    session.execute(
        delete(SectorSuggestionUsage).where(
            SectorSuggestionUsage.date < current.date() - timedelta(days=31)
        )
    )
    session.execute(
        delete(LoginAttempt).where(LoginAttempt.created_at < current - timedelta(days=30))
    )
    session.execute(delete(UserSession).where(UserSession.expires_at <= current))
    session.execute(
        delete(GenerationKey).where(
            GenerationKey.expires_at <= current, GenerationKey.state != "pending"
        )
    )
    session.execute(
        delete(GlobalBudget).where(
            GlobalBudget.date < current.date() - timedelta(days=31),
            GlobalBudget.pending_requests == 0,
        )
    )
    session.execute(
        delete(BusinessDailyQuota).where(
            BusinessDailyQuota.date < current.date() - timedelta(days=31),
            BusinessDailyQuota.pending_requests == 0,
        )
    )
    session.execute(delete(UsageDaily).where(UsageDaily.date < func_month_cutoff()))
    session.execute(text("SET LOCAL strivx.retention = 'on'"))
    session.execute(delete(Audit).where(Audit.created_at < text("now() - interval '24 months'")))
    return {"recovered_pending_generations": recovered}


def func_month_cutoff() -> TextClause:
    return text("(now() - interval '24 months')::date")
