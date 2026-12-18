// Gap tests (full-system-review-20261217): executable pure-slice checks for the
// secret field helpers in SchemaField.tsx (F-072 AC-13). Node type-stripping has
// no JSX transform, so the pure slice before `export function SchemaField` is
// written to a temp .ts module (import lines removed, MASK_SUFFIX appended) and
// executed: the helpers' behaviour is graded, not a regex.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SOURCE_PATH = resolve(HERE, "../src/components/settings/SchemaField.tsx");

interface PureModule {
  SECRET_SCHEMES: readonly string[];
  maskedRef: (value: unknown) => string;
  isMasked: (value: unknown) => boolean;
  containsSecret: (value: unknown, depth?: number) => boolean;
  parseSecretDraft: (text: string) => { ref: string | null; display: string; error: string | null };
  buildSecretRef: (ref: string) => { $secret: string };
}

async function loadPure(): Promise<PureModule> {
  const source = readFileSync(SOURCE_PATH, "utf8");
  const cut = source.indexOf("export function SchemaField");
  assert.notEqual(cut, -1, "SchemaField.tsx must still export the component after the helpers");
  const slice = source
    .slice(0, cut)
    .split(/\r?\n/)
    .filter((line) => !/^import\s/.test(line.trim()))
    .join("\n");
  // MASK_SUFFIX is declared at the bottom of the file; the slice needs it at module scope.
  const match = source.match(/export const MASK_SUFFIX\s*=\s*"([^"]+)"/);
  assert.ok(match, "MASK_SUFFIX must stay a static string literal");
  const moduleSource = `${slice}\nexport const MASK_SUFFIX = ${JSON.stringify(match[1])};\n`;
  const dir = mkdtempSync(join(tmpdir(), "gap-schema-secret-"));
  const modulePath = join(dir, "schema-field.pure.ts");
  writeFileSync(modulePath, moduleSource, "utf8");
  try {
    return (await import(pathToFileURL(modulePath).href)) as PureModule;
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("parseSecretDraft accepts only allow-listed complete references and masks the display", async () => {
  const mod = await loadPure();
  assert.deepEqual(mod.parseSecretDraft("keyring://providers.openai"), {
    ref: "keyring://providers.openai",
    display: "keyring://***",
    error: null,
  });
  assert.deepEqual(mod.parseSecretDraft("  env://OPENAI_API_KEY  "), {
    ref: "env://OPENAI_API_KEY",
    display: "env://***",
    error: null,
  });
  assert.deepEqual(mod.parseSecretDraft(""), { ref: null, display: "", error: null });
});

test("parseSecretDraft never echoes a raw secret literal in the display badge", async () => {
  const mod = await loadPure();
  const raw = "sk-" + "live-" + "rawSecret1234567890";
  const literal = mod.parseSecretDraft(raw);
  assert.equal(literal.ref, null, "a raw literal is never a writable reference");
  assert.ok(literal.error, "a raw literal gets a field error");
  assert.equal(
    literal.display.includes("rawSecret"),
    false,
    "the display value must not echo the pasted secret literal",
  );
  assert.equal(literal.display, "", "an invalid literal renders no badge text");
});

test("parseSecretDraft rejects unknown schemes and missing key names without echoing input", async () => {
  const mod = await loadPure();
  const unknown = mod.parseSecretDraft("https://example.test/api?key=" + "rawSecret");
  assert.equal(unknown.ref, null);
  assert.ok(unknown.error);
  assert.equal(unknown.display.includes("rawSecret"), false);
  assert.equal(unknown.display, "");

  const missing = mod.parseSecretDraft("env://");
  assert.equal(missing.ref, null);
  assert.ok(missing.error);
});

test("maskedRef renders only the scheme or the bare mask, never a stored literal", async () => {
  const mod = await loadPure();
  assert.equal(mod.maskedRef("keyring://a"), "keyring://***");
  assert.equal(mod.maskedRef("env://X"), "env://***");
  assert.equal(mod.maskedRef({ $secret: "env://X" }), "env://***");
  assert.equal(mod.maskedRef("plain-stored-secret"), "://***");
  assert.equal(mod.maskedRef({}), "://***");
  assert.equal(mod.isMasked("env://***"), true);
  assert.equal(mod.isMasked("***"), true);
  assert.equal(mod.isMasked("env://X"), false);
  assert.equal(mod.isMasked({}), false);
});

test("containsSecret finds nested credential keys and $secret locators only", async () => {
  const mod = await loadPure();
  assert.equal(mod.containsSecret({ items: [{ password: "x" }] }), true);
  assert.equal(mod.containsSecret({ providers: [{ $secret: "env://X" }] }), true);
  assert.equal(mod.containsSecret({ nested: { apiKey: "x" } }), true);
  assert.equal(mod.containsSecret({ max_tokens: 4096 }), false);
  assert.equal(mod.containsSecret({ note: "safe" }), false);
  assert.equal(mod.containsSecret("plain-string"), false);
});

test("buildSecretRef wraps only the complete reference", async () => {
  const mod = await loadPure();
  assert.deepEqual(mod.buildSecretRef("env://OPENAI_API_KEY"), {
    $secret: "env://OPENAI_API_KEY",
  });
});
