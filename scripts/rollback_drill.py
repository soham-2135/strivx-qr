"""Local compose rollback to the saved Phase 6 images and forward to Phase 7."""

import json
import subprocess
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]

# These historical V1 images lack the batch-2 quota and payment-reversal hooks.
# Never let this old drill silently run against a newer accounting schema.
guard_engine = create_engine(dotenv_values(ROOT / ".env")["DATABASE_URL"])
try:
    with guard_engine.connect() as connection:
        revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
        if str(revision).startswith("batch2_"):
            raise SystemExit(
                "Historical V1 rollback drill forbidden on batch-2 schema; use a compatible tested image pair per docs/CI_DEPLOYMENT.md"
            )
finally:
    guard_engine.dispose()
override = ROOT / "reports/raw/rollback.yml"
override.parent.mkdir(parents=True, exist_ok=True)


def start(phase):
    override.write_text(
        f"services:\n  backend:\n    image: strivxqr-backend:phase{phase}\n  frontend:\n    image: strivxqr-frontend:phase{phase}\n"
    )
    result = subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(ROOT / "docker-compose.yml"),
            "-f",
            str(override),
            "up",
            "-d",
            "--no-build",
            "--force-recreate",
            "backend",
            "frontend",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if result.returncode:
        raise RuntimeError("Compose image switch failed; inspect container health")
    for _ in range(30):
        try:
            # The Phase 6 nginx did not proxy /readyz; check inside backend too.
            check = subprocess.run(
                [
                    "docker",
                    "compose",
                    "exec",
                    "-T",
                    "backend",
                    ".venv/bin/python",
                    "-c",
                    "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8000/readyz').status == 200",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
            )
            with urllib.request.urlopen(
                "http://localhost:18080/api/v1/public/config", timeout=5
            ) as response:
                assert response.status == 200
                config = json.load(response)
                assert config["brand"]
            with urllib.request.urlopen(
                "http://localhost:18080/api/v1/public/plans", timeout=5
            ) as response:
                assert json.load(response) == [], "Local app must have no fabricated plans"
            with urllib.request.urlopen("http://localhost:18080/", timeout=5) as response:
                assert response.status == 200 and b"<html" in response.read()
            if check.returncode == 0:
                return {
                    "phase": phase,
                    "readiness": 200,
                    "marketing": 200,
                    "public_config": 200,
                    "published_plans": 0,
                }
        except (OSError, AssertionError):
            pass
        time.sleep(1)
    raise RuntimeError("Readiness/smoke checks timed out")


results = []
try:
    results.append(start(6))
finally:
    # Always attempt restoring the current release, even if old images failed.
    results.append(start(7))
report = {
    "at_utc": datetime.now(UTC).isoformat(),
    "environment": "local Docker; not remote staging",
    "migration_downgrade": False,
    "results": results,
    "result": "PASS",
}
(ROOT / "reports/rollback.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
