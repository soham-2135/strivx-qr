"""Merge native output into stdout so PowerShell transcript retains every line."""

import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

command = sys.argv[1:]
if not command:
    raise SystemExit("Expected a command")
command[0] = shutil.which(command[0]) or command[0]
environment = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
with subprocess.Popen(
    command,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    encoding="utf-8",
    errors="replace",
    env=environment,
) as process:
    assert process.stdout is not None
    for line in process.stdout:
        print(line.rstrip("\r\n"), flush=True)
    raise SystemExit(process.wait())
