// F-073 StatesView / a11y / UX-metric acceptance oracle (M-020, QA wave 1) — AC-19..AC-25.
//
// Test-first: StateView is delivered as a primitive but is not yet adopted in
// App.tsx or SettingsDialog.tsx, and the empty state carries no live region, so
// the AC-19 / AC-21 / AC-22 / BR-12 checks are expected RED at this wave.
// Source-contract level for .tsx (Node type-stripping has no JSX transform);
// the runtime focus walk named by AC-23 is recorded as a gap in the wave report.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");

function walk(dir: string, acc: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, acc);
    else if (/\.(ts|tsx|css)$/.test(entry.name)) acc.push(full);
  }
  return acc;
}

const files = walk(SRC);
const rel = (file: string): string => file.slice(SRC.length + 1).replace(/\\/g, "/");
const readRel = (path: string): string => readFileSync(resolve(HERE, path), "utf8");
const stateTags = (text: string): string[] => text.match(/<StateView\b[\s\S]*?\/>/g) ?? [];

test("AC-19 App and SettingsDialog render loading/empty/error through StateView, not hand-written markup", () => {
  for (const path of ["../src/App.tsx", "../src/components/settings/SettingsDialog.tsx"]) {
    const text = readRel(path);
    assert.match(text, /import\s*\{[^}]*\bStateView\b[^}]*\}/, `${path} imports StateView`);
    assert.match(text, /<StateView\b/, `${path} renders a StateView`);
    const leftovers = [...text.matchAll(/className="[^"]*?(?:app-empty|settings-empty)[^"]*"/g)].map((m) => m[0]);
    assert.deepEqual(leftovers, [], `${path} still hand-writes a state block: ${leftovers.join(", ")}`);
  }
});

test("AC-20 loading is announced as a polite status with aria-busy and a hidden spinner", () => {
  const source = readRel("../src/ui/StateView.tsx");
  assert.match(source, /loading:\s*"status"/, "loading uses role=status");
  assert.match(source, /aria-live/, "the live region declares its politeness");
  assert.match(source, /"polite"/, "loading is announced politely");
  assert.match(source, /aria-busy/, "loading marks the region busy");
  assert.match(source, /ui-state__spinner[^>]*aria-hidden="true"|aria-hidden="true"[^>]*ui-state__spinner/);
});

test("AC-21 error is an alert with a visible reason and a recovery action at every call site", () => {
  const source = readRel("../src/ui/StateView.tsx");
  assert.match(source, /error:\s*"alert"/, "error uses role=alert");
  assert.match(source, /role="alert"|DEFAULT_ROLE|error:\s*"alert"/, "the error variant is announced as an alert");
  const missing: string[] = [];
  let errorSites = 0;
  for (const file of files.filter((f) => rel(f).endsWith(".tsx"))) {
    for (const tag of stateTags(readFileSync(file, "utf8"))) {
      if (!/state="error"/.test(tag)) continue;
      errorSites += 1;
      if (!/\baction=/.test(tag)) missing.push(rel(file));
    }
  }
  assert.ok(errorSites >= 1, "at least one pane renders the error state");
  assert.deepEqual(missing, [], `error states without a recovery control: ${missing.join(", ")}`);
  const joined = files.map((file) => readFileSync(file, "utf8")).join("\n");
  assert.match(joined, /Thử lại|thử lại/, "the recovery control retries the request");
});

test("AC-22 empty is a status with guidance or an action, and BR-12 gives it a live region", () => {
  const source = readRel("../src/ui/StateView.tsx");
  assert.match(source, /empty:\s*"status"/, "empty uses role=status");
  assert.match(
    source,
    /aria-live=\{?[^>]*empty/,
    "BR-12: the empty state is also a polite live region, not only loading",
  );
  const bare: string[] = [];
  let emptySites = 0;
  for (const file of files.filter((f) => rel(f).endsWith(".tsx"))) {
    for (const tag of stateTags(readFileSync(file, "utf8"))) {
      if (!/state="empty"/.test(tag)) continue;
      emptySites += 1;
      if (!/\baction=|\bdescription=/.test(tag)) bare.push(rel(file));
    }
  }
  assert.ok(emptySites >= 1, "at least one pane renders the empty state");
  assert.deepEqual(bare, [], `empty states with no guidance or action: ${bare.join(", ")}`);
});

test("AC-23 Esc closes and restores focus through the Dialog primitive; the ring is token-driven in both themes", () => {
  const dialog = readRel("../src/ui/Dialog.tsx");
  assert.match(dialog, /Escape/, "Esc closes the modal");
  assert.match(dialog, /previouslyFocused|returnFocus|activeElement/, "focus returns to the opener");
  assert.match(dialog, /focus/i, "the modal owns focus containment");
  const tokens = readRel("../src/styles/tokens.css");
  assert.match(tokens, /:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--theme-focus\)/);
  const app = readRel("../src/App.tsx");
  assert.match(app, /<button\b[^>]*aria-haspopup="dialog"/, "the settings trigger is a keyboard-reachable button");
});

test("AC-25 the four UX measures hold on the measured scenarios", () => {
  // (a) one action opens the configuration center from the default shell.
  const app = readRel("../src/App.tsx");
  const settingsTrigger = app.search(/<button\b[\s\S]{0,600}?setSettingsOpen\(true\)/);
  assert.ok(settingsTrigger >= 0, "the settings button opens the dialog in one action");

  // (b) hand-written state blocks count is zero in the two files F-073 names.
  const handWritten = ["../src/App.tsx", "../src/components/settings/SettingsDialog.tsx"].flatMap((path) =>
    [...readRel(path).matchAll(/className="[^"]*?(?:empty|state)__[a-z-]+"/g)].map((m) => `${path}: ${m[0]}`),
  );
  assert.deepEqual(handWritten, [], `hand-written state blocks remain:\n${handWritten.join("\n")}`);

  // (c) at 390x760 the shell collapses to one column, so no fixed track exceeds the viewport.
  const tokens = readRel("../src/styles/tokens.css");
  const narrow = tokens.slice(tokens.indexOf("@media (max-width: 760px)"));
  assert.match(narrow, /\.app-shell\s*\{[^}]*grid-template-columns:\s*minmax\(0,\s*1fr\)/, "one column at 390 wide");
  assert.doesNotMatch(narrow, /\d+px\s+\d+px\s+minmax/, "no multi-track grid survives below 760px");

  // (d) zero contrast violations: run the contract's own instrument instead of
  // asserting that a constant exists — the script is the measurement and its
  // exit code is the number.
  const contrast = spawnSync("node", [resolve(HERE, "../scripts/check-tokens.mjs")], {
    cwd: resolve(HERE, ".."),
    encoding: "utf8",
  });
  assert.equal(contrast.status, 0, `check-tokens failed:\n${contrast.stdout}\n${contrast.stderr}`);
  assert.match(contrast.stdout, /check-tokens: OK/);
  assert.match(contrast.stdout, /colour literals\s+:\s+0/);
});
