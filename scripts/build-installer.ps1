# Đóng gói AI QA Test Studio thành một installer NSIS duy nhất (M-007 F-023).
#
# Hai bước:
#   1. freeze orchestrator (Python/FastAPI) thành `orchestrator.exe` bằng PyInstaller
#      → apps/desktop-ui/src-tauri/binaries/orchestrator.exe (Tauri bundle như resource)
#   2. `tauri build` → đóng gói shell + UI bundle + sidecar thành một file cài đặt.
#
# Yêu cầu trên máy build: Python 3.12 + `pip install -e "services/agent-orchestrator[dev]"`,
# `pip install pyinstaller`, Node 20+, Rust toolchain.
# Sản phẩm: apps/desktop-ui/src-tauri/target/release/bundle/nsis/*-setup.exe

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$service = Join-Path $root "services\\agent-orchestrator"
$distPath = Join-Path $root "apps\\desktop-ui\\src-tauri\\binaries"
$workRoot = Join-Path $env:TEMP "ai-qa-pyi"

Write-Host "[1/2] Freeze orchestrator -> $distPath\\orchestrator.exe"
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
Write-Host ("      sidecar: {0:N0} bytes" -f (Get-Item $sidecar).Length)

Write-Host "[2/2] Build installer (tauri build, NSIS)"
Push-Location (Join-Path $root "apps\\desktop-ui")
try {
    npm run tauri build
} finally {
    Pop-Location
}

$targetDir = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { Join-Path $root "apps\\desktop-ui\\src-tauri\\target" }
$bundle = Join-Path $targetDir "release\\bundle\\nsis"
if (Test-Path $bundle) {
    Get-ChildItem $bundle -Filter "*-setup.exe" | ForEach-Object {
        Write-Host ("      installer: {0} ({1:N0} bytes)" -f $_.FullName, $_.Length)
    }
} else {
    Write-Warning "Không thấy thư mục bundle: $bundle"
}
