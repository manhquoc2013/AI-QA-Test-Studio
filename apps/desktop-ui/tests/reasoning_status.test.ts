// Source-contract oracle for M-017/F-062-AC-5 — the read-only reasoning line.
//
// Run (cwd apps/desktop-ui): node --test tests/reasoning_status.test.ts
//
// Node type-stripping cannot execute JSX and this environment has no bundler or
// browser, so the criterion is graded on the two source contracts the brief
// names: the component offers no interactive control and maps level+scope onto
// the line, and the dialog's `dd` renders it (default copy when no row wins).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const SETTINGS_DIR = resolve(here, "../src/components/settings");
const COMPONENT = resolve(SETTINGS_DIR, "ReasoningStatus.tsx");
const DIALOG = resolve(SETTINGS_DIR, "SettingsDialog.tsx");

function read(path: string): string {
  return readFileSync(path, "utf8");
}

/** JSX wraps prose across lines; compare on collapsed whitespace. */
function collapse(source: string): string {
  return source.replace(/\s+/g, " ");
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
  assert.match(source, /import \{ ReasoningStatus, type ReasoningOverride \} from "\.\/ReasoningStatus";/);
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

test("the winning override comes from the orchestrator, not from a guess", () => {
  const source = collapse(read(DIALOG));
  assert.match(source, /function useReasoningOverride\(\): ReasoningOverride \| null/);
  assert.match(source, /reasoning\.override/, "reads the key at its definition site");
  assert.match(source, /item\.is_set !== true/, "an unset row never becomes an override");
  assert.match(source, /source\.scope/, "names the layer that supplied the value");
  assert.match(source, /setOverride\(\{ level: item\.value, scope \}\)/, "passes level + scope");
});
