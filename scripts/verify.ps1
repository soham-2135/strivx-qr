param([Parameter(Mandatory=$true)][int]$Phase)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
New-Item -ItemType Directory -Force .pytest-tmp | Out-Null
$env:PYTEST_DEBUG_TEMPROOT = Join-Path $repoRoot '.pytest-tmp'
New-Item -ItemType Directory -Force reports | Out-Null
$logFile = Join-Path $repoRoot "reports/phase-$Phase.txt"
Start-Transcript -Path $logFile -Force
try {
    $commands = @(
        @('uv', 'run', '--project', 'backend', 'ruff', 'check', 'backend'),
        @('uv', 'run', '--project', 'backend', 'ruff', 'format', '--check', 'backend'),
        @('uv', 'run', '--project', 'backend', 'mypy', '--config-file', 'backend/pyproject.toml', 'backend/app')
    )
    foreach ($command in $commands) { & $command[0] $command[1..($command.Length-1)]; if ($LASTEXITCODE -ne 0) { throw "Failed: $command" } }
    Push-Location backend
    try {
        uv run python ../scripts/migrate_test.py
        if ($LASTEXITCODE -ne 0) { throw 'migration checks failed' }
        uv run pytest -q
        if ($LASTEXITCODE -ne 0) { throw 'pytest failed' }
        uv build
        if ($LASTEXITCODE -ne 0) { throw 'backend build failed' }
    } finally { Pop-Location }
    Push-Location frontend
    try {
        foreach ($task in @('lint', 'typecheck', 'test', 'build')) { npm run $task; if ($LASTEXITCODE -ne 0) { throw "npm $task failed" } }
        if ($Phase -ge 2) { npm run e2e; if ($LASTEXITCODE -ne 0) { throw 'Playwright failed' } }
    } finally { Pop-Location }
    Write-Output "PHASE ${Phase}: ALL LOCAL CHECKS PASSED"
} finally {
    Stop-Transcript
    $normalized = (Get-Content $logFile | ForEach-Object { $_.TrimEnd() }) -join "`n"
    [System.IO.File]::WriteAllText($logFile, $normalized + "`n")
}
