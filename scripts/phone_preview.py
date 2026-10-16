"""Temporary customer-only public HTTPS access; does not activate any business.

Run with backend/.venv/Scripts/python.exe scripts/phone_preview.py start|stop.
Private env secrets are neither printed nor copied into a state/backup file.
"""

import argparse
import base64
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "reports/raw/phone-preview-state.json"
COMPOSE = [
    "docker",
    "compose",
    "-f",
    str(ROOT / "docker-compose.yml"),
    "-f",
    str(ROOT / "docker-compose.phone.yml"),
]


def run(*args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, check=False)
    if result.returncode:
        # Do not echo arbitrary Docker/config output that might include environment values.
        raise RuntimeError("Docker operation failed; inspect local container status")
    return result.stdout


def compose(*args):
    return run(*COMPOSE, *args)


def set_base_url(value):
    path = ROOT / ".env"
    lines = path.read_text().splitlines()
    assert any(line.startswith("PUBLIC_BASE_URL=") for line in lines)
    path.write_text(
        "\n".join(
            "PUBLIC_BASE_URL=" + value if line.startswith("PUBLIC_BASE_URL=") else line
            for line in lines
        )
        + "\n"
    )


def restart_app():
    compose("up", "-d", "--no-deps", "--force-recreate", "backend")
    for _ in range(30):
        try:
            compose(
                "exec",
                "-T",
                "backend",
                ".venv/bin/python",
                "-c",
                "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8000/readyz', timeout=3).status == 200",
            )
            break
        except RuntimeError:
            time.sleep(1)
    else:
        raise RuntimeError("Backend readiness timed out")
    # nginx resolves the recreated backend when it starts.
    compose("restart", "frontend")


def get(url):
    try:
        response = urllib.request.urlopen(url, timeout=15)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read()


def start():
    config = dotenv_values(ROOT / ".env")
    if config.get("APP_ENV", "development") != "development":
        raise RuntimeError("Phone preview is only for explicit local development")
    previous = config["PUBLIC_BASE_URL"]
    if STATE.exists():
        old_state = json.loads(STATE.read_text())
        if previous == old_state["url"]:
            previous = old_state["previous_base_url"]
    compose("config", "--quiet")
    compose("up", "-d", "--no-build", "phone-proxy", "phone-tunnel")
    compose("exec", "-T", "phone-proxy", "nginx", "-t")
    container = compose("ps", "-q", "phone-tunnel").decode().strip()
    assert container
    for _ in range(60):
        # cloudflared logs to stderr; merge only in memory, output just the public URL.
        logs = subprocess.run(["docker", "logs", container], capture_output=True, check=True)
        match = re.search(rb"https://[a-z0-9-]+\.trycloudflare\.com", logs.stdout + logs.stderr)
        if match:
            url = match.group().decode()
            break
        time.sleep(1)
    else:
        raise RuntimeError("Tunnel did not return a public URL")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"url": url, "previous_base_url": previous}, indent=2) + "\n")
    set_base_url(url)
    restart_app()
    compose("restart", "phone-proxy")
    for _ in range(40):
        try:
            if get(url)[0] == 200:
                break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError("Public HTTPS preview did not become reachable")

    for path in [
        "/admin",
        "/admin/",
        "/api/v1/admin/businesses",
        "/api/v1/auth/me",
        "/api/v1/auth/login",
        "/docs",
        "/openapi.json",
        "/api/v1/public/../auth/me",
    ]:
        assert get(url + path)[0] == 404, "Private route was exposed"
    code = """import base64,json
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import engine
from app.models import Business
from app.qr import generate,payload
from app.availability import available
with Session(engine()) as session:
 print(json.dumps([{'slug':b.public_slug,'status':b.status,'available':available(session,b),'url':payload(b),'png':base64.b64encode(generate(b)).decode()} for b in session.scalars(select(Business))]))
"""
    businesses = json.loads(compose("exec", "-T", "backend", ".venv/bin/python", "-c", code))
    checks = []
    for business in businesses:
        png = base64.b64decode(business.pop("png"))
        decoded = cv2.QRCodeDetector().detectAndDecode(
            cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
        )[0]
        assert decoded == business["url"] and decoded.startswith(url + "/r/")
        target = STATE.parent / ("phone-qr-" + business["slug"] + ".png")
        target.write_bytes(png)
        status, headers, _ = get(decoded)
        assert status == 200 and headers.get("X-Robots-Tag") == "noindex"
        api_status, _, body = get(url + "/api/v1/public/r/" + business["slug"])
        assert api_status == (200 if business["available"] else 410)
        if not business["available"]:
            assert "google_review_url" not in json.loads(body)
        checks.append(
            {
                **business,
                "png_path": str(target),
                "qr_decoded": True,
                "page_status": status,
                "api_status": api_status,
            }
        )
    report = {
        "at_utc": datetime.now(UTC).isoformat(),
        "public_url": url,
        "environment": "temporary Cloudflare Quick Tunnel to local Docker",
        "admin_routes_blocked": True,
        "business_records_changed": False,
        "physical_phone_scan": "pending user check",
        "businesses": checks,
    }
    (ROOT / "reports/phone-access.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


def stop():
    compose("stop", "phone-tunnel", "phone-proxy")
    if STATE.exists():
        state = json.loads(STATE.read_text())
        if dotenv_values(ROOT / ".env").get("PUBLIC_BASE_URL") == state["url"]:
            set_base_url(state["previous_base_url"])
            restart_app()
        STATE.unlink()
    print("Phone tunnel stopped; prior base URL restored when unchanged by the operator.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["start", "stop"])
    arguments = parser.parse_args()
    {"start": start, "stop": stop}[arguments.command]()
