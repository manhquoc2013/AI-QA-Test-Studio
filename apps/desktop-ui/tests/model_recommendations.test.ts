// F-121 model recommendations acceptance oracle (M-020, QA wave 1) — AC-30, AC-31.
//
// Landed design contract (F-121 design/00-design-plan.md, OD-4):
//   api/models.ts: fetchModelRecommendations(), existing fetchBindings()/saveBindings()
//   components/settings/ModelRecommendations.tsx + SETTINGS_TABS id "recommendations".
// Executable half: api/models.ts is loaded into a temp dir and driven through a
// stubbed `fetch` (GET /models/recommendations, PUT /models/bindings + if_revision,
// 401/409/422 mapping). Source-contract half: .tsx cannot run here (no JSX
// transform), so the render/approve wiring is pinned at source level.
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { test } from "node:test";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");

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

const collapse = (text: string): string => text.replace(/\s+/g, " ");
const readSource = (relPath: string): string => {
  const entry = entries.find((item) => item.path === relPath);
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

/** Balanced-brace block starting at the first `{` at or after `index`. */
function braceBlock(text: string, index: number): string {
  const start = text.indexOf("{", index);
  if (start < 0) return "";
  let depth = 0;
  for (let i = start; i < text.length; i += 1) {
    if (text[i] === "{") depth += 1;
    else if (text[i] === "}") {
      depth -= 1;
      if (depth === 0) return text.slice(start, i + 1);
    }
  }
  return text.slice(start);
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

const SUGGESTION = {
  role: "analyzer",
  from_model: "gpt-4o",
  to_model: "gpt-4o-mini",
  reason: "cost",
  estimated_saving_pct: 62.5,
  quality_comparable: true,
  calls: 40,
};

test("AC-30 fetchModelRecommendations GETs /models/recommendations and surfaces 401 as an actionable error", async () => {
  const api = await loadModule("api/models.ts");
  assert.equal(typeof api.fetchModelRecommendations, "function", "api/models.ts must export fetchModelRecommendations");
  const call = api.fetchModelRecommendations as unknown as (cfg?: typeof CFG) => Promise<{
    suggestions: Array<Record<string, unknown>>;
    thresholds?: Record<string, unknown>;
  }>;

  const okStub = installFetch(() => ({
    status: 200,
    body: { suggestions: [SUGGESTION], thresholds: { min_calls: 20 } },
  }));
  try {
    const result = await call(CFG);
    assert.equal(okStub.calls.length, 1, "exactly one GET");
    assert.equal(okStub.calls[0]?.url, "http://127.0.0.1:8765/models/recommendations");
    assert.equal(okStub.calls[0]?.init?.method ?? "GET", "GET");
    const headers = (okStub.calls[0]?.init?.headers ?? {}) as Record<string, string>;
    assert.equal(headers.Authorization, "Bearer loopback-token");
    assert.equal(okStub.calls[0]?.init?.redirect, "error");
    assert.deepEqual(result.suggestions, [SUGGESTION], "the suggestion objects round-trip unchanged");
    assert.deepEqual(result.thresholds, { min_calls: 20 });
  } finally {
    okStub.restore();
  }

  const unauthorized = installFetch(() => ({ status: 401, body: { detail: "unauthorized" } }));
  try {
    await assert.rejects(
      () => call(CFG),
      (error: unknown) => {
        const typed = error as { status?: number; message?: string };
        assert.equal(typed.status, 401, "a 401 is a typed rejection, not a silent empty list");
        assert.match(typed.message ?? "", /401/, "the error message names the HTTP status");
        assert.match(typed.message ?? "", /phiên|Hãy mở lại ứng dụng/, "the message tells the operator what to do");
        return true;
      },
    );
  } finally {
    unauthorized.restore();
  }

  const offline = installFetch(() => new Error("ECONNREFUSED"));
  try {
    await assert.rejects(
      () => call(CFG),
      (error: unknown) => {
        assert.match((error as Error).message, /Không kết nối được dịch vụ nội bộ/, "an unreachable service keeps the friendly message");
        return true;
      },
    );
  } finally {
    offline.restore();
  }
});

test("AC-30 the Gợi ý model tab calls recommendations on open and renders the sentence with reason", () => {
  const dialog = readSource("components/settings/SettingsDialog.tsx");
  const panel = readSource("components/settings/ModelRecommendations.tsx");
  const models = readSource("api/models.ts");
  const joined = `${dialog}\n${panel}\n${models}`;

  assert.ok(dialog.includes("Gợi ý model"), "SettingsDialog exposes the 'Gợi ý model' tab");
  assert.match(dialog, /id:\s*"recommendations"/, "the tab id is 'recommendations'");
  assert.match(dialog, /<ModelRecommendations\b/, "the tab renders ModelRecommendations");
  assert.match(models, /\/models\/recommendations/, "api/models.ts calls GET /models/recommendations");
  assert.match(panel, /fetchModelRecommendations\(/, "the panel calls fetchModelRecommendations on open");
  assert.match(panel, /useEffect\([\s\S]{0,500}?fetchModelRecommendations\(/, "the fetch runs when the section mounts");

  const flat = collapse(panel);
  assert.match(flat, /Gợi ý:\s*chuyển/, "the sentence starts 'Gợi ý: chuyển'");
  assert.match(flat, / từ /, "the sentence names the source model");
  assert.match(flat, / sang /, "the sentence names the target model");
  assert.match(flat, /tiết kiệm\s*~/, "the sentence shows the saving");
  assert.match(flat, /%/, "the saving percentage is printed");
  assert.match(flat, /chất lượng tương đương/, "the sentence states comparable quality");
  for (const field of ["role", "from_model", "to_model", "estimated_saving_pct", "reason"]) {
    assert.match(panel, new RegExp(field), `suggestion field ${field} is consumed`);
  }
  assert.match(panel, /Chi phí|Tỷ lệ lỗi|Danh mục giá|reason/, "the suggestion reason is rendered");
});

test("AC-30 suggestions=[] renders a StateView empty state and an error/401 renders StateView error with retry", () => {
  const panel = readSource("components/settings/ModelRecommendations.tsx");
  const blocks = stateViewBlocks(panel);

  const loading = blocks.find((block) => /state="loading"/.test(block));
  assert.ok(loading, "loading renders <StateView state=\"loading\">");
  const empty = blocks.find((block) => /state="empty"/.test(block));
  assert.ok(empty, "suggestions=[] renders <StateView state=\"empty\">");
  assert.match(empty, /description=|action=|title=/, "the empty state carries guidance");
  const error = blocks.find((block) => /state="error"/.test(block) && /Thử lại/.test(block) && /onClick=/.test(block));
  assert.ok(error, "a 401/error renders <StateView state=\"error\"> with a 'Thử lại' retry control");

  assert.match(panel, /catch\s*\(|\.catch\(/, "a failed or 401 load is caught");
  assert.match(panel, /catch\s*(?:\([^)]*\))?\s*\{[\s\S]{0,500}?set[A-Z]\w*\(/, "the failure is stored for the error state");
  const retryIndex = panel.indexOf("Thử lại");
  const retryNear = panel.slice(Math.max(0, retryIndex - 300), retryIndex + 300);
  assert.match(retryNear, /onClick=\{/, "Thử lại is wired to re-send the request");
});

test("AC-31 fetchBindings and saveBindings PUT /models/bindings with if_revision and reject 409/422 as typed errors", async () => {
  const api = await loadModule("api/models.ts");
  const fetchBindings = api.fetchBindings as unknown as (cfg?: typeof CFG) => Promise<Record<string, unknown>>;
  const saveBindings = api.saveBindings as unknown as (
    bindings: Record<string, unknown>,
    ifRevision: number,
    cfg?: typeof CFG,
  ) => Promise<Record<string, unknown>>;
  assert.equal(typeof fetchBindings, "function");
  assert.equal(typeof saveBindings, "function");

  const bindings = {
    analyzer: { provider_id: "p-kilo", model: "gpt-4o", max_tokens: 2048, fallback: null },
    orchestrator: null,
  };
  const current = {
    bindings,
    roles: ["analyzer", "orchestrator"],
    revision: 7,
    etag: "e-7",
    missing_roles: ["orchestrator"],
  };
  const getStub = installFetch(() => ({ status: 200, body: current, headers: { ETag: "e-7" } }));
  try {
    const map = await fetchBindings(CFG);
    assert.equal(getStub.calls[0]?.url, "http://127.0.0.1:8765/models/bindings");
    assert.equal(getStub.calls[0]?.init?.method ?? "GET", "GET");
    assert.equal(map.revision, 7, "the current bindings revision is read for if_revision");
  } finally {
    getStub.restore();
  }

  const next = {
    ...bindings,
    analyzer: { provider_id: "p-kilo", model: "gpt-4o-mini", max_tokens: 2048, fallback: null },
  };
  const putStub = installFetch(() => ({ status: 200, body: { ...current, bindings: next, revision: 8 } }));
  try {
    const saved = await saveBindings(next, 7, CFG);
    assert.equal(putStub.calls.length, 1);
    assert.equal(putStub.calls[0]?.url, "http://127.0.0.1:8765/models/bindings");
    assert.equal(putStub.calls[0]?.init?.method, "PUT");
    const headers = (putStub.calls[0]?.init?.headers ?? {}) as Record<string, string>;
    assert.equal(headers.Authorization, "Bearer loopback-token");
    assert.equal(headers["Content-Type"], "application/json");
    assert.equal(putStub.calls[0]?.init?.redirect, "error");
    const body = JSON.parse(String(putStub.calls[0]?.init?.body)) as {
      bindings: typeof next;
      if_revision: number;
    };
    assert.equal(body.if_revision, 7, "the PUT carries if_revision");
    assert.deepEqual(body.bindings, next, "the PUT carries the whole map");
    assert.deepEqual(body.bindings.orchestrator, null, "other roles travel unchanged");
    assert.equal(saved.revision, 8);
  } finally {
    putStub.restore();
  }

  const conflict = installFetch(() => ({
    status: 409,
    body: { code: "stale_revision", current_revision: 9 },
  }));
  try {
    await assert.rejects(
      () => saveBindings(next, 7, CFG),
      (error: unknown) => {
        const typed = error as { status?: number; name?: string; currentRevision?: number };
        assert.equal(typed.status, 409);
        assert.equal(typed.currentRevision, 9, "409 stale_revision exposes the winner revision");
        return true;
      },
    );
  } finally {
    conflict.restore();
  }

  const validation = installFetch(() => ({
    status: 422,
    body: { code: "invalid_value", key: "models.bindings", field: "bindings" },
  }));
  try {
    await assert.rejects(
      () => saveBindings(next, 7, CFG),
      (error: unknown) => {
        const typed = error as { status?: number; name?: string };
        assert.equal(typed.status, 422, "a 422 rejection surfaces as a typed error");
        return true;
      },
    );
  } finally {
    validation.restore();
  }
});

test("AC-31 Duyệt fetches bindings, swaps only that role's model to to_model, and calls saveBindings with the revision", () => {
  const panel = readSource("components/settings/ModelRecommendations.tsx");
  const models = readSource("api/models.ts");
  const joined = `${panel}\n${models}`;

  assert.ok(panel.includes("Duyệt"), "each suggestion row has a Duyệt control");
  assert.match(panel, /import\s*\{[^}]*\bfetchBindings\b[^}]*\}\s*from\s*"\.\.\/\.\.\/api\/models"/, "the panel reuses fetchBindings");
  assert.match(panel, /import\s*\{[^}]*\bsaveBindings\b[^}]*\}\s*from\s*"\.\.\/\.\.\/api\/models"/, "the panel reuses saveBindings");
  assert.match(panel, /\.\.\.bindings|\.\.\.current\b|Object\.entries|Object\.fromEntries/, "the approve builds a new map from the current bindings");
  assert.match(panel, /\[[^\]]*(?:\.role|\brole\b)[^\]]*\]\s*:/, "only the suggested role's entry is replaced");
  assert.match(panel, /model:\s*to_model/, "the role's model becomes to_model");
  assert.match(panel, /provider_id:\s*current\.provider_id|\.\.\.current\b/, "the existing provider_id/max_tokens/fallback are preserved");
  assert.match(panel, /from_model/, "the current binding's model is checked against from_model before applying");
  assert.match(panel, /saveBindings\(\s*[^;]{0,200}(?:revision|Revision)/, "saveBindings receives the bindings revision (if_revision)");
  assert.match(panel, /disabled=\{[^}]*\b(?:approving|applying|pending|busy|inFlight|saving|submitting|working)/, "one approval in flight disables the Duyệt buttons");

  // BR-19: nothing is written before the click — the mount effect never saves.
  for (const match of panel.matchAll(/useEffect\s*\(/g)) {
    const effectBlock = braceBlock(panel, match.index ?? 0);
    assert.doesNotMatch(effectBlock, /saveBindings\(/, "no binding write happens on mount");
  }
});

test("AC-31 success shows Đã cập nhật and refreshes; 409/422 shows an error and never the applied note", () => {
  const panel = readSource("components/settings/ModelRecommendations.tsx");
  const flat = collapse(panel);

  assert.match(panel, /Đã cập nhật/, "success shows 'Đã cập nhật'");
  assert.match(
    flat,
    /await\s+saveBindings\([\s\S]{0,1200}?(?:set[A-Z]\w*\(|Đã cập nhật)/,
    "the success state is set only after saveBindings resolves",
  );
  assert.match(
    flat,
    /await\s+saveBindings\([\s\S]{0,1600}?(?:fetchModelRecommendations|fetchBindings|load\w*|reload\w*)\s*\(/i,
    "approval refreshes the recommendations after saving",
  );
  assert.match(panel, /SettingsConflictError|stale_revision|\b409\b/, "a 409 stale revision is handled explicitly");
  assert.match(panel, /SettingsValidationError|\b422\b/, "a 422 validation rejection is handled explicitly");

  // The applied note is never rendered from a catch branch.
  for (const match of panel.matchAll(/catch\s*(?:\([^)]*\))?\s*/g)) {
    const block = braceBlock(panel, (match.index ?? 0) + match[0].length);
    assert.ok(block.length > 0, "catch has a block");
    assert.doesNotMatch(block, /Đã cập nhật/, "409/422 never shows the applied note");
    assert.match(block, /set[A-Z]\w*\(|throw\b/, "the catch surfaces an error state");
  }

  // Review rework (AC-31): the approval note lives outside the suggestion list,
  // is keyed to the suggestion identity, survives the post-approve reload and
  // is cleared only by a manual reload/retry.
  assert.match(
    flat,
    /type ApproveNote = \{ key: string; tone: "ok" \| "error"; text: string \};/,
    "the approval note carries its suggestion key and tone",
  );
  const keyFnBlock = braceBlock(panel, panel.indexOf("function suggestionKey"));
  assert.ok(
    collapse(keyFnBlock).includes("`${suggestion.role}:${suggestion.from_model}:${suggestion.to_model}`"),
    "suggestionKey is role:from_model:to_model so a note cannot attach to a different suggestion",
  );

  const approveBlock = braceBlock(panel, panel.indexOf("const approve = async"));
  assert.ok(approveBlock.length > 0, "the approve handler exists");
  const approveSaveIndex = approveBlock.indexOf("await saveBindings(");
  const okNoteIndex = approveBlock.search(/setApproveNote\(\s*\{\s*key,\s*tone:\s*"ok"/);
  const approveReloadIndex = approveBlock.indexOf("setReloadKey(");
  assert.ok(approveSaveIndex > 0, "approve awaits saveBindings");
  assert.ok(okNoteIndex > approveSaveIndex, "the success note is set after saveBindings resolves");
  assert.ok(
    approveReloadIndex > okNoteIndex,
    "the success note is set before the post-approve reload starts",
  );
  assert.doesNotMatch(
    approveBlock.slice(okNoteIndex),
    /setApproveNote\(\s*null\s*\)/,
    "the post-approve reload keeps the success note",
  );
  assert.doesNotMatch(
    approveBlock,
    /\breload\s*\(/,
    "the post-approve reload does not go through the manual reload that clears the note",
  );

  const noteStart = panel.indexOf("{approveNote ? (");
  assert.ok(noteStart > 0, "the approval note is rendered as its own block");
  const noteBlock = braceBlock(panel, noteStart);
  assert.match(noteBlock, /key=\{approveNote\.key\}/, "the note is keyed to the suggestion identity");
  assert.match(
    noteBlock,
    /role=\{approveNote\.tone === "error" \? "alert" : "status"\}/,
    "the note is announced as status (ok) or alert (error)",
  );
  assert.match(noteBlock, /\{approveNote\.text\}/, "the note renders its text");
  const loadingIndex = panel.indexOf("{loading ? (");
  assert.ok(loadingIndex > noteStart, "the note renders above the loading/empty/error/list branch");
  assert.ok(
    noteStart + noteBlock.length <= loadingIndex,
    "the note block sits outside and before the state/list branch",
  );

  const listStart = panel.indexOf('<ul className="settings-role-list"');
  const listEnd = panel.indexOf("</ul>", listStart);
  assert.ok(listStart > noteStart + noteBlock.length, "the suggestion list starts after the note");
  assert.ok(listEnd > listStart, "the suggestion list is a closed element");
  assert.doesNotMatch(
    panel.slice(listStart, listEnd),
    /approveNote/,
    "no per-row approval note remains inside the suggestion list",
  );

  for (const match of panel.matchAll(/useEffect\s*\(/g)) {
    const effectBlock = braceBlock(panel, match.index ?? 0);
    assert.doesNotMatch(
      effectBlock,
      /setApproveNote/,
      "the fetch/reload effect never clears the approval note",
    );
  }

  const reloadBlock = braceBlock(panel, panel.indexOf("const reload = () =>"));
  assert.ok(reloadBlock.length > 0, "manual reload handler exists");
  assert.match(reloadBlock, /setApproveNote\(\s*null\s*\)/, "manual reload clears the approval note");
  assert.match(reloadBlock, /setReloadKey\(/, "manual reload re-fetches recommendations");
  const manualIndex = panel.indexOf("Tải lại");
  assert.ok(manualIndex > 0, "the manual Tải lại control exists");
  assert.match(
    panel.slice(manualIndex - 160, manualIndex + 60),
    /onClick=\{reload\}/,
    "the Tải lại button runs the clearing reload",
  );
  const retryIndex = panel.indexOf("Thử lại");
  assert.match(
    panel.slice(retryIndex - 300, retryIndex + 120),
    /onClick=\{reload\}/,
    "the error Thử lại control runs the clearing reload",
  );
});
