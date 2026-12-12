// Unit tests for the provider catalog + draft validation (F-057/F-058).
// Run: node --test apps/desktop-ui/tests/providers.test.ts
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  draftForPreset,
  emptyDraft,
  PROVIDER_PRESETS,
  validateProvider,
} from "../src/components/settings/providers.ts";

test("every preset prefills a draft and hosted ones need a key", () => {
  for (const preset of PROVIDER_PRESETS) {
    const draft = draftForPreset(preset.id, "");
    const filled = {
      ...draft,
      apiKey: preset.requiresKey ? "env://QA_TEST_KEY" : "",
    };
    const result = validateProvider(filled);
    if (preset.id === "custom") {
      assert.equal(result.ok, false, `${preset.id} needs user input`);
    } else {
      assert.equal(result.ok, true, `${preset.id}: ${JSON.stringify(result.errors)}`);
    }
  }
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

test("a hosted provider needs a credential REFERENCE, never a literal key", () => {
  const missing = { ...draftForPreset("openai", ""), apiKey: "" };
  assert.match(validateProvider(missing).errors.apiKey, /tham chiếu/);
  // A pasted key is refused before it can reach a request body (AC-13).
  const literal = { ...draftForPreset("openai", ""), apiKey: "sk-live-123" };
  assert.match(validateProvider(literal).errors.apiKey, /không dán khóa/);
  const envRef = { ...draftForPreset("openai", ""), apiKey: "env://OPENAI_API_KEY" };
  assert.equal(validateProvider(envRef).errors.apiKey, "");
  const keyring = { ...draftForPreset("openai", ""), apiKey: "keyring://qa/openai" };
  assert.equal(validateProvider(keyring).errors.apiKey, "");
  const ollama = { ...draftForPreset("ollama", ""), apiKey: "" };
  assert.equal(validateProvider(ollama).ok, true);
});
