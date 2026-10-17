import csv
import io
import logging
import uuid
from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import func, select

from app.availability import available
from app.billing_schemas import PaymentAction, PaymentInput, PlanInput, SubscriptionInput
from app.business_service import dump, get_business
from app.models import Payment, Plan, Subscription, UsageDaily, User, now
from app.schemas import DateRange
from app.security import DB, Admin, SuperAdmin, audit, lock_accounts

router = APIRouter(prefix="/api/v1/admin")
log = logging.getLogger("strivx")


@router.get("/plans")
def plans(user: Admin, session: DB, page: int = Query(default=1, ge=1)) -> list[dict[str, Any]]:
    return [
        dump(row)
        for row in session.scalars(
            select(Plan).order_by(Plan.created_at).offset((page - 1) * 100).limit(100)
        )
    ]


@router.post("/plans", status_code=201)
def create_plan(
    payload: PlanInput, request: Request, user: SuperAdmin, session: DB
) -> dict[str, Any]:
    row = Plan(**payload.model_dump())
    session.add(row)
    session.flush()
    audit(session, request, user, "plan.create", "plan", row.id, {"after": dump(row)})
    return dump(row)


@router.put("/plans/{identifier}")
def edit_plan(
    identifier: uuid.UUID, payload: PlanInput, request: Request, user: SuperAdmin, session: DB
) -> dict[str, Any]:
    row = session.scalar(select(Plan).where(Plan.id == identifier).with_for_update())
    if row is None:
        raise HTTPException(404, "not_found")
    before = dump(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    audit(
        session,
        request,
        user,
        "plan.update",
        "plan",
        identifier,
        {"before": before, "after": dump(row)},
    )
    return dump(row)


@router.get("/businesses/{identifier}/subscription")
def subscription(identifier: uuid.UUID, user: Admin, session: DB) -> dict[str, Any]:
    business = get_business(session, identifier)
    row = session.scalar(select(Subscription).where(Subscription.business_id == identifier))
    plan = session.get(Plan, row.plan_id) if row else None
    attempts = (
        session.scalar(
            select(func.coalesce(func.sum(UsageDaily.generation_attempts), 0)).where(
                UsageDaily.business_id == identifier,
                UsageDaily.date >= now().date().replace(day=1),
                UsageDaily.date <= now().date(),
            )
        )
        or 0
    )
    return {
        "subscription": dump(row) if row else None,
        "plan": dump(plan) if plan else None,
        "available": available(session, business),
        "monthly_attempts": int(attempts),
        "monthly_cap": plan.monthly_draft_cap if plan else None,
    }


@router.put("/businesses/{identifier}/subscription")
def set_subscription(
    identifier: uuid.UUID,
    payload: SubscriptionInput,
    request: Request,
    user: SuperAdmin,
    session: DB,
) -> dict[str, Any]:
    get_business(session, identifier, True)
    if session.get(Plan, payload.plan_id) is None:
        raise HTTPException(422, "invalid_plan")
    row = session.scalar(select(Subscription).where(Subscription.business_id == identifier))
    before = dump(row) if row else {}
    if row is None:
        row = Subscription(business_id=identifier)
        session.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    session.flush()
    audit(
        session,
        request,
        user,
        "subscription.update",
        "business",
        identifier,
        {"before": before, "after": dump(row)},
    )
    return dump(row)


@router.get("/businesses/{identifier}/usage")
def usage(
    identifier: uuid.UUID, user: Admin, session: DB, days: DateRange = DateRange.month
) -> dict[str, Any]:
    get_business(session, identifier)
    rows = list(
        session.scalars(
            select(UsageDaily)
            .where(
                UsageDaily.business_id == identifier,
                UsageDaily.date >= now().date() - timedelta(days=days - 1),
            )
            .order_by(UsageDaily.date)
        )
    )
    counters = ["visits", "generation_attempts", "generation_successes", "generation_failures"]
    return {
        "days": days,
        "totals": {counter: sum(getattr(row, counter) for row in rows) for counter in counters},
        "daily": [
            {
                "date": row.date.isoformat(),
                **{counter: getattr(row, counter) for counter in counters},
            }
            for row in rows
        ],
    }


@router.get("/businesses/{identifier}/payments")
def payments(
    identifier: uuid.UUID, user: Admin, session: DB, page: int = Query(default=1, ge=1)
) -> dict[str, Any]:
    get_business(session, identifier)
    query = select(Payment).where(Payment.business_id == identifier)
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    return {
        "items": [
            dump(row)
            for row in session.scalars(
                query.order_by(Payment.paid_at.desc(), Payment.id).offset((page - 1) * 20).limit(20)
            )
        ],
        "total": total,
        "page": page,
    }


@router.post("/businesses/{identifier}/payments", status_code=201)
def record_payment(
    identifier: uuid.UUID, payload: PaymentInput, request: Request, user: Admin, session: DB
) -> dict[str, Any]:
    get_business(session, identifier)
    if payload.plan_id and session.get(Plan, payload.plan_id) is None:
        raise HTTPException(422, "invalid_plan")
    row = Payment(
        business_id=identifier,
        recorded_by=user.id,
        status="pending_verification",
        **payload.model_dump(),
    )
    session.add(row)
    session.flush()
    audit(
        session,
        request,
        user,
        "payment.record",
        "business",
        identifier,
        {"payment_id": str(row.id), "amount_minor": row.amount_minor, "status": row.status},
    )
    return dump(row)


@router.post("/businesses/{identifier}/payments/{payment_id}/{action}")
def payment_action(
    identifier: uuid.UUID,
    payment_id: uuid.UUID,
    action: Literal["verify", "reject", "void"],
    payload: PaymentAction,
    request: Request,
    user: SuperAdmin,
    session: DB,
) -> dict[str, Any]:
    lock_accounts(session)
    supers = list(
        session.scalars(
            select(User)
            .where(User.role == "super_admin", User.active.is_(True))
            .order_by(User.id)
            .with_for_update()
        )
    )
    if not any(account.id == user.id for account in supers):
        raise HTTPException(401, "authentication_required")
    row = session.scalar(
        select(Payment)
        .where(Payment.business_id == identifier, Payment.id == payment_id)
        .with_for_update()
    )
    if row is None:
        raise HTTPException(404, "not_found")
    old = row.status
    warning = False
    if action == "verify":
        if old != "pending_verification":
            raise HTTPException(409, "payment_not_pending")
        if row.recorded_by == user.id and len(supers) > 1:
            raise HTTPException(403, "cannot_verify_own_payment")
        warning = row.recorded_by == user.id
        row.status = "verified"
        row.verified_by = user.id
        row.verified_at = now()
        if warning:
            log.warning('{"event":"sole_super_admin_self_verification"}')
    elif action == "reject":
        if old != "pending_verification":
            raise HTTPException(409, "payment_not_pending")
        row.status = "rejected"
    else:
        if old == "void" or not payload.reason.strip():
            raise HTTPException(409, "void_requires_reason")
        row.status = "void"
        row.void_reason = payload.reason
    session.flush()
    audit(
        session,
        request,
        user,
        "payment." + action,
        "business",
        identifier,
        {
            "payment_id": str(row.id),
            "before": old,
            "after": row.status,
            "sole_super_admin_override": warning,
        },
    )
    if action == "void":
        from app.referral_service import reverse_payment

        reverse_payment(session, row.id, user, request, payload.reason)
    return dump(row)


def csv_cell(value: Any) -> str:
    cell = str(value or "")
    return (
        "'" + cell
        if cell.lstrip().startswith(("=", "+", "-", "@")) or cell.startswith(("\t", "\r", "\n"))
        else cell
    )


@router.get("/businesses/{identifier}/payments.csv")
def export_payments(
    identifier: uuid.UUID, request: Request, user: SuperAdmin, session: DB
) -> Response:
    business = get_business(session, identifier)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    columns = [
        "id",
        "amount_minor",
        "currency",
        "paid_at",
        "method",
        "external_reference",
        "notes",
        "status",
        "recorded_by",
        "verified_by",
        "verified_at",
        "void_reason",
    ]
    writer.writerow(columns)
    for row in session.scalars(
        select(Payment)
        .where(Payment.business_id == identifier)
        .order_by(Payment.paid_at)
        .execution_options(yield_per=100)
    ):
        writer.writerow(csv_cell(getattr(row, column)) for column in columns)
    audit(session, request, user, "payment.export", "business", identifier)
    return Response(
        output.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="strivx-{business.public_slug}-payments.csv"'
        },
    )
