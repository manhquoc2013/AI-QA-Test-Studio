---
module: M-003
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
confidence: high
revision: 8e76a3809de1d4c21f97e15c8e10cc7618e341d3
delivery-commits: c4c729122 (dev wave-1 delivery, oracle relocation to tests/test/), 8e76a3809 (AC-19 + AC-24 implementation, strict xfail retired)
previous-revision: bacbfa2978c7a6c86aa01be88df4600cc645bacb
oracle-map: qa/acceptance-map.json (24 entries, 0 due_stage)
---

## 1. Battery executed on `8e76a3809` (HEAD of the working tree this report describes)

Every row below was executed by this seat on the delivered bytes; nothing is quoted from an
earlier attempt. `python` is the workspace interpreter (3.12.x, win32 sandbox); working directory
is `services/agent-orchestrator` unless the command says otherwise.

| # | Command (verbatim) | Exit | Observed result | Receipt |
|---|---|---|---|---|
| 1 | `cd services/agent-orchestrator && python -m pytest tests/test_test_architect.py tests/test/test_ingestion.py -q` | **0** | `93 passed` in 0.36s — **0 failed, 0 xfailed, 0 skipped** (1 pre-existing `PytestCollectionWarning` on `app/agents/test_architect.py:56`) | executed in-session; the 94-item sibling run is typed `run_call_00_v4XAnWLR25H7atEPEsN20602` |
| 2 | `cd services/agent-orchestrator && python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` | **0** | `94 passed` in 0.27s | typed `test_runner` receipt `run_call_00_v4XAnWLR25H7atEPEsN20602` — `94 passed, 94 total` |
| 3 | `python scripts/check_layers.py` (repo root) | **0** | `check_layers: OK — 32 file(s) scanned, imports clean` | executed in-session |
| 4 | `cd services/agent-orchestrator && python -m pytest tests/test/test_storage.py -q` | **0** | `7 passed` in 0.40s | executed in-session |
| 5 | `cd services/agent-orchestrator && python -m pytest tests/test/test_storage.py tests/test/test_sop_models.py -q` (M-002 regression) | **0** | `13 passed` in 0.42s | typed `test_runner` receipt `run_call_02_zUwDqym364CJZ0jiJONR5153` — `13 passed, 13 total` |
| 6 | `pytest tests/test_test_architect.py -q` | **0** | `13 passed` in 0.27s | typed `test_runner` receipt `run_call_01_2QonvsAkqPK05YskuiAz5443` — `13 passed, 13 total` |
| 7 | `python <scratch>/probe_run.py` from `services/agent-orchestrator` (wave-2 probe suite, outside the workspace) | **0** | `checks=34 passed=34 failed=0` | executed in-session, full per-check list captured |

Reading the counts: run 2 is the declared `white_box` entry `_gates.json:8` (masker + ingestion,
14 masker items + 80 ingestion items); run 1 is the dispatch command (13 architect + 80 ingestion);
run 6 is declared entry `_gates.json:9`. No `xfail` marker survives anywhere under
`services/agent-orchestrator/tests/test/` (`grep xfail` → 0 matches), so a `0 xfailed` line is a
real signal, not a suite that never ran the criteria.

Not run here, deliberately: `ai-kit-gate --scope white_box`. Its receipt must postdate the last
code edit, and `8e76a3809` changed `app/agents/test_architect.py` and `app/storage/db.py`; the stage
recorder runs that gate itself when it records this Pass, so its receipt is owned there, not here.
The rust entries in the shared manifest belong to M-007's scope.

## 2. What changed since the last signed wave-2 run, and oracle integrity

`git show --stat 8e76a3809` = 4 files: `app/agents/test_architect.py` (+23/−5 loop cap and progress
callback), `app/storage/db.py` (+3/−1 `source_type` CHECK), `tests/test/test_ingestion.py` (−6:
the AC-24 `xfail(strict=True)` decorator), `tests/test_test_architect.py` (−6: the AC-19 decorator).
No test body and no test name moved; the map's 24 selectors therefore still name live tests.

- **AC-19 implementation, read at the definition site:** `generate_from_document(..., max_batches:
  int | None = None, on_progress: Callable[[dict], None] | None = None)` (`app/agents/test_architect.py:98-99`),
  `cap = MAX_BATCHES if max_batches is None else max_batches` (`:108`), one
  `on_progress({"batch_index": index, "cases": kept})` per saved batch (`:128-129`). The audit's M3
  ("no live spec names `on_progress`, `max_batches` absent from `app/`") is closed by the
  implementation and by design decision D3 (`design/00-design-plan.md:17`).
- **AC-24 implementation:** `source_type TEXT NOT NULL CHECK (source_type IN ('chat','markdown',
  'docx','pdf','xlsx','openapi','code','image'))` (`app/storage/db.py:27-28`) — exactly the eight
  §4.1 values, and the column is `source_documents.source_type`, so the CHECK binds the persisted
  row the criterion names.
- **Producer did not edit the F-008 oracle.** `git log -- tests/test/test_secret_masker.py` yields one
  commit (`b3af67322`, the validation candidate that created the relocated file);
  `git diff --stat b3af67322 HEAD -- services/agent-orchestrator/tests/test/test_secret_masker.py`
  is **empty**, so neither the dev delivery `c4c729122` nor `8e76a3809` touched it. The file still
  holds the same 12 test functions and the same assertion values (`:60` `out.count(API_KEY) == 3`,
  `:91` `out.count(PASSWORD) == 4`, `:147` five-value set equality). `app/security/secret_masker.py:37-43`
  now builds the five constants through `_placeholder("...")`; the runtime values are proven
  unchanged by `test_placeholder_inventory_exactly_five` passing, which compares them to the five
  `[REDACTED_*]` literal strings.

## 3. AC-1 … AC-24 on the delivered build

"Oracle" = the committed assertion named in `qa/acceptance-map.json`; all 24 selectors executed green
in runs 1, 2 and 6 above. "Basis" marks a criterion the committed oracle only partly observes and
that the wave-2 probe suite (run 7) observes fully; the probe is scratch, so it is evidence, not an
oracle.

| AC | Then (short) | Committed oracle (file:line) | Status | Deciding evidence / basis |
|---|---|---|---|---|
| AC-1 | `sk-`/`ghp_`/`AIza`→API_KEY; Bearer→API_KEY; JWT→JWT; fragment absent | `test_secret_masker.py:51,45,39` | Covered | `:60` count==3, `:57-59` fragments absent; `:48` the whole Authorization value collapses to the single API_KEY placeholder; `:42` `"eyJ" not in out` |
| AC-2 | 7 KV keys → PASSWORD (4) / API_KEY (3), value gone | `test_secret_masker.py:87,94` | Covered | `:91` count==4, `:99` count==3, raw values absent |
| AC-3 | conn strings + postgres/mysql/mongodb URIs + PEM → CONN_STR / PRIVATE_KEY | `test_secret_masker.py:63,80,32` | Covered | `:69` CONN_STR in; `:82` CONN_STR in for 3 URI dialects; `:34-36` PEM body gone |
| AC-4 | exactly five placeholders, same order, no sixth | `test_secret_masker.py:139` | Covered | `:147` set equality on the five literals; probe `ac4_no_sixth_placeholder_from_a_mixed_document` PASS |
| AC-5 | idempotent second pass; benign text byte-identical | `test_secret_masker.py:107,102` | Covered | `:117` `mask(once) == once`; `:104` equality |
| AC-6 | dict/list/tuple recursed; secret-named value replaced whole; benign keys survive; non-string scalars keep value and type; container type preserved | `test_secret_masker.py:120` | Covered | oracle at `:129-136` (dict + tuple + list + `count`/`None`); **basis: probe** `ac6_all_seven_secret_named_keys_masked_whole`, `ac6_key_case_and_whitespace_normalised`, `ac6_container_types_preserved`, `ac6_top_level_non_string_scalars_pass_through`, `ac6_benign_keys_and_values_survive_and_raw_secret_absent` — 5/5 PASS |
| AC-7 | pre-call mask (system+user); retry suffix masked after concatenation; adapter sees only masked text; replay returns stored result without a second call | `test_test_architect.py:202,222,317` | Covered | `:202-220` raw key absent from `llm.calls[0]`; `:222-239` `[RETRY]` in, raw key absent from `calls[1]["user"]`; `:328-329` `first is second`, `len(llm.calls) == 1` |
| AC-8 | exactly four modes registered | `test_ingestion.py:24` | Covered | set equality on the four values |
| AC-9 | both GĐ1 modes accepted (enum + string) | `test_ingestion.py:38` | Covered | 4 parametrised cases, `route` returns the enum |
| AC-10 | NOT_ENABLED refusal names mode value, phase GĐ2/GĐ3, carries `.mode`; no pipeline work started | `test_ingestion.py:43` | Covered | oracle `:47-48` (token + mode value); **basis: probe** `ac10_refusal_names_mode_phase_and_carries_mode_attr[sync_and_automate|execute_and_heal]`, `ac10_no_pipeline_work_started` — 3/3 PASS |
| AC-11 | unregistered string → input error before any mode work, not a phase refusal | `test_ingestion.py:51` | Covered | `:54-56` `ValueError` and not a `ModeNotEnabledError` |
| AC-12 | later-phase opening is a scope-set edit: enum, refusal surface and signature unchanged; executable set exactly two | `test_ingestion.py:24` | Covered | oracle pins the enum; **basis: probe** `ac12_gd1_executable_set_is_exactly_two` PASS; `check_layers` exit 0 = no consumer edit needed |
| AC-13 | ATX split, section_path dotted, content span, `token_estimate == estimate_tokens(content)` | `test_ingestion.py:67` | Covered | oracle `:67-85`; probe `ac13_15_exact_token_estimate_and_heading_chunks` PASS |
| AC-14 | preamble-only, no-heading and empty input each yield the documented chunk set | `test_ingestion.py:87` + `:94` | Covered | `chunk_markdown("") == []`, whitespace → `[]`, no-heading → one chunk |
| AC-15 | `len//4`, `Chunk` fields frozen | `test_ingestion.py:61` | Covered | `:62-64` 8→2, 7→1, 0→0; probe `contract_chunk_fields_frozen` PASS |
| AC-16 | n≤0→[]; ≤25→[n]; ≤25 ceiling; Σ=n; balanced within 15–25 | `test_ingestion.py:101,107,113,121` | Covered | oracle 0/10/25, 40→[20,20], 50→[25,25], sums+ceiling over 26…199, floor over 30…195; **basis: probe** `ac16_boundary_values[n=-1,0,1,15,25,26,40,50,51]` and `ac16_invariants_over_range[n=1..300]` — 10/10 PASS |
| AC-17 | sha256 over `"{doc_id}|batch|{batch_index}|{content_prefix}"`, byte-identical, any component changes it | `test_ingestion.py:127` | Covered | oracle `:132-134` determinism + content/index sensitivity + 64 lowercase hex; **basis: probe** `ac17_batch_key_matches_documented_payload_and_doc_id_sensitive` PASS (the oracle omits the `doc_id` component) |
| AC-18 | sha256 over `"{batch_key}|step|{step_index}|{step_name}"`, reproducible from the rebuilt parent | `test_ingestion.py:137` | Covered | oracle `:139-143` determinism, index sensitivity, parent recompute; **basis: probe** `ac18_step_key_name_sensitive_and_recomputable` PASS (the oracle omits the `step_name` component) |
| AC-19 | each batch validated and persisted UNBOUND; next batch planned with `batch_index` + generated codes; continues while scenarios remain and `max_batches` not reached, then stops; each case persisted once; progress event per batch | `test_test_architect.py:242` + `:141` + `:176` | **Covered (new)** | `:261-264` stops at cap, no third LLM call, 2 events with `batch_index == [0,1]`; `:158-170` 48 cases persist UNBOUND, `batch_index 0/1/2` in prompts, `TC-DOC-001` carried forward; `:192-193` duplicates not persisted |
| AC-20 | `parse_text` returns exactly `{"kind":"text","content":<input unmodified>}`; `parse_markdown` preserves headings/whitespace | `test_ingestion.py:152` + `:148` | Covered | oracle asserts exact two-key dicts; **basis: probe** `ac20_markdown_preserved_byte_for_byte` PASS |
| AC-21 | exactly `{kind, content}`, non-empty string kind, string content, no third key | `test_ingestion.py:148` + `:156` | Covered | dict equality in the parsers and in `parse_then_chunk` |
| AC-22 | out-of-set `source_type` refused naming the value + GĐ1 set + phase, no content returned, no passthrough | `test_ingestion.py:173` | Covered | `:173-181` seven refused values + the two dispatched ones; probe `ac22_unsupported_source_refused_and_gd1_dispatches` PASS |
| AC-23 | parse then chunk yields the same section paths | `test_ingestion.py:156` | Covered | equality of `section_path` lists |
| AC-24 | persisted `source_type` closed to the eight §4.1 values; out-of-set row refused; `kind` stays a parser discriminator | `test_ingestion.py:186` | **Covered (new)** | `:199` CHECK in the stored DDL, `:208-217` `Repository.add_document_chunks(source_type="yaml")` raises `IntegrityError` or leaves 0 rows; the eight values read at `app/storage/db.py:27-28` |

### Tally

**24 Covered / 0 Partial / 0 Gap** — 17 by the committed oracle alone, 7 (AC-6, AC-10, AC-12, AC-16,
AC-17, AC-18, AC-20) by the committed oracle *plus* the executed probe suite, because the committed
oracle names the behaviour but tests only one sample of it. AC-19 and AC-24 moved from Partial/Gap to
Covered in this round: both the implementation and the retired-xfail oracles are green, so the map no
longer carries `due_stage` on either entry (`qa/acceptance-map.json:20,25`).

## 4. Findings

- **F-1 (recommendation, owner qa-engineer next wave):** promote the probe checks for AC-6, AC-10,
  AC-12, AC-16, AC-17, AC-18, AC-20 into `services/agent-orchestrator/tests/test/`. The dispatch for
  this round forbids editing test bodies, so the gap between "build satisfies the Then" and "the
  committed oracle proves it" is closed only by a scratch receipt; without that promotion a later
  refactor can regress a clause and stay green.
- **F-2 (observation, owner M-004 F-013):** the AC-19 progress event carries `{"batch_index","cases"}`
  (`app/agents/test_architect.py:129`) while the oracle asserts only `batch_index`; the `cases` count
  is unasserted. The criterion's "a progress event is emitted per batch" is satisfied, and the
  F-010 constraint that the event never carries document text has no negative assertion.
- **F-3 (closed):** audit M2/M3 (AC-19 oracle under-covers persistence; `on_progress` unspecified) —
  persistence and exactly-once are asserted by `:141-173` and `:176-196`, and both parameters exist
  in the implementation; the retired `xfail(strict=True)` no longer masks anything.
- **F-4 (stale doc, owner engineering-solution-designer):** `design/00-design-plan.md:49` still says
  "AC-24 cannot close inside M-003 … `db.py:25-28` declares `source_type TEXT NOT NULL` with no
  CHECK". That is no longer true of the tree (`db.py:27-28` carries the CHECK); the design's risk row
  at `:54` is likewise stale. No code change is implied — documentation only.
- **F-5 (pre-existing, unchanged):** `PytestCollectionWarning` from `app/agents/test_architect.py:56`
  (a model class named `TestArchitect` in a test-imported module). Cosmetic; the suite is green.

## 5. Write boundary

Written by this attempt: `qa/07-qa-report-w2.md` (this file) and two attribute removals in
`qa/acceptance-map.json` (`due_stage` dropped from AC-19 and AC-24; every `ac_id`, `file` and
`test_name` untouched). No `app/**`, `services/**`, `tests/**`, `docs/intel/**`, `_state.md` or
feature-brief change was made by this seat; `git status --porcelain -- services/agent-orchestrator`
is clean for the files this report cites.

## 6. Assumptions

- assumption: `check_layers.py` is the module's import-invariant gate although it is in no
  `_gates.json` entry — the design NFR-5 names it (`design/00-design-plan.md:25`) and the M-003
  white-box declaration lists the Python suites only. Owner able to overturn: orchestrator.
- assumption: the scratch probe suite from the previous wave-2 attempt may be re-executed as
  evidence on unchanged bytes; `git diff a231d87aa HEAD -- services/agent-orchestrator/app` shows
  only `test_architect.py` and `db.py` changed, so the masker/router/chunker/parser bytes it exercises
  are identical. Owner able to overturn: evidence auditor.

Journal line (the QA seat's write grant for this round covers `qa/` only):

`2026-12-08  evidence(M-003): wave-2 re-run on 8e76a3809 — masker+ingestion 94 passed exit 0, architect+ingestion 93 passed exit 0 (0 xfailed), check_layers exit 0 (32 files), M-002 regression 13 passed, probe suite 34/34; AC-19 and AC-24 now Covered (real implementation + retired strict xfail), map due_stage removed on both; tally 24 covered / 0 partial / 0 gap, with 7 criteria resting on the scratch probe plus a narrower committed oracle.`
