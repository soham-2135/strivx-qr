import re
from pathlib import Path

import yaml


def test_ci_uses_isolated_services_read_only_permissions_and_pinned_actions():
    path = Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml"
    workflow = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert workflow["permissions"] == {"contents": "read"}
    assert workflow["on"]["push"]["branches"] == ["main"]
    assert "pull_request" in workflow["on"] and "pull_request_target" not in workflow["on"]
    job = workflow["jobs"]["checks"]
    assert job["env"]["AI_PROVIDER"] == "fake" and job["env"]["APP_ENV"] == "test"
    assert job["env"]["TURNSTILE_ENABLED"] == "false" and job["env"]["IP_RISK_ENABLED"] == "false"
    assert job["env"]["DATABASE_URL"].endswith("/strivx_test")
    assert "secrets." not in path.read_text(encoding="utf-8")
    uses = [step["uses"] for step in job["steps"] if "uses" in step]
    assert uses and all(re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", action) for action in uses)
    assert job["steps"][0]["with"]["persist-credentials"] == "false"
    assert "--gitleaks-ignore-path /repo/.gitleaksignore" in job["steps"][-1]["run"]
    ignore = path.parents[2] / ".gitleaksignore"
    fingerprints = [
        line
        for line in ignore.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    assert fingerprints == [
        "4206a194215e4e6be9a2a4836e48bf79f81fea0c:docs/BATCH_2_PROGRESS.md:generic-api-key:45"
    ]
