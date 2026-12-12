// Stage the three sidecars the bundle overlay expects (M-007 F-023).
//
// `src-tauri/tauri.bundle.conf.json` declares `resources: ["binaries/*"]`, so
// `tauri build` refuses to package until that directory holds the service and
// the two MCP servers. Doing it here — as part of `npm run tauri:bundle`, the
// same way `scripts/build-installer.ps1` does it by hand — keeps the packaging
// reproducible for CI and for a developer who only types one command.
//
//   1. copy the two Rust servers out of the cargo target directory
//   2. freeze the Python orchestrator with PyInstaller
//
// Nothing is downloaded: a missing toolchain or a missing PyInstaller fails
// loudly with the command that would fix it, rather than shipping a shell whose
// service cannot start.
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, rmSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const UI = resolve(HERE, "..");
const ROOT = resolve(UI, "../..");
const SERVICE = join(ROOT, "services/agent-orchestrator");
const BINARIES = join(UI, "src-tauri/binaries");
const TARGET = process.env.CARGO_TARGET_DIR
  ? resolve(process.env.CARGO_TARGET_DIR)
  : join(ROOT, "target");

const fail = (message) => {
  console.error(`stage-sidecars: ${message}`);
  process.exit(1);
};

mkdirSync(BINARIES, { recursive: true });

// The third-party pieces are provisioned at run time (POST /mcp/provision), so a
// development copy left in the staging directory must never reach the bundle:
// `resources: ["binaries/*"]` would swallow ~2 GB of wheels and a browser.
for (const vendored of ["uv", "uv-cache", "node", "pw-browsers"]) {
  const path = join(BINARIES, vendored);
  if (existsSync(path)) {
    rmSync(path, { recursive: true, force: true });
    console.log(`stage-sidecars: removed dev-only ${vendored} from the bundle`);
  }
}

for (const name of ["qa-runner-mcp", "qa-workspace-mcp"]) {
  const source = join(TARGET, "release", `${name}.exe`);
  if (!existsSync(source)) {
    fail(`missing ${source} — run: cargo build --release -p qa-runner-mcp -p qa-workspace-mcp`);
  }
  const dest = join(BINARIES, `${name}.exe`);
  copyFileSync(source, dest);
  console.log(`stage-sidecars: ${name}.exe ${statSync(dest).size} bytes`);
}

const orchestrator = join(BINARIES, "orchestrator.exe");
const pyinstaller = spawnSync(
  "python",
  [
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--name",
    "orchestrator",
    "--paths",
    ".",
    // The builtin manifests are data, not code: without this the frozen service
    // ships with an empty package builtin directory, so the five MCP servers and
    // six skills it "declares" do not exist in an installed app (M-014 F-048).
    "--add-data",
    `${join(SERVICE, "app/extensions/builtin")};app/extensions/builtin`,
    "--distpath",
    BINARIES,
    "--workpath",
    join(process.env.TEMP ?? ROOT, "ai-qa-pyi", "build"),
    "--specpath",
    join(process.env.TEMP ?? ROOT, "ai-qa-pyi"),
    "--hidden-import",
    "uvicorn.logging",
    "--hidden-import",
    "uvicorn.loops.auto",
    "--hidden-import",
    "uvicorn.protocols.http.auto",
    "--hidden-import",
    "uvicorn.protocols.websockets.auto",
    "--hidden-import",
    "uvicorn.lifespan.on",
    "--hidden-import",
    "websockets",
    "--collect-submodules",
    "uvicorn",
    "orchestrator_entry.py",
  ],
  { cwd: SERVICE, stdio: "inherit" },
);

if (pyinstaller.status !== 0) {
  fail(
    `PyInstaller exited ${pyinstaller.status} — run: python -m PyInstaller --version (install with pip install pyinstaller)`,
  );
}
if (!existsSync(orchestrator)) {
  fail(`PyInstaller did not produce ${orchestrator}`);
}
console.log(`stage-sidecars: orchestrator.exe ${statSync(orchestrator).size} bytes`);
