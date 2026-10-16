import uuid
from datetime import date

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import UsageDaily, now


def increment(
    session: Session, business_id: uuid.UUID, counter: str, day: date | None = None
) -> None:
    if counter not in {
        "visits",
        "generation_attempts",
        "generation_successes",
        "generation_failures",
    }:
        raise ValueError("Invalid aggregate counter")
    statement = insert(UsageDaily).values(
        business_id=business_id, date=day or now().date(), **{counter: 1}
    )
    session.execute(
        statement.on_conflict_do_update(
            index_elements=[UsageDaily.business_id, UsageDaily.date],
            set_={counter: getattr(UsageDaily, counter) + 1},
        )
    )
