// Unit tests for the provider catalog + draft validation (F-057/F-058).
// Run: node --test apps/desktop-ui/tests/providers.test.ts
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import {
  draftForPreset,
  emptyDraft,
  maskKeyPreview,
  recordModels,
  presetFor,
  PROVIDER_PRESETS,
  splitModels,
  validateProvider,
  withBaseUrl,
  withDefaultModel,
  withExtraModels,
} from "../src/components/settings/providers.ts";

test("every preset prefills a draft and hosted ones need a key", () => {
  for (const preset of PROVIDER_PRESETS) {
    const draft = draftForPreset(preset.id, "");
    const filled = {
      ...draft,
      apiKey: preset.requiresKey ? "sk-test-key-123" : "",
    };
    const result = validateProvider(filled);
    if (preset.id === "custom") {
      assert.equal(result.ok, false, `${preset.id} needs user input`);
    } else {
      assert.equal(result.ok, true, `${preset.id}: ${JSON.stringify(result.errors)}`);
    }
  }
});

test("the key preview shows only first 3 … last 3 and never the middle", () => {
  const preview = maskKeyPreview("sk-live-example");
  assert.equal(preview, "sk-…ple");
  assert.ok(!preview.includes("live"), "the middle is never part of the preview");
  assert.equal(maskKeyPreview("qa-1234"), "•••");
  assert.equal(maskKeyPreview(""), "");
});

test("custom endpoint requires a model and a valid https URL", () => {
  const draft = {
    ...emptyDraft(),
    presetId: "custom" as const,
    name: "My gateway",
    baseUrl: "https://gw.example.com/v1",
    model: "my-model",
  };
  assert.equal(validateProvider(draft).ok, true);
  assert.equal(
    validateProvider({ ...draft, baseUrl: "http://gw.example.com/v1" }).ok,
    false,
  );
  assert.equal(validateProvider({ ...draft, model: "  " }).ok, false);
});

test("localhost http is allowed for a local runtime, remote http is not", () => {
  const local = {
    ...emptyDraft(),
    presetId: "custom" as const,
    name: "Local",
    baseUrl: "http://127.0.0.1:8000/v1",
    model: "m",
  };
  assert.equal(validateProvider(local).ok, true);
  assert.equal(
    validateProvider({ ...local, baseUrl: "http://10.0.0.5/v1" }).ok,
    false,
  );
});

test("credentials or query strings in the URL are refused", () => {
  const draft = {
    ...emptyDraft(),
    presetId: "custom" as const,
    name: "Gateway",
    baseUrl: "https://user:secret@gw.example.com/v1",
    model: "m",
  };
  assert.match(validateProvider(draft).errors.baseUrl, /tài khoản/);
  const withQuery = { ...draft, baseUrl: "https://gw.example.com/v1?key=1" };
  assert.match(validateProvider(withQuery).errors.baseUrl, /query/);
});

test("a hosted provider takes only a pasted key: env:// and keyring:// are refused", () => {
  const missing = { ...draftForPreset("openai", ""), apiKey: "" };
  assert.match(validateProvider(missing).errors.apiKey, /khoá API/i);

  // A pasted literal is accepted *by this form* because the save handler sends
  // it to PUT /models/providers/{id}/secret first: the keyring holds the value
  // and the record keeps the reference that comes back. AC-13 still holds —
  // no literal ever reaches `models.providers`.
  const literal = { ...draftForPreset("openai", ""), apiKey: "sk-live-123" };
  assert.equal(validateProvider(literal).errors.apiKey, "");

  const envRef = { ...draftForPreset("openai", ""), apiKey: "env://OPENAI_API_KEY" };
  assert.equal(validateProvider(envRef).ok, false);
  assert.match(validateProvider(envRef).errors.apiKey, /không dùng tham chiếu/);

  const keyring = { ...draftForPreset("openai", ""), apiKey: "keyring://qa/openai" };
  assert.equal(validateProvider(keyring).ok, false);
  assert.match(validateProvider(keyring).errors.apiKey, /không dùng tham chiếu/);

  // A foreign scheme is neither a key nor something this service resolves.
  const web = {
    ...draftForPreset("openai", ""),
    apiKey: "https://gw.example.com/key",
  };
  assert.match(validateProvider(web).errors.apiKey, /nhập thẳng|không dùng tham chiếu/i);

  const short = { ...draftForPreset("openai", ""), apiKey: "sk-1" };
  assert.match(validateProvider(short).errors.apiKey, /quá ngắn/);

  const ollama = { ...draftForPreset("ollama", ""), apiKey: "" };
  assert.equal(validateProvider(ollama).ok, true);
});

test("Kilo is offered with its gateway URL and documented default model", () => {
  const draft = draftForPreset("kilo", "");

  assert.equal(draft.baseUrl, "https://ai-gateway.kilo.ai/api/v1");
  // The default is the gateway's free router; the paid ids stay selectable.
  assert.equal(draft.model, "kilo-auto/free");
  assert.equal(presetFor("kilo").models.includes("anthropic/claude-sonnet-4.5"), true);
  assert.match(presetFor("kilo").note ?? "", /miễn phí/);
  // A record saved by the service with kind "kilo" must not throw when the
  // saved list is rendered — the preset has to exist on this side too.
  assert.equal(presetFor("kilo").label, "Kilo AI Gateway");
  assert.equal(
    validateProvider({ ...draft, apiKey: "sk-kilo-123456" }).ok,
    true,
  );
});

test("FreeLLMAPI is offered as a local router preset with model auto", () => {
  const draft = draftForPreset("freellmapi", "");

  assert.equal(draft.baseUrl, "http://127.0.0.1:3001/v1");
  assert.equal(draft.model, "auto");
  assert.equal(presetFor("freellmapi").requiresKey, true);
  assert.match(presetFor("freellmapi").note ?? "", /429/);
  assert.equal(
    validateProvider({ ...draft, apiKey: "freellmapi-123456" }).ok,
    true,
  );
  // The FreeLLMAPI key is pasted directly; an env:// reference is refused.
  assert.equal(
    validateProvider({ ...draft, apiKey: "env://QA_FREELLMAPI_API_KEY" }).ok,
    false,
  );
});

test("the provider form never reveals a key and has no reveal control", () => {
  const dialog = readFileSync(
    resolve(
      dirname(fileURLToPath(import.meta.url)),
      "../src/components/settings/SettingsDialog.tsx",
    ),
    "utf8",
  );

  assert.doesNotMatch(dialog, /revealKey/);
  assert.doesNotMatch(dialog, /Hiện khoá API|Ẩn khoá API|Xem khoá/);
  assert.match(dialog, /type="password"/);
  // No env:// instruction or pass-through in the provider key field.
  assert.doesNotMatch(dialog, /env:\/\/TEN_BIEN/);
  assert.doesNotMatch(dialog, /\^\[a-z\]\+:\\\/\\\//);
});

test("switching preset replaces a name that was only another preset's label", () => {
  // OpenAI -> Kilo must not save the Kilo endpoint as "OpenAI".
  assert.equal(draftForPreset("kilo", "OpenAI").name, "Kilo AI Gateway");
  // A name the person typed survives the switch.
  assert.equal(draftForPreset("kilo", "Gateway nội bộ").name, "Gateway nội bộ");
});

test("one provider carries several models, the default always first", () => {
  const base = draftForPreset("kilo", "");
  assert.deepEqual(base.models, ["kilo-auto/free"]);

  const withExtras = withExtraModels(
    base,
    "anthropic/claude-sonnet-4.5, meta/muse-ember-1.1:free , kilo-auto/free",
  );
  assert.deepEqual(withExtras.models, [
    "kilo-auto/free",
    "anthropic/claude-sonnet-4.5",
    "meta/muse-ember-1.1:free",
  ]);
  assert.equal(validateProvider({ ...withExtras, apiKey: "sk-kilo-123456" }).ok, true);

  // Changing the default moves it to the front instead of adding a second copy.
  const moved = withDefaultModel(withExtras, "anthropic/claude-sonnet-4.5");
  assert.deepEqual(moved.models, [
    "anthropic/claude-sonnet-4.5",
    "kilo-auto/free",
    "meta/muse-ember-1.1:free",
  ]);
  assert.equal(recordModels(moved)[0], "anthropic/claude-sonnet-4.5");
});

test("model names are split on commas, semicolons and newlines", () => {
  assert.deepEqual(splitModels("a, b;c\nd ,  a "), ["a", "b", "c", "d"]);
  assert.deepEqual(splitModels("   "), []);
});

test("the model list is bounded like the service bounds it", () => {
  const draft = withExtraModels(
    draftForPreset("kilo", ""),
    Array.from({ length: 25 }, (_, index) => `m-${index}`).join(", "),
  );

  assert.match(validateProvider({ ...draft, apiKey: "sk-kilo-123456" }).errors.model, /Tối đa/);
});

test("a pasted base URL decides the preset, so the catalogue matches the endpoint", () => {
  const openai = draftForPreset("openai", "");

  const pasted = withBaseUrl(openai, "https://ai-gateway.kilo.ai/api/v1");

  assert.equal(pasted.presetId, "kilo", "the preset follows the endpoint");
  // A different provider means a different catalogue: the old provider's chosen
  // models must not travel under the new host.
  assert.deepEqual(pasted.models, ["kilo-auto/free"]);
  assert.equal(pasted.model, "kilo-auto/free");
  // A trailing slash is the same endpoint.
  assert.equal(withBaseUrl(openai, "https://ai-gateway.kilo.ai/api/v1/").presetId, "kilo");
  // An unknown host stays whatever preset it was; the record is still valid.
  assert.equal(withBaseUrl(openai, "https://gw.internal/v1").presetId, "openai");
});

test("an edit may leave the key empty: the stored credential is kept", () => {
  const empty = { ...draftForPreset("kilo", ""), apiKey: "" };

  // A new provider needs a key…
  assert.match(validateProvider(empty).errors.apiKey, /khoá API/i);
  assert.equal(validateProvider(empty).ok, false);

  // …but an edit of a saved record does not: the service reuses the stored ref.
  assert.equal(validateProvider(empty, { keyStored: true }).ok, true);
});
