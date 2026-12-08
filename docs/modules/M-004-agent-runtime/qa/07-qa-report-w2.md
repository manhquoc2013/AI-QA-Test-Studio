---
module: M-004
stage: qa-engineer-wave-2
wave: 2
verdict: Pass
revision: a97f59f88827f8cf3b42974ff2e30ef37f72b031
delivery: 5b9147493a3ffee52c737eea823f6282faa5cce9 (dev wave W1 Pass 2026-12-08T07:09:37Z)
date: 2026-12-08
scope: verify the delivered build; no production/test file edited
---

# M-004 wave 2 — validation of the delivered build

Wave 1 was a **test-first** wave: 137 passed / 9 reds, where the 9 reds were the deltas the
design assigned to work not yet landed. Wave 2 re-runs the same battery against the
delivered tree and checks that every red flipped for a production reason, that all 24
mapped ACs are cleared by executed cases, and that the D-04 / masking / supply-chain
claims hold in the shipped code.

Worktree clean at `a97f59f88` (= delivery `5b9147493`). All commands below were run from
the workspace root `…\l-7fa7fd-mxebs1ds`, Python 3.12.3, pytest 9.2.0.

**Engine receipts** (typed `test_runner` executions on this revision, re-run so a seat
holding no runner can cite them):

| Command | Receipt | Result |
|---|---|---|
| §1.1 `pytest … test_storage.py test_sop_models.py` | `run_call_00_MnitBqgo0pbNZBZsIfY92375` | 13 passed / 13 total, exit 0 |
| §1.3 `pytest … test_test_architect.py test_secret_masker.py test_ingestion.py` | `run_call_00_1sDrt30ZyVX7elWFvaxR5506` | 146 passed / 146 total, exit 0 |
| §1.4 `pytest …` remainder of the service suite | `run_call_00_RuWhAPEuUC2aAaOBbg6T5388` | 69 passed / 69 total, exit 0 |

§1.2 and §1.5 are scripts, not tests: `python scripts/check_layers.py` and
`ai-kit verify --scopes secret_scan` were executed directly (exit 0 each).

## 1. Declared battery — verbatim output

### 1.1 `python -m pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py -q`

```
.............                                                            [100%]
13 passed in 0.44s
```

exit **0**

### 1.2 `python scripts/check_layers.py`

```
check_layers: OK ? 33 file(s) scanned, imports clean
```

exit **0** — the `?` is the em dash mis-rendered by the cmd.exe console codepage; the
process printed `check_layers: OK — 33 file(s) scanned, imports clean`.

### 1.3 `python -m pytest services/agent-orchestrator/tests/test_test_architect.py services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py -q`

```
........................................................................ [ 49%]
........................................................................ [ 98%]
..                                                                       [100%]
============================== warnings summary ===============================
services\agent-orchestrator\app\agents\test_architect.py:51
  …\services\agent-orchestrator\app\agents\test_architect.py:51: PytestCollectionWarning: cannot collect test class 'TestArchitect' because it has a __init__ constructor (from: tests/test_test_architect.py)
    class TestArchitect:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
146 passed, 1 warning in 1.20s
```

exit **0**. The one warning is a pytest collection artifact (`TestArchitect` is the class
under test, not a test class) — present in wave 1 as well, not a defect.

**The 9 wave-1 reds are green and nothing else moved.** 146 items = wave-1's
`137 passed + 9 failed`. Arithmetic proving item parity: `test_secret_masker.py` +
`test_ingestion.py` are byte-identical to the lane seed (`git diff 54427daf0..HEAD` empty
for both) and hold **105** items (measured: `105 passed`), so wave 1's 137 passed =
32 architect greens + 105, i.e. the oracle file carried the same **41** items then
(32 green + 9 red) as now (41 green). No case was added, deleted or skipped.

### 1.4 Supplementary — remainder of the service suite (regression blast radius)

`python -m pytest …tests/test_browser_coder.py …tests/test_evidence_store.py …tests/test_a11y_snapshot.py …tests/test_ipc_contract.py …tests/test_pom_codegen.py …tests/test_healing_patch_persistence.py …tests/test_self_healing.py …tests/test/test_agent_runtime_contracts.py -q`

```
69 passed, 2 warnings in 2.21s
```

exit **0** (both warnings are the same `PytestCollectionWarning` class).

### 1.5 Supplementary — `ai-kit verify --scopes secret_scan --module M-004`

exit **0**, `passed 0 / failed 0 / warnings 1`; the single warning is
`gitleaks-unavailable` (built-in regex tier only). This is the scope that raised three
HIGH `regex-secret-detected` findings in wave 1 — **none remain**, and the AC-15/DD-5,
D6 and DD-6 probes are unchanged (they still send an API-key-shaped literal and assert the
raw literal is absent).

**Battery total: 228 executed items (13 + 146 + 69), 228 passed, 0 failed, 0 skipped,
0 xfail.** A runner exits 0 on a suite that never ran; here `n pass` is read, not the exit
code alone.

## 2. Every AC cleared by an executed case (24/24)

The acceptance index in `ba/00-lean-spec.md:22-25` declares exactly AC-1…AC-24 across
F-012…F-015; `qa/acceptance-map.json` has 24 rows, one per AC, and **every `test_name` in
the map matched a node id that pytest reported PASSED** (`-v` run of the oracle file:
41 items, 0 FAILED lines).

| AC | Feature | Executed case (`services/agent-orchestrator/tests/test_test_architect.py`) | What it pins |
|---|---|---|---|
| AC-1 | F-012 | `test_runtime_pre_call_masks_secrets_before_llm` (:257) | each §7.1 placeholder sits at the secret's position in the captured egress; raw key/password/JWT/conn-string absent; benign prose intact |
| AC-2 | F-012 | `test_runtime_success_records_one_succeeded_step_and_charges_tokens` (:566) | one `StepRecord` SUCCEEDED, tokens charged once |
| AC-3 | F-012 | `test_runtime_post_call_retries_with_schema_error_then_succeeds` (:351) | malformed payload retried, then succeeds |
| AC-4 | F-012 | `test_runtime_max_retries_zero_makes_one_attempt` (:585) | boundary `max_retries=0` ⇒ exactly one attempt |
| AC-5 | F-012 | `test_runtime_budget_gate_refuses_before_any_llm_call` (:388) | refusal precedes the call; equality case allowed one step |
| AC-6 | F-012 | `test_service_declares_no_agent_framework_and_roles_are_step_graphs` (:599) | roles are step graphs, no agent framework |
| AC-7 | F-012 | `test_runtime_retry_suffix_is_masked_before_llm` (:299) | retry prompt (masked user + schema error echoing a key) carries no raw secret |
| AC-8 | F-013 | `test_runtime_step_key_replays_stored_result` (:410) | redelivery replays: `len(llm.calls) == 1`, no second token charge, no second `StepRecord` |
| AC-9 | F-013 | `test_keys_batch_key_is_bare_sha256_over_the_documented_frame` (:628) | batch key = bare sha256 over the frozen `{doc_id}|batch|{i}|{prefix}` frame |
| AC-10 | F-013 | `test_keys_step_key_is_chained_sha256_from_the_batch_key` (:653) | step key chained from the batch key |
| AC-11 | F-013 | `test_keys_never_collide_across_identity_batch_and_step` (:672) | two keys equal iff every component equal; false-hit frame refused |
| AC-12 | F-013 | `test_runtime_failed_step_is_not_replayed_on_redelivery` (:694) | negative: a failed step is not cached as a replay hit |
| AC-13 | F-014 | `test_openai_compatible_client_posts_payload_and_parses` (:439) | exactly one POST to `{base_url}/chat/completions`, exact body/header |
| AC-14 | F-014 | `test_openai_compatible_client_rejects_malformed_200_shapes` (:814, 5 params) | malformed 200 shapes refused |
| AC-15 | F-014 | `test_openai_compatible_client_http_error_raises_llm_error` (:483) | HTTP error → `LLMError`, key-free text |
| AC-16 | F-014 | `test_scripted_llm_records_calls_in_order_and_fails_when_exhausted` (:838) | call order recorded, exhaustion raises |
| AC-17 | F-014 | `test_adapter_module_uses_stdlib_only_and_declares_no_model_sdk` (:851) | stdlib-only adapter, no model SDK |
| AC-18 | F-015 | `test_generate_from_chat_long_keeps_model_flags_and_pins_tenant` (:149) | long chat keeps model flags, tenant pinned |
| AC-19 | F-015 | `test_generate_from_document_stops_at_max_batches_and_emits_progress` (:319) | loop stops at `max_batches`, one event per batch |
| AC-20 | F-015 | `test_generate_from_document_rejects_non_positive_max_batches` (:932, params `0`, `-1`) | `ValueError` before any model call, any event, any write |
| AC-21 | F-015 | `test_generate_from_document_clamps_max_batches_above_the_hard_ceiling` (:953) | `101 → 100`: exactly 100 calls, 100 batches, 100 events |
| AC-22 | F-015 | `test_generate_from_document_progress_events_carry_counts_only` (:987) | each event is exactly `{batch_index, cases}`; counts sum to persisted; no document text, case code or secret |
| AC-23 | F-015 | `test_generate_from_chat_at_120_chars_keeps_flags_and_document_path_never_flags` (:1026) | 120-char boundary keeps flags; document path never flags |
| AC-24 | F-015 | `test_generate_from_document_all_repeat_batch_persists_nothing_and_stops` (:1049) | all-repeat batch persists nothing and ends the loop |

Map row equivalence: `git diff 5b9147493..HEAD -- qa/acceptance-map.json` is empty and all
24 rows still point at `tests/test_test_architect.py`; no AC resolves to a producer-authored
or not-yet-existing file.

## 3. Required proofs

### 3.1 D-04 replay by `step_key` performs no second LLM call — PROVEN BY EXECUTION

- `app/agents/runtime.py:128-131` — `replayed = self._replay.get(step_key)` returns the
  stored result **before** the pre-call hook, the budget charge and the call site.
- `app/agents/runtime.py:152` — `raw = self._llm.complete(...)` is the **only** `.complete(`
  site in `app/` (`git grep -n "\.complete(" -- services/agent-orchestrator/app` → 1 hit).
- Oracle: AC-8 (`test_test_architect.py:410-419`) redelivers the same `step_key` with
  *different* prompts and asserts `len(llm.calls) == 1`, token total unchanged, and
  `len(runtime.records) == 1`. AC-12 (:694) proves the negative: a FAILED step is not a
  replay hit, so a redelivery re-executes.

### 3.2 `batch_key`/`step_key` are sha256 over the frozen chunker composition — PROVEN BY FILE:LINE

- `app/ingestion/chunker.py:73-76` — `batch_key(doc_id, batch_index, content_prefix)`:
  `sha256(f"{doc_id}|batch|{batch_index}|{content_prefix}".encode("utf-8")).hexdigest()`.
- `app/ingestion/chunker.py:79-82` — `step_key(batch_key_value, step_index, step_name)`:
  `sha256(f"{batch_key_value}|step|{step_index}|{step_name}".encode("utf-8")).hexdigest()`.
- `app/agents/keys.py:93,98` — every M-004 key delegates to those two functions
  (`batch_key_for` → `chunker.batch_key`, `step_key_for` → `chunker.step_key`); keys.py's
  only digest site is `:69` (`_identity_digest`, the `sha256(title + "\x00" + text)` /
  `sha256(text)` identity), so no key payload is rebuilt here — the M-003 freeze holds.
- **Frozen composition untouched in this delivery:** `git diff --stat 54427daf0..HEAD --
  services/agent-orchestrator/app/ingestion` is empty — `chunker.py` is byte-identical to
  the pre-delivery tree.
- Oracles: AC-9 (:628, asserts the digest is the bare sha256 of the documented frame),
  AC-10 (:653, chained step key), AC-11 (:672, equality iff components equal; the forged
  `DOC-1|batch|0|x` frame cannot manufacture a hit).

### 3.3 Every LLM egress is masked — PROVEN BY FILE:LINE + EXECUTION

- `app/agents/runtime.py:133-134` — both prompt sides masked in the pre-call hook:
  `masked_system = mask(system)` / `masked_user = mask(user)`.
- `app/agents/runtime.py:143` — the retry prompt is masked as well:
  `prompt_user = mask(masked_user + _retry_suffix(errors))`.
- `app/agents/runtime.py:152-154` — the **single** egress passes only `masked_system` and
  `prompt_user`.
- `app/llm/adapter.py:112` — the only outbound primitive in `app/`
  (`git grep -n "urlopen" -- …/app` → 1 hit); no `logging` import, no second HTTP client.
- Oracles: AC-1 (:257, every placeholder at the secret's position, raw literals absent,
  prose intact), AC-7 (:299, retry suffix path). Errors are additionally masked *at
  collection* (`runtime.py:157,162`, DD-3) — oracle :747.

### 3.4 No autogen / openai / anthropic import or dependency — PROVEN BY FILE:LINE

- `git grep -n -E "^\s*(import|from)\s+(autogen|openai|anthropic|langchain|crewai)"` →
  **no match** (exit 1). A case-insensitive sweep of `services/agent-orchestrator` returns
  only the *module name* `OpenAICompatibleClient` and comments asserting the ban
  (`app/agents/__init__.py:1`, `app/agents/runtime.py:3`, `app/browser/browser_coder.py:21`,
  `app/llm/adapter.py:6`).
- `services/agent-orchestrator/pyproject.toml:9` — `dependencies = ["pydantic>=2.7,<3"]`;
  `:12` — dev extra `pytest>=8`. No model SDK, no agent framework, at any version pin.
- Oracles: AC-6 (:599), AC-17 (:851, adapter imports stdlib only and declares no model SDK).

### 3.5 `max_batches` counterfactuals 0 / -1 / 101 — PROVEN BY EXECUTION

- Implementation: `app/agents/test_architect.py:106-107` raises before any call when
  `max_batches < 1`; `:112` `cap = min(max_batches, MAX_BATCHES)` with `MAX_BATCHES = 100`
  (`:28`).
- AC-20 (:932) parametrized `[0]` and `[-1]` — `pytest.raises(ValueError)`, then
  `llm.calls == []`, `events == []`, and `test_stories`/`test_scenarios`/`test_cases` all
  count 0.
- AC-21 (:953) — `max_batches=MAX_BATCHES + 1` (101) ⇒ `len(llm.calls) == 100`,
  `len(batches) == 100`, `len(events) == 100`, `100 × 20` rows persisted. 101 is never run.

### 3.6 Per-event `cases` payload — PROVEN BY EXECUTION + FILE:LINE

- `app/agents/test_architect.py:133` — `on_progress({"batch_index": index, "cases": kept})`,
  where `kept` is an int count.
- AC-22 (:987) asserts each event's key set is exactly `{"batch_index", "cases"}`, indices
  are `[0, 1, 2]`, Σ`cases` == persisted rows == 55, and that the serialized event carries
  no document sentinel, no case code, and no secret (`CHECKOUT-SENTINEL`, `TC-PROG`,
  `hunter2-s3cret`, `password` all absent).

### 3.7 Oracle integrity — the producer did not touch the QA file

1. `git diff 5b9147493..HEAD -- services/agent-orchestrator/tests/test_test_architect.py`
   is **empty**; the file has not changed since the delivery commit.
2. Item parity (§1.3): 146 items before and after; companion files byte-identical, so the
   oracle file held the same 41 items at wave 1 (32 green + 9 red) as now (41 green).
   Nothing was added, deleted or skipped to manufacture a green.
3. No relaxation markers: `git grep -n -E "xfail|pytest.mark.skip|pytest.skip|
   @pytest.mark"` returns only two `@pytest.mark.parametrize` sites (:804 AC-14, :931
   AC-20) — no xfail, no skip.
4. The 9 flips have production causes, all in the delivered diff of the four source files
   (`keys.py` new, `runtime.py`, `adapter.py`, `test_architect.py`): keys extracted and
   delegating, errors masked at collection, `TimeoutError`/`ConnectionError` → `LLMError`,
   `_hash` deleted and `max_batches` validated/clamped.
5. The dev summary's own claim (`dev/05-dev-w1-agent-runtime.md:13` "QA's file untouched")
   and its `Files changed` list (`:10`, the four `app/` files) agree with (1)–(4).

Observation, not a defect: the delivery also adds a **producer-authored** test file,
`services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py` (4 contract tests,
all green in §1.4). It is not an AC oracle — no row in `acceptance-map.json` points at it —
so the acceptance verdict rests entirely on the QA-owned oracle. Flagged so a later seat
does not mistake it for AC evidence.

## 4. `qa/acceptance-map.json` — zero entries pointing at a later stage

- `git grep -c "due_stage" -- docs/modules/M-004-agent-runtime/qa/acceptance-map.json` →
  **no match (exit 1)**, and `grep due_stage docs/modules/M-004-agent-runtime` → no match
  anywhere in the module. **0 of 24 rows defer anything.**
- 24 rows, one per AC-1…AC-24, each naming an existing file and a `test_name` that pytest
  reported PASSED.
- The map is therefore **left byte-identical** (no artificial `due_stage: null` keys added);
  its already-zero deferral state is the released shape M-003 uses
  (`docs/modules/M-003-security-ingestion/qa/acceptance-map.json`).

## 5. Security design deltas DD-1…DD-6 — closure oracles executed

`security/03-threat-model.md` left DD-1…DD-6 as must-fix deltas. Each has an executed
oracle in the battery of §1.3:

| Delta | Oracle (executed, green) | Line |
|---|---|---|
| DD-1 frame-bearing `doc_id`/`project_id` refused | `test_keys_refuse_frame_bearing_doc_id_and_project_id` | :712 |
| DD-2 `project_id` inside the supplied-`doc_id` identity | `test_keys_project_id_is_inside_the_supplied_doc_id_identity` | :726 |
| DD-3 errors masked at collection | `test_runtime_step_failed_errors_are_masked_at_collection` | :747 |
| DD-4 no full 64-hex digest in `StepFailed.message` | `test_runtime_step_failed_message_carries_no_full_digest` | :764 |
| DD-5 timeout/reset mapping leaks no request data | `test_openai_compatible_read_timeout_becomes_retryable_llm_error`, `test_openai_compatible_client_http_error_raises_llm_error` | :880, :483 |
| DD-6 key constructor-only, `repr` key-free | `test_openai_compatible_client_repr_is_key_free` | :920 |

BR-4's bound also has its oracle: `test_runtime_retry_tail_is_bounded_to_500_chars` (:778).

## 6. Defects

**None.** No case failed; no oracle was relaxed; no command needed a retry for a cause other
than shell quoting.

## 7. Notes, risks, deferred

- `note:` **T5 (Medium, open) mechanism is closed in code, the security record still says
  open.** DD-2 is implemented and green (AC-11 + `:726`): the supplied-`doc_id` branch
  builds `document:{project_id}:{doc_id}`, so two projects passing the same `doc_id` derive
  different keys. The disposition line belongs to `security/03-threat-model.md` (owner:
  security-auditor / orchestrator) — outside `qa/**`, not edited here.
- `note:` **`ruff` was not run** (not installed in this environment; needs
  `pip install -e "services/agent-orchestrator[dev]"`). Python has no compile step and the
  layer invariant is green (§1.2), so the delivered code is checked structurally, not
  linted. Owner: CI or the release gate.
- `note:` The locked wave-1 report's prose says the oracle file went "13 → 37 cases"; the
  file holds 36 test functions / 41 items. The battery arithmetic in §1.3 shows the item
  count never changed, so this is a wording miscount in a signed, locked artifact, not an
  oracle change. It cannot be corrected (07-qa-report-w1.md is frozen); read "37" as 41.
- `deferred:` `services/agent-orchestrator/tests/test/acceptance/` (M-002 F-005/F-006/F-007)
  was not run — it is another module's acceptance surface, untouched by this delivery.
- `risk:` `gitleaks` is unavailable, so secret scanning ran on the built-in regex tier only
  (§1.5). Residual coverage gap for generic provider patterns, unchanged from wave 1.
- `assumption:` "the whole battery" = the three declared commands plus the remainder of the
  service suite (§1.4) and the secret-scan scope (§1.5); the M-002 acceptance directory is
  excluded as another module's surface.

## 8. Verdict

**Pass.** Delivered revision `5b9147493` (worktree `a97f59f88`) clears all three declared
commands with exit 0 (13 passed / check_layers OK, 33 files / 146 passed, 1 warning), 228
executed items green in total under typed engine receipts
(`run_call_00_MnitBqgo0pbNZBZsIfY92375`, `run_call_00_1sDrt30ZyVX7elWFvaxR5506`,
`run_call_00_RuWhAPEuUC2aAaOBbg6T5388`), AC-1…AC-24 each tied to an executed PASSED case,
the D-04 no-second-call, sha256 key composition, mask-before-egress and no-AutoGen claims
each proven by file:line **and** an executed oracle, `acceptance-map.json` at 0 deferred
rows, and no production or test file edited by this seat.
