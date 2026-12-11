// F-064-AC-7 acceptance oracle — Settings > MCP connections (M-018 wave 1).
//
// A .tsx test cannot execute here: Node type-stripping has no JSX transform
// (app_shell.test.ts:3-11). So this is a source-contract oracle over the .tsx
// files, the shipped pattern for UI verification (`app_shell.test.ts`,
// `providers.test.ts`), run with `node --test apps/desktop-ui/tests/mcp_connections.test.ts`.
// It diverges deliberately from design/00-design-plan.md:41 (WO-M018-ui names a
// .tsx oracle that the runner cannot collect); the divergence is recorded in
// docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w1.md.
import assert from "node:assert/strict";
import test from "node:test";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const settingsDir = join(here, "..", "src", "components", "settings");
const dialogPath = join(settingsDir, "SettingsDialog.tsx");
const panelPath = join(settingsDir, "McpConnections.tsx");

function read(path: string, what: string): string {
  assert.ok(existsSync(path), `${what} must exist at ${path}`);
  return readFileSync(path, "utf8");
}

test("F-064-AC-7: the tools tab renders the MCP connections panel", () => {
  const dialog = read(dialogPath, "SettingsDialog.tsx");
  assert.match(dialog, /id:\s*["']tools["']/, "tab id `tools` in SETTINGS_TABS (SettingsDialog.tsx:16,342)");
  assert.match(dialog, /McpConnections/, "the tools tab renders <McpConnections/>");
});

test("F-064-AC-7: the panel drives the connection routes and sends if_revision", () => {
  const panel = read(panelPath, "McpConnections.tsx");
  assert.match(panel, /\/mcp\/connections/, "GET/PUT /mcp/connections");
  assert.match(panel, /if_revision/, "the PUT carries if_revision");
  for (const field of ["state", "reason", "tools_count"]) {
    assert.match(panel, new RegExp(field), `renders ${field}`);
  }
});

test("F-064-AC-7: every field the criterion names is rendered per row", () => {
  const panel = read(panelPath, "McpConnections.tsx");
  // feature-brief.md:43 — tên, cấp manifest, state, số tool, restarts, lý do lỗi,
  // và một điều khiển start/stop mỗi dòng.
  for (const field of ["name", "level", "state", "tools_count", "restarts", "reason", "last_error"]) {
    assert.match(panel, new RegExp(`row\\.${field}`), `row.${field} is rendered`);
  }
  assert.match(panel, /<Switch[\s\S]{0,200}ariaLabel=/, "each row carries its own start/stop control");
});

test("F-064-AC-7: the panel stays on existing src/ui primitives", () => {
  const panel = read(panelPath, "McpConnections.tsx");
  assert.match(panel, /from\s+["'][^"']*ui\//, "imports the existing ui primitives");
  assert.doesNotMatch(
    panel,
    /from\s+["'](?:@radix-ui|@headlessui|lucide-react)["']/,
    "no new design-system dependency is added",
  );
});
