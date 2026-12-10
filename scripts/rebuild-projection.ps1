# scripts/rebuild-projection.ps1 - refresh the ai-kit projection (.ai-kit/intel.db).
# The projection is a content-hash cache of docs/modules (ADR-009/0011). A module whose
# white-box evidence lands after the last rebuild keeps its older computed status.
# Measured on ai-kit 2.4.5 in this workspace:
#   ai-kit sdlc query --fresh            -> projection_refresh.rebuilt=false (no rebuild)
#   ai-kit sdlc nightly                  -> nightly:unhandled:internal (broken here)
#   ai-kit sdlc projection-watch --once  -> rebuilds: the 2026-12-10T02:28:55.223Z
#                                           workspace_meta.rebuilt_at was written by this
#                                           watcher run (started 02:28:24Z, exited 02:28:55Z).
#                                           The later 02:56:34.170Z stamp came from a state
#                                           write, not from the watcher.
# Exit codes: 0 fresh or already clean | 1 still stale or a module not verified | 2 environment error.
# Environment: REBUILD_PROJECTION_REQUIRE_ADVANCE=1 makes an unchanged rebuilt_at an error (exit 1).

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Stop-EnvironmentError {
    param([string]$Message)
    [Console]::Error.WriteLine("ERROR: $Message")
    exit 2
}

function Get-AiKitQueryText {
    param([string]$Sql)
    $raw = ai-kit sdlc query --workspace $root --sql $Sql
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Stop-EnvironmentError "ai-kit query failed (exit $code): $Sql"
    }
    $text = ($raw | Out-String).Trim()
    if (-not $text) {
        Stop-EnvironmentError "ai-kit query returned no output: $Sql"
    }
    if ($text -notmatch '"ok"\s*:\s*true') {
        Stop-EnvironmentError "ai-kit query refused: $Sql"
    }
    return $text
}

function Get-RebuiltAt {
    $text = Get-AiKitQueryText 'select rebuilt_at from workspace_meta'
    $match = [regex]::Match($text, '"rebuilt_at"\s*:\s*"([^"]+)"')
    if (-not $match.Success) {
        Stop-EnvironmentError 'workspace_meta carries no rebuilt_at; the projection was never built'
    }
    return $match.Groups[1].Value
}

function Get-StatusCounts {
    param([string]$Sql)
    $text = Get-AiKitQueryText $Sql
    $rows = @()
    foreach ($m in [regex]::Matches($text, '"status"\s*:\s*"([^"]+)"\s*,\s*"n"\s*:\s*(\d+)')) {
        $rows += [pscustomobject]@{ status = $m.Groups[1].Value; n = [int]$m.Groups[2].Value }
    }
    return $rows
}

try {
    if (-not (Test-Path -LiteralPath (Join-Path $root 'docs/modules'))) {
        Stop-EnvironmentError "not a workspace root (no docs/modules): $root"
    }
    $aiKitCommand = Get-Command ai-kit -ErrorAction SilentlyContinue
    if (-not $aiKitCommand) {
        Stop-EnvironmentError 'ai-kit is not on PATH; cannot rebuild the projection'
    }

    Write-Host "repo: $root"
    Write-Host "ai-kit: $($aiKitCommand.Source)"

    $before = Get-RebuiltAt
    Write-Host "rebuilt_at (before): $before"

    $watchOut = ai-kit sdlc projection-watch --workspace $root --once
    $watchCode = $LASTEXITCODE
    Write-Host ((($watchOut | Out-String).Trim()))
    if ($watchCode -ne 0) {
        Stop-EnvironmentError "projection-watch failed (exit $watchCode)"
    }

    $after = Get-RebuiltAt
    Write-Host "rebuilt_at (after):  $after"
    if ($after -eq $before) {
        Write-Host 'result: unchanged'
    }
    else {
        Write-Host 'result: advanced'
    }

    $moduleRows = @(Get-StatusCounts 'select status, count(*) as n from modules group by status')
    $featureRows = @(Get-StatusCounts 'select status, count(*) as n from features group by status')
    if ($moduleRows.Count -lt 1) {
        Stop-EnvironmentError 'the modules table is empty; the projection did not build'
    }

    Write-Host 'modules:'
    foreach ($row in $moduleRows) { Write-Host ("  {0,-16} {1}" -f $row.status, $row.n) }
    Write-Host 'features:'
    foreach ($row in $featureRows) { Write-Host ("  {0,-16} {1}" -f $row.status, $row.n) }

    $bad = @($moduleRows | Where-Object { $_.status -ne 'verified' })
    if ($bad.Count -gt 0) {
        $names = ($bad | ForEach-Object { "$($_.status)=$($_.n)" }) -join ', '
        [Console]::Error.WriteLine("WARNING: modules not verified: $names")
        exit 1
    }
    if ($after -eq $before -and $env:REBUILD_PROJECTION_REQUIRE_ADVANCE -eq '1') {
        [Console]::Error.WriteLine('WARNING: rebuilt_at did not advance although REBUILD_PROJECTION_REQUIRE_ADVANCE=1')
        exit 1
    }
    exit 0
}
catch {
    [Console]::Error.WriteLine("ERROR: $($_.Exception.Message)")
    exit 2
}
