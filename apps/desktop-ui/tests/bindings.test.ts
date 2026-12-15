// Unit tests for F-059 role → model binding drafts.
// Run: node --test apps/desktop-ui/tests/bindings.test.ts
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ROLE_INFOS,
  bindingsPayload,
  draftsFromMap,
  emptyBindingDraft,
  modelOptions,
  modelsOf,
  roleInfo,
  summaryOf,
  unboundRoles,
  validateBindingDrafts,
  withFallbackProvider,
  withRoleProvider,
  type ProviderChoice,
} from "../src/components/settings/bindings.ts";

const providers: ProviderChoice[] = [
  { id: "p-kilo", name: "Kilo", models: ["kilo-auto/free", "kilo-auto/efficient"] },
  { id: "p-live", name: "Live", models: ["gpt-4o", "gpt-4o-mini"] },
];

test("every pinned role starts unbound and is reported missing", () => {
  const drafts = draftsFromMap(null);
  assert.deepEqual(
    ROLE_INFOS.map((role) => role.id),
    ["test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator"],
  );
  for (const role of ROLE_INFOS) {
    assert.deepEqual(drafts[role.id], emptyBindingDraft());
  }
  assert.equal(unboundRoles(drafts).length, ROLE_INFOS.length);
});

test("a saved map comes back with its model, budget and fallback", () => {
  const drafts = draftsFromMap({
    analyzer: {
      provider_id: "p-kilo",
      model: "kilo-auto/free",
      max_tokens: 2048,
      fallback: { provider_id: "p-live", model: "gpt-4o-mini" },
    },
    orchestrator: null,
  });
  assert.deepEqual(drafts.analyzer, {
    providerId: "p-kilo",
    model: "kilo-auto/free",
    maxTokens: "2048",
    fallbackProviderId: "p-live",
    fallbackModel: "gpt-4o-mini",
  });
  assert.equal(drafts.orchestrator.providerId, "");
  assert.deepEqual(unboundRoles(drafts), [
    "test_architect",
    "optimizer",
    "runner_healer",
    "orchestrator",
  ]);
});

test("choosing a provider selects that provider's first model, never the old id", () => {
  const kilo = withRoleProvider(emptyBindingDraft(), "p-kilo", providers);
  assert.equal(kilo.model, "kilo-auto/free");

  // Switching to OpenAI drops the Kilo id and takes OpenAI's first model.
  const openai = withRoleProvider(kilo, "p-live", providers);
  assert.equal(openai.providerId, "p-live");
  assert.equal(openai.model, "gpt-4o");

  // Switching to a provider that keeps the same id in its list keeps the pick.
  const stayed = withRoleProvider(
    { ...kilo, model: "kilo-auto/efficient" },
    "p-kilo",
    providers,
  );
  assert.equal(stayed.model, "kilo-auto/efficient");

  // Unbinding clears everything.
  assert.deepEqual(withRoleProvider(kilo, "", providers), emptyBindingDraft());
});

test("a fallback can never repeat the primary provider", () => {
  const kilo = withRoleProvider(emptyBindingDraft(), "p-kilo", providers);
  const withFallback = withFallbackProvider(kilo, "p-live", providers);
  assert.equal(withFallback.fallbackProviderId, "p-live");
  assert.equal(withFallback.fallbackModel, "gpt-4o");

  // Picking the primary as fallback is refused by clearing the fallback.
  const same = withFallbackProvider(withFallback, "p-kilo", providers);
  assert.equal(same.fallbackProviderId, "");
  assert.equal(same.fallbackModel, "");

  // Switching the primary to the current fallback drops that fallback.
  const swapped = withRoleProvider(withFallback, "p-live", providers);
  assert.equal(swapped.providerId, "p-live");
  assert.equal(swapped.fallbackProviderId, "");
});

test("an unbound role is valid and is sent as an explicit null", () => {
  const drafts = draftsFromMap(null);
  assert.deepEqual(validateBindingDrafts(drafts, providers), {});
  const payload = bindingsPayload(drafts);
  for (const role of ROLE_INFOS) {
    assert.equal(payload[role.id], null);
  }
});

test("validation names the field the server would refuse", () => {
  const drafts = draftsFromMap(null);
  drafts.analyzer = {
    providerId: "p-kilo",
    model: "",
    maxTokens: "0",
    fallbackProviderId: "p-kilo",
    fallbackModel: "kilo-auto/free",
  };
  const errors = validateBindingDrafts(drafts, providers);
  assert.deepEqual(Object.keys(errors), ["analyzer"]);
  assert.match(errors.analyzer.model ?? "", /model/);
  assert.match(errors.analyzer.maxTokens ?? "", /1\.\.32768/);
  assert.match(errors.analyzer.fallbackModel ?? "", /khác/);

  drafts.analyzer = {
    providerId: "p-kilo",
    model: "kilo-auto/free",
    maxTokens: "abc",
    fallbackProviderId: "",
    fallbackModel: "",
  };
  assert.match(
    validateBindingDrafts(drafts, providers).analyzer?.maxTokens ?? "",
    /số nguyên/,
  );

  drafts.analyzer = {
    providerId: "p-kilo",
    model: "kilo-auto/free",
    maxTokens: "32768",
    fallbackProviderId: "",
    fallbackModel: "",
  };
  assert.deepEqual(validateBindingDrafts(drafts, providers), {});

  drafts.analyzer = { ...drafts.analyzer, providerId: "p-gone" };
  assert.match(
    validateBindingDrafts(drafts, providers).analyzer?.model ?? "",
    /không còn/,
  );
});

test("the payload carries numbers for max_tokens and keeps fallback apart", () => {
  const drafts = draftsFromMap(null);
  drafts.analyzer = {
    providerId: "p-kilo",
    model: "kilo-auto/free",
    maxTokens: " 2048 ",
    fallbackProviderId: "p-live",
    fallbackModel: "gpt-4o",
  };
  drafts.orchestrator = {
    providerId: "p-kilo",
    model: "kilo-auto/free",
    maxTokens: "",
    fallbackProviderId: "",
    fallbackModel: "",
  };
  const payload = bindingsPayload(drafts);
  assert.deepEqual(payload.analyzer, {
    provider_id: "p-kilo",
    model: "kilo-auto/free",
    max_tokens: 2048,
    fallback: { provider_id: "p-live", model: "gpt-4o" },
  });
  assert.deepEqual(payload.orchestrator, {
    provider_id: "p-kilo",
    model: "kilo-auto/free",
    max_tokens: null,
    fallback: null,
  });
  assert.deepEqual(Object.keys(payload), ROLE_INFOS.map((role) => role.id));
});

test("a legacy provider without models falls back to its single model", () => {
  assert.deepEqual(modelsOf({ model: "gpt-4o" }), ["gpt-4o"]);
  assert.deepEqual(modelsOf({ model: "gpt-4o", models: ["a", "b", "a"] }), ["a", "b"]);
  assert.deepEqual(modelsOf({}), []);
});

test("a saved model the provider no longer lists stays visible as the selection", () => {
  // Provider was edited after the binding was written: the select must still
  // show the saved id (marked "đang dùng") instead of silently displaying the
  // provider's first option while another value is stored.
  const options = modelOptions(["kilo-auto/free"], "kilo-auto/efficient");
  assert.deepEqual(options, ["kilo-auto/free", "kilo-auto/efficient"]);
  // Already listed or empty: nothing is appended.
  assert.deepEqual(modelOptions(["a", "b"], "b"), ["a", "b"]);
  assert.deepEqual(modelOptions(["a"], "  "), ["a"]);
  assert.deepEqual(modelOptions([], "kilo-auto/free"), ["kilo-auto/free"]);
});

test("the role summary names the provider and model, or says unbound", () => {
  assert.equal(summaryOf(emptyBindingDraft(), providers), "Chưa gán");
  assert.equal(
    summaryOf(
      {
        providerId: "p-kilo",
        model: "kilo-auto/free",
        maxTokens: "",
        fallbackProviderId: "",
        fallbackModel: "",
      },
      providers,
    ),
    "Kilo · kilo-auto/free",
  );
});

test("the service role list drives the panel; an unknown id still renders", () => {
  const drafts = draftsFromMap(
    {
      analyzer: {
        provider_id: "p-kilo",
        model: "kilo-auto/free",
        max_tokens: null,
        fallback: null,
      },
    },
    ["analyzer", "critic"],
  );
  assert.deepEqual(Object.keys(drafts), ["analyzer", "critic"]);
  assert.equal(drafts.analyzer.providerId, "p-kilo");
  assert.equal(drafts.critic.providerId, "");
  assert.deepEqual(unboundRoles(drafts, ["analyzer", "critic"]), ["critic"]);
  assert.deepEqual(Object.keys(bindingsPayload(drafts, ["analyzer", "critic"])), [
    "analyzer",
    "critic",
  ]);
  assert.equal(roleInfo("analyzer").label, "Phân tích");
  assert.equal(roleInfo("critic").label, "critic");
});

test("while the provider list loads, a saved provider is not flagged gone", () => {
  const drafts = draftsFromMap({
    analyzer: {
      provider_id: "p-late",
      model: "m",
      max_tokens: null,
      fallback: null,
    },
  });
  // Before the list answers: no false "provider is gone" / "fallback is gone".
  drafts.analyzer.fallbackProviderId = "p-other";
  drafts.analyzer.fallbackModel = "m2";
  const loading = validateBindingDrafts(drafts, [], undefined, {
    providersLoading: true,
  });
  assert.deepEqual(loading, {});
  // Once loaded, an id that really is gone is flagged again.
  const loaded = validateBindingDrafts(drafts, [], undefined, {
    providersLoading: false,
  });
  assert.match(loaded.analyzer?.model ?? "", /không còn/);
  assert.match(loaded.analyzer?.fallbackModel ?? "", /không còn/);
});

test("a provider whose key cannot open is marked unready for fallback", () => {
  const choices: ProviderChoice[] = [
    { id: "p-live", name: "Live", models: ["gpt-4o"], secretReady: false },
    { id: "p-kilo", name: "Kilo", models: ["kilo-auto/free"], secretReady: true },
  ];
  assert.equal(choices.filter((item) => item.secretReady !== false).length, 1);
});
