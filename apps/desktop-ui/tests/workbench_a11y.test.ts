// F-073 accessibility oracle (M-020, implementation wave 1) — AC-20, AC-21,
// AC-23, AC-24 at the level this checkout can execute: the .tsx sources are
// type-stripped by no runner here, so each assertion pins the markup contract
// the browser exposes (role, live region, focus order) rather than a render.
//
// Owner: engineering-frontend-developer-wave-1. The QA seat's
// `workbench_states.test.ts` owns AC-19/AC-21/AC-22/AC-23/AC-25; this file adds
// the announcement and focus-cycle assertions AC-20 names.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");

const collapse = (text: string): string => text.replace(/\s+/g, " ");

test("AC-20 every async region announces itself: role, live region and busy flag", () => {
  const view = read("ui/StateView.tsx");
  assert.match(view, /role=\{role \?\? DEFAULT_ROLE\[state\]\}/, "the role is resolved per state");
  assert.match(view, /loading:\s*"status"/, "loading is a status");
  assert.match(view, /empty:\s*"status"/, "empty is a status, not silence");
  assert.match(view, /error:\s*"alert"/, "error is an alert");
  // A live region that covers loading **and** empty; the exact expression is a
  // refactor detail, so the contract is "empty is announced politely".
  assert.match(view, /aria-live=/, "a live region exists");
  assert.match(
    view,
    /empty[\s\S]{0,120}polite|polite[\s\S]{0,120}empty/,
    "BR-12: the empty state is announced politely, not silent",
  );
  assert.match(view, /aria-busy=/u, "a pending load marks the region busy");
  assert.match(
    collapse(view),
    /ui-state__spinner" aria-hidden="true"/,
    "the spinner is decorative, so it never reaches the announced text",
  );
});

test("AC-23 Esc closes the popup and focus returns to the opener", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(dialog, /event\.key === "Escape"/, "Esc is handled on the document while open");
  assert.match(dialog, /event\.preventDefault\(\)/, "the default action is suppressed");
  assert.match(dialog, /onClose\(\)/, "Esc closes the popup");
  assert.match(dialog, /previous\?\.focus\(\)/, "the opener gets focus back on unmount");
  assert.match(dialog, /const previous = document\.activeElement/, "the opener is captured first");
  assert.match(dialog, /dialogRef\.current\?\.focus\(\)/, "focus enters the dialog on mount");
});

test("AC-23 Tab is a cycle inside the popup, never an escape hatch", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(dialog, /event\.key !== "Tab"/, "Tab is handled");
  assert.match(dialog, /event\.shiftKey/, "shift+Tab wraps backwards");
  assert.match(dialog, /last\.focus\(\)/, "forward wrap targets the last control");
  assert.match(dialog, /first\.focus\(\)/, "backward wrap targets the first control");
  assert.match(dialog, /querySelectorAll<HTMLElement>/, "the focusable set is read from the DOM");
});

test("AC-23 the popup is a modal dialog with a stable accessible name", () => {
  const dialog = collapse(read("components/settings/SettingsDialog.tsx"));
  assert.match(dialog, /role="dialog"/);
  assert.match(dialog, /aria-modal="true"/);
  assert.match(dialog, /aria-labelledby="settings-title"/);
  assert.match(dialog, /<h2 id="settings-title"/, "the name resolves to a heading");
});

test("AC-22/AC-23 the settings trigger is a keyboard-reachable button that opens a dialog", () => {
  const app = collapse(read("App.tsx"));
  assert.match(app, /<button[^>]*aria-haspopup="dialog"/, "the trigger advertises the popup type");
  assert.match(app, /setSettingsOpen\(true\)/, "one activation opens the popup");
  assert.match(app, /aria-label=/, "an icon-only trigger still has a name");
});

test("AC-20 a section nav marks the active entry and every field has a label", () => {
  const dialog = collapse(read("components/settings/SettingsDialog.tsx"));
  assert.match(dialog, /<nav className="settings-nav" aria-label="Mục cấu hình"/);
  assert.match(dialog, /aria-current=\{tab === item\.id \? "page" : undefined\}/);

  const field = collapse(read("components/settings/SchemaField.tsx"));
  assert.match(field, /<Field label=\{item\.key\} htmlFor=\{fieldId\}/, "the label is bound to the control");
  for (const control of ["TextInput", "Select", "Switch"]) {
    assert.match(field, new RegExp(`<${control}[\\s\\S]{0,120}id=\\{fieldId\\}`), `${control} carries the label target`);
  }
});
