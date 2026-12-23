---
module: M-035
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-23
features: F-114 Coverage-Gap Case Synthesis; F-115 Misunderstanding Detector; F-116 Recurrent Failure Optimizer
source: ba/00-lean-spec.md (AC-1..AC-20, BR-1..BR-20, NFR-1..NFR-3); _features/F-114..F-116 feature-briefs; design/00-design-plan.md; docs/intel/_intake/TRI-1797929801218-4563.json
---

# M-035 QA Wave-1 Report (test-first acceptance oracles)

## Summary
- Read `ba/00-lean-spec.md`, three frozen feature briefs, `design/00-design-plan.md`, triage record; wrote 20 black-box acceptance oracles (1 per AC) + shared support; mapped AC-1..AC-20 in `qa/acceptance-map.json`.
- Baseline red as expected: receipt `run_call_00_ZLkNyhgIjahzthvuSGxm7259` (3 oracle files, **20 failed / 20**, 2.88s, cwd `services/agent-orchestrator`, exit 1). Causes are product gaps only: `learning.enabled` absent from `SHIPPED_SETTING_KEYS` (PUT -> 422 `unknown_key`), `app.learning.*` missing, three routes 404.
- Lint gate: `python -m ruff check app tests` (cwd `services/agent-orchestrator`) -> exit 0 `All checks passed!`.
- Earlier baseline `run_call_01_UfcJMnDW3JLhTfC78OBb0880` (20 failed / 20, 3.24s) was superseded after fixing an oracle-helper bug (`test_stories.updated_at` column) in `learning_oracle_support.insert_case`; single recheck `run_call_00_VjLUn5TBryZXoUQpGFIw8236` (AC-18 red on missing `app.learning.recurrent`).
- No production file edited; existing seams (`app/generator/coverage.py`, `app/evaluation/cross_model.py`, `app/agents/test_architect.py`, `app/generator/api_test.py`, `app/schemas/test_artifact.py`, `app/agents/recurrent_healer.py`, `app/browser/self_healing.py`, `MemoryStore`, `SiteModelStore`) exercised read-only. Ticket app paths untouched: M-035 code is developer wave-1 (`app/learning/*`, router mounting, `SHIPPED_SETTING_KEYS`).

## Artifacts
- `docs/modules/M-035-self-learning/qa/acceptance-map.json` (20 entries, status fail = expected red)
- `docs/modules/M-035-self-learning/qa/07-qa-report-w1.md`
- `services/agent-orchestrator/tests/test/learning_oracle_support.py` (shared helpers, not collected)
- `services/agent-orchestrator/tests/test/test_f114_coverage_gap_synthesis.py` (AC-1..AC-7)
- `services/agent-orchestrator/tests/test/test_f115_misunderstanding_detector.py` (AC-8..AC-13)
- `services/agent-orchestrator/tests/test/test_f116_recurrent_failure_optimizer.py` (AC-14..AC-20)
- No filename collides with developer slice files (`test_learning_*_slice.py`).

## AC -> oracle map
- F-114 AC-1 `test_ac1_...priority_order`: `GAP_PRIORITY` flow_rule<field_rule<edge<api_op; only MISSING rows prompted in order; cases persisted UNBOUND with assertion; targets covered; llm_calls=3.
- F-114 AC-2 `test_ac2_rebuild_...coverage`: rebuild rows COVERED, `missing()==[]`, `coverage_before < coverage_after == coverage_pct`, `still_missing` sums 0, rebuild deterministic.
- F-114 AC-3 `test_ac3_empty_boundaries...`: `no_site_model`/`no_targets`/`no_gaps` -> 0 LLM calls, unchanged table snapshot.
- F-114 AC-4 `test_ac4_disabled_flag...`: default-off -> typed `disabled` on seam/hook/route, 0 writes/network, coverage render byte-identical, spec bool/false/non-secret, bare app boots and fails closed.
- F-114 AC-5 `test_ac5_per_target_failure...`: `max_targets` cap; invalid draft and LLM exception isolated typed errors with 0 write; failed row stays MISSING reason `no_case`; bounded retries; `max_targets=0` refused.
- F-114 AC-6 `test_ac6_route_token_gate...`: 401 + `WWW-Authenticate: Bearer` before DB; setting 422 0-row/0-audit then 1-row/1-audit; secret sentinel masked on wire/persisted case/response/DB; one `llm_usage` row (`learning:gap:*`); `DEFAULT_SETTING_KEYS == ()`.
- F-114 AC-7 `test_ac7_hook_idempotent...`: second `after_generation_batch` = `no_gaps` + 0 LLM/0 rows; project isolation; existing case payload/review_flag VERIFIED unchanged; no `project_memories` writes.
- F-115 AC-8 `test_ac8_flagged_case...`: only flagged writes `project_memories` kind `decision`, source_kind `learning.misunderstanding`, `[misunderstanding]` content + provenance (case/chunks/verdict/confidence/models); proposals; aligned counted only; one F-127 flag call.
- F-115 AC-9 `test_ac9_rescan_idempotent...`: same semantic key -> `created=false` same id, one active row; new verdict -> new row; MemoryStore feedback works.
- F-115 AC-10 `test_ac10_disabled_gates...`: learning off -> `disabled` 0 calls; cross-model off -> F-127 `disabled` with zero runtime/model-resolution calls; same-model bindings propagate `cross_model_unavailable`; `same_model` pass-through.
- F-115 AC-11 `test_ac11_aligned_no_context...`: aligned/no-context counted only (0 entry; 0 LLM for no-context); judge non-JSON -> atomic `judge_failed`; unknown/cross-project -> `case_not_found` + route 404; route 422 extra field.
- F-115 AC-12 `test_ac12_proposal_advice_only...`: proposal fields + masked hint; case payload steps/test_data identical; hint not applied; F-115 neither sets nor clears review_flag; no extra cases; no raw sentinel persisted.
- F-115 AC-13 `test_ac13_route_token_gate...`: 401 before DB/LLM on both routes; setting contract; one judge call model gpt-4o masked on wire; one `llm_usage` row (role optimizer, `cross-model:{project}:{case}`); masked project-scoped listing.
- F-116 AC-14 `test_ac14_ingest_outcome_and_patch`: locator->selector, logic->convention, data->fact, `source_kind=learning.recurrent_failure`, deterministic content/provenance, masked secret signature, project iteration, dangling/foreign skipped, no new healing_patches.
- F-116 AC-15 `test_ac15_duplicate...`: same (project, patch_kind, failure_signature) -> `created=false` same id; new signature/kind -> new row; MemoryStore feedback intact.
- F-116 AC-16 `test_ac16_guidance_block...`: same-project active entries only, `## Learned guidance`, top_k cap, whole-entry token budget, empty no-match -> `""`, `apply_guidance` exact append/identity, masking, read-only, disabled -> `""`, F-114 prompts carry only own project's guidance.
- F-116 AC-17 `test_ac17_no_side_effects`: healing_patches/execution_runs/test_cases payloads+flags and table list byte-identical; 0 llm_usage rows; F-119/F-045 thresholds 3, `repeat:v1:`, 0.65/0.85 unchanged.
- F-116 AC-18 `test_ac18_disabled_flag...`: default-off -> disabled `created=0/entry=None` on seam/project/hook; `guidance_block==""`; `guided_heal_prompt` returns baseline identical; 0 rows.
- F-116 AC-19 `test_ac19_invalid_inputs...`: unknown/cross-project patch, empty/malformed/unresolvable refs, missing classification -> typed non-ok 0 rows; failing `write_tx` -> hook typed `error` no raise; guidance store failure degrades; later valid run succeeds then dedupes.
- F-116 AC-20 `test_ac20_route_token_gate...`: 401 before DB; setting contract; extra body 422; patched ingest masked in response/DB, 0 LLM/usage; cross-project patch refused; project-wide ingest remaining; masked project-scoped listing; healing_patches untouched.

## Seams pinned
- `ENABLED_KEY="learning.enabled"` (bool, default false, non-secret) in `SHIPPED_SETTING_KEYS`; `LEARNING_SETTING_KEYS`; `SHIPPED_SETTING_KEYS` only.
- `app.learning.coverage_gap`: `GAP_PRIORITY`, `rebuild_matrix`, `synthesize_coverage_gaps(conn, settings, repo, llm_factory=None, *, project_id, max_targets=10)`; response `status/project_id/coverage_before/coverage_after/synthesized/still_missing/targets/llm_calls`.
- `app.learning.misunderstanding.scan_misunderstandings(conn, settings, repo, llm_factory=None, *, project_id, case_ids=None)` -> F-127 `evaluate_cases` only.
- `app.learning.recurrent.ingest_recurrent_failure(...)` / `ingest_project_recurrent_failures(...)`; `app.learning.guidance.guidance_block/apply_guidance`; `app.learning.hooks.after_generation_batch/after_recurrent_heal/guided_heal_prompt`.
- Routes behind loopback bearer gate: `POST /learning/coverage-gap`, `POST /learning/misunderstanding-scan`, `POST /learning/recurrent-failures/ingest`, `GET /projects/{project_id}/learning`.
- Bodies: F-114 `{"project_id", "max_targets"?}`; F-115 `{"project_id", "case_ids"?}` `extra="forbid"`; F-116 `{"project_id", "patch_id"?}` `extra="forbid"`.

## Assumptions
- `rebuild_matrix` generates scenarios tracing the flow, so `flow_rule` is PARTIAL (`no_case`), never MISSING; AC-1 asserts the `GAP_PRIORITY` constant + observed order of reachable MISSING kinds (field_rule, edge, api_op).
- F-119/F-116 `evidence_refs` fixtures use `{"file","sha256"}` object refs resolved against a real file under the run `evidence_dir` (design prose says list of non-empty strings; persisted F-119 contract is object refs).
- F-115 `same_model` pass-through is asserted when the module exposes `evaluate_cases`; reachable typed error via F-115's parameterless call is `cross_model_unavailable` (asserted unconditionally).
- Response tolerance: `coverage_before/after` also accept `coverage_pct_*`; entry id from `entry.id` or `entry.memory_id`; `created` truthy.
- Reused QA support helpers `work_evaluation_oracle_support` (M-030) and `usage_oracle_support` (M-029) for `fresh_db`, `SettingsPut`, `Harness`, `FakeNet`.

## Gaps / handoff
- No coverage gap; no browser-only criterion in wave 1 (no visual receipts owed).
- Developer wave 1 must not edit oracle files; designer contract changes go to QA (oracle owner). Watch: register `learning.enabled` before fixtures run; mount routes behind bearer gate (401 before DB, not 404); `run_step` schema `GapDraftSet` + one `llm_usage` row per gap call (`step_key` `learning:gap:*`); `guidance_block` uses `MemoryStore.list(q=query)` AND-token FTS; hooks swallow store exceptions into typed `error` dicts.
