// Desktop UI settings review fixes (TRI-1797320300290-9b48) — source-contract
// plus pure-model checks. Run:
//   node --test tests/review_settings_fixes.test.ts
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import {
  draftForPreset,
  emptyDraft,
  isValidProviderId,
  MAX_PROVIDER_ID,
  plainSecretRef,
  PROVIDER_ID_PATTERN,
  providerId,
  validateProvider,
  withBaseUrl,
} from "../src/components/settings/providers.ts";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");
const between = (text: string, start: string, end: string): string => {
  const from = text.indexOf(start);
  assert.notEqual(from, -1, `missing start marker: ${start}`);
  const to = text.indexOf(end, from);
  assert.notEqual(to, -1, `missing end marker: ${end}`);
  return text.slice(from, to);
};

test("H-02 a masked secret_ref is never sent back; only a new stored ref travels", () => {
  assert.equal(
    plainSecretRef({ $secret: "keyring://***", is_set: true }),
    "",
    "the masked GET object means unchanged, not a literal ref",
  );
  assert.equal(
    plainSecretRef("keyring://ai-qa-test-studio/p-openai"),
    "keyring://ai-qa-test-studio/p-openai",
  );

  const models = read("api/models.ts");
  assert.match(models, /interface MaskedSecretRef/, "the masked wire shape is typed");
  assert.match(models, /secret_ref:\s*ProviderSecretRef/, "the record admits the masked object");

  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(
    dialog,
    /secretRef:\s*plainSecretRef\(item\.secret_ref\)/,
    "the list keeps only a plain string ref",
  );
  const save = between(dialog, "const saveProvider = async", "// A removal is a store write");
  assert.match(save, /secret_ref:\s*""/, "an unchanged key sends empty secret_ref");
  assert.doesNotMatch(
    save,
    /prior\?\.secret_ref/,
    "the masked object from the prior record is never echoed into the PUT body",
  );
  assert.doesNotMatch(save, /savedPrior\?\.secretRef/);
  assert.match(
    save,
    /\{ \.\.\.record, secret_ref: storedRef \}/,
    "only the ref the keyring just returned is sent on a new record",
  );
});

test("H-05 the skills tab mounts the install/upgrade/pin surface as well as catalog + schema", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(
    dialog,
    /import \{ SkillsPanel as SkillsInstallPanel \} from "\.\.\/skills\/SkillsPanel"/,
    "the real SkillsSection surface is imported from components/skills/SkillsPanel",
  );
  const tabBody = between(dialog, '{tab === "skills" &&', '{tab === "advanced"');
  assert.match(tabBody, /<SkillsInstallPanel \/>/, "install/upgrade/pin surface is mounted");
  assert.match(tabBody, /<SkillsPanel \/>/, "the skills catalog stays mounted");
  assert.match(
    tabBody,
    /<ConfigurationCenter section="skills" \/>/,
    "the schema-driven skills section stays mounted",
  );
  const install = read("components/skills/SkillsPanel.tsx");
  assert.match(install, /<SkillsSection \{\.\.\.props\} \/>/, "the export wraps SkillsSection");
});

test("focus effect no longer depends on the inline onClose prop", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(dialog, /const onCloseRef = useRef\(onClose\)/, "onClose is kept in a ref");
  assert.match(dialog, /onCloseRef\.current = onClose/, "the ref follows the latest callback");
  const focusEffect = between(
    dialog,
    "const previous = document.activeElement",
    "}, []);",
  );
  assert.match(focusEffect, /onCloseRef\.current\(\)/, "Escape closes through the ref");
  assert.doesNotMatch(focusEffect, /\bonClose\(\)/, "the effect never captures the changing prop");
  assert.doesNotMatch(dialog, /\[onClose\]/, "the effect does not re-run on parent renders");
});

test("provider ids are capped to the service's 40-char slug and validated in providers.ts", () => {
  assert.equal(MAX_PROVIDER_ID, 40);
  const longId = providerId(`Provider ${"a".repeat(100)}`);
  assert.ok(longId.startsWith("p-"));
  assert.ok(longId.length <= MAX_PROVIDER_ID, `id ${longId.length} chars fits <= 40`);
  assert.match(longId, PROVIDER_ID_PATTERN);
  assert.equal(isValidProviderId(longId), true);
  assert.equal(isValidProviderId(`p-${"a".repeat(39)}`), false, "41 chars is refused");
  assert.equal(isValidProviderId("P-upper"), false, "uppercase is refused");

  const vietnamese = providerId("Nhà cung cấp địa phương");
  assert.equal(isValidProviderId(vietnamese), true, "diacritics are slugged");
  assert.doesNotMatch(vietnamese, /[^a-z0-9-]/);

  const draft = {
    ...draftForPreset("custom", ""),
    name: "x".repeat(90),
    baseUrl: "https://gw.example.com/v1",
    model: "m",
  };
  assert.equal(validateProvider(draft).ok, true, "a long display name is capped, not rejected");

  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.doesNotMatch(dialog, /slice\(0,\s*64\)/, "the old 64-char slug slice is gone");
  assert.match(dialog, /providerId,/, "SettingsDialog imports providerId from providers.ts");
});

test("provider headers travel in form state and in the saved record", () => {
  assert.deepEqual(draftForPreset("custom", "").headers, {});
  const withHeaders = {
    ...emptyDraft(),
    headers: { "x-tenant": "acme" },
  };
  assert.deepEqual(
    withBaseUrl(withHeaders, "https://gw.example.com/v1").headers,
    { "x-tenant": "acme" },
    "draft transforms preserve headers",
  );

  const models = read("api/models.ts");
  assert.match(models, /headers\?: ProviderHeaders;/, "the API record type carries headers");

  const dialog = read("components/settings/SettingsDialog.tsx");
  const listMapping = between(dialog, "secretRef: plainSecretRef(item.secret_ref)", "timeout: item.timeout");
  assert.match(listMapping, /headers:/, "GET headers are copied into the saved row");
  const startEdit = between(dialog, "const startEdit = (item: SavedProvider)", "const cancelEdit");
  assert.match(startEdit, /headers:\s*item\.headers \?/, "edit form state includes headers");
  const save = between(dialog, "const saveProvider = async", "// A removal is a store write");
  assert.match(save, /\bheaders,/, "the PUT record sends headers so the server keeps them");
});

test("H-09 provider key ordering protects the old key and rolls back a new one", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  const save = between(dialog, "const saveProvider = async", "// A removal is a store write");

  const existing = between(save, "if (exists && entered)", "} else if (!exists && entered)");
  const existingProviderAt = existing.indexOf("await persistProvider(record, current.revision)");
  const existingSecretAt = existing.indexOf(
    "await storeProviderApiKey(recordId, entered, updated.revision)",
  );
  assert.ok(existingProviderAt >= 0, "existing provider is written first");
  assert.ok(existingSecretAt > existingProviderAt, "the secret rotates only after the provider lands");
  assert.match(existing, /updated\.revision/, "the secret PUT carries the provider's if_revision");

  const fresh = between(save, "} else if (!exists && entered)", "} else {");
  const freshSecretAt = fresh.indexOf("await storeProviderApiKey(recordId, entered)");
  const freshProviderAt = fresh.indexOf("await persistProvider(");
  assert.ok(freshSecretAt >= 0, "a new provider stores its secret first");
  assert.ok(freshProviderAt > freshSecretAt, "then writes the provider carrying that ref");
  assert.match(fresh, /deleteProviderSecret\(recordId\)/, "provider failure rolls the secret back");

  const models = read("api/models.ts");
  const putSecret = between(models, "export async function storeProviderApiKey", "export async function deleteProviderSecret");
  assert.match(putSecret, /payload\.if_revision = ifRevision/, "PUT secret supports optional if_revision");
  assert.match(putSecret, /"method": "PUT"|method: "PUT"/);
  const deleteSecret = models.slice(models.indexOf("export async function deleteProviderSecret"));
  assert.match(deleteSecret, /method: "DELETE"/, "DELETE /secret exists for rollback");
  assert.match(deleteSecret, /\/models\/providers\/\$\{encodeURIComponent\(id\)\}\/secret/);
});

test("ConfigurationCenter reconciles each saved key and never retries an already-saved key", () => {
  const center = read("components/settings/ConfigurationCenter.tsx");
  assert.match(center, /const draftsRef = useRef\(drafts\)/, "latest drafts are readable after an await");
  const save = between(center, "const save = useCallback", 'if (state === "loading")');
  assert.match(save, /const result = await putSetting\(/, "each write result is captured");
  assert.match(save, /const revision = result\.record\.revision/, "the row revision is reconciled");
  assert.match(save, /value,\s*revision,/, "the stored value is reconciled too");
  assert.match(save, /delete next\[key\]/, "a saved key's draft is dropped");
  assert.match(save, /draftsRef\.current\[key\] === value/, "only an untouched draft is cleared");
  assert.match(save, /const pending = changedKeys\.map/, "the save loop snapshots only pending keys");

  const catchSlice = save.slice(save.indexOf("} catch (error) {"));
  assert.doesNotMatch(catchSlice, /\bload\(/, "a partial failure does not reload over saved state");
  assert.match(save, /await load\(\);/, "a fully successful save refreshes from the service");
});

test("SchemaField JsonField resyncs its text when current changes externally", () => {
  const field = read("components/settings/SchemaField.tsx");
  const json = between(field, "function JsonField(", "// What a stored reference renders as");
  assert.match(json, /const echoRef = useRef/, "own edits are distinguished from external updates");
  assert.match(json, /useEffect\(\(\) => \{[\s\S]*setText\(JSON\.stringify\(current/, "text syncs from current");
  assert.match(json, /\}, \[current\]\);/, "the sync is keyed on current (Undo / conflict reload)");
  assert.match(json, /echoRef\.current = \{ value: parsed \}/, "a successful parse records the echo");
  const hookAt = json.indexOf("useEffect(");
  const secretAt = json.indexOf("if (containsSecret(current))");
  assert.ok(hookAt < secretAt, "the hook runs before the readonly secret branch");
});

test("AuditLog keeps rows on load-more failure, blocks double clicks and dedupes rows/cursors", () => {
  const audit = read("components/settings/AuditLog.tsx");
  assert.match(audit, /const inFlightRef = useRef\(false\)/, "one request at a time");
  assert.match(
    audit,
    /if \(before !== null && loadedCursorsRef\.current\.has\(before\)\) return;/,
    "an already-answered cursor is not fetched twice",
  );
  assert.match(audit, /loadedCursorsRef\.current\.add\(before\)/, "answered cursors are remembered");
  assert.match(audit, /const seen = new Set\(current\.map\(\(entry\) => entry\.id\)\)/);
  assert.match(audit, /page\.items\.filter\(\(entry\) => !seen\.has\(entry\.id\)\)/, "rows are deduped");
  assert.match(audit, /disabled=\{loadingMore\}/, "the load-more control is disabled in flight");
  assert.match(audit, /setMoreError\(message\)/, "load-more failure goes inline");
  assert.match(audit, /role="alert"/, "the inline error is announced");

  const catchSlice = between(audit, "} catch (cause) {", "} finally {");
  assert.match(catchSlice, /if \(before === null\)/, "only the initial page may replace the table");
  const moreBranch = catchSlice.slice(catchSlice.indexOf("} else {"));
  assert.doesNotMatch(moreBranch, /setState\("error"\)/, "load-more failure keeps the loaded rows");
  assert.doesNotMatch(moreBranch, /setEntries\(\[\]\)/, "loaded rows are not cleared on failure");
});
