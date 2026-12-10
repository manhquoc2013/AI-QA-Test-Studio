# scripts/rebuild-projection.ps1 - refresh the ai-kit projection (.ai-kit/intel.db).
# The projection is a content-hash cache of docs/modules (ADR-009/0011). A module whose
# white-box evidence lands after the last rebuild keeps its older computed status.
# Measured on ai-kit 2.4.5 in this workspace:
#   ai-kit sdlc query --fresh            -> projection_refresh.rebuilt=false (no rebuild)
#   ai-kit sdlc nightly                  -> nightly:unhandled:internal (broken here)
#   ai-kit sdlc projection-watch --once  -> rebuilds; workspace_meta.rebuilt_at advances
# Exit codes: 0 fresh or already clean | 1 still stale or a module not verified | 2 environment error.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path -LiteralPath (Join-Path $root 'docs/modules'))) {
    Write-Error "Not a workspace root (no docs/modules): $root"
    exit 2
}
$aiKitCommand = Get-Command ai-kit -ErrorAction SilentlyContinue
if (-not $aiKitCommand) {
    Write-Error 'ai-kit is not on PATH; cannot rebuild the projection.'
    exit 2
}

Write-Host "repo: $root"
Write-Host "ai-kit: $($aiKitCommand.Source)"

$beforeOut = ai-kit sdlc query --workspace $root --sql "select rebuilt_at from workspace_meta"
if ($LASTEXITCODE -ne 0) {
    Write-Error "cannot read workspace_meta: $beforeOut"
    exit 2
}
$before = ($beforeOut | Out-String | ConvertFrom-Json).data.rows[0].rebuilt_at
Write-Host "rebuilt_at (before): $before"

$watchOut = ai-kit sdlc projection-watch --workspace $root --once
$watchCode = $LASTEXITCODE
Write-Host ($watchOut | Out-String).Trim()
if ($watchCode -ne 0) {
    Write-Error "projection-watch failed (exit $watchCode)"
    exit 2
}

$afterOut = ai-kit sdlc query --workspace $root --sql "select rebuilt_at from workspace_meta"
$after = ($afterOut | Out-String | ConvertFrom-Json).data.rows[0].rebuilt_at
Write-Host "rebuilt_at (after):  $after"
if ($after -eq $before) {
    Write-Host 'result: unchanged'
} else {
    Write-Host 'result: advanced'
}

$moduleOut = ai-kit sdlc query --workspace $root --sql "select status, count(*) as n from modules group by status"
$featureOut = ai-kit sdlc query --workspace $root --sql "select status, count(*) as n from features group by status"
$moduleRows = ($moduleOut | Out-String | ConvertFrom-Json).data.rows
$featureRows = ($featureOut | Out-String | ConvertFrom-Json).data.rows

Write-Host 'modules:'
foreach ($row in $moduleRows) { Write-Host ("  {0,-16} {1}" -f $row.status, $row.n) }
Write-Host 'features:'
foreach ($row in $featureRows) { Write-Host ("  {0,-16} {1}" -f $row.status, $row.n) }

$bad = @($moduleRows | Where-Object { $_.status -ne 'verified' })
if ($bad.Count -gt 0) {
    Write-Warning ("modules not verified: " + (($bad | ForEach-Object { "$($_.status)=$($_.n)" }) -join ', '))
    exit 1
}
if ($after -eq $before -and $env:REBUILD_PROJECTION_REQUIRE_ADVANCE -eq '1') {
    Write-Warning 'rebuilt_at did not advance although REBUILD_PROJECTION_REQUIRE_ADVANCE=1'
    exit 1
}
exit 0
