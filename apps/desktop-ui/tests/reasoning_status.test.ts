// Acceptance oracle for M-017/F-062-AC-5 — the read-only reasoning line.
//
// Run (cwd apps/desktop-ui): node --test tests/reasoning_status.test.ts
//
// Node type-stripping cannot execute JSX and this environment has no bundler or
// browser, so this file loads the shipped pure slice of ReasoningStatus.tsx
// (everything before the JSX component), writes it to a temp .ts module and
// executes it. The mapping cases therefore grade the real functions' behaviour
// behind the `GET /reasoning/status` seam (a stubbed `fetch`), not a regex: a
// project-scoped body becomes "high · project", and no row, a 401 or an
// unreachable orchestrator keeps the automatic copy.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const SETTINGS_DIR = resolve(here, "../src/components/settings");
const COMPONENT = resolve(SETTINGS_DIR, "ReasoningStatus.tsx");
const DIALOG = resolve(SETTINGS_DIR, "SettingsDialog.tsx");
const COPY =
  "Tự động theo độ phức tạp của task giao cho agent — không cần cấu hình.";

function read(path: string): string {
  return readFileSync(path, "utf8");
}

/** JSX wraps prose across lines; compare on collapsed whitespace. */
function collapse(source: string): string {
  return source.replace(/\s+/g, " ");
}

/** The shipped pure helpers, executed: everything before the JSX component. */
async function loadPure() {
  const source = read(COMPONENT);
  const cut = source.indexOf("export function ReasoningStatus");
  assert.notEqual(cut, -1, "ReasoningStatus.tsx must still export the component after the helpers");
  const dir = mkdtempSync(join(tmpdir(), "m017-reasoning-status-"));
  const modulePath = join(dir, "reasoning-status.pure.ts");
  writeFileSync(modulePath, source.slice(0, cut), "utf8");
  try {
    return await import(pathToFileURL(modulePath).href);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

type Call = { url: string; headers: Record<string, string> | undefined };

/** A stub for the only thing the hook touches: `fetch`. */
function stubFetch(
  answer: { ok: boolean; body?: unknown } | Error,
): { calls: Call[]; impl: (url: string, init?: { headers?: Record<string, string> }) => Promise<{ ok: boolean; json: () => Promise<unknown> }> } {
  const calls: Call[] = [];
  return {
    calls,
    impl: async (url: string, init?: { headers?: Record<string, string> }) => {
      calls.push({ url, headers: init?.headers });
      if (answer instanceof Error) {
        throw answer;
      }
      return {
        ok: answer.ok,
        json: async () => {
          if (answer.body === undefined) {
            throw new SyntaxError("no body");
          }
          return answer.body;
        },
      };
    },
  };
}

test("the reasoning line has no interactive control", () => {
  const source = read(COMPONENT);
  assert.equal(
    /<(select|input|textarea|button)[\s>]/.test(source),
    false,
    "ReasoningStatus must not render a form control",
  );
  assert.equal(
    /type=["'](radio|checkbox|range|number)["']/.test(source),
    false,
    "no radio/checkbox/range/number control",
  );
});

test("no override renders the automatic copy", () => {
  const source = collapse(read(COMPONENT));
  assert.match(source, /if \(!override\?\.level\) \{/, "null row falls back");
  assert.match(source, /return automaticCopy;/);
});

test("a winning override renders level and scope", () => {
  const source = collapse(read(COMPONENT));
  assert.match(source, /const scope = override\.scope \? ` · \$\{override\.scope\}` : "";/);
  assert.match(source, /return `\$\{override\.level\}\$\{scope\}`;/);
});

test("the settings dialog renders the line in the thinking-level dd", () => {
  const source = collapse(read(DIALOG));
  assert.match(
    source,
    /import \{ ReasoningStatus, loadReasoningOverride, type ReasoningOverride \} from "\.\/ReasoningStatus";/,
  );
  assert.match(source, /<dt>Mức suy nghĩ<\/dt>/);
  assert.match(
    source,
    /<ReasoningStatus automaticCopy=\{AUTOMATIC_REASONING_COPY\} override=\{reasoningOverride\} \/>/,
    "the dialog passes the resolved override row to the line",
  );
  assert.match(source, /const reasoningOverride = useReasoningOverride\(\);/);
  assert.match(
    source,
    /Tự động theo độ phức tạp của task giao cho agent — không cần cấu hình\./,
    "the screen still owns the automatic copy",
  );
  assert.equal(
    /<(select|input|textarea)[^>]*(reasoning|effort|thinking)/i.test(read(DIALOG)),
    false,
    "the dialog exposes no reasoning control",
  );
});

test("the dialog asks the active-scope status route, not the global settings layer", () => {
  const source = collapse(read(DIALOG));
  assert.match(source, /function useReasoningOverride\(\): ReasoningOverride \| null/);
  assert.match(
    source,
    /loadReasoningOverride\(runtimeConfig\(\)\)/,
    "the hook goes through the status seam",
  );
  assert.equal(
    /\/settings\?key=reasoning\.override/.test(read(DIALOG)),
    false,
    "the global /settings layer is no longer read: it hid project-scoped rows",
  );
});

test("a project-scoped status answer renders high · project", async () => {
  const { loadReasoningOverride, describeReasoning } = await loadPure();
  const stub = stubFetch({
    ok: true,
    body: {
      is_set: true,
      level: "high",
      scope: "project",
      scope_id: "P1",
      reason: "project_override",
    },
  });
  const row = await loadReasoningOverride({ port: 8765, token: "t" }, stub.impl);
  assert.deepEqual(row, { level: "high", scope: "project" });
  assert.equal(describeReasoning(row, COPY), "high · project");
  assert.equal(stub.calls.length, 1, "exactly one read, no provider call");
  assert.match(stub.calls[0].url, /^http:\/\/127\.0\.0\.1:8765\/reasoning\/status$/);
  assert.equal(
    stub.calls[0].headers?.Authorization,
    "Bearer t",
    "same bearer header as every other orchestrator call",
  );
});

test("no row, a 401 or an unreachable orchestrator keeps the automatic copy", async () => {
  const { loadReasoningOverride, describeReasoning } = await loadPure();

  const unset = stubFetch({
    ok: true,
    body: { is_set: false, level: null, scope: null, scope_id: null, reason: null },
  });
  assert.equal(await loadReasoningOverride({ port: 8765, token: null }, unset.impl), null);
  assert.equal(describeReasoning(null, COPY), COPY);

  const unauthorized = stubFetch({ ok: false });
  assert.equal(await loadReasoningOverride({ port: 8765, token: null }, unauthorized.impl), null);

  const offline = stubFetch(new Error("ECONNREFUSED"));
  assert.equal(await loadReasoningOverride({ port: 8765, token: "t" }, offline.impl), null);

  const noScope = stubFetch({ ok: true, body: { is_set: true, level: "high", scope: null } });
  assert.equal(await loadReasoningOverride({ port: 8765, token: "t" }, noScope.impl), null);
});

// F-062-AC-5 end-to-end case (b), landed verbatim from the wave-2 candidate run
// (022b9f51a). The scratch module re-declared this file's helpers and pinned an
// absolute SETTINGS_DIR, so the case body below is unchanged while the helper
// calls reuse this file's `loadPure` / `stubFetch` / `COPY`.
test("F-062-AC-5 the settings line shows the level and layer the status route reports", async () => {
  const { loadReasoningOverride, describeReasoning } = await loadPure();

  // Verbatim body recorded from the executed HTTP receipt for a project-scope
  // `reasoning.override = high` (pytest case of the same pair).
  const projectStub = stubFetch({
    ok: true,
    body: {
      is_set: true,
      level: "high",
      scope: "project",
      scope_id: "P1",
      reason: "override_project",
    },
  });
  const projectRow = await loadReasoningOverride({ port: 8765, token: "t" }, projectStub.impl);
  assert.deepEqual(projectRow, { level: "high", scope: "project" });
  const line = describeReasoning(projectRow, COPY);
  assert.equal(line, "high · project");
  assert.equal(line.includes("P1"), false, "the line names the layer, not the internal scope id");
  assert.equal(projectStub.calls.length, 1, "exactly one read, no provider call");
  assert.equal(projectStub.calls[0].url, "http://127.0.0.1:8765/reasoning/status");

  // The same route at a workspace layer names that layer.
  const workspaceStub = stubFetch({
    ok: true,
    body: {
      is_set: true,
      level: "medium",
      scope: "workspace",
      scope_id: "d:/ws/P1",
      reason: "override_workspace",
    },
  });
  const workspaceRow = await loadReasoningOverride(
    { port: 8765, token: "t" },
    workspaceStub.impl,
  );
  assert.equal(describeReasoning(workspaceRow, COPY), "medium · workspace");

  // No row: the screen keeps the automatic copy it ships.
  const unsetStub = stubFetch({
    ok: true,
    body: { is_set: false, level: null, scope: null, scope_id: null, reason: null },
  });
  const unset = await loadReasoningOverride({ port: 8765, token: "t" }, unsetStub.impl);
  assert.equal(describeReasoning(unset, COPY), COPY);
});
