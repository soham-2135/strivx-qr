import io
import secrets
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, func, or_, select

from app.business_service import dump, get_business, save_business, topic_labels
from app.config import settings
from app.models import Audit, Business, Category, DefaultTopic, Subscription, User, UserSession, now
from app.schemas import BusinessInput, Confirm, StateChange, UserInput
from app.security import DB, Admin, SuperAdmin, audit, lock_accounts, password_hasher

router = APIRouter(prefix="/api/v1/admin", tags=["administration"])


@router.get("/categories")
def categories(user: Admin, session: DB) -> list[dict[str, Any]]:
    return [
        {
            **dump(category),
            "topics": list(
                session.scalars(
                    select(DefaultTopic.label)
                    .where(DefaultTopic.category_id == category.id)
                    .order_by(DefaultTopic.position)
                )
            ),
        }
        for category in session.scalars(select(Category).order_by(Category.label))
    ]


@router.get("/businesses")
def businesses(
    user: Admin,
    session: DB,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: str = Query(default="", max_length=100),
    category: uuid.UUID | None = None,
    status: Literal["inactive", "active", "suspended", "archived"] | None = None,
    subscription_status: Literal["trialing", "active", "past_due", "expired", "cancelled"]
    | None = None,
    sort: Literal["name", "created_at"] = "created_at",
) -> dict[str, Any]:
    query = select(Business)
    if subscription_status:
        query = query.join(Subscription, Subscription.business_id == Business.id).where(
            Subscription.status == subscription_status
        )
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(
            or_(
                Business.name.ilike(f"%{escaped}%", escape="\\"),
                Business.public_slug.ilike(f"%{escaped}%", escape="\\"),
            )
        )
    if category:
        query = query.where(Business.category_id == category)
    if status == "archived":
        query = query.where(Business.archived_at.is_not(None))
    else:
        query = query.where(Business.archived_at.is_(None))
        if status:
            query = query.where(Business.status == status)
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    query = query.order_by(
        Business.name if sort == "name" else Business.created_at.desc(), Business.id
    )
    return {
        "items": [
            dump(row) for row in session.scalars(query.offset((page - 1) * size).limit(size))
        ],
        "total": total,
        "page": page,
        "size": size,
    }


@router.post("/businesses", status_code=201)
def create_business(
    payload: BusinessInput, request: Request, user: Admin, session: DB
) -> dict[str, Any]:
    result = save_business(session, request, user, payload)
    return {**dump(result), "topics": topic_labels(session, result.id)}


@router.get("/businesses/{identifier}")
def detail(identifier: uuid.UUID, user: Admin, session: DB) -> dict[str, Any]:
    business = get_business(session, identifier)
    return {**dump(business), "topics": topic_labels(session, identifier)}


@router.put("/businesses/{identifier}")
def update(
    identifier: uuid.UUID, payload: BusinessInput, request: Request, user: Admin, session: DB
) -> dict[str, Any]:
    business = save_business(session, request, user, payload, identifier)
    return {**dump(business), "topics": topic_labels(session, identifier)}


@router.post("/businesses/{identifier}/status")
def change_status(
    identifier: uuid.UUID, payload: StateChange, request: Request, user: Admin, session: DB
) -> dict[str, Any]:
    business = get_business(session, identifier, True)
    before = business.status
    if payload.status == "archived":
        business.archived_at = now()
    else:
        if business.archived_at:
            raise HTTPException(409, "business_archived")
        business.status = payload.status
    audit(
        session,
        request,
        user,
        "business.status",
        "business",
        business.id,
        {"before": before, "after": payload.status, "reason": payload.reason},
    )
    return dump(business)


@router.get("/businesses/{identifier}/audit")
def audit_list(
    identifier: uuid.UUID, user: Admin, session: DB, page: int = Query(default=1, ge=1)
) -> list[dict[str, Any]]:
    get_business(session, identifier)
    return [
        dump(row)
        for row in session.scalars(
            select(Audit)
            .where(Audit.entity_type == "business", Audit.entity_id == identifier)
            .order_by(Audit.created_at.desc())
            .offset((page - 1) * 50)
            .limit(50)
        )
    ]


@router.post("/businesses/{identifier}/logo")
async def logo(
    identifier: uuid.UUID, request: Request, file: UploadFile, user: Admin, session: DB
) -> dict[str, str]:
    business = get_business(session, identifier, True)
    raw = await file.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise HTTPException(413, "logo_too_large")
    try:
        image = Image.open(io.BytesIO(raw))
        if image.format not in {"PNG", "JPEG", "WEBP"} or max(image.size) > 4096:
            raise ValueError("Unsupported image")
        image.load()
        image.thumbnail((512, 512))
        output = io.BytesIO()
        clean_image = Image.new("RGBA", image.size)
        clean_image.paste(image.convert("RGBA"))
        clean_image.save(output, format="PNG")
    except (UnidentifiedImageError, ValueError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "invalid_logo") from exc
    key = secrets.token_hex(24) + ".png"
    directory = Path(settings().logo_directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / key).write_bytes(output.getvalue())
    business.logo_key = key
    audit(session, request, user, "business.logo", "business", identifier)
    return {"logo_url": f"/api/v1/public/logos/{key}"}


@router.get("/users")
def users(
    user: SuperAdmin, session: DB, page: int = Query(default=1, ge=1)
) -> list[dict[str, Any]]:
    return [
        {
            "id": str(row.id),
            "email": row.email,
            "role": row.role,
            "active": row.active,
            "two_factor_enrolled": row.totp_confirmed,
        }
        for row in session.scalars(
            select(User).order_by(User.created_at).offset((page - 1) * 50).limit(50)
        )
    ]


@router.post("/users", status_code=201)
def create_user(
    payload: UserInput, request: Request, user: SuperAdmin, session: DB
) -> dict[str, str]:
    lock_accounts(session)
    if session.scalar(select(User.id).where(User.email == payload.email.lower())):
        raise HTTPException(409, "account_exists")
    row = User(
        email=payload.email.lower(),
        role=payload.role,
        password_hash=password_hasher.hash(payload.password),
    )
    session.add(row)
    session.flush()
    audit(session, request, user, "user.create", "user", row.id)
    return {"id": str(row.id)}


@router.post("/users/{identifier}/{action}")
def manage_user(
    identifier: uuid.UUID,
    action: Literal["deactivate", "reset-totp"],
    payload: Confirm,
    request: Request,
    user: SuperAdmin,
    session: DB,
) -> dict[str, bool]:
    # Serialize account administration and protect the final active super-admin.
    lock_accounts(session)
    rows = list(
        session.scalars(
            select(User)
            .where(User.role == "super_admin", User.active.is_(True))
            .order_by(User.id)
            .with_for_update()
        )
    )
    target = session.get(User, identifier)
    if target is None:
        raise HTTPException(404, "not_found")
    if target.id == user.id or (target.role == "super_admin" and len(rows) <= 1):
        raise HTTPException(409, "cannot_change_own_or_last_super_admin")
    if action == "deactivate":
        target.active = False
    else:
        target.totp_secret = None
        target.totp_confirmed = False
        target.totp_last_step = 0
    session.execute(delete(UserSession).where(UserSession.user_id == identifier))
    audit(session, request, user, f"user.{action}", "user", identifier)
    return {"updated": True}
