---
feature-id: F-106
module-id: M-002
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer-wave-2
verdict: Pass
wave: 2
revision: 297929bb2ab174010094fb33f6ae4fd5c6cd01fa
canonical-report: docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/qa/07-qa-report-w2.md
---

# QA Wave-2 Report — F-106 TestSuite Storage & Schema v10 (M-002)

This path (`08-qa-report-w2.md`) is the alias named by the task header; the canonical report ordered by the dispatch note is `qa/07-qa-report-w2.md` (same content, same receipts).

## Receipts

| Gate | cwd | Command | Receipt | Result |
|---|---|---|---|---|
| AC-20..AC-26 exact-file oracle | `services/agent-orchestrator` | `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` | `run_call_00_zPsEvQyUNd1NKtu5pmSG7570` | 18 passed / 18 total, exit 0 |
| AC-24 14 pinned files | `services/agent-orchestrator` | `pytest tests/test/test_agent_profiles.py … test_vision_grounding_guard.py -q` (14 files) | `run_call_01_UY1KE9rgbnX5Bg9xot181621` | 96 passed / 96 total, exit 0 |
| Python lint | `services/agent-orchestrator` | `python -m ruff check app tests` | lint exit 0 | All checks passed! |
| Layer invariant | repo root | `python scripts/check_layers.py` | exit 0 | OK — 235 files, imports clean |

QA-owned oracle edits on the candidate: `_git_blob_sha1` CRLF→LF normalisation in `test_suite_migration_v10.py`; new `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row` and `test_ac21_explicit_suite_id_is_trimmed` in `test_suite_storage.py`. No product source edited.

AC-25 frozen-surface: F-106 commits (`3855b480b`, `0d3ca18b1`, `67391f2aa`) touch only migrations/repository/sop models, 14 head-10 pin tests and F-106 docs; no `/suites` route, generator, LLM, `test_artifact.py`, UI or crates change from F-106.

## Acceptance map

Module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` append (AC-20..AC-26) was refused by this session's write guard (declared output is feature-scoped); 7 rows are ready in the feature `qa/acceptance-map.json` for a module-scoped append.

## Verdict — Pass
