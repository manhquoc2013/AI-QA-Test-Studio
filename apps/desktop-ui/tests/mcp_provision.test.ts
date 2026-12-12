// F-048 acceptance oracle — Configuration > MCP provisioning and the installer hook.
//
// A .tsx test cannot execute here: Node type-stripping has no JSX transform, so
// this asserts the shipped source contract (the same pattern as
// `mcp_connections.test.ts`). It covers the two places the request names: the
// panel's install/retry with a per-step progress bar, and the installer's
// post-install fetch with its "retry?" prompt.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const app = join(here, "..");
const read = (...parts: string[]): string => readFileSync(join(app, ...parts), "utf8");

test("the MCP panel can install the components and retry a failed fetch", () => {
  const panel = read("src", "components", "settings", "McpConnections.tsx");
  assert.ok(panel.includes('"/mcp/provision"'), "reads and starts the job");
  assert.ok(
    panel.includes("/mcp/provision/${encodeURIComponent(jobId)}/retry"),
    "a failure retries the same job by id",
  );
  assert.match(panel, /Cài thành phần MCP/, "the install control is labelled");
  assert.match(panel, /Tải lại thành phần/, "a second press fetches again");
  assert.match(panel, /role="progressbar"/, "each step shows progress");
  assert.match(panel, /var\(--theme-accent\)/, "the bar is themed, never a literal");
  assert.doesNotMatch(
    panel,
    /from\s+["'](?:@radix-ui|@headlessui|lucide-react)["']/,
    "no new design-system dependency is added",
  );
});

test("the installer fetches the components and asks before retrying", () => {
  const hooks = read("src-tauri", "nsis", "provision-hooks.nsh");
  assert.match(hooks, /!macro NSIS_HOOK_POSTINSTALL/, "runs as part of the install");
  assert.ok(
    hooks.includes(`nsExec::ExecToLog '"$R2" --provision'`),
    "runs the frozen provisioner and streams its step lines to the log",
  );
  assert.match(hooks, /MB_RETRYCANCEL/, "a failed fetch asks the person");
  assert.match(hooks, /IDRETRY provision_retry/, "Retry runs it again");
  assert.match(hooks, /Cấu hình > MCP/, "the skip path names where to retry later");
});

test("the bundle config wires the hook and keeps the payload out of the installer", () => {
  const conf = JSON.parse(read("src-tauri", "tauri.conf.json")) as {
    bundle: { windows: { nsis: { installerHooks?: string } } };
  };
  assert.equal(
    conf.bundle.windows.nsis.installerHooks,
    "nsis/provision-hooks.nsh",
    "the hook file is declared, not just present",
  );
});

test("the packaged sidecar exposes the --provision entry the hook calls", () => {
  const entry = readFileSync(
    join(app, "..", "..", "services", "agent-orchestrator", "orchestrator_entry.py"),
    "utf8",
  );
  assert.ok(entry.includes('"--provision" in sys.argv[1:]'), "the flag is honoured");
  assert.match(entry, /STEP \{step\['id'\]\}/, "one machine-readable line per step");
  assert.match(entry, /return 1/, "a failed step exits non-zero so the installer asks");
});
