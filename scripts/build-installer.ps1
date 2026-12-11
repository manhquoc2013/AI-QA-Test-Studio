# Đóng gói AI QA Test Studio thành một installer NSIS duy nhất (M-007 F-023).
#
# Ba bước:
#   1. build hai MCP server (Rust, release) và đặt cạnh sidecar
#      → apps/desktop-ui/src-tauri/binaries/{qa-runner-mcp.exe, qa-workspace-mcp.exe}
#   2. freeze orchestrator (Python/FastAPI) bằng PyInstaller
#      → apps/desktop-ui/src-tauri/binaries/orchestrator.exe
#   3. `tauri build` → một file cài đặt chứa shell + UI bundle + cả ba binary trên.
#
# Yêu cầu trên máy build: Python 3.12 + `pip install -e "services/agent-orchestrator[dev]"`,
# `pip install pyinstaller`, Node 20+, Rust toolchain.
# Sản phẩm: <target>/release/bundle/nsis/*-setup.exe

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$service = Join-Path $root "services\\agent-orchestrator"
$distPath = Join-Path $root "apps\\desktop-ui\\src-tauri\\binaries"
$workRoot = Join-Path $env:TEMP "ai-qa-pyi"
$targetDir = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { Join-Path $root "target" }

Write-Host "[1/3] Build MCP servers (release) -> $distPath"
Push-Location $root
try {
    cargo build --release -p qa-runner-mcp -p qa-workspace-mcp
} finally {
    Pop-Location
}
New-Item -ItemType Directory -Force -Path $distPath | Out-Null
foreach ($name in @("qa-runner-mcp", "qa-workspace-mcp")) {
    $source = Join-Path $targetDir "release\\$name.exe"
    if (-not (Test-Path $source)) { throw "Không thấy binary: $source" }
    Copy-Item $source (Join-Path $distPath "$name.exe") -Force
    Write-Host ("      {0}.exe: {1:N0} bytes" -f $name, (Get-Item $source).Length)
}

Write-Host "[2/3] Freeze orchestrator -> $distPath\\orchestrator.exe"
Push-Location $service
try {
    python -m PyInstaller --noconfirm --clean --onefile --name orchestrator --paths . `
        --distpath $distPath `
        --workpath (Join-Path $workRoot "build") `
        --specpath $workRoot `
        --hidden-import uvicorn.logging `
        --hidden-import uvicorn.loops.auto `
        --hidden-import uvicorn.protocols.http.auto `
        --hidden-import uvicorn.protocols.websockets.auto `
        --hidden-import uvicorn.lifespan.on `
        --hidden-import websockets `
        --collect-submodules uvicorn `
        orchestrator_entry.py
} finally {
    Pop-Location
}

$sidecar = Join-Path $distPath "orchestrator.exe"
if (-not (Test-Path $sidecar)) {
    throw "PyInstaller không tạo ra $sidecar"
}
Write-Host ("      orchestrator.exe: {0:N0} bytes" -f (Get-Item $sidecar).Length)

Write-Host "[3/3] Build installer (tauri build, NSIS)"
Push-Location (Join-Path $root "apps\\desktop-ui")
try {
    $env:CI = "true"   # tauri CLI đọc CI; giá trị "1" bị nó từ chối
    # `tauri:bundle` là `tauri build --config src-tauri/tauri.bundle.conf.json`:
    # sidecar nằm trong overlay đó, nên `cargo build`/`tauri dev` không đòi ba
    # binary phải tồn tại trước (chúng chỉ cần lúc đóng gói).
    npm run tauri:bundle
} finally {
    Pop-Location
}

$bundle = Join-Path $targetDir "release\\bundle\\nsis"
if (Test-Path $bundle) {
    Get-ChildItem $bundle -Filter "*-setup.exe" | ForEach-Object {
        Write-Host ("      installer: {0} ({1:N0} bytes)" -f $_.FullName, $_.Length)
    }
} else {
    Write-Warning "Không thấy thư mục bundle: $bundle"
}
