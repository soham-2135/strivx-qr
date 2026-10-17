import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from test_billing import payment_payload

from app.db import engine
from app.models import ReferralCredit, Subscription, User, now

ROOT = "/api/v1/admin/referrals"


def configure(client):
    result = client.put(
        ROOT + "/policy",
        json={"enabled": True, "credit_minor": 10000, "minimum_payment_minor": 50000},
    )
    assert result.status_code == 200, result.text


def onboard(client, payload):
    result = client.post("/api/v1/admin/businesses", json={**payload, "status": "active"})
    assert result.status_code == 201, result.text
    business = result.json()
    with Session(engine()) as session, session.begin():
        template = session.scalar(select(Subscription))
        session.add(
            Subscription(
                business_id=uuid.UUID(business["id"]),
                plan_id=template.plan_id,
                status="active",
                valid_from=now() - timedelta(days=1),
                valid_until=now() + timedelta(days=30),
                grace_days=0,
            )
        )
    return business


def attribute(client, referrer, referred):
    code = client.post(ROOT + "/codes", json={"business_id": referrer["id"]})
    assert code.status_code == 200, code.text
    result = client.post(
        ROOT + "/attribute",
        json={
            "code": code.json()["code"],
            "referred_id": referred["id"],
            "distinct_businesses_confirmed": True,
            "identity_check": "Separate legal businesses checked in test fixture",
        },
    )
    assert result.status_code == 201, result.text
    return result.json()


def payment(client, business, reference="receipt-test-1", amount=50000):
    path = f"/api/v1/admin/businesses/{business['id']}/payments"
    result = client.post(
        path, json={**payment_payload(), "external_reference": reference, "amount_minor": amount}
    )
    assert result.status_code == 201, result.text
    return result.json(), path


def verified(client, business, reference="receipt-test-1", amount=50000):
    row, path = payment(client, business, reference, amount)
    result = client.post(path + f"/{row['id']}/verify", json={"confirmed": True})
    assert result.status_code == 200, result.text
    return row, path


def grant(client, referral, paid):
    return client.post(
        ROOT + f"/{referral['id']}/grant", json={"payment_id": paid["id"], "confirmed": True}
    )


def test_referral_pilot_default_off_roles_and_confirmation(admin_client, available_business):
    assert admin_client.get(ROOT + "/policy").json()["policy"] is None
    assert (
        admin_client.post(
            ROOT + "/codes", json={"business_id": available_business["id"]}
        ).status_code
        == 409
    )
    assert (
        admin_client.put(
            ROOT + "/policy",
            json={"enabled": True, "credit_minor": 15000, "minimum_payment_minor": 10000},
        ).status_code
        == 422
    )
    configure(admin_client)
    code = admin_client.post(ROOT + "/codes", json={"business_id": available_business["id"]}).json()
    assert (
        admin_client.post(ROOT + "/codes", json={"business_id": available_business["id"]}).json()[
            "code"
        ]
        == code["code"]
    )
    assert "?ref=" + code["code"] in code["link"]
    data = {
        "code": code["code"],
        "referred_id": available_business["id"],
        "distinct_businesses_confirmed": True,
        "identity_check": "Identity checked carefully",
    }
    assert admin_client.post(ROOT + "/attribute", json=data).status_code == 422
    assert (
        admin_client.post(
            ROOT + "/attribute", json={**data, "distinct_businesses_confirmed": False}
        ).status_code
        == 422
    )
    with Session(engine()) as session, session.begin():
        session.scalar(select(User)).role = "admin"
    assert admin_client.get(ROOT).status_code == 403
    assert admin_client.get(ROOT + "/policy").status_code == 403
    assert (
        admin_client.put(
            ROOT + "/policy",
            json={"enabled": False, "credit_minor": 10000, "minimum_payment_minor": 50000},
        ).status_code
        == 403
    )


def test_concurrent_grant_snapshot_apply_and_payment_void(
    admin_client, available_business, business_payload
):
    configure(admin_client)
    referred = onboard(admin_client, business_payload)
    referral = attribute(admin_client, available_business, referred)
    # Future policy changes do not change an approved attribution's financial terms.
    admin_client.put(
        ROOT + "/policy",
        json={"enabled": True, "credit_minor": 15000, "minimum_payment_minor": 60000},
    )
    paid, path = verified(admin_client, referred)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: grant(admin_client, referral, paid), range(4)))
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    with Session(engine()) as session:
        assert session.scalar(select(func.count()).select_from(ReferralCredit)) == 1
        assert session.scalar(select(ReferralCredit.amount_minor)) == 10000
    assert (
        admin_client.post(
            ROOT + f"/{referral['id']}/apply",
            json={"confirmed": False, "reference": "External invoice credit"},
        ).status_code
        == 422
    )
    for _ in range(2):
        result = admin_client.post(
            ROOT + f"/{referral['id']}/apply",
            json={"confirmed": True, "reference": "External invoice credit"},
        )
        assert result.status_code == 200, result.text
    void = admin_client.post(
        path + f"/{paid['id']}/void",
        json={"confirmed": True, "reason": "Refund verified outside this app"},
    )
    assert void.status_code == 200, void.text
    for _ in range(2):
        assert (
            admin_client.post(
                ROOT + f"/{referral['id']}/cancel",
                json={"confirmed": True, "reference": "Repeated refund correction"},
            ).status_code
            == 200
        )
    row = admin_client.get(ROOT).json()["items"][0]
    assert row["state"] == "reversed" and row["available_credit_minor"] == -10000
    assert grant(admin_client, referral, paid).status_code == 409
    with Session(engine()) as session:
        assert session.scalar(select(func.count()).select_from(ReferralCredit)) == 3
    with pytest.raises(DBAPIError), engine().begin() as connection:
        connection.execute(text("UPDATE referral_credits SET amount_minor=1"))


def test_referral_rejects_pending_small_missing_receipt_and_expired_subscriber(
    admin_client, available_business, business_payload
):
    configure(admin_client)
    referred = onboard(admin_client, business_payload)
    referral = attribute(admin_client, available_business, referred)
    pending, path = payment(admin_client, referred)
    assert grant(admin_client, referral, pending).status_code == 409
    small, _ = verified(admin_client, referred, "small", 49999)
    assert grant(admin_client, referral, small).status_code == 409
    blank, _ = verified(admin_client, referred, "")
    assert grant(admin_client, referral, blank).status_code == 409
    paid, _ = verified(admin_client, referred, "good")
    with Session(engine()) as session, session.begin():
        sub = session.scalar(
            select(Subscription).where(Subscription.business_id == uuid.UUID(referred["id"]))
        )
        sub.valid_until = now() - timedelta(seconds=1)
    assert grant(admin_client, referral, paid).status_code == 409
    with Session(engine()) as session:
        assert session.scalar(select(func.count()).select_from(ReferralCredit)) == 0


def test_referral_duplicate_attribution_receipt_and_cancel(
    admin_client, available_business, business_payload
):
    configure(admin_client)
    referred = onboard(admin_client, business_payload)
    referral = attribute(admin_client, available_business, referred)
    code = admin_client.get(ROOT + "/codes").json()[0]["code"]
    duplicate = admin_client.post(
        ROOT + "/attribute",
        json={
            "code": code,
            "referred_id": referred["id"],
            "distinct_businesses_confirmed": True,
            "identity_check": "Identity reviewed manually",
        },
    )
    assert duplicate.status_code == 409
    second = onboard(admin_client, business_payload)
    other = attribute(admin_client, available_business, second)
    paid, _ = verified(admin_client, referred, " RECEIPT 999 ")
    copied, _ = verified(admin_client, second, "receipt999")
    assert grant(admin_client, referral, paid).status_code == 200
    assert grant(admin_client, other, copied).status_code == 409
    another, _ = verified(admin_client, referred, "different-receipt")
    assert grant(admin_client, referral, another).status_code == 409
    for _ in range(2):
        assert (
            admin_client.post(
                ROOT + f"/{other['id']}/cancel",
                json={"confirmed": True, "reference": "Cancelled new onboarding"},
            ).status_code
            == 200
        )
    assert grant(admin_client, other, copied).status_code == 409


def test_preexisting_payment_or_void_cannot_qualify(
    admin_client, available_business, business_payload
):
    configure(admin_client)
    referred = onboard(admin_client, business_payload)
    paid, path = verified(admin_client, referred)
    code = admin_client.post(
        ROOT + "/codes", json={"business_id": available_business["id"]}
    ).json()["code"]
    assert (
        admin_client.post(
            ROOT + "/attribute",
            json={
                "code": code,
                "referred_id": referred["id"],
                "distinct_businesses_confirmed": True,
                "identity_check": "Reviewed payment timing",
            },
        ).status_code
        == 409
    )
    assert (
        admin_client.post(
            path + f"/{paid['id']}/void",
            json={"confirmed": True, "reason": "Test-only refund record"},
        ).status_code
        == 200
    )
    referral = attribute(admin_client, available_business, referred)
    assert grant(admin_client, referral, paid).status_code == 409
