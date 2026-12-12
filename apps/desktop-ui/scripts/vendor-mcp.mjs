// Vendor the third-party launchers the builtin MCP servers need (F-048).
//
// A manifest that says `uvx browser-use` is only a declaration: on a machine
// without `uv` the server cannot start. This step puts the missing programs in
// the package so a fresh install runs offline from the first launch:
//
//   uv/uv.exe, uv/uvx.exe        the launcher itself (pip wheel, no network at run time)
//   uv-cache/                    wheels for the Python servers, so `uv --offline` resolves
//   node/node.exe + node_modules Node runtime and the two Node MCP servers
//   pw-browsers/                 the Chromium build Playwright MCP needs
//
// Everything lands under `src-tauri/binaries`, which `tauri.bundle.conf.json`
// already ships as `resources: ["binaries/*"]`. Nothing is downloaded at run
// time; this script is the only place that touches the network.
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, readdirSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const UI = resolve(HERE, "..");
const BINARIES = join(UI, "src-tauri/binaries");
const STAGE = join(process.env.TEMP ?? UI, "ai-qa-vendor");

const PY_THIRD_PARTY = ["markitdown-mcp", "browser-use"];
const NODE_THIRD_PARTY = ["@upstash/context7-mcp", "@playwright/mcp"];

const run = (command, args, options = {}) => {
  const result = spawnSync(command, args, { stdio: "inherit", ...options });
  if (result.status !== 0) {
    throw new Error(`${command} ${args.join(" ")} exited ${result.status}`);
  }
  return result;
};

const uvDir = join(BINARIES, "uv");
const uvExe = join(uvDir, "uv.exe");
const cacheDir = join(BINARIES, "uv-cache");

// 1. The launcher. `pip install --target` unpacks the wheel without touching the
//    machine's own Python, and the wheel carries the real uv.exe (33 MB).
if (!existsSync(uvExe)) {
  const target = join(STAGE, "uvtool");
  mkdirSync(target, { recursive: true });
  run("python", ["-m", "pip", "install", "uv", "--target", target, "--quiet", "--upgrade"]);
  mkdirSync(uvDir, { recursive: true });
  const wheelBin = join(target, "bin");
  if (!existsSync(wheelBin)) {
    throw new Error(`uv wheel unpacked without bin/: ${readdirSync(target).join(", ")}`);
  }
  cpSync(wheelBin, uvDir, { recursive: true });
}
console.log(`vendor-mcp: uv ${(statSync(uvExe).size / 1e6).toFixed(1)} MB`);

// 2. Populate the wheel cache for the Python servers. `uv tool run --offline`
//    at run time then resolves from here instead of the network. The tool env is
//    created in the app's data directory on first start (uv needs a writable
//    path, and the install directory is not one).
mkdirSync(cacheDir, { recursive: true });
const toolDir = join(STAGE, "tools");
const env = {
  ...process.env,
  UV_CACHE_DIR: cacheDir,
  UV_TOOL_DIR: toolDir,
  UV_TOOL_BIN_DIR: join(STAGE, "bin"),
};
for (const pkg of PY_THIRD_PARTY) {
  run(uvExe, ["tool", "run", "--from", pkg, pkg, "--help"], {
    env,
    // `--help` is not accepted by every server; a non-zero exit still warms the
    // cache, so the failure is not fatal here.
    stdio: "ignore",
  });
}
console.log(`vendor-mcp: uv cache ${(dirSize(cacheDir) / 1e6).toFixed(1)} MB`);

// 3. Node runtime + the two Node servers, installed next to each other so the
//    manifest can name one absolute entry point.
const nodeDir = join(BINARIES, "node");
const nodeExe = join(nodeDir, "node.exe");
if (!existsSync(nodeExe)) {
  mkdirSync(nodeDir, { recursive: true });
  const source = process.execPath;
  cpSync(source, nodeExe);
}
run(process.execPath, [
  join(dirname(process.execPath), "node_modules/npm/bin/npm-cli.js"),
  "install",
  "--prefix",
  nodeDir,
  "--omit=dev",
  "--no-audit",
  "--no-fund",
  ...NODE_THIRD_PARTY,
]);
console.log(`vendor-mcp: node ${(statSync(nodeExe).size / 1e6).toFixed(1)} MB, node_modules ${
  (dirSize(join(nodeDir, "node_modules")) / 1e6).toFixed(1)
} MB`);

// 4. The browser Playwright drives. Without it the Playwright MCP server starts
//    and then fails on its first navigation.
const browsers = join(BINARIES, "pw-browsers");
mkdirSync(browsers, { recursive: true });
const playwrightCli = join(nodeDir, "node_modules", "playwright", "cli.js");
if (existsSync(playwrightCli)) {
  run(nodeExe, [playwrightCli, "install", "chromium"], {
    env: { ...process.env, PLAYWRIGHT_BROWSERS_PATH: browsers },
  });
  console.log(`vendor-mcp: chromium ${(dirSize(browsers) / 1e6).toFixed(1)} MB`);
} else {
  console.log("vendor-mcp: playwright cli absent — chromium not vendored");
}

function dirSize(path) {
  if (!existsSync(path)) return 0;
  let total = 0;
  for (const entry of readdirSync(path, { withFileTypes: true })) {
    const child = join(path, entry.name);
    total += entry.isDirectory() ? dirSize(child) : statSync(child).size;
  }
  return total;
}
