"""Controlled local additive migration, record-preservation proof and HTTP smoke.

Private backups never enter Git. No AI calls or business/financial mutations.
Run only after the full phase gate and building the matching Docker images.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from batch2_backup import backup
from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parents[1]
TABLES = [
    "businesses",
    "categories",
    "category_default_topics",
    "business_topics",
    "business_memberships",
    "plans",
    "subscriptions",
    "payments",
    "users",
]


def run(*args):
    result = subprocess.run(["docker", "compose", *args], cwd=ROOT, capture_output=True)
    if result.returncode:
        raise RuntimeError("Compose operation failed; inspect private container diagnostics")
    return result.stdout


def save(name, report):
    (ROOT / "reports" / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def migrate():
    config = dotenv_values(ROOT / ".env")
    engine = create_engine(config["DATABASE_URL"])
    try:
        run("stop", "backend", "frontend")
        with engine.connect() as conn:
            assert (
                conn.scalar(text("SELECT count(*) FROM idempotency_keys WHERE state='pending'"))
                == 0
            ), "Drain pending requests before migrating"
            old_revision = conn.scalar(text("SELECT version_num FROM alembic_version"))
            assert old_revision == "payment_invariants", "One-time V1-to-batch-2 verification only"
        backup(11)
        # docker cp streams a tar archive, including the existing named volume.
        container = run("ps", "-aq", "backend").decode().strip()
        assert container and container.isalnum()
        logos = subprocess.run(
            ["docker", "cp", container + ":/data/logos/.", "-"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        ).stdout
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        logo_path = ROOT / "reports/raw" / ("batch-2-logos-" + stamp + ".tar")
        logo_path.write_bytes(logos)
        columns = {
            table: [c["name"] for c in inspect(engine).get_columns(table)] for table in TABLES
        }

        def snapshot():
            result = {}
            with engine.connect() as conn:
                for table, names in columns.items():
                    selected = ",".join('"' + name + '"' for name in names)
                    rows = conn.execute(text(f'SELECT {selected} FROM "{table}"')).all()
                    encoded = sorted(
                        json.dumps(list(row), default=str, ensure_ascii=False) for row in rows
                    )
                    result[table] = {
                        "rows": len(rows),
                        "sha256": hashlib.sha256("\n".join(encoded).encode()).hexdigest(),
                    }
            return result

        before = snapshot()
        # Migrations are run once, separately from application startup.
        output = run("run", "--rm", "--no-deps", "backend", ".venv/bin/alembic", "upgrade", "head")
        after = snapshot()
        assert before == after, "Core record values changed; keep traffic stopped and inspect"
        with engine.connect() as conn:
            head = conn.scalar(text("SELECT version_num FROM alembic_version"))
            assert head == "batch2_referrals"
            assert conn.scalar(text("SELECT count(*) FROM referral_policy")) == 0
        save(
            "batch-2-local-migration.json",
            {
                "at_utc": datetime.now(UTC).isoformat(),
                "environment": "local Docker development",
                "before_head": old_revision,
                "after_head": head,
                "core_records_identical": before == after,
                "matching_original_columns": columns,
                "matching_core_records": before,
                "logo_backup_bytes": len(logos),
                "logo_backup_sha256": hashlib.sha256(logos).hexdigest(),
                "alembic_stdout": output.decode(),
                "referral_pilot": "unconfigured; disabled",
                "result": "PASS",
            },
        )
    finally:
        engine.dispose()


def smoke():
    checks = []
    for path, expected in [
        ("/", 200),
        ("/healthz", 200),
        ("/readyz", 200),
        ("/api/v1/public/config", 200),
        ("/api/v1/public/plans", 200),
        ("/robots.txt", 200),
        ("/sitemap.xml", 200),
        ("/r/unknown234", 200),
        ("/api/v1/public/r/unknown234", 404),
        ("/api/v1/admin/businesses", 401),
        ("/api/v1/admin/referrals", 401),
    ]:
        request = urllib.request.Request(
            "http://localhost:18080" + path, headers={"User-Agent": "StrivX verification bot"}
        )
        try:
            response = urllib.request.urlopen(request, timeout=10)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            assert response.status == expected, (path, response.status)
            assert response.headers["X-Content-Type-Options"] == "nosniff"
            assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
            checks.append({"path": path, "status": response.status, "security_headers": True})
    safe_config = json.loads(
        run(
            "exec",
            "-T",
            "backend",
            ".venv/bin/python",
            "-c",
            "import json; from app.config import settings; c=settings(); print(json.dumps({'environment':c.app_env,'provider':c.ai_provider,'model':c.ai_model,'global_limit':c.global_daily_generation_limit,'business_limit':c.business_daily_generation_limit,'turnstile':c.turnstile_enabled,'risk_enabled':c.ip_risk_enabled,'session_action':c.customer_session_action}))",
        )
    )
    assert safe_config["global_limit"] == 100 and safe_config["business_limit"] == 50
    assert safe_config["provider"] == "groq" and safe_config["environment"] == "development"
    uids = {name: int(run("exec", "-T", name, "id", "-u")) for name in ["backend", "frontend"]}
    assert all(value > 0 for value in uids.values())
    save(
        "batch-2-docker-smoke.json",
        {
            "at_utc": datetime.now(UTC).isoformat(),
            "environment": "local Docker HTTP; not remote TLS/mobile acceptance",
            "configuration": safe_config,
            "process_uids": uids,
            "checks": checks,
            "actual_business_qr_checks": verify_qrs(),
            "ai_calls": 0,
            "result": "PASS",
        },
    )


def verify_qrs():
    # Local development settings only; QR bytes stay in memory, no AI invocation.
    sys.path.insert(0, str(ROOT / "backend"))
    os.chdir(ROOT / "backend")
    try:
        import cv2
        import numpy as np
        from app.db import engine
        from app.models import Business
        from app.qr import generate, payload
        from sqlalchemy import select
        from sqlalchemy.orm import Session

        results = []
        with Session(engine()) as session:
            for business in session.scalars(select(Business)):
                raw = generate(business)
                pixels = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
                decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(pixels)
                assert decoded == payload(business)
                assert b"<svg" in generate(business, svg=True)
                status = None
                request = urllib.request.Request(
                    "http://localhost:18080/api/v1/public/r/" + business.public_slug,
                    headers={"User-Agent": "StrivX verification bot"},
                )
                try:
                    response = urllib.request.urlopen(request, timeout=10)
                except urllib.error.HTTPError as exc:
                    response = exc
                with response:
                    status = response.status
                    assert status in {200, 410}
                results.append(
                    {
                        "slug": business.public_slug,
                        "png_roundtrip": True,
                        "svg": True,
                        "local_customer_api_status": status,
                    }
                )
        return results
    finally:
        os.chdir(ROOT)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["migrate", "smoke"])
    args = parser.parse_args()
    {"migrate": migrate, "smoke": smoke}[args.action]()
