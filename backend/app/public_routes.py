import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select

from app.availability import available
from app.business_service import topic_labels
from app.config import settings
from app.customer_sessions import ensure as ensure_customer_session
from app.limits import limiter
from app.models import Business, Category, Plan
from app.security import DB, client_ip, cookie_name, digest
from app.usage import increment

router = APIRouter(prefix="/api/v1/public", tags=["public"])


@router.get("/config")
def public_config() -> dict[str, Any]:
    config = settings()
    return {
        "brand": config.brand,
        "contact_email": config.contact_email,
        "currency": config.default_currency,
        "ai_provider": config.ai_provider,
        "development_provider": config.ai_provider == "fake",
        "public_base_url": config.public_base_url,
        "turnstile_enabled": config.turnstile_enabled,
        "turnstile_site_key": config.turnstile_site_key if config.turnstile_enabled else "",
    }


@router.get("/plans")
def published_plans(session: DB, page: int = Query(default=1, ge=1)) -> list[dict[str, Any]]:
    return [
        {
            "name": row.name,
            "price_minor": row.price_minor,
            "currency": row.currency,
            "billing_period": row.billing_period,
            "monthly_draft_cap": row.monthly_draft_cap,
        }
        for row in session.scalars(
            select(Plan)
            .where(Plan.published.is_(True))
            .order_by(Plan.price_minor, Plan.id)
            .offset((page - 1) * 100)
            .limit(100)
        )
    ]


@router.get("/categories")
def public_categories(session: DB, page: int = Query(default=1, ge=1)) -> list[dict[str, str]]:
    return [
        {"key": row.key, "label": row.label}
        for row in session.scalars(
            select(Category).order_by(Category.created_at).offset((page - 1) * 100).limit(100)
        )
    ]


def resolve(session: DB, slug: str) -> Business:
    if not re.fullmatch(r"[23456789abcdefghjkmnpqrstuvwxyz]{8,10}", slug):
        raise HTTPException(404, "not_found")
    business = session.scalar(select(Business).where(Business.public_slug == slug))
    if business is None:
        raise HTTPException(404, "not_found")
    return business


@router.get("/r/{slug}")
def landing(slug: str, request: Request, response: Response, session: DB) -> Any:
    limiter.check(
        "resolve:" + digest(client_ip(request)),
        settings().resolution_ip_limit,
        settings().resolution_window_seconds,
    )
    business = resolve(session, slug)
    if not available(session, business):
        return JSONResponse(
            {
                "available": False,
                "name": settings().brand,
                "message": "Review drafting is currently unavailable for this business.",
            },
            status_code=410,
            headers={"X-Robots-Tag": "noindex"},
        )
    category = session.get(Category, business.category_id)
    ensure_customer_session(session, business.id, request, response)
    if not re.search(
        r"bot|crawl|spider|preview|headless", request.headers.get("user-agent", ""), re.I
    ) and not request.cookies.get(cookie_name()):
        increment(session, business.id, "visits")
    return {
        "name": business.name,
        "category": category.label if category else "",
        "logo_url": f"/api/v1/public/logos/{business.logo_key}" if business.logo_key else None,
        "accent_colour": business.accent_colour,
        "topics": topic_labels(session, business.id),
        "language": business.language,
        "google_review_url": business.google_review_url,
        "turnstile": {
            "enabled": settings().turnstile_enabled,
            "required": settings().turnstile_mode == "always",
            "site_key": settings().turnstile_site_key if settings().turnstile_enabled else "",
        },
    }


@router.get("/logos/{key}")
def logo(key: str) -> FileResponse:
    if not re.fullmatch(r"[0-9a-f]{48}\.png", key):
        raise HTTPException(404, "not_found")
    file = Path(settings().logo_directory) / key
    if not file.is_file():
        raise HTTPException(404, "not_found")
    return FileResponse(
        file,
        media_type="image/png",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "public, max-age=3600"},
    )
