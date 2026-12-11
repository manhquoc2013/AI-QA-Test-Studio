// F-072 Configuration Center acceptance oracle (M-020, QA wave 1) — AC-11..AC-18.
//
// Test-first: the settings UI does not call GET /settings/schema yet, so most of
// these are expected RED at this wave. They are written against the frozen wire
// contract in services/agent-orchestrator/app/api/settings_router.py and the
// registry projection (key, type, enum, default, allowed_scopes, secret,
// restart, description). Source-contract level: .tsx cannot be executed here.
import assert from "node:assert/strict";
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
    else if (/\.(ts|tsx)$/.test(entry.name)) acc.push(full);
  }
  return acc;
}

const files = walk(SRC);
const rel = (file: string): string => file.slice(SRC.length + 1).replace(/\\/g, "/");
/** Comments never satisfy a contract check: only executable text counts. */
const stripComments = (text: string): string =>
  text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");
const textOf = (file: string): string => stripComments(readFileSync(file, "utf8"));
const mentioning = (pattern: RegExp): Array<{ file: string; text: string }> =>
  files
    .map((file) => ({ file, text: textOf(file) }))
    .filter((entry) => pattern.test(entry.text));

const SETTINGS_UI_MENTION = /["'`]\/settings\/schema/;

test("AC-11 settings fields are generated from GET /settings/schema, not a hard-coded list", () => {
  const schemaConsumers = mentioning(SETTINGS_UI_MENTION);
  assert.ok(schemaConsumers.length >= 1, "the settings UI calls GET /settings/schema");
  const joined = schemaConsumers.map((entry) => entry.text).join("\n");
  assert.match(joined, /items/, "the response items array is consumed");
  assert.match(joined, /\.map\(|\.flatMap\(/, "fields are enumerated from the response, not written out");
  for (const field of ["key", "type", "default", "allowed_scopes", "secret"]) {
    assert.match(joined, new RegExp(`\\b${field}\\b`), `schema field ${field} drives rendering`);
  }

  const hardCoded: string[] = [];
  for (const entry of mentioning(/settings/i)) {
    for (const match of entry.text.matchAll(/"((?:provider|reasoning|mcp|skills)\.[a-z][\w.-]*)"/g)) {
      if (match[1] !== "ui.theme") hardCoded.push(`${rel(entry.file)}: ${match[1]}`);
    }
  }
  assert.deepEqual(hardCoded, [], `setting keys must come from the schema, found literals:\n${hardCoded.join("\n")}`);
});

test("AC-12 five sections follow ui, provider, reasoning, mcp, skills and unmapped keys fall into Nâng cao", () => {
  const sectionFiles = mentioning(/Nâng cao/);
  assert.ok(sectionFiles.length >= 1, "a fallback section labelled Nâng cao exists");
  const text = sectionFiles.map((entry) => entry.text).join("\n");
  const order = ['"ui."', '"provider."', '"reasoning."', '"mcp."', '"skills."'].map((prefix) =>
    text.indexOf(prefix),
  );
  assert.ok(order.every((index) => index >= 0), "all five prefixes are mapped to a section");
  assert.deepEqual([...order].sort((a, b) => a - b), order, "sections are declared in the specified order");
  assert.ok(text.indexOf("Nâng cao") > order[order.length - 1], "the fallback comes after the five mapped sections");
});

test("AC-13 secrets are written as $secret refs with scheme allow-list and shown masked", () => {
  const writers = mentioning(/\$secret/);
  assert.ok(writers.length >= 1, "the UI builds a $secret reference body for secret fields");
  const text = writers.map((entry) => entry.text).join("\n");
  assert.match(text, /keyring:\/\//, "keyring:// is an accepted reference scheme");
  assert.match(text, /env:\/\//, "env:// is an accepted reference scheme");
  assert.match(text, /:\/\/\*\*\*/, "a stored reference renders as <scheme>://***");
  assert.match(text, /ALLOWED|allowlist|allowedSchemes|SCHEMES/, "the scheme allow-list is explicit, so a literal is refused");
});

test("AC-14 a save carries if_revision and surfaces 409 stale revision with a reload control, 422 per field", () => {
  const settingsApi = mentioning(/["'`]\/settings\//);
  assert.ok(settingsApi.length >= 1, "a settings write path exists next to the read path");
  const text = settingsApi.map((entry) => entry.text).join("\n");
  assert.match(text, /if_revision/, "the write body carries if_revision");
  assert.match(text, /method:\s*"PUT"|"PUT"/, "the save is a PUT");
  assert.match(text, /409/, "a stale revision (409) is handled");
  assert.match(text, /stale_revision/, "the 409 body's stale_revision code drives the message");
  assert.match(text, /Tải lại|tải lại/, "the conflict state offers a reload control");
  assert.match(text, /422/, "a validation rejection (422) is handled");
  assert.match(text, /detail\.key|fieldErrors|errorsByKey|errorFor\(/, "the 422 error is attached to its own field");
});

test("AC-15 Save is gated by the dry-run endpoint", () => {
  const validators = mentioning(/\/settings\/validate/);
  assert.ok(validators.length >= 1, "the UI calls the dry-run validate endpoint");
  const text = validators.map((entry) => entry.text).join("\n");
  assert.match(text, /\bvalid\b/, "the valid flag from the response gates the action");
  assert.match(text, /disabled=\{/, "the save control is disabled while the draft is invalid");
});

test("AC-16 theme preference moves to the settings store and localStorage leaves the theme module", () => {
  const theme = readFileSync(resolve(SRC, "shell/theme.ts"), "utf8");
  assert.doesNotMatch(theme, /localStorage/, "theme.ts no longer touches localStorage");
  assert.match(theme, /export function readTheme|export const readTheme/, "readTheme stays the read seam");
  assert.match(theme, /export function writeTheme|export const writeTheme/, "writeTheme stays the write seam");
  const uiTheme = mentioning(/"ui\.theme"|'ui\.theme'/);
  assert.ok(uiTheme.length >= 1, "the theme is stored under the ui.theme key");
});

test("AC-17 the configuration center stays a modal and its sections are focusable controls", () => {
  const dialogs = mentioning(/settings/i).filter((entry) => /<Dialog|from "[^"]*ui[^"]*"/.test(entry.text));
  assert.ok(dialogs.length >= 1, "settings render inside the Dialog primitive (inherits focus trap and Esc)");
  const settings = textOf(resolve(SRC, "components/settings/SettingsDialog.tsx"));
  assert.match(settings, /<button\b/, "section controls are buttons");
  assert.match(settings, /aria-current=/, "the active section is announced");
  // Five sections, declared either as {id, label} or {prefix, label} entries.
  const idEntries = (settings.match(/\bid:\s*"[^"]+",\s*label:/g) ?? []).length;
  const prefixEntries = (settings.match(/\bprefix:\s*"[^"]+"/g) ?? []).length;
  const sections = Math.max(idEntries, prefixEntries);
  assert.ok(sections >= 5, `five section entries are declared, found ${sections}`);
  const app = readFileSync(resolve(SRC, "App.tsx"), "utf8");
  assert.equal([...app.matchAll(/<aside\b/g)].length, 2, "the popup does not become a fourth column");
});

test("AC-18 the audit tab reads the audit trail, newest first, and paginates on next_before", () => {
  const audits = mentioning(/\/settings\/audit/);
  assert.ok(audits.length >= 1, "the UI calls GET /settings/audit");
  const text = audits.map((entry) => entry.text).join("\n");
  assert.match(text, /next_before/, "pagination follows the next_before cursor");
  assert.match(text, /Tải thêm/, "a load-more control exists");
  for (const field of ["key", "actor", "scope"]) {
    assert.match(text, new RegExp(`\\b${field}\\b`), `the audit row renders ${field}`);
  }
});
