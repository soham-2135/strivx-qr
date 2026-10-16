import uuid
from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from app.schemas import Confirm, Input


class PlanInput(Input):
    name: str = Field(min_length=1, max_length=100)
    price_minor: int = Field(ge=0, le=1_000_000_000_000, strict=True)
    currency: Literal["INR"] = "INR"
    billing_period: Literal["month", "year"]
    monthly_draft_cap: int = Field(ge=0, le=1_000_000, strict=True)
    published: bool = False


class SubscriptionInput(Input):
    plan_id: uuid.UUID
    status: Literal["trialing", "active", "past_due", "expired", "cancelled"]
    valid_from: AwareDatetime
    valid_until: AwareDatetime
    grace_days: int = Field(default=0, ge=0, le=30, strict=True)

    @field_validator("valid_from", "valid_until")
    @classmethod
    def utc(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def valid_range(self) -> Self:
        if self.valid_until <= self.valid_from:
            raise ValueError("Subscription end must be after start")
        return self


class PaymentInput(Input):
    plan_id: uuid.UUID | None = None
    amount_minor: int = Field(gt=0, le=1_000_000_000_000, strict=True)
    currency: Literal["INR"] = "INR"
    paid_at: AwareDatetime
    method: Literal["bank", "upi", "cash", "other"]
    external_reference: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=500)


class PaymentAction(Confirm):
    reason: str = Field(default="", max_length=300)
