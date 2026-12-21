# Chay TOAN BO test cua he thong bang mot lenh, roi in bang tong ket.
#
# Tam tang (dung cac lenh trong AGENTS.md, gop lai) — 8 dong trong bang TONG KET:
#   1. Python service  : pytest tren services/agent-orchestrator/tests (moi thu muc con)
#   2. Python lint     : ruff theo ruleset pin trong pyproject.toml
#   3. Bat bien tang   : scripts/check_layers.py
#   4. Rust fmt        : cargo fmt --all -- --check
#   5. Rust clippy     : cargo clippy --workspace --all-targets -- -D warnings
#   6. Rust workspace  : cargo test --workspace (bon crate)
#   7. Desktop UI      : node --test (tests/**/*.test.ts)
#   8. Desktop UI type : tsc --noEmit
#
# Dung:
#   powershell -NoProfile -File scripts/test-all.ps1              # du tam tang
#   powershell -NoProfile -File scripts/test-all.ps1 -SkipRust    # bo tang Rust
#   powershell -NoProfile -File scripts/test-all.ps1 -WithBuild   # them npm run build (tokens + vite)
#
# Exit 0 khi moi tang xanh, exit 1 khi co tang do (bang tong ket van in ra).
# Log tung tang nam trong $env:TEMP\aiqa-test-all-*; duong dan in o cuoi.
#
# Ghi chu: tep nay co y de ASCII thuan - Windows PowerShell 5.1 doc .ps1 khong BOM
# theo codepage ANSI, nen dau tieng Viet se lam vo parser.

param(
    [switch]$SkipPython,
    [switch]$SkipRust,
    [switch]$SkipUi,
    [switch]$WithBuild
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$service = Join-Path $root "services\agent-orchestrator"
$ui = Join-Path $root "apps\desktop-ui"
$logDir = Join-Path $env:TEMP ("aiqa-test-all-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$results = New-Object System.Collections.ArrayList
$index = 0

# Chay mot tang: in dau muc, stream output ra man hinh, luu log rieng de dem.
function Invoke-Gate {
    param(
        [string]$Name,
        [string]$WorkDir,
        [string]$Command,
        [scriptblock]$Pattern
    )
    $script:index++
    $log = Join-Path $logDir ("{0:D2}-{1}.log" -f $script:index, ($Name -replace '[^A-Za-z0-9]+', '-'))

    Write-Host ""
    Write-Host ("=== [{0}] {1} ===" -f $script:index, $Name) -ForegroundColor Cyan
    Write-Host ("    cd `"{0}`"" -f $WorkDir) -ForegroundColor DarkGray
    Write-Host ("    {0}" -f $Command) -ForegroundColor DarkGray

    $exit = 0
    Push-Location $WorkDir
    $savedEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $global:LASTEXITCODE = 0
        if (Test-Path $log) { Remove-Item $log -Force }
        # Tee-Object vua stream ra man hinh vua ghi log: mot tang chay vai phut
        # khong duoc im lang roi do het output ra mot cuc.
        Invoke-Expression $Command 2>&1 | Tee-Object -FilePath $log | Out-Host
        $exit = $LASTEXITCODE
        if ($null -eq $exit) { $exit = 0 }
    }
    catch {
        $_ | Out-String | Out-Host
        $_ | Out-String | Out-File -FilePath $log -Append -Encoding utf8
        $exit = 1
    }
    finally {
        $ErrorActionPreference = $savedEap
        Pop-Location
    }

    $detail = ""
    if ($Pattern) {
        $text = if (Test-Path $log) { Get-Content -Raw -Encoding utf8 $log } else { "" }
        $detail = & $Pattern $text
    }

    [void]$results.Add([pscustomobject]@{
        Name   = $Name
        Exit   = $exit
        Detail = $detail
        Log    = $log
    })
}

function Format-Pytest([string]$text) {
    $passed = [regex]::Matches($text, '(\d+) passed')
    $failed = [regex]::Matches($text, '(\d+) failed')
    $errored = [regex]::Matches($text, '(\d+) error')
    $skipped = [regex]::Matches($text, '(\d+) skipped')
    $p = if ($passed.Count) { $passed[$passed.Count - 1].Groups[1].Value } else { "?" }
    $f = if ($failed.Count) { $failed[$failed.Count - 1].Groups[1].Value } else { "0" }
    $e = if ($errored.Count) { $errored[$errored.Count - 1].Groups[1].Value } else { "0" }
    $s = if ($skipped.Count) { $skipped[$skipped.Count - 1].Groups[1].Value } else { "0" }
    return ("{0} passed, {1} skipped, {2} failed, {3} error" -f $p, $s, $f, $e)
}

function Strip-Ansi([string]$text) {
    # node --test to mau bang ESC[...m; bo truoc khi dem so lieu.
    return [regex]::Replace($text, "`e\[[0-9;]*[A-Za-z]", "")
}

function Format-Node([string]$text) {
    $text = Strip-Ansi $text
    $pass = [regex]::Match($text, '(?m)^\S*\s*pass (\d+)')
    $fail = [regex]::Match($text, '(?m)^\S*\s*fail (\d+)')
    $skip = [regex]::Match($text, '(?m)^\S*\s*skipped (\d+)')
    $p = if ($pass.Success) { $pass.Groups[1].Value } else { "?" }
    $f = if ($fail.Success) { $fail.Groups[1].Value } else { "?" }
    $s = if ($skip.Success) { $skip.Groups[1].Value } else { "?" }
    return ("{0} passed, {1} skipped, {2} failed" -f $p, $s, $f)
}

function Format-Cargo([string]$text) {
    $sum = 0
    $fail = 0
    foreach ($m in [regex]::Matches($text, 'test result: \w+\. (\d+) passed; (\d+) failed')) {
        $sum += [int]$m.Groups[1].Value
        $fail += [int]$m.Groups[2].Value
    }
    return ("{0} passed, {1} failed" -f $sum, $fail)
}

# --- 1..3: Python service ---------------------------------------------------
if (-not $SkipPython) {
    Invoke-Gate -Name "python: pytest (toan bo tests)" -WorkDir $service `
        -Command '& python -m pytest tests -q' -Pattern ${function:Format-Pytest}
    Invoke-Gate -Name "python: ruff" -WorkDir $service `
        -Command '& python -m ruff check app tests' -Pattern { param($t) if ($t -match 'All checks passed') { "All checks passed" } else { "xem log" } }
    Invoke-Gate -Name "python: check_layers" -WorkDir $root `
        -Command '& python scripts/check_layers.py' -Pattern { param($t) $m = [regex]::Match($t, 'check_layers: (OK|FAIL)\D+(\d+) file'); if ($m.Success) { "{0} / {1} file" -f $m.Groups[1].Value, $m.Groups[2].Value } else { "xem log" } }
}

# --- 4..6: Rust workspace ---------------------------------------------------
if (-not $SkipRust) {
    Invoke-Gate -Name "rust: cargo fmt" -WorkDir $root `
        -Command '& cargo fmt --all -- --check' -Pattern { param($t) if ($t -match 'Diff in|could not') { "xem log" } else { "format OK" } }
    Invoke-Gate -Name "rust: clippy" -WorkDir $root `
        -Command '& cargo clippy --workspace --all-targets -- -D warnings' -Pattern { param($t) if ($t -match 'warning:|error') { "xem log" } else { "no warnings" } }
    Invoke-Gate -Name "rust: cargo test --workspace" -WorkDir $root `
        -Command '& cargo test --workspace' -Pattern ${function:Format-Cargo}
}

# --- 7..8: Desktop UI -------------------------------------------------------
if (-not $SkipUi) {
    $uiTests = Get-ChildItem -Path (Join-Path $ui "tests") -Recurse -Filter *.test.ts |
        Sort-Object FullName |
        ForEach-Object { $_.FullName.Substring($ui.Length + 1).Replace("\", "/") }
    $nodeCmd = '& node --test ' + (($uiTests | ForEach-Object { '"' + $_ + '"' }) -join ' ')
    Invoke-Gate -Name "ui: node --test" -WorkDir $ui `
        -Command $nodeCmd -Pattern ${function:Format-Node}
    Invoke-Gate -Name "ui: tsc --noEmit" -WorkDir $ui `
        -Command '& npx tsc --noEmit' -Pattern { param($t) if ($t -match 'error TS') { "type errors" } else { "no type errors" } }
    if ($WithBuild) {
        Invoke-Gate -Name "ui: build (tokens + vite)" -WorkDir $ui `
            -Command '& npm run build' -Pattern { param($t) if ($t -match 'built in') { "build OK" } else { "xem log" } }
    }
}

# --- Tong ket ---------------------------------------------------------------
Write-Host ""
Write-Host "===== TONG KET =====" -ForegroundColor Cyan
$bad = 0
foreach ($r in $results) {
    if ($r.Exit -ne 0) { $bad++ }
    $verdict = if ($r.Exit -eq 0) { "PASS" } else { "FAIL" }
    $colour = if ($r.Exit -eq 0) { "Green" } else { "Red" }
    Write-Host ("  {0,-5} {1,-34} {2}" -f $verdict, $r.Name, $r.Detail) -ForegroundColor $colour
}
Write-Host ("  log: {0}" -f $logDir) -ForegroundColor DarkGray

if ($bad -gt 0) {
    Write-Host ("`n" + $bad + " tang DO - xem log o tren.") -ForegroundColor Red
    exit 1
}
Write-Host "`nMoi tang xanh." -ForegroundColor Green
exit 0
