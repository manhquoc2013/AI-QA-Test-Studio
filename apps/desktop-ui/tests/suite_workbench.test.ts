// F-121 suite workbench acceptance oracle (M-020, QA wave 1) — AC-26, AC-27,
// AC-28, AC-32.
//
// Landed design contract (F-121 design/00-design-plan.md):
//   api/suites.ts: listProjectSuites(projectId), addSuiteCases(suiteId, projectId, caseIds), runSuite(suiteId)
//   components/workbench/SuiteTree.tsx + TestTree.tsx props + App.tsx seams.
// Executable half: api/suites.ts is loaded into a temp dir and driven through a
// stubbed `fetch` (URL, method, bearer header, body, 2xx/4xx/5xx mapping).
// Source-contract half: the .tsx surfaces cannot be executed under Node
// type-stripping (no JSX transform), so their render/wiring contract is pinned
// at source level, the same level the frozen M-020 baseline tests use.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { test } from "node:test";

const HERE = dirname(fileURLToPath(import.meta.url));
const APP_ROOT = resolve(HERE, "..");
const SRC = resolve(APP_ROOT, "src");

function walk(dir: string, acc: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, acc);
    else if (/\.(ts|tsx)$/.test(entry.name)) acc.push(full);
  }
  return acc;
}

const stripComments = (text: string): string =>
  text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

/**
 * Node strip-only cannot execute TypeScript parameter properties
 * (`constructor(readonly x: T)`), which api/settings.ts uses for its error
 * classes. Rewrite them to plain params + field assignments on the temp copy
 * only; the shipped source is never edited.
 */
function makeErasable(text: string): string {
  return text.replace(
    /constructor\s*\(([^)]*)\)\s*\{(\s*super\([^;]*\);)?/g,
    (whole, params: string, superCall: string | undefined) => {
      const props: string[] = [];
      const cleaned = params
        .split(",")
        .map((part) => {
          const match = part.match(/\b(?:readonly|public|protected|private)\s+(\w+)\s*:/);
          if (!match) return part;
          props.push(match[1] as string);
          return part.replace(/\b(?:readonly|public|protected|private)\s+/, "");
        })
        .join(",");
      if (props.length === 0 || !superCall) return whole;
      const assignments = props.map((name) => `this.${name} = ${name};`).join(" ");
      return `constructor(${cleaned}) {${superCall} ${assignments}\n`;
    },
  );
}

const entries = walk(SRC).map((file) => ({
  path: file.slice(SRC.length + 1).replace(/\\/g, "/"),
  text: stripComments(readFileSync(file, "utf8")),
}));

const byPath = (path: string) => entries.find((entry) => entry.path === path);
const collapse = (text: string): string => text.replace(/\s+/g, " ");
const readSource = (relPath: string): string => {
  const entry = byPath(relPath);
  assert.ok(entry, `${relPath} must exist`);
  return entry.text;
};

/** Extract every <StateView ...> element (brace-depth aware for nested actions). */
function stateViewBlocks(text: string): string[] {
  const blocks: string[] = [];
  let from = 0;
  while (true) {
    const start = text.indexOf("<StateView", from);
    if (start < 0) break;
    let depth = 0;
    let end = -1;
    for (let i = start + "<StateView".length; i < text.length; i += 1) {
      const ch = text[i];
      if (ch === "{") depth += 1;
      else if (ch === "}") depth -= 1;
      else if (depth === 0 && ch === "/" && text[i + 1] === ">") {
        end = i + 2;
        break;
      } else if (depth === 0 && text.startsWith("</StateView>", i)) {
        end = i + "</StateView>".length;
        break;
      }
    }
    if (end < 0) end = Math.min(text.length, start + 900);
    blocks.push(text.slice(start, end));
    from = Math.max(end, start + 1);
  }
  return blocks;
}

/** Copy a TS module graph flat into a temp dir, extending relative specifiers. */
async function loadModule(relPath: string): Promise<Record<string, unknown>> {
  const entryAbs = resolve(SRC, relPath);
  assert.ok(existsSync(entryAbs), `${relPath} must exist`);
  const dir = mkdtempSync(join(tmpdir(), "f121-module-"));
  const copied = new Set<string>();
  const flatName = (rel: string): string => rel.replace(/[\\/]/g, "__");
  const resolveRel = (fromRel: string, spec: string): string | null => {
    if (!spec.startsWith(".")) return null;
    const fromDir = fromRel.includes("/") ? fromRel.slice(0, fromRel.lastIndexOf("/")) : "";
    const parts = (fromDir ? fromDir.split("/") : []).concat(spec.split("/"));
    const out: string[] = [];
    for (const part of parts) {
      if (!part || part === ".") continue;
      if (part === "..") out.pop();
      else out.push(part);
    }
    const base = out.join("/");
    for (const candidate of [base, `${base}.ts`, `${base}.tsx`, `${base}/index.ts`]) {
      if (existsSync(resolve(SRC, candidate))) return candidate;
    }
    return null;
  };
  const copy = (rel: string): string => {
    const name = flatName(rel);
    if (copied.has(name)) return `./${name}`;
    copied.add(name);
    let text = readFileSync(resolve(SRC, rel), "utf8");
    text = makeErasable(text);
    text = text.replace(/(from\s+|import\s+)(["'])(\.[^"']+)\2/g, (whole, prefix, quote, spec) => {
      const target = resolveRel(rel, spec);
      if (!target || !/\.(ts|tsx)$/.test(target)) return whole;
      copy(target);
      return `${prefix}${quote}./${flatName(target)}${quote}`;
    });
    writeFileSync(join(dir, name), text, "utf8");
    return `./${name}`;
  };
  try {
    copy(relPath);
    return await import(pathToFileURL(join(dir, flatName(relPath))).href);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

interface StubCall {
  url: string;
  init: RequestInit | undefined;
}

function installFetch(
  responder: (
    url: string,
    init?: RequestInit,
  ) => { status: number; body?: unknown; headers?: Record<string, string> } | Error,
): { calls: StubCall[]; restore: () => void } {
  const original = globalThis.fetch;
  const calls: StubCall[] = [];
  globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
    const url = typeof input === "string" ? input : String(input);
    calls.push({ url, init });
    const plan = responder(url, init);
    if (plan instanceof Error) throw plan;
    const headers = plan.headers ?? {};
    const bodyText = plan.body === undefined ? "" : JSON.stringify(plan.body);
    return {
      ok: plan.status >= 200 && plan.status < 300,
      status: plan.status,
      headers: {
        get: (name: string) => headers[name] ?? headers[name.toLowerCase()] ?? null,
      },
      text: async () => bodyText,
      json: async () => (plan.body === undefined ? null : plan.body),
    } as unknown as Response;
  }) as typeof fetch;
  return {
    calls,
    restore: () => {
      globalThis.fetch = original;
    },
  };
}

const CFG = { port: 8765, token: "loopback-token" };

async function suitesApi(): Promise<Record<string, unknown>> {
  return await loadModule("api/suites.ts");
}

test("AC-26 listProjectSuites GETs /projects/{id}/suites and preserves cases with order_no", async () => {
  const api = await suitesApi();
  assert.equal(typeof api.listProjectSuites, "function", "api/suites.ts must export listProjectSuites");
  const fixture = {
    items: [
      {
        id: "S-1",
        project_id: "P/1 x",
        name: "Bộ test đăng nhập",
        description: "luồng chính",
        criteria_json: {},
        created_at: "2026-12-23T00:00:00Z",
        updated_at: "2026-12-23T00:00:00Z",
        cases: [
          { suite_id: "S-1", case_id: "C-1", order_no: 0 },
          { suite_id: "S-1", case_id: "C-2", order_no: 1 },
        ],
      },
      {
        id: "S-2",
        project_id: "P/1 x",
        name: "Bộ test thanh toán",
        description: null,
        criteria_json: {},
        created_at: "2026-12-23T00:00:00Z",
        updated_at: "2026-12-23T00:00:00Z",
        cases: [],
      },
    ],
  };
  const stub = installFetch(() => ({ status: 200, body: fixture }));
  try {
    const listSuites = api.listProjectSuites as unknown as (
      id: string,
      cfg: typeof CFG,
    ) => Promise<Array<Record<string, unknown>>>;
    const list = await listSuites("P/1 x", CFG);
    assert.equal(stub.calls.length, 1, "one GET");
    assert.equal(stub.calls[0]?.url, "http://127.0.0.1:8765/projects/P%2F1%20x/suites");
    assert.equal(stub.calls[0]?.init?.method ?? "GET", "GET");
    const headers = (stub.calls[0]?.init?.headers ?? {}) as Record<string, string>;
    assert.equal(headers.Authorization, "Bearer loopback-token");
    assert.equal(stub.calls[0]?.init?.redirect, "error", "TM-3 redirect: error");
    assert.equal(list.length, 2, "both suites are returned");
    assert.equal(list[0]?.id, "S-1");
    assert.equal(list[0]?.name, "Bộ test đăng nhập");
    assert.equal(list[0]?.description, "luồng chính");
    const first = list[0] as { cases: Array<{ order_no: number; case_id: string }> };
    assert.deepEqual(first.cases.map((member) => member.order_no), [0, 1], "order_no is preserved");
    assert.deepEqual(first.cases.map((member) => member.case_id), ["C-1", "C-2"], "server order is preserved");
    assert.equal((list[1] as { cases: unknown[] }).cases.length, 0, "an empty suite stays empty");
    const firstCounted = list[0] as { case_count?: number; caseCount?: number };
    if ("case_count" in firstCounted || "caseCount" in firstCounted) {
      assert.equal(firstCounted.case_count ?? firstCounted.caseCount, 2, "a derived case_count equals cases.length");
    }
  } finally {
    stub.restore();
  }

  const missing = installFetch(() => ({ status: 404, body: { detail: { code: "not_found", project_id: "P-x" } } }));
  try {
    const call = api.listProjectSuites as unknown as (id: string, cfg: typeof CFG) => Promise<unknown>;
    await assert.rejects(
      () => call("P-x", CFG),
      (error: unknown) => {
        assert.equal((error as { status?: number }).status, 404, "unknown project surfaces as 404");
        return true;
      },
    );
  } finally {
    missing.restore();
  }
});

test("AC-26 the Bộ test node lists suite name and case count and expands member cases in server order", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const testTree = readSource("components/workbench/TestTree.tsx");
  const app = readSource("App.tsx");
  const joined = `${suiteTree}\n${testTree}`;

  assert.match(joined, /Bộ test/, "the Test Explorer exposes a 'Bộ test' node");
  assert.match(suiteTree, /<nav\b[^>]*aria-label="Bộ test"|aria-label="Bộ test"/, "the suite node is a labelled landmark");
  assert.match(joined, /suite\.name|\.name\b/, "each suite shows its name");
  assert.match(joined, /case_count|caseCount|cases\.length|cases\?\.length/, "each suite shows its case count");
  assert.match(collapse(joined), /case\b/, "the case count is labelled with the word case");
  assert.match(joined, /\bcases\b[\s\S]{0,260}?\.map\(|\.map\([\s\S]{0,260}?\bcases\b/, "an expanded suite maps its member cases in order");
  assert.match(joined, /case_id/, "member rows identify their case_id");

  // TestTree accepts the suite props the design names and forwards them to SuiteTree.
  for (const prop of ["suites", "suitesLoading", "suitesError", "onRetrySuites", "onAddCaseToSuite", "onRunSuite"]) {
    assert.match(testTree, new RegExp(`\\b${prop}\\??\\s*:`), `TestTree prop ${prop}`);
  }
  assert.match(testTree, /<SuiteTree\b/, "TestTree renders SuiteTree");
  for (const prop of ["suites=", "suitesLoading=", "suitesError=", "onRetrySuites=", "onAddCaseToSuite=", "onRunSuite="]) {
    assert.match(app, new RegExp(prop.replace("=", "=\\{")), `App passes ${prop}`);
  }
  assert.match(app, /listProjectSuites\(/, "App loads suites via listProjectSuites");
});

test("AC-26 project with no suites shows a guided empty state through StateView", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const blocks = stateViewBlocks(suiteTree);
  const empty = blocks.find((block) => /state="empty"/.test(block));
  assert.ok(empty, "the empty suite state renders <StateView state=\"empty\">");
  assert.match(empty, /description=|action=/, "the empty state carries guidance (description or action)");
  assert.match(suiteTree, /chưa có bộ test/i, "the empty copy tells the user there is no suite yet");
  assert.match(suiteTree, /Thêm vào bộ test|kéo/i, "the empty copy names the next step");
  const loading = blocks.find((block) => /state="loading"/.test(block));
  assert.ok(loading, "the suite load renders <StateView state=\"loading\">");
});

test("AC-26 suite load error renders StateView error with Thử lại that re-issues the same GET", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const app = readSource("App.tsx");
  const blocks = stateViewBlocks(suiteTree);
  const error = blocks.find((block) => /state="error"/.test(block) && /Thử lại/.test(block) && /onClick=/.test(block));
  assert.ok(error, "the error state is a <StateView state=\"error\"> with a 'Thử lại' retry control");
  assert.match(error, /onRetrySuites/, "the retry control calls onRetrySuites");

  // App owns the fetch: the retry bumps the reload key the effect keys on.
  assert.match(app, /useEffect\([\s\S]{0,900}?listProjectSuites\(/, "an effect loads the suites");
  assert.match(app, /suitesReloadKey/, "the suite effect keys on a reload key");
  assert.match(collapse(app), /onRetrySuites=\{[^}]*setSuitesReloadKey\(/, "onRetrySuites bumps the same reload key");
  assert.match(app, /suitesError|setSuitesError/, "a load failure is stored for the error state");
});

test("AC-27 addSuiteCases POSTs {project_id, case_ids} to /suites/{id}/cases and maps rejections", async () => {
  const api = await suitesApi();
  assert.equal(typeof api.addSuiteCases, "function", "api/suites.ts must export addSuiteCases");
  const call = api.addSuiteCases as unknown as (
    suiteId: string,
    projectId: string,
    caseIds: string[],
    cfg?: typeof CFG,
  ) => Promise<unknown>;

  const okStub = installFetch(() => ({
    status: 201,
    body: { suite_id: "S-1", items: [{ suite_id: "S-1", case_id: "C-9", order_no: 2 }] },
  }));
  try {
    const result = await call("S-1", "P/1", ["C-9"], CFG);
    assert.equal(okStub.calls.length, 1);
    assert.equal(okStub.calls[0]?.url, "http://127.0.0.1:8765/suites/S-1/cases");
    assert.equal(okStub.calls[0]?.init?.method, "POST");
    const headers = (okStub.calls[0]?.init?.headers ?? {}) as Record<string, string>;
    assert.equal(headers.Authorization, "Bearer loopback-token");
    assert.equal(headers["Content-Type"], "application/json");
    assert.equal(okStub.calls[0]?.init?.redirect, "error");
    assert.deepEqual(JSON.parse(String(okStub.calls[0]?.init?.body)), {
      project_id: "P/1",
      case_ids: ["C-9"],
    });
    assert.deepEqual(result, { suite_id: "S-1", items: [{ suite_id: "S-1", case_id: "C-9", order_no: 2 }] });
  } finally {
    okStub.restore();
  }

  for (const status of [404, 409, 422, 500]) {
    const stub = installFetch(() => ({
      status,
      body: { detail: { code: status === 409 ? "case_already_in_suite" : "not_found", case_id: "C-9" } },
    }));
    try {
      await assert.rejects(
        () => call("S-1", "P/1", ["C-9"], CFG),
        (error: unknown) => {
          const typed = error as { status?: number; message?: string; detail?: unknown };
          assert.equal(typed.status, status, `HTTP ${status} surfaces as a typed rejection`);
          if (status === 409) {
            assert.match(JSON.stringify(typed.detail ?? ""), /case_already_in_suite/, "409 keeps the server detail");
          }
          return true;
        },
      );
    } finally {
      stub.restore();
    }
  }
});

test("AC-27 drag-and-drop and the keyboard \"Thêm vào bộ test\" control call the add path", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const testTree = readSource("components/workbench/TestTree.tsx");
  const joined = `${suiteTree}\n${testTree}`;

  for (const token of ["draggable", "onDragStart", "onDragOver", "onDrop", "dataTransfer"]) {
    assert.ok(joined.includes(token), `drag-and-drop wiring uses ${token}`);
  }
  assert.match(joined, /setData\([^)]*case_id|setData\([^)]*caseId/, "drag payload carries the case id");
  assert.match(joined, /Thêm vào bộ test/, "the keyboard alternative is labelled 'Thêm vào bộ test'");
  assert.match(joined, /aria-label="Chọn bộ test"|aria-label=\{[^}]*Chọn[^}]*\}/, "the suite picker has a Vietnamese label");
  const addIndex = joined.indexOf("Thêm vào bộ test");
  const near = joined.slice(Math.max(0, addIndex - 500), addIndex + 200);
  assert.match(near, /<(?:Button|button)\b/, "the add control is a keyboard-reachable button");
  assert.match(joined, /onAddCaseToSuite\(|addSuiteCases\(/, "the control calls the add path");
});

test("AC-27 a rejected add never inserts locally and offers an error with retry; success reloads suites from the server", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const app = readSource("App.tsx");

  // Failure UX: alert note + Thử lại wired to retry the same call.
  assert.match(suiteTree, /role="alert"/, "an add failure renders an alert");
  const retryIndex = suiteTree.indexOf("Thử lại");
  assert.ok(retryIndex >= 0, "an add failure offers 'Thử lại'");
  const retryNear = suiteTree.slice(Math.max(0, retryIndex - 400), retryIndex + 400);
  assert.match(retryNear, /onClick=\{/, "Thử lại is wired to retry the failed call");
  assert.match(
    retryNear,
    /(?:retry|Retry|onAddCaseToSuite|onRunSuite|failed|pending|last|repeat)/,
    "Thử lại re-invokes the failed call",
  );
  assert.doesNotMatch(suiteTree, /setInterval\(/, "no interval auto-retries the add/run call");

  // App: the add handler awaits the POST then bumps the reload key (BR-16/BR-17).
  assert.match(app, /addSuiteCases\(/, "App calls addSuiteCases");
  assert.match(collapse(app), /await\s+addSuiteCases\([\s\S]{0,700}?setSuitesReloadKey\(/, "after the 2xx the suite list is reloaded from the server (no local insert)");
  assert.doesNotMatch(
    app,
    /setSuites\(\s*\(?[^)]*\)?\s*=>\s*\[\.\.\.[^\]]*case_id/,
    "BR-17: the suite list is never mutated locally before the API confirms",
  );
  assert.match(`${app}\n${suiteTree}`, /catch\s*(?:\([^)]*\))?\s*\{[\s\S]{0,600}?set[A-Z]\w*\(/, "a rejected add sets an error state");
});

test("AC-28 runSuite POSTs /suites/{id}/run and returns campaign_id and run_ids", async () => {
  const api = await suitesApi();
  assert.equal(typeof api.runSuite, "function", "api/suites.ts must export runSuite");
  const call = api.runSuite as unknown as (suiteId: string, cfg?: typeof CFG) => Promise<unknown>;

  const body = {
    campaign_id: "CMP-1",
    project_id: "P/1",
    status: "PENDING",
    run_ids: ["RUN-1", "RUN-2"],
    case_count: 2,
  };
  const stub = installFetch(() => ({ status: 201, body }));
  try {
    const result = await call("S-1", CFG);
    assert.equal(stub.calls.length, 1, "one POST");
    assert.equal(stub.calls[0]?.url, "http://127.0.0.1:8765/suites/S-1/run");
    assert.equal(stub.calls[0]?.init?.method, "POST");
    const headers = (stub.calls[0]?.init?.headers ?? {}) as Record<string, string>;
    assert.equal(headers.Authorization, "Bearer loopback-token");
    assert.equal(stub.calls[0]?.init?.redirect, "error");
    assert.deepEqual(result, body, "campaign_id and run_ids are returned unchanged");
  } finally {
    stub.restore();
  }

  const conflict = installFetch(() => ({ status: 409, body: { detail: { code: "empty_suite" } } }));
  try {
    await assert.rejects(
      () => call("S-1", CFG),
      (error: unknown) => {
        const typed = error as { status?: number; detail?: unknown };
        assert.equal(typed.status, 409);
        assert.match(JSON.stringify(typed.detail ?? ""), /empty_suite/);
        return true;
      },
    );
  } finally {
    conflict.restore();
  }
});

test("AC-28 Run Suite disables on an empty or pending suite and opens run_ids[0] in Runs", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const app = readSource("App.tsx");

  assert.match(suiteTree, /Run Suite/, "the control is labelled 'Run Suite'");
  assert.match(suiteTree, /disabled=\{/, "Run Suite can be disabled");
  assert.match(
    suiteTree,
    /\.length\s*(?:===|==|<=|>|<)\s*0|!\s*[A-Za-z_.?]*cases\??\.length|case_count\s*(?:===|==)\s*0/,
    "an empty suite disables Run Suite",
  );
  assert.match(suiteTree, /rỗng|chưa có|không có|trống|case nào/i, "the disabled state explains why");

  const disabledExprs = suiteTree.match(/disabled=\{([^}]+)\}/g) ?? [];
  const pendingIdent = disabledExprs
    .map((expression) => expression.match(/\b\w*(?:running|pending|busy|starting|submitting)\w*\b/i)?.[0])
    .find(Boolean);
  assert.ok(pendingIdent, "a pending/running state gates the Run Suite disabled attribute");
  const combined = `${suiteTree}\n${app}`;
  const setterPattern = new RegExp(
    `set${pendingIdent[0]?.toUpperCase()}${pendingIdent.slice(1)}|set${pendingIdent}`,
    "i",
  );
  assert.match(combined, setterPattern, `the pending state ${pendingIdent} is toggled around the run call`);
  assert.match(suiteTree, /Đang chạy…|Đang chạy\.\.\./, "the pending control shows a running state");

  // App: one POST, then open run_ids[0]/campaign_id in the Runs area and highlight the campaign.
  assert.match(app, /runSuite\(/, "App calls the suites client's runSuite");
  assert.match(app, /run_ids\[0\]|run_ids\s*\[0\]/, "the first returned run id is selected");
  assert.match(app, /setSelectedRunId\(/, "the first returned run id is selected in Runs");
  assert.match(app, /campaign_id/, "the returned campaign_id is read");
  assert.match(app, /setSection\(\s*["']runs["']\s*\)/, "the Runs area is opened");
  assert.match(app, /selectedCampaignId/, "the selected campaign is tracked");
  assert.match(app, /campaignId=\{selectedCampaignId\}|campaignId=/, "RunsPanel receives the campaign id to highlight");
  assert.match(app, /row\.campaign_id\s*===\s*campaignId|campaign_id\s*===\s*campaignId/, "Runs rows highlight the opened campaign");
  assert.match(app, /Đã chạy|Mã chiến dịch|campaign_id/, "the returned campaign/run id is visible to the user");
  assert.doesNotMatch(app, /setInterval\([\s\S]{0,200}?runSuite\(/, "a failed run is never auto-resent");
});

test("AC-32 F-121 surfaces render loading/empty/error through StateView with no hand-written state markup", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const recommendations = readSource("components/settings/ModelRecommendations.tsx");
  const joined = `${suiteTree}\n${recommendations}`;

  assert.match(suiteTree, /import\s*\{[^}]*\bStateView\b[^}]*\}\s*from\s*"\.\.\/\.\.\/ui"/, "SuiteTree imports StateView from src/ui");
  assert.match(recommendations, /import\s*\{[^}]*\bStateView\b[^}]*\}\s*from\s*"\.\.\/\.\.\/ui"/, "ModelRecommendations imports StateView from src/ui");

  const blocks = stateViewBlocks(joined);
  for (const state of ["loading", "empty", "error"]) {
    assert.ok(
      blocks.some((block) => block.includes(`state="${state}"`)),
      `F-121 surfaces render <StateView state="${state}">`,
    );
  }
  assert.ok(
    blocks.some((block) => /state="error"/.test(block) && /Thử lại/.test(block) && /onClick=/.test(block)),
    "every error state offers a retry control",
  );

  const leftovers: string[] = [];
  for (const [name, source] of [["SuiteTree.tsx", suiteTree], ["ModelRecommendations.tsx", recommendations]] as const) {
    const stripped = stateViewBlocks(source).reduce((acc, block) => acc.replace(block, ""), source);
    for (const match of stripped.matchAll(
      /className="[^"]*(?:app-empty|settings-empty|(?:suite|recommend\w*|f121)[-_](?:empty|error|loading))[^"]*"/g,
    )) {
      leftovers.push(`${name}: ${match[0]}`);
    }
  }
  assert.deepEqual(leftovers, [], `hand-written state markup remains:\n${leftovers.join("\n")}`);
});

test("AC-32 controls come from src/ui, the token gate is clean, and new controls are keyboard reachable with Vietnamese labels", () => {
  const suiteTree = readSource("components/workbench/SuiteTree.tsx");
  const recommendations = readSource("components/settings/ModelRecommendations.tsx");
  const settingsDialog = readSource("components/settings/SettingsDialog.tsx");
  const joined = `${suiteTree}\n${recommendations}\n${settingsDialog}`;

  // Executable token gate: 0 colour literals outside tokens.css, contrast intact.
  const result = spawnSync(process.execPath, ["scripts/check-tokens.mjs"], {
    cwd: APP_ROOT,
    encoding: "utf8",
  });
  assert.equal(result.status, 0, `check-tokens must exit 0:\n${result.stdout}${result.stderr}`);
  assert.match(`${result.stdout}${result.stderr}`, /colour literals\s*:\s*0/, "0 new colour literals outside tokens");

  // Controls come from the src/ui barrel; no new design-system dependency.
  assert.match(suiteTree, /import\s*\{[^}]*\bButton\b[^}]*\}\s*from\s*"\.\.\/\.\.\/ui"/, "SuiteTree actions use the Button primitive");
  assert.match(recommendations, /import\s*\{[^}]*\bButton\b[^}]*\}\s*from\s*"\.\.\/\.\.\/ui"/, "ModelRecommendations actions use the Button primitive");
  assert.match(joined, /<Button\b/, "actions render <Button>");
  assert.doesNotMatch(joined, /from\s*["'](?:@radix-ui|@headlessui|lucide-react)["']/, "no new design-system dependency");
  const pkg = JSON.parse(readFileSync(resolve(APP_ROOT, "package.json"), "utf8")) as {
    dependencies: Record<string, string>;
    devDependencies: Record<string, string>;
  };
  assert.deepEqual(Object.keys(pkg.dependencies).sort(), ["@tauri-apps/api", "react", "react-dom"]);
  assert.deepEqual(Object.keys(pkg.devDependencies).sort(), [
    "@tauri-apps/cli",
    "@types/react",
    "@types/react-dom",
    "@vitejs/plugin-react",
    "typescript",
    "vite",
  ]);

  // Vietnamese labels the criterion names.
  for (const label of ["Bộ test", "Thêm vào bộ test", "Thử lại", "Gợi ý model", "Duyệt"]) {
    assert.ok(joined.includes(label), `Vietnamese label '${label}' is rendered`);
  }

  // Keyboard reachability of the new controls.
  const nodeFile = suiteTree;
  const nodeReachable =
    /<(?:Button|button)\b/.test(nodeFile) ||
    (/onKeyDown=/.test(nodeFile) && /Enter/.test(nodeFile)) ||
    (/role="treeitem"/.test(nodeFile) && /tabIndex=\{?0/.test(nodeFile));
  assert.ok(nodeReachable, "the 'Bộ test' node and its suite rows are reachable by keyboard");
  assert.match(suiteTree, /aria-label=/, "the new tree controls carry Vietnamese accessible names");
  assert.match(recommendations, /aria-label=/, "the Duyệt control names the role/from/to it applies");
  const approveIndex = recommendations.indexOf("Duyệt");
  const approveNear = recommendations.slice(Math.max(0, approveIndex - 500), approveIndex + 200);
  assert.match(approveNear, /<(?:Button|button)\b/, "Duyệt is a keyboard-operable button");
  assert.match(settingsDialog, /id:\s*"recommendations"[\s\S]{0,80}?label:\s*"Gợi ý model"|label:\s*"Gợi ý model"[\s\S]{0,80}?id:\s*"recommendations"/, "the Settings nav exposes the Gợi ý model tab");
});
