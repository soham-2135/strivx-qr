import uuid
from typing import Literal

from fastapi import APIRouter, Request, Response

from app.business_service import get_business
from app.qr import generate
from app.security import DB, Admin, audit

router = APIRouter(prefix="/api/v1/admin")


@router.get("/businesses/{identifier}/qr.{format}")
def download(
    identifier: uuid.UUID, format: Literal["png", "svg"], request: Request, user: Admin, session: DB
) -> Response:
    business = get_business(session, identifier)
    audit(session, request, user, "qr.download", "business", identifier, {"format": format})
    # Filenames use a fixed safe prefix; display-brand text is never a header value.
    return Response(
        generate(business, format == "svg"),
        media_type="image/svg+xml" if format == "svg" else "image/png",
        headers={
            "Content-Disposition": f'attachment; filename="strivx-{business.public_slug}-qr.{format}"'
        },
    )
