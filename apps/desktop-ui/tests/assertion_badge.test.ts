// F-121 AC-29 acceptance oracle (M-020, QA wave 1) — assertion badge in the
// ISO 29119 case form.
//
// Landed design contract (F-121 design/00-design-plan.md, OD-3):
//   components/workspace/assertions.ts exports AssertionSummary {kind, count}
//   and parseAssertionSummaries(payload: unknown): AssertionSummary[].
// Executable half: the pure module is materialised into a temp dir (Node
// type-stripping has no extensionless ESM resolution) and called directly.
// Source-contract half: IsoCaseForm.tsx / App.tsx are .tsx and no JSX transform
// exists in this checkout, so the render contract is pinned at source level —
// the same level the frozen M-020 baseline tests use.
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

const form = entries.find((entry) => entry.path === "components/workspace/IsoCaseForm.tsx");
const app = entries.find((entry) => entry.path === "App.tsx");

test("AC-29 parseAssertionSummaries groups payload_json.assertions by kind in first-seen order", async () => {
  const mod = await loadModule("components/workspace/assertions.ts");
  const parse = mod.parseAssertionSummaries as (payload: unknown) => Array<{ kind: string; count: number }>;
  assert.equal(typeof parse, "function", "assertions.ts must export parseAssertionSummaries");

  const payloadText = JSON.stringify({
    assertions: [
      { kind: "visible", target: "#submit", expected: true },
      { kind: "text", target: "h1", expected: "Xin chào" },
      { kind: "visible", target: "#cancel", expected: true },
      { kind: "aria_role_new", target: "[role=dialog]", expected: "dialog" },
      { kind: "visible", target: "#ok", expected: true },
      { kind: 42, target: "bad-kind" },
      { target: "missing-kind" },
    ],
  });
  const summaries = parse(payloadText);
  assert.deepEqual(summaries, [
    { kind: "visible", count: 3 },
    { kind: "text", count: 1 },
    { kind: "aria_role_new", count: 1 },
  ]);
  for (const summary of summaries) {
    assert.deepEqual(Object.keys(summary).sort(), ["count", "kind"]);
  }
});

test("AC-29 parseAssertionSummaries accepts an object payload and returns [] for missing or corrupt input", async () => {
  const mod = await loadModule("components/workspace/assertions.ts");
  const parse = mod.parseAssertionSummaries as (payload: unknown) => Array<{ kind: string; count: number }>;
  assert.equal(typeof parse, "function", "assertions.ts must export parseAssertionSummaries");

  assert.deepEqual(
    parse({ assertions: [{ kind: "schema" }, { kind: "url" }, { kind: "url" }] }),
    [
      { kind: "schema", count: 1 },
      { kind: "url", count: 2 },
    ],
    "an object payload is grouped by kind",
  );
  assert.deepEqual(parse(undefined), [], "absent payload");
  assert.deepEqual(parse(null), [], "null payload");
  assert.deepEqual(parse("not json {"), [], "corrupt JSON text");
  assert.deepEqual(parse({}), [], "payload without assertions");
  assert.deepEqual(parse({ assertions: "visible" }), [], "non-array assertions");
  assert.deepEqual(parse({ assertions: [] }), [], "empty assertions");
});

test("AC-29 IsoCaseForm renders one Badge per kind with count, an open label map, and \"Chưa có assertion\" when empty", () => {
  assert.ok(form, "IsoCaseForm.tsx must exist");
  const text = form.text;
  const assertionsModule = entries.find((entry) => entry.path === "components/workspace/assertions.ts");
  const joined = `${text}\n${assertionsModule?.text ?? ""}`;

  assert.match(text, /import\s*\{[^}]*\bparseAssertionSummaries\b[^}]*\}\s*from\s*"\.\/assertions"/, "IsoCaseForm uses the pure summaries module");
  assert.match(text, /payloadJson\??\s*:\s*unknown/, "IsoCaseForm accepts a payloadJson prop");
  assert.match(text, /<Badge\b/, "each kind renders the Badge primitive");
  assert.match(text, /×/, "the badge prints the kind count (label ×count)");
  assert.match(text, /Chưa có assertion/, "an empty assertion list shows the marker");
  assert.match(text, /aria-label="Assertion của test case"/, "the badge row has a Vietnamese accessible name");
  assert.match(joined, /parseAssertionSummaries\([^)]*payloadJson|useMemo\([\s\S]{0,400}payloadJson/, "summaries derive from the payloadJson prop");

  // Labels are an open map with the raw kind as fallback — no closed kind union.
  assert.doesNotMatch(joined, /type\s+AssertionKind\s*=/, "no closed AssertionKind union gates rendering");
  assert.doesNotMatch(joined, /\[\s*["']visible["']\s*,\s*["']text["'][^\]]*\]/, "no hard-coded kind array gates rendering");
  assert.match(
    joined,
    /Record<\s*string\s*,\s*string\s*>|\[[^\]]+\]\s*\?\?\s*[\w.]+|\?\?\s*[A-Za-z_]*kind[A-Za-z_]*/,
    "the label map is open and falls back to the raw kind for new F-109 kinds",
  );
});

test("AC-29 badges follow the selected case: App passes the selected row's payload_json to IsoCaseForm", () => {
  assert.ok(app, "App.tsx must exist");
  const text = app.text;
  assert.match(text, /payload_json/, "App reads the selected row's payload_json");
  assert.match(text, /<IsoCaseForm\b[\s\S]{0,300}?payloadJson=/, "App passes payloadJson to IsoCaseForm");
  assert.match(text, /testCase=\{selectedCase\}|testCase=\{[^}]*[Cc]ase[^}]*\}/, "IsoCaseForm still follows the selected case");

  assert.ok(form, "IsoCaseForm.tsx must exist");
  assert.match(
    form.text,
    /useMemo\([\s\S]{0,600}payloadJson|parseAssertionSummaries\(\s*payloadJson\s*\)/,
    "the badge list recomputes when the selected case's payload changes",
  );
});
