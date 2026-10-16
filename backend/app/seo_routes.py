from xml.sax.saxutils import escape

from fastapi import APIRouter, Response

from app.config import settings

router = APIRouter()


@router.get("/robots.txt", include_in_schema=False)
def robots() -> Response:
    base = settings().public_base_url.rstrip("/")
    return Response(
        f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /r/\nSitemap: {base}/sitemap.xml\n",
        media_type="text/plain",
    )


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap() -> Response:
    base = escape(settings().public_base_url.rstrip("/"))
    urls = "".join(f"<url><loc>{base}{path}</loc></url>" for path in ["/", "/privacy", "/terms"])
    return Response(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + urls
        + "</urlset>",
        media_type="application/xml",
    )
