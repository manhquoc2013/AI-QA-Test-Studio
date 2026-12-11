// M-020 AC-13 negative half (evidence-audit M4) — the acceptance oracle proves the
// $secret path exists; this file proves a plaintext secret is never bound to a
// control and never wrapped as a "$secret". Source-contract level: SchemaField is
// .tsx and Node type-stripping has no JSX transform, so no render is attempted here.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const FIELD = readFileSync(resolve(HERE, "../../../src/components/settings/SchemaField.tsx"), "utf8");

test("AC-13 negative: a stored or typed secret literal never reaches an input or a $secret body", () => {
  assert.doesNotMatch(
    FIELD,
    /value=\{stored\?\.value\}|value=\{stored\.value\}/,
    "a stored secret value is never bound to an input's value",
  );
  assert.doesNotMatch(
    FIELD,
    /type="password"/,
    "no password input echoes a secret literal",
  );
  assert.doesNotMatch(
    FIELD,
    /buildSecretRef\(\s*(?:text|next|trimmed)\s*\)/,
    "raw field text is never wrapped as a $secret; only the parsed ref is",
  );
  assert.match(
    FIELD,
    /buildSecretRef\(draft\.ref\)/,
    "the writer receives the allow-listed ref, not the typed text",
  );
  assert.match(
    FIELD,
    /MASK_SUFFIX\s*=\s*":\/\/\*\*\*"/,
    "the display mask keeps the scheme and drops the key",
  );
  assert.match(
    FIELD,
    /SECRET_SCHEMES\s*=\s*\["keyring",\s*"env"\]/,
    "the allow-list admits only keyring and env",
  );
});
