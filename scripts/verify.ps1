param([Parameter(Mandatory=$true)][int]$Phase, [switch]$Batch2)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
New-Item -ItemType Directory -Force .pytest-tmp | Out-Null
$env:PYTEST_DEBUG_TEMPROOT = Join-Path $repoRoot '.pytest-tmp'
New-Item -ItemType Directory -Force reports | Out-Null
$logFile = Join-Path $repoRoot "reports/phase-$Phase.txt"
if ($Batch2) { $logFile = Join-Path $repoRoot "reports/batch-2-phase-$Phase.txt" }
if (Test-Path -LiteralPath $logFile) { Copy-Item -LiteralPath $logFile -Destination ($logFile + '.' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfff') + '.previous.txt') }
$mobilePath = Join-Path $repoRoot 'reports/customer-mobile.json'
$priorMobile = if ($Batch2 -and (Test-Path -LiteralPath $mobilePath)) { [System.IO.File]::ReadAllBytes($mobilePath) } else { $null }
$python = Join-Path $repoRoot 'backend/.venv/Scripts/python.exe'
$runner = Join-Path $repoRoot 'scripts/run_checked.py'
function Invoke-Checked([string[]]$Command) {
    Write-Host ('> ' + ($Command -join ' '))
    & $python $runner @Command | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) { throw ('Failed: ' + ($Command -join ' ')) }
}
Start-Transcript -Path $logFile -Force
try {
    if ($Batch2) { Invoke-Checked -Command @($python, 'scripts/batch2_backup.py', [string]$Phase) }
    $commands = @(
        @('uv', 'run', '--project', 'backend', 'ruff', 'check', 'backend'),
        @('uv', 'run', '--project', 'backend', 'ruff', 'format', '--check', 'backend'),
        @('uv', 'run', '--project', 'backend', 'mypy', '--config-file', 'backend/pyproject.toml', 'backend/app')
    )
    foreach ($command in $commands) { Invoke-Checked -Command $command }
    Invoke-Checked -Command @('uv', 'run', '--project', 'backend', 'ruff', 'check', '--config', 'backend/pyproject.toml', 'scripts')
    Invoke-Checked -Command @('uv', 'run', '--project', 'backend', 'ruff', 'format', '--config', 'backend/pyproject.toml', '--check', 'scripts')
    Push-Location backend
    try {
        Invoke-Checked -Command @('uv', 'run', 'python', '../scripts/migrate_test.py')
        Invoke-Checked -Command @('uv', 'run', 'pytest', '-q')
        Invoke-Checked -Command @('uv', 'build')
    } finally { Pop-Location }
    Push-Location frontend
    try {
        foreach ($task in @('lint', 'typecheck', 'test', 'build')) { Invoke-Checked -Command @('npm', 'run', $task) }
        if ($Phase -ge 2) { Invoke-Checked -Command @('npm', 'run', 'e2e') }
    } finally { Pop-Location }
    Write-Output "PHASE ${Phase}: ALL LOCAL CHECKS PASSED"
} finally {
    if ($Batch2 -and $null -ne $priorMobile) {
        Copy-Item -LiteralPath $mobilePath -Destination (Join-Path $repoRoot "reports/batch-2-phase-$Phase-mobile.json")
        [System.IO.File]::WriteAllBytes($mobilePath, $priorMobile)
    }
    Stop-Transcript
    $normalized = (Get-Content $logFile | ForEach-Object { $_.TrimEnd() }) -join "`n"
    [System.IO.File]::WriteAllText($logFile, $normalized + "`n")
}
