---
module: M-003
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
confidence: high
revision: 8e76a3809de1d4c21f97e15c8e10cc7618e341d3
delivery-commits: c4c729122 (dev wave-1 delivery, oracle relocation), 8e76a3809 (AC-19 + AC-24 implementation, strict xfail retired)
oracle-rework: 2 — answers utility-evidence-auditor Changes-requested (evidence-audit/09-evidence-audit-report.md): ORACLE_PARTIAL, EVIDENCE_UNREPRODUCIBLE
oracle-map: qa/acceptance-map.json (24 entries, 0 due_stage)
---

## 1. Rework: what changed for each audit finding

**ORACLE_PARTIAL (AC-17, AC-18).** Both payload components the criteria name are now varied and
recomputed in the committed oracles:
- `tests/test/test_ingestion.py:186` — `batch_key("doc-2", 0, "nội dung A") != k1`: `doc_id` now changes
  the key; `:188-189` recomputes `sha256("doc-1|batch|0|nội dung A")` and asserts equality, so the
  documented payload itself is the oracle, not just stability.
- `:199-202` — `step_key(bk, 0, "validate_cases") != step_key(bk, 0, "generate_cases")`: `step_name` now
  changes the key; `:201-202` recomputes `sha256(f"{bk}|step|0|generate_cases")`.
- `import hashlib` added at `:5` (no other import changed).

**EVIDENCE_UNREPRODUCIBLE (the 7 probe-only criteria).** Every one of the seven now has an in-repo
committed assertion; the scratch probe is no longer cited as evidence:
- AC-6 — `test_mask_value_recurses_and_preserves_structure` extended (`test_secret_masker.py:137-158`):
  all seven secret-named keys mask their value whole, key lookup is case/whitespace-insensitive
  (`"  PASSWORD "`, `"API_Key"`, `"Token"`), top-level non-string scalars keep identity and type, and
  list/tuple container types survive.
- AC-10 — `test_route_raises_not_enabled_naming_the_mode` is now parametrised `(mode, phase)`
  (`test_ingestion.py:55-67`) and asserts the phase (`GĐ2`/`GĐ3`) and `exc.value.mode is mode`.
  "No pipeline work started" stays a source-verified clause, not a test: `intent_router.py:10` imports
  only `enum`, and `:42-46` has no ingest/generate seam, so the refusal cannot be preceded by work.
- AC-12 — the mapped enum test (`test_ingestion.py:26-43`) now also asserts the executable set is
  exactly the two modes `route` accepts, in enum and in string form (`:43`).
- AC-16 — new `test_plan_batches_boundary_values` (`:145-159`) with `-1, 0, 1, 15, 25, 26, 40, 41, 50,
  51` exact results plus count/total/balance invariants, and
  `test_plan_batches_invariants_hold_across_the_documented_range` (`:162-175`) sweeping 1…300 for
  ceiling, exact total, batch count and balance, with the soft floor only where `15 × count ≤ n`.
  The map's AC-16 selector now names this test (`qa/acceptance-map.json:17`).
- AC-17 / AC-18 — see ORACLE_PARTIAL above.
- AC-20 — `test_parse_markdown_minimal_contract` (`:211-225`) now parses a multi-heading document with
  blank lines and trailing spaces and asserts `{"kind": "markdown", "content": doc}` byte for byte.

Audit points owned outside this stage, routed, not silently dropped: the backend receipt
"2 passed, 93 deselected" (owner engineering-backend-developer-wave-1 — the current 13/80 split makes
that arithmetic wrong), `max_batches` replacing instead of clamping `MAX_BATCHES`
(`app/agents/test_architect.py:108`, owner M-004 F-013), and the stale design rows
(`design/00-design-plan.md:17,49,54`, owner engineering-solution-designer).

## 2. Battery re-run after the oracle edits (`8e76a3809` + the test edits above)

| # | Command (verbatim) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `cd services/agent-orchestrator && python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` (declared `_gates.json:8`) | **0** | **`105 passed`** in 0.30s — 0 failed, 0 xfailed, 0 skipped (was 94 before the 11 added items) | typed `run_call_00_rvQzxzUMkYt5fgZ0E96i3950` — `105 passed, 105 total` |
| 2 | `cd services/agent-orchestrator && python -m pytest tests/test_test_architect.py tests/test/test_ingestion.py -q` | **0** | `93 passed` + 11 new items = 0 failed, 0 xfailed | in-session |
| 3 | `cd services/agent-orchestrator && python -m pytest tests/test_test_architect.py -q` (declared `:9`) | **0** | `13 passed`, 1 pre-existing `PytestCollectionWarning` | in-session |
| 4 | `python scripts/check_layers.py` | **0** | `check_layers: OK — 32 file(s) scanned, imports clean` | in-session |
| 5 | `cd services/agent-orchestrator && python -m pytest tests/test/test_storage.py -q` | **0** | `7 passed` | in-session |
| 6 | `cd services/agent-orchestrator && python -m pytest tests/test/test_storage.py tests/test/test_sop_models.py -q` (M-002 regression) | **0** | `13 passed` | in-session |

`grep xfail` over `tests/test/` → 0 matches. The earlier `ai-kit-gate --scope white_box` receipt
(05:56:02Z, 7/7 exit 0) predates these test edits and is therefore stale; the stage recorder re-runs
it on `Pass`, and runs 1-6 above are the current receipts for the files changed here.

## 3. AC-1 … AC-24 on the delivered build

All 24 selectors in `qa/acceptance-map.json` resolve and executed green in runs 1-3. Basis is the
committed oracle in every row — no row now rests on a scratch artifact.

| AC | Then (short) | Committed oracle | Status | Deciding assertion |
|---|---|---|---|---|
| AC-1 | `sk-`/`ghp_`/`AIza`, Bearer, JWT → their placeholders, fragment gone | `test_secret_masker.py:51,45,39` | Covered | `:60` count==3; `:48` whole value → API_KEY; `:42` no `eyJ` |
| AC-2 | 7 KV keys → PASSWORD (4) / API_KEY (3) | `test_secret_masker.py:87,94` | Covered | `:91` count==4, `:99` count==3 |
| AC-3 | conn strings, 3 URI dialects, PEM → CONN_STR / PRIVATE_KEY | `test_secret_masker.py:63,80,32` | Covered | `:69`, `:82`, `:34-36` |
| AC-4 | exactly five placeholders, no sixth | `test_secret_masker.py:161` | Covered | set equality on the five literals |
| AC-5 | idempotent; benign text untouched | `test_secret_masker.py:107,102` | Covered | `:117`, `:104` |
| AC-6 | recurse dict/list/tuple; secret-named value whole; benign survives; scalars keep type | `test_secret_masker.py:120` | Covered | `:129-158` (dict/tuple/list, seven keys, normalised keys, scalars, container types) |
| AC-7 | pre-call mask; retry suffix masked; adapter sees masked; replay reuses stored result | `test_test_architect.py:202,222,317` | Covered | `:202-220`, `:222-239`, `:328-329` |
| AC-8 | exactly four modes | `test_ingestion.py:26` | Covered | set equality |
| AC-9 | both GĐ1 modes accepted (enum + str) | `test_ingestion.py:51` | Covered | 4 parametrised cases |
| AC-10 | NOT_ENABLED names mode, phase, `.mode`; no work started | `test_ingestion.py:59` | Covered | `:65-66` phase + typed mode; no-work clause source-verified (§1) |
| AC-11 | unregistered string → input error | `test_ingestion.py:71` | Covered | `ValueError`, not `ModeNotEnabledError` |
| AC-12 | later phase = scope-set edit; executable set exactly two | `test_ingestion.py:26` | Covered | `:43` accepted set == the two GĐ1 modes |
| AC-13 | ATX split, dotted section_path, token_estimate | `test_ingestion.py:87` | Covered | chunk fields and paths |
| AC-14 | preamble-only / no-heading / empty | `test_ingestion.py:107,114` | Covered | documented chunk sets |
| AC-15 | `len//4` | `test_ingestion.py:81` | Covered | 8→2, 7→1, 0→0 |
| AC-16 | n≤0→[]; ≤25→[n]; ceiling 25; Σ=n; balanced | `test_ingestion.py:150` | Covered | boundary table + `:162-175` 1…300 invariants |
| AC-17 | sha256 over `"{doc_id}|batch|{batch_index}|{content_prefix}"`, any component changes it | `test_ingestion.py:177` | Covered | `:186` doc_id, `:189` recompute |
| AC-18 | sha256 over `"{batch_key}|step|{step_index}|{step_name}"`, parent-reproducible | `test_ingestion.py:192` | Covered | `:199-202` name sensitivity + recompute |
| AC-19 | batch persisted UNBOUND, next planned with index + codes, stop at cap, once each, progress event per batch | `test_test_architect.py:242` | Covered (new) | `:261-264` cap/2 calls/2 events `[0,1]`; `:158-170` 48 UNBOUND rows; `:192-193` no duplicates |
| AC-20 | `parse_text`/`parse_markdown` exact dict, input unmodified | `test_ingestion.py:211` | Covered | `:225` byte-for-byte multi-heading document |
| AC-21 | exactly `{kind, content}`, no third key | `test_ingestion.py:207` | Covered | dict equality |
| AC-22 | out-of-set source refused, no passthrough | `test_ingestion.py:245` | Covered | 7 refused values, 2 dispatched |
| AC-23 | parse then chunk keeps section paths | `test_ingestion.py:228` | Covered | path and content lists equal |
| AC-24 | persisted `source_type` closed to the eight §4.1 values | `test_ingestion.py:258` | Covered (new) | `:265` CHECK in DDL, `:278-287` out-of-set row refused; values at `app/storage/db.py:27-28` |

**Tally: 24 Covered / 0 Partial / 0 Gap**, every row on a committed oracle. AC-19 and AC-24 remain
green from the previous round and the map carries no `due_stage` on either.

## 4. Findings after the rework

- **F-1 (closed):** the seven probe-only criteria are committed (§1). The scratch probe is retired and
  is not cited anywhere above.
- **F-2 (observation, owner M-004 F-013):** the AC-19 event carries `{"batch_index","cases"}` with
  `cases` an int (`app/agents/test_architect.py:129,155`); the oracle asserts `batch_index` only. Adding
  `assert [e["cases"] for e in events] == [20, 20]` would pin it — deferred because
  `tests/test_test_architect.py` is M-004's oracle file.
- **F-3 (closed):** audit M2/M3 (AC-19 persistence, unspecified `on_progress`) stay closed.
- **F-4 (stale doc, owner engineering-solution-designer):** `design/00-design-plan.md:17,49,54` still
  describe `max_batches`/`on_progress` and the AC-24 CHECK as absent; the tree carries both.
- **F-5 (pre-existing):** `PytestCollectionWarning` from `app/agents/test_architect.py:56`.

## 5. Write boundary

Changed by this rework: `qa/07-qa-report-w2.md`, `qa/acceptance-map.json` (AC-16 selector repointed to
`test_plan_batches_boundary_values`; `due_stage` still absent from AC-19/AC-24),
`services/agent-orchestrator/tests/test/test_ingestion.py` (+11 items, 4 tests extended/new),
`services/agent-orchestrator/tests/test/test_secret_masker.py` (AC-6 assertions). No `app/**`,
`docs/intel/**`, `_state.md` or feature brief was touched; test names the map already used were kept.

## 6. Assumptions

- assumption: `check_layers.py` is M-003's import-invariant gate although no `_gates.json` entry names
  it (design NFR-5 does). Owner able to overturn: orchestrator.
- assumption: `plan_batches(41) == [21, 20]` is the intended balance (minimum count and spread ≤ 1),
  derived from the docstring at `app/ingestion/chunker.py:57-70` and NFR-4. Owner: business-analyst.

Journal line (write grant for this round covers `qa/` and this module's oracles):

`2026-12-08  test(M-003): promoted the seven probe-only criteria into tests/test/ — AC-6 all seven secret-named keys + normalisation, AC-10 phase/.mode, AC-12 executable set == 2, AC-16 boundary table + 1..300 invariants, AC-17 doc_id + AC-18 step_name sensitivity with sha256 recompute, AC-20 markdown byte-preservation; masker+ingestion 105 passed exit 0, architect 13, storage regression 13, check_layers exit 0; tally 24 covered on committed oracles.`
