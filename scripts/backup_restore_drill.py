"""Back up the compose DB, restore a uniquely named scratch DB, verify, then drop it.

No credentials in command arguments/output. The dump stays in ignored reports/raw.
"""

# Imports of the app must follow the explicit workspace bootstrap.
# ruff: noqa: E402

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--batch2", action="store_true", help="Write batch-2 evidence without overwriting V1"
)
arguments = parser.parse_args()
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT)
from app.models import Base

config = dotenv_values(ROOT / ".env")
source = config.get("POSTGRES_DB") or "strivx"
user = config.get("POSTGRES_USER") or "strivx"
assert re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", source)
assert re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", user)
scratch = "strivx_restore_" + uuid.uuid4().hex[:12]
assert scratch.startswith("strivx_restore_") and scratch != source


def run(*args, input=None):
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "db", *args],
        input=input,
        capture_output=True,
        check=True,
    ).stdout


def snapshot(url):
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            counts = {
                table.name: conn.scalar(select(func.count()).select_from(table))
                for table in Base.metadata.sorted_tables
            }
            hashes = {
                table.name: hashlib.sha256(
                    "\n".join(
                        sorted(
                            json.dumps(list(row), default=str, ensure_ascii=False)
                            for row in conn.execute(select(table))
                        )
                    ).encode()
                ).hexdigest()
                for table in Base.metadata.sorted_tables
            }
            triggers = (
                conn.execute(
                    text("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal ORDER BY tgname")
                )
                .scalars()
                .all()
            )
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            return {
                "counts": counts,
                "row_sha256": hashes,
                "triggers": triggers,
                "migration_head": revision,
            }
    finally:
        engine.dispose()


url = make_url(config["DATABASE_URL"])
before = snapshot(url)
dump = run("pg_dump", "-U", user, "-Fc", source)
outdir = ROOT / "reports/raw"
outdir.mkdir(parents=True, exist_ok=True)
dump_path = outdir / ("backup-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + ".dump")
dump_path.write_bytes(dump)
created = False
try:
    run("createdb", "-U", user, scratch)
    created = True
    run(
        "pg_restore",
        "-U",
        user,
        "--exit-on-error",
        "--no-owner",
        "-d",
        scratch,
        input=dump,
    )
    after = snapshot(url.set(database=scratch))
    assert before == after, "Restored schema/counts differ"
    report = {
        "at_utc": datetime.now(UTC).isoformat(),
        "environment": "local Docker",
        "dump_bytes": len(dump),
        "scratch_database": scratch,
        "matching": before,
        "result": "PASS",
    }
finally:
    if created:
        run("dropdb", "-U", user, scratch)
report["scratch_dropped"] = True
(
    ROOT
    / "reports"
    / ("batch-2-backup-restore.json" if arguments.batch2 else "backup-restore.json")
).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
