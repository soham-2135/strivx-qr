"""Read-only local Docker runtime/header/provider configuration smoke checks."""

import json
import subprocess
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
results = []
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
]:
    try:
        response = urllib.request.urlopen("http://localhost:18080" + path, timeout=10)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        assert response.status == expected, (path, response.status)
        headers = {
            name: response.headers.get(name)
            for name in [
                "Content-Security-Policy",
                "X-Content-Type-Options",
                "Referrer-Policy",
                "Permissions-Policy",
                "Cache-Control",
            ]
        }
        assert all(headers.values())
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
        if path.startswith("/r/"):
            assert response.headers.get("X-Robots-Tag") == "noindex"
        results.append({"path": path, "status": response.status, "headers_verified": True})


def docker(*args):
    return subprocess.run(
        ["docker", "compose", "exec", "-T", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


provider = json.loads(
    docker(
        "backend",
        ".venv/bin/python",
        "-c",
        "import json; from app.config import settings; c=settings(); print(json.dumps({'provider':c.ai_provider,'model':c.ai_model,'key_configured':bool(c.groq_api_key.get_secret_value())}))",
    )
)
assert provider == {"provider": "groq", "model": "openai/gpt-oss-20b", "key_configured": True}
uids = {name: int(docker(name, "id", "-u")) for name in ["backend", "frontend"]}
assert all(value > 0 for value in uids.values())
report = {
    "at_utc": datetime.now(UTC).isoformat(),
    "environment": "local Docker HTTP, not TLS",
    "provider": provider,
    "process_uids": uids,
    "checks": results,
    "result": "PASS",
}
(ROOT / "reports/docker-smoke.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
