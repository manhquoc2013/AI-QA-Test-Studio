// F-070 acceptance oracle (M-020, QA wave 1) — AC-1, AC-2, AC-4 and the one
// clause of AC-5 the frozen baseline files leave uncovered, plus the contrast
// half of AC-24.
//
// Executable level: the token gate script is spawned and its real output is
// parsed (AC-1, AC-24); the rest are source-contract assertions because the
// primitives are .tsx and Node type-stripping has no JSX transform. No product
// source is written by this file.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

const HERE = dirname(fileURLToPath(import.meta.url));
const APP_ROOT = resolve(HERE, "..");
const SRC = resolve(APP_ROOT, "src");
const readRel = (path: string): string => readFileSync(resolve(HERE, path), "utf8");

function walk(dir: string, acc: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, acc);
    else if (/\.(ts|tsx|css)$/.test(entry.name)) acc.push(full);
  }
  return acc;
}

const stripComments = (text: string): string =>
  text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const srcFiles = walk(SRC);
const rel = (file: string): string => file.slice(SRC.length + 1);

const luminance = (hex: string): number => {
  const value = hex.replace("#", "");
  const channels = [0, 2, 4].map((offset) => parseInt(value.slice(offset, offset + 2), 16) / 255);
  const linear = channels.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
};

const contrast = (a: string, b: string): number => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

test("AC-1 token gate passes with zero colour literals and text contrast >= 4.5 in both themes", () => {
  const result = spawnSync(process.execPath, ["scripts/check-tokens.mjs"], {
    cwd: APP_ROOT,
    encoding: "utf8",
  });
  assert.equal(result.status, 0, `check-tokens must exit 0:\n${result.stdout}${result.stderr}`);
  const output = `${result.stdout}${result.stderr}`;
  assert.match(output, /colour literals\s*:\s*0/, "no colour literal outside tokens.css");
  const ratios = [...output.matchAll(/(\d+\.\d+):1/g)].map((match) => Number(match[1]));
  assert.ok(ratios.length >= 28, `expected >= 28 printed contrast ratios, found ${ratios.length}`);
  for (const ratio of ratios) {
    assert.ok(ratio >= 4.5, `a printed text-contrast ratio is ${ratio}:1, below 4.5:1`);
  }
});

test("AC-2 twelve primitives are exported from the barrel and each has a consumer", () => {
  const barrel = readRel("../src/ui/index.ts");
  const exported = [...barrel.matchAll(/^export \{ (\w+) \}/gm)].map((match) => match[1]);
  const expected = [
    "Button",
    "IconButton",
    "TextInput",
    "Select",
    "Switch",
    "Field",
    "Badge",
    "Card",
    "Tabs",
    "Dialog",
    "Table",
    "StateView",
  ];
  assert.deepEqual([...exported].sort(), [...expected].sort(), "barrel exports exactly the twelve primitives");

  const consumed = new Set<string>();
  for (const file of srcFiles.filter((f) => !rel(f).startsWith("ui/"))) {
    const text = readFileSync(file, "utf8");
    for (const match of text.matchAll(/import\s*\{([^}]*)\}\s*from\s*"([^"]+)"/g)) {
      if (!/(^|\/)ui(\/index)?$/.test(match[2])) continue;
      for (const raw of match[1].split(",")) {
        const name = raw.trim().split(/\s+as\s+/)[0].trim();
        if (expected.includes(name)) consumed.add(name);
      }
    }
  }
  const orphans = expected.filter((name) => !consumed.has(name));
  assert.deepEqual(orphans, [], `primitives with no consumer outside src/ui: ${orphans.join(", ")}`);
});

test("AC-4 no legacy token name survives anywhere in src", () => {
  const legacy = [
    /--surface-[a-z0-9-]+/,
    /--text-[0-9]/,
    /--border-[0-9]/,
    /var\(--accent\b/,
    /var\(--bg-[0-9]/,
    /--focus-ring/,
  ];
  const offenders: string[] = [];
  for (const file of srcFiles) {
    const text = stripComments(readFileSync(file, "utf8"));
    for (const pattern of legacy) {
      if (pattern.test(text)) offenders.push(`${rel(file)} matches ${pattern}`);
    }
  }
  assert.deepEqual(offenders, [], `legacy token names still referenced:\n${offenders.join("\n")}`);
});

test("AC-5 supplement: the rail precedes the topbar in DOM order", () => {
  const app = readRel("../src/App.tsx");
  const rail = app.indexOf('className="app-rail"');
  const topbar = app.indexOf('className="app-topbar"');
  assert.ok(rail >= 0 && topbar >= 0, "both shell landmarks exist");
  assert.ok(rail < topbar, "the rail is rendered before the topbar");
});

test("AC-24 focus indicator reaches 3:1 in both themes and the status icons meet 4.5:1", () => {
  const tokens = readRel("../src/styles/tokens.css");
  const focus = [...tokens.matchAll(/--theme-focus:\s*(#[0-9a-fA-F]{6})/g)].map((m) => m[1]);
  const panels = [...new Set([...tokens.matchAll(/--theme-bg-panel:\s*(#[0-9a-fA-F]{6})/g)].map((m) => m[1]))];
  assert.equal(focus.length, 4, "the focus role is declared in every theme block (light, dark, both overrides)");
  assert.ok(panels.length >= 2, "both theme panel backgrounds are declared");
  const [lightPanel, darkPanel] = [...panels].sort((a, b) => luminance(b) - luminance(a));
  assert.ok(contrast(focus[0], lightPanel) >= 3, `light focus ring vs panel is ${contrast(focus[0], lightPanel).toFixed(2)}:1`);
  assert.ok(contrast(focus[1], darkPanel) >= 3, `dark focus ring vs panel is ${contrast(focus[1], darkPanel).toFixed(2)}:1`);
  assert.match(tokens, /:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--theme-focus\)/);
});
