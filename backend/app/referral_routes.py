import secrets
import uuid
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.business_service import dump
from app.config import settings
from app.models import Business, Payment, Referral, ReferralCode, ReferralCredit, ReferralPolicy
from app.referral_service import cancel, credit, subscriber
from app.schemas import Confirm, Input
from app.security import DB, SuperAdmin, audit, digest

router = APIRouter(prefix="/api/v1/admin/referrals")


class PolicyInput(Input):
    enabled: bool
    credit_minor: int = Field(ge=1, le=100_000_000, strict=True)
    minimum_payment_minor: int = Field(ge=1, le=1_000_000_000_000, strict=True)

    @model_validator(mode="after")
    def covered(self) -> "PolicyInput":
        if self.minimum_payment_minor < self.credit_minor:
            raise ValueError("Minimum qualifying payment must cover credit")
        return self


class CodeInput(Input):
    business_id: uuid.UUID


class Attribution(Input):
    code: str = Field(min_length=12, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")
    referred_id: uuid.UUID
    distinct_businesses_confirmed: Literal[True]
    identity_check: str = Field(min_length=10, max_length=300)


class Grant(Confirm):
    payment_id: uuid.UUID


class Correction(Confirm):
    reference: str = Field(min_length=10, max_length=300)


def policy(session: DB, lock: bool = False) -> ReferralPolicy:
    query = select(ReferralPolicy).where(ReferralPolicy.id == 1)
    row = session.scalar(query.with_for_update() if lock else query)
    if row is None or not row.enabled:
        raise HTTPException(409, "referral_pilot_disabled")
    return row


@router.get("/policy")
def get_policy(user: SuperAdmin, session: DB) -> dict[str, Any]:
    row = session.get(ReferralPolicy, 1)
    return {"policy": dump(row) if row else None, "manual_pilot": True}


@router.put("/policy")
def set_policy(
    payload: PolicyInput, user: SuperAdmin, request: Request, session: DB
) -> dict[str, Any]:
    session.execute(
        insert(ReferralPolicy)
        .values(
            id=1,
            enabled=False,
            credit_minor=payload.credit_minor,
            minimum_payment_minor=payload.minimum_payment_minor,
            version=1,
        )
        .on_conflict_do_nothing()
    )
    row = session.scalars(
        select(ReferralPolicy)
        .where(ReferralPolicy.id == 1)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.version += 1
    audit(
        session, request, user, "referral.policy", "referral_policy", changes={"after": dump(row)}
    )
    return dump(row)


@router.post("/codes")
def create_code(
    payload: CodeInput, user: SuperAdmin, request: Request, session: DB
) -> dict[str, Any]:
    policy(session)
    business = session.scalar(
        select(Business).where(Business.id == payload.business_id).with_for_update()
    )
    if not business or not subscriber(session, business.id):
        raise HTTPException(409, "referrer_not_eligible")
    row = session.scalar(select(ReferralCode).where(ReferralCode.business_id == business.id))
    if row is None:
        row = ReferralCode(business_id=business.id, code=secrets.token_urlsafe(12))
        session.add(row)
        session.flush()
        audit(session, request, user, "referral.code", "business", business.id)
    return {**dump(row), "link": settings().public_base_url + "/?ref=" + row.code + "#get-started"}


@router.get("/codes")
def codes(
    user: SuperAdmin, session: DB, page: int = Query(default=1, ge=1)
) -> list[dict[str, Any]]:
    return [
        {**dump(row), "link": settings().public_base_url + "/?ref=" + row.code + "#get-started"}
        for row in session.scalars(
            select(ReferralCode)
            .order_by(ReferralCode.created_at.desc())
            .offset((page - 1) * 50)
            .limit(50)
        )
    ]


@router.post("/attribute", status_code=201)
def attribute(
    payload: Attribution, user: SuperAdmin, request: Request, session: DB
) -> dict[str, Any]:
    config = policy(session)
    code = session.scalar(select(ReferralCode).where(ReferralCode.code == payload.code))
    if code is None or code.business_id == payload.referred_id:
        raise HTTPException(422, "invalid_or_self_referral")
    businesses = list(
        session.scalars(
            select(Business)
            .where(Business.id.in_([code.business_id, payload.referred_id]))
            .order_by(Business.id)
            .with_for_update()
        )
    )
    if (
        len(businesses) != 2
        or any(b.archived_at for b in businesses)
        or not subscriber(session, code.business_id)
    ):
        raise HTTPException(409, "referrer_not_eligible")
    if session.scalar(select(Referral.id).where(Referral.referred_id == payload.referred_id)):
        raise HTTPException(409, "referral_already_attributed")
    if session.scalar(
        select(Payment.id).where(
            Payment.business_id == payload.referred_id, Payment.status == "verified"
        )
    ):
        raise HTTPException(409, "referral_requires_new_onboarding")
    row = Referral(
        referrer_id=code.business_id,
        referred_id=payload.referred_id,
        code_id=code.id,
        credit_minor=config.credit_minor,
        minimum_payment_minor=config.minimum_payment_minor,
        policy_version=config.version,
        identity_check=payload.identity_check,
        state="attributed",
    )
    session.add(row)
    session.flush()
    audit(
        session,
        request,
        user,
        "referral.attribute",
        "business",
        payload.referred_id,
        {
            "referral_id": str(row.id),
            "referrer_id": str(row.referrer_id),
            "identity_check": row.identity_check,
        },
    )
    return dump(row)


@router.get("")
def referrals(user: SuperAdmin, session: DB, page: int = Query(default=1, ge=1)) -> dict[str, Any]:
    rows = list(
        session.scalars(
            select(Referral).order_by(Referral.created_at.desc()).offset((page - 1) * 50).limit(50)
        )
    )
    return {
        "items": [
            {
                **dump(row),
                "available_credit_minor": int(
                    session.scalar(
                        select(func.coalesce(func.sum(ReferralCredit.amount_minor), 0)).where(
                            ReferralCredit.referral_id == row.id
                        )
                    )
                    or 0
                ),
            }
            for row in rows
        ],
        "page": page,
        "total": session.scalar(select(func.count()).select_from(Referral)) or 0,
    }


@router.post("/{identifier}/grant")
def grant(
    identifier: uuid.UUID, payload: Grant, user: SuperAdmin, request: Request, session: DB
) -> dict[str, Any]:
    policy(session)
    initial = session.get(Referral, identifier)
    if initial is None:
        raise HTTPException(404, "not_found")
    list(
        session.scalars(
            select(Business)
            .where(Business.id.in_([initial.referrer_id, initial.referred_id]))
            .order_by(Business.id)
            .with_for_update()
        )
    )
    payment = session.scalar(
        select(Payment)
        .where(Payment.id == payload.payment_id, Payment.business_id == initial.referred_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = session.scalars(
        select(Referral)
        .where(Referral.id == identifier)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    if row.state in {"granted", "applied"}:
        if row.qualifying_payment_id != payload.payment_id:
            raise HTTPException(409, "referral_payment_conflict")
        return dump(row)
    if (
        row.state != "attributed"
        or not subscriber(session, row.referrer_id)
        or not subscriber(session, row.referred_id)
    ):
        raise HTTPException(409, "referral_not_eligible")
    if (
        payment is None
        or payment.status != "verified"
        or payment.verified_at is None
        or payment.verified_at < row.created_at
        or payment.paid_at < row.created_at
        or payment.amount_minor < row.minimum_payment_minor
        or not payment.external_reference.strip()
    ):
        raise HTTPException(409, "referral_payment_not_eligible")
    key = digest("referral-payment:" + "".join(payment.external_reference.casefold().split()))
    if session.scalar(select(Referral.id).where(Referral.payment_hmac == key)):
        raise HTTPException(409, "referral_payment_already_used")
    # Serialize shared receipt claims across different business/referral rows.
    session.execute(select(func.pg_advisory_xact_lock(int(key[:15], 16))))
    if session.scalar(select(Referral.id).where(Referral.payment_hmac == key)):
        raise HTTPException(409, "referral_payment_already_used")
    row.qualifying_payment_id = payment.id
    row.payment_hmac = key
    row.state = "granted"
    credit(session, row, "grant", user, "Verified payment qualification")
    audit(
        session,
        request,
        user,
        "referral.grant",
        "business",
        row.referrer_id,
        {
            "referral_id": str(row.id),
            "payment_id": str(payment.id),
            "credit_minor": row.credit_minor,
            "policy_version": row.policy_version,
        },
    )
    return dump(row)


@router.post("/{identifier}/{action}")
def correction(
    identifier: uuid.UUID,
    action: Literal["apply", "cancel"],
    payload: Correction,
    user: SuperAdmin,
    request: Request,
    session: DB,
) -> dict[str, Any]:
    row = session.scalar(
        select(Referral)
        .where(Referral.id == identifier)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if row is None:
        raise HTTPException(404, "not_found")
    if action == "cancel":
        cancel(session, row, user, request, payload.reference)
    elif row.state == "applied":
        return dump(row)
    elif row.state != "granted":
        raise HTTPException(409, "referral_not_granted")
    else:
        credit(session, row, "apply", user, payload.reference)
        row.state = "applied"
        audit(
            session,
            request,
            user,
            "referral.apply",
            "business",
            row.referrer_id,
            {"referral_id": str(row.id), "reference": payload.reference},
        )
    return dump(row)
