from datetime import timedelta

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import TextClause

from app.models import (
    Audit,
    GenerationKey,
    GlobalBudget,
    LoginAttempt,
    UsageDaily,
    UserSession,
    now,
)
from app.usage import increment


def cleanup(session: Session) -> dict[str, int]:
    current = now()
    recovered = 0
    for key in session.scalars(
        select(GenerationKey)
        .where(
            GenerationKey.state == "pending",
            GenerationKey.created_at < current - timedelta(minutes=2),
        )
        .with_for_update(skip_locked=True)
    ):
        key.state = "failed"
        increment(session, key.business_id, "generation_failures", key.attempt_date)
        recovered += 1
    session.flush()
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
        delete(GlobalBudget).where(GlobalBudget.date < current.date() - timedelta(days=31))
    )
    session.execute(delete(UsageDaily).where(UsageDaily.date < func_month_cutoff()))
    session.execute(text("SET LOCAL strivx.retention = 'on'"))
    session.execute(delete(Audit).where(Audit.created_at < text("now() - interval '24 months'")))
    return {"recovered_pending_generations": recovered}


def func_month_cutoff() -> TextClause:
    return text("(now() - interval '24 months')::date")
