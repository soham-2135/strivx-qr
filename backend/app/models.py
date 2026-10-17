import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Entity:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Entity, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    totp_secret: Mapped[str | None] = mapped_column(Text)
    totp_confirmed: Mapped[bool] = mapped_column(default=False)
    totp_last_step: Mapped[int] = mapped_column(default=0)
    __table_args__ = (CheckConstraint("role IN ('admin','super_admin')"),)


class Category(Entity, Base):
    __tablename__ = "categories"
    key: Mapped[str] = mapped_column(String(50), unique=True)
    label: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(500), default="")
    attributes: Mapped[list[str]] = mapped_column(JSON, default=list)
    guidance: Mapped[str] = mapped_column(String(500), default="")
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)


class SectorSuggestionUsage(Base):
    __tablename__ = "sector_suggestion_usage"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (CheckConstraint("attempts >= 0"),)


class DefaultTopic(Entity, Base):
    __tablename__ = "category_default_topics"
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"))
    label: Mapped[str] = mapped_column(String(40))
    position: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("category_id", "position"),)


class Business(Entity, Base):
    __tablename__ = "businesses"
    public_slug: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"), index=True)
    google_review_url: Mapped[str] = mapped_column(String(2048))
    google_url_verified: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(String(20), default="inactive", index=True)
    logo_key: Mapped[str | None] = mapped_column(String(100))
    accent_colour: Mapped[str] = mapped_column(String(7), default="#11665b")
    language: Mapped[str] = mapped_column(String(12), default="en")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint("status IN ('inactive','active','suspended')"),)


class Topic(Entity, Base):
    __tablename__ = "business_topics"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), index=True)
    label: Mapped[str] = mapped_column(String(40))
    position: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("business_id", "position"),)


class Membership(Base):
    __tablename__ = "business_memberships"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(20))


class Audit(Entity, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(80))
    entity_type: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[uuid.UUID | None]
    changes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    ip: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(256))


class UserSession(Entity, Base):
    __tablename__ = "user_sessions"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    two_factor: Mapped[bool] = mapped_column(default=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginAttempt(Entity, Base):
    __tablename__ = "login_attempts"
    email_hmac: Mapped[str] = mapped_column(String(64), index=True)
    ip_hmac: Mapped[str] = mapped_column(String(64), index=True)
    succeeded: Mapped[bool] = mapped_column(default=False)


class Plan(Entity, Base):
    __tablename__ = "plans"
    name: Mapped[str] = mapped_column(String(100))
    price_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    billing_period: Mapped[str] = mapped_column(String(10), default="month")
    monthly_draft_cap: Mapped[int] = mapped_column(Integer)
    published: Mapped[bool] = mapped_column(default=False)
    __table_args__ = (
        CheckConstraint("price_minor >= 0 AND monthly_draft_cap >= 0"),
        CheckConstraint("billing_period IN ('month','year')"),
    )


class Subscription(Entity, Base):
    __tablename__ = "subscriptions"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), unique=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plans.id"))
    status: Mapped[str] = mapped_column(String(20))
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    grace_days: Mapped[int] = mapped_column(default=0)
    __table_args__ = (
        CheckConstraint("status IN ('trialing','active','past_due','expired','cancelled')"),
        CheckConstraint("valid_until > valid_from AND grace_days BETWEEN 0 AND 30"),
    )


class UsageDaily(Base):
    __tablename__ = "usage_daily"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    visits: Mapped[int] = mapped_column(BigInteger, default=0)
    generation_attempts: Mapped[int] = mapped_column(BigInteger, default=0)
    generation_successes: Mapped[int] = mapped_column(BigInteger, default=0)
    generation_failures: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (
        CheckConstraint(
            "visits >= 0 AND generation_attempts >= 0 AND generation_successes >= 0 AND generation_failures >= 0"
        ),
    )


class GenerationKey(Base):
    __tablename__ = "idempotency_keys"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    key: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    request_hmac: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    attempt_date: Mapped[date] = mapped_column(Date)
    quota_date: Mapped[date | None] = mapped_column(Date)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    __table_args__ = (CheckConstraint("state IN ('pending','succeeded','failed')"),)


class GlobalBudget(Base):
    __tablename__ = "global_daily_budget"
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    reserved_calls: Mapped[int] = mapped_column(BigInteger, default=0)
    pending_requests: Mapped[int] = mapped_column(BigInteger, default=0)
    successful_requests: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (
        CheckConstraint("reserved_calls >= 0"),
        CheckConstraint(
            "pending_requests >= 0 AND successful_requests >= 0", name="global_success_nonnegative"
        ),
    )


class BusinessDailyQuota(Base):
    __tablename__ = "business_daily_quota"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    pending_requests: Mapped[int] = mapped_column(BigInteger, default=0)
    successful_requests: Mapped[int] = mapped_column(BigInteger, default=0)
    __table_args__ = (
        CheckConstraint(
            "pending_requests >= 0 AND successful_requests >= 0",
            name="business_success_nonnegative",
        ),
    )


class CustomerSession(Base):
    __tablename__ = "customer_sessions"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    token_hmac: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class SecurityCounter(Base):
    __tablename__ = "security_counters"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    count: Mapped[int] = mapped_column(BigInteger, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    throttle_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint("count >= 0"),)


class ChallengeToken(Base):
    __tablename__ = "challenge_tokens"
    token_hmac: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class ReferralPolicy(Base):
    __tablename__ = "referral_policy"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    credit_minor: Mapped[int] = mapped_column(BigInteger)
    minimum_payment_minor: Mapped[int] = mapped_column(BigInteger)
    version: Mapped[int] = mapped_column(Integer, default=1)
    __table_args__ = (
        CheckConstraint(
            "id = 1 AND credit_minor > 0 AND minimum_payment_minor >= credit_minor AND version > 0"
        ),
    )


class ReferralCode(Entity, Base):
    __tablename__ = "referral_codes"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), unique=True)
    code: Mapped[str] = mapped_column(String(24), unique=True)


class Referral(Entity, Base):
    __tablename__ = "referrals"
    referrer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"))
    referred_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), unique=True)
    code_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("referral_codes.id"))
    credit_minor: Mapped[int] = mapped_column(BigInteger)
    minimum_payment_minor: Mapped[int] = mapped_column(BigInteger)
    policy_version: Mapped[int] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(20), default="attributed")
    qualifying_payment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payments.id"), unique=True
    )
    payment_hmac: Mapped[str | None] = mapped_column(String(64), unique=True)
    identity_check: Mapped[str] = mapped_column(String(300))
    __table_args__ = (
        CheckConstraint(
            "referrer_id != referred_id AND credit_minor > 0 AND minimum_payment_minor >= credit_minor"
        ),
        CheckConstraint("state IN ('attributed','granted','applied','cancelled','reversed')"),
    )


class ReferralCredit(Entity, Base):
    __tablename__ = "referral_credits"
    referral_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("referrals.id"))
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"))
    kind: Mapped[str] = mapped_column(String(12))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    reference: Mapped[str] = mapped_column(String(300))
    __table_args__ = (
        UniqueConstraint("referral_id", "kind"),
        CheckConstraint(
            "(kind = 'grant' AND amount_minor > 0) OR (kind IN ('apply','reverse') AND amount_minor < 0)"
        ),
    )


class Payment(Entity, Base):
    __tablename__ = "payments"
    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id"), index=True)
    plan_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("plans.id"))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    method: Mapped[str] = mapped_column(String(20))
    external_reference: Mapped[str] = mapped_column(String(100), default="")
    notes: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(24), default="pending_verification")
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    void_reason: Mapped[str | None] = mapped_column(String(300))
    __table_args__ = (
        CheckConstraint("amount_minor > 0"),
        CheckConstraint("currency = 'INR'"),
        CheckConstraint("method IN ('bank','upi','cash','other')"),
        CheckConstraint("status IN ('pending_verification','verified','rejected','void')"),
        CheckConstraint(
            "status != 'verified' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)"
        ),
    )
