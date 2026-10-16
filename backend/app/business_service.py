import secrets
import uuid
from datetime import datetime
from typing import Any

from fastapi import HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Base, Business, Category, DefaultTopic, Topic, User
from app.schemas import BusinessInput
from app.security import audit

ALPHABET = "23456789abcdefghjkmnpqrstuvwxyz"


def slug() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(10))


def dump(row: Base) -> dict[str, Any]:
    def scalar(value: Any) -> Any:
        return (
            str(value)
            if isinstance(value, uuid.UUID)
            else value.isoformat()
            if isinstance(value, datetime)
            else value
        )

    return {column.name: scalar(getattr(row, column.name)) for column in row.__table__.columns}


def get_business(session: Session, identifier: uuid.UUID, lock: bool = False) -> Business:
    query = select(Business).where(Business.id == identifier)
    result = session.scalar(query.with_for_update() if lock else query)
    if result is None:
        raise HTTPException(404, "not_found")
    return result


def topic_labels(session: Session, identifier: uuid.UUID) -> list[str]:
    return list(
        session.scalars(
            select(Topic.label).where(Topic.business_id == identifier).order_by(Topic.position)
        )
    )


def save_business(
    session: Session,
    request: Request,
    actor: User,
    payload: BusinessInput,
    identifier: uuid.UUID | None = None,
) -> Business:
    if session.get(Category, payload.category_id) is None:
        raise HTTPException(422, "invalid_category")
    business = (
        get_business(session, identifier, True) if identifier else Business(public_slug=slug())
    )
    before = dump(business) if identifier else {}
    old_url = business.google_review_url if identifier else None
    fields = payload.model_dump(exclude={"topics"})
    if identifier and old_url != payload.google_review_url:
        # A destination change always requires fresh human verification.
        fields["google_url_verified"] = False
    for key, value in fields.items():
        setattr(business, key, value)
    session.add(business)
    session.flush()
    labels = payload.topics
    if labels is None and not identifier:
        labels = list(
            session.scalars(
                select(DefaultTopic.label)
                .where(DefaultTopic.category_id == payload.category_id)
                .order_by(DefaultTopic.position)
            )
        )
    if labels is not None:
        session.execute(delete(Topic).where(Topic.business_id == business.id))
        for position, label in enumerate(labels):
            session.add(Topic(business_id=business.id, label=label, position=position))
        audit(
            session, request, actor, "business.topics", "business", business.id, {"topics": labels}
        )
    audit(
        session,
        request,
        actor,
        "business.update" if identifier else "business.create",
        "business",
        business.id,
        {"before": before, "after": dump(business)},
    )
    if identifier and old_url != business.google_review_url:
        audit(
            session,
            request,
            actor,
            "business.google_url",
            "business",
            business.id,
            {"old": old_url, "new": business.google_review_url},
        )
    return business
