---
feature-id: M-011 (F-036..F-040)
stage: code-reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-09
---

**Gates cited.** `qa/07-qa-report-w1.md` red baseline `48 failed/48` @900b17b9e; dev `48 passed/48` (`run_call_00_etn74Hnsbxu6cYhbl4py4218`) and M-006 `56 passed` (`run_call_00_95Z0d6PQq1zkHhri7DIb9156`) @1c34d7fe4; `scripts/check_layers.py` exit 0 (dev receipt). `git diff 900b17b9e..1c34d7fe4 -- tests/test/` = 9 pure additions (no deletion, tree clean), node names match `qa/acceptance-map.json`; QA's authored bytes cannot be proven identical (no hash recorded before the commit).
**Checks I ran** @1c34d7fe4 (`repro_persist.py`, real SQLite+Repository): `REPERSIST_SAME_SET binding_status='UNBOUND' script_path=None`; `SECOND_PERSIST_RAISED IntegrityError: UNIQUE constraint failed: test_stories.id`. The 48-node suite was not re-executed (cited receipts).
**Scope inspected.** Diff 900b17b9e..1c34d7fe4, 19 files. Read `app/generator/{canonical,coverage,scenario,case,script,api_test,__init__}.py`, `app/schemas/test_artifact.py`, `pom_codegen`/`test_architect` diffs, `repository.save_artifact`/`update_case_binding`/`load_tree`; oracle sampled per AC across all 8 files + `generator_fixtures.py`.

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 upsert re-enters the insert-only path / demotes BOUND | high × likely | `case.py:228,312-317`; `repository.py:162-168` | M-006-bound case is rewritten to `UNBOUND`, `script_path` NULL on the next persist (AC-19 "giữ đúng giá trị đã lưu"); a changed set (re-crawl ⇒ new site_hash ⇒ all new ids) INSERTs the fixed story id → IntegrityError after files were written (partial state; D1/R-4 holds only for an identical set) | repro above; `_story_id(project_id, case_set.project_id)` puts the project id in the site_hash slot; `save_artifact` has no OR IGNORE/upsert | derive the story id from site_hash or upsert story+scenario; never overwrite an existing BOUND status/script_path | backend-developer-w1 |
| B2 lint contract incomplete | medium × high | `scenario.py:290-309,30` | `lint()` never returns `orphan_step` (AC-9), emits off-contract `no_assertion`, never `empty_then`/`syntax`; `_DATA_SLUG` accepts uppercase so AC-11's "hoa" negative control is unimplemented | code read; oracle node asserts only `OrphanStepError` | emit exactly `{missing_trace,bad_data_tag,orphan_step,empty_then,syntax}`; lowercase-only slug | backend-developer-w1 |
| B3 BOUND scripts import a page module nothing emits | high × likely | `__init__.py:40-41,94-95`; `test_generator_script.py:299` | every generated test imports `pages.generated_page`; the oracle hand-writes that module, so in the product the suite fails at collection while `bind_report` reports bound — F-039 requires choosing the Page Object/module target | grep: only the test creates `pages/generated_page.py` | resolve the page module per flow/page and emit the page object via the frozen `generate_page_object` | backend-developer-w1 |
| R1 bind_report vocabulary drift | medium × possible | `api_test.py:250-285` | design D2 (`schema`, `"0.95"`, 5 codes) ≠ F-040 brief (`no_element…`) ≠ code (`schema_version:1`, float, `unbound_skip/assertion_shortfall/dangling_requirement_ref`) — no consumer can switch on it | design:29 vs code | designer freezes one shape; align writer and M-007/M-013 readers | engineering-solution-designer |
| R2 coverage.json duplicate count is always 0 | medium × possible | `coverage.py` render | D4 says `duplicate_targets_dropped: n`; AC-6 byte-identity vs AC-4 value conflict resolved by hardcoding 0 | code vs design:24 | design ruling; drop the field if it must stay constant | engineering-solution-designer |
| R3 dead `REASONS` tuple | low | `coverage.py:114-130` | omits `unbound_only` which the code emits; never read | code | delete or complete | backend-developer-w1 |
| R4 `site_signature` unused | low | `canonical.py` (design seam) | mandatory seam has no caller (AP-CODE-SPECULATIVE) | grep | use it in the hashed payload or delete | backend-developer-w1 |
| R5 AC-23 evidence is a stub run | medium × possible | `test_generator_script.py:264-409` | stub playwright + hand-written page app; AC-24 does prove a wrong expectation fails, but no real browser run exists | file read; QA report §4 | real-playwright run in wave 2 when the dep is available | qa-engineer |

**Verdict: Changes-requested** — B1 (data loss + IntegrityError on the only DB path), B2 (AC-9/AC-11 contract), B3 (bound scripts uncollectable in the product). Determinism (canonical JSON, sorted rows/cases, no clock/id, utf-8/newline), POM byte-freeze and the LLM-free layer invariant are sound.
**Untested edges.** `pom_codegen.py:120-220` read via diff only; canonical/coverage/api/hook test bodies sampled, not line-by-line; 48-node suite and M-006 regression not re-run by me; no real-browser execution anywhere (playwright unavailable).
