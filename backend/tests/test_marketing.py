from app.models import Plan


def test_published_pricing_and_public_config(client):
    from sqlalchemy.orm import Session

    from app.db import engine

    assert client.get("/api/v1/public/plans").json() == []
    with Session(engine()) as session, session.begin():
        session.add(
            Plan(
                name="Hidden fixture",
                price_minor=10000,
                currency="INR",
                billing_period="month",
                monthly_draft_cap=10,
                published=False,
            )
        )
        session.add(
            Plan(
                name="Published fixture",
                price_minor=12345,
                currency="INR",
                billing_period="month",
                monthly_draft_cap=37,
                published=True,
            )
        )
    result = client.get("/api/v1/public/plans").json()
    assert len(result) == 1 and result[0]["price_minor"] == 12345
    assert "id" not in result[0]
    config = client.get("/api/v1/public/config").json()
    assert not {"database_url", "groq_api_key", "session_secret", "totp_encryption_key"} & set(
        config
    )


def test_seo_routes(client):
    robots = client.get("/robots.txt")
    assert robots.status_code == 200 and "Disallow: /r/" in robots.text
    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200 and "/privacy" in sitemap.text
    assert "/admin" not in sitemap.text and "/r/" not in sitemap.text
