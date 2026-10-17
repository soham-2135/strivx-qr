"""Private local database backup before each batch-2 migration/test gate."""

import argparse
import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def backup(phase: int) -> None:
    config = dotenv_values(ROOT / ".env")
    user = config.get("POSTGRES_USER") or "strivx"
    database = config.get("POSTGRES_DB") or "strivx"
    assert all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", value) for value in [user, database])
    prefix = ["docker", "compose", "exec", "-T", "db"]
    result = subprocess.run(
        [*prefix, "pg_dump", "-U", user, "-Fc", database], cwd=ROOT, capture_output=True
    )
    if result.returncode or not result.stdout.startswith(b"PGDMP"):
        raise RuntimeError("Database backup failed; no migration is permitted")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    target = ROOT / "reports/raw" / f"batch-2-phase-{phase}-{stamp}.dump"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(result.stdout)
    check = subprocess.run(
        [*prefix, "pg_restore", "--list"], cwd=ROOT, input=result.stdout, capture_output=True
    )
    if check.returncode:
        raise RuntimeError("Backup archive validation failed")
    report = {
        "at_utc": stamp,
        "phase": phase,
        "database": database,
        "path": str(target),
        "bytes": len(result.stdout),
        "sha256": hashlib.sha256(result.stdout).hexdigest(),
        "archive_list_verified": True,
        "restore_instructions": "docs/BATCH_2_PHASE_1_AUDIT.md; restore into a new empty database using binary stdin, validate, then switch connection; preserve original DB and separately back up logos/secrets",
    }
    (ROOT / "reports" / f"batch-2-phase-{phase}-backup.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", type=int)
    backup(parser.parse_args().phase)
