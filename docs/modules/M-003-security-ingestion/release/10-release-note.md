# Release note — M-003

Release revision: 29726fa7abbeb84f14e5f2095ebe1e1a5fe12d56

## Known defects

Five items were open at the release revision; each is recorded here exactly as it stands in `docs/JOURNAL.md`.

| ID | Defect | Owner | Status |
|---|---|---|---|
| S-1 / R-6 | `CREATE TABLE IF NOT EXISTS` does not migrate an existing DB file: a database created before 8e76a3809 has no `source_type` CHECK constraint | M-002 F-006 | Open — not affecting today because `main.py` defaults to `:memory:` |
| S-2 | code fix landed mid-run (6a0f447b1) but the branch has no counterfactual oracle (`max_batches=99` -> 5 calls; `max_batches=0` -> `ValueError`); residual M1 open | M-004 F-013/F-015 | Open |
| R-1 (CWE-117) | `source_type` is interpolated unbounded into the exception message at `services/agent-orchestrator/app/ingestion/parsers/__init__.py:22` | WO-f011 | Open |
| R-2 (CWE-248) | `source_type` is interpolated into the exception message at `services/agent-orchestrator/app/ingestion/parsers/__init__.py:22` (a throwing `__repr__` can raise inside the constructor) | WO-f011 | Open |
| R-7 | message-only csv drift | WO-f011 | Open |

## Stage verdicts

| Stage | Verdict | Performed | Completed |
|---|---|---|---|
| consulting-intelligence-extractor | Ready for BA | — | 2026-11-30T03:09:43Z |
| engineering-business-analyst | Pass | dispatched | 2026-12-08T01:45:15Z |
| engineering-solution-designer | Pass | dispatched | 2026-12-08T02:20:39Z |
| utility-security-auditor-design | Pass | dispatched | 2026-12-08T02:01:23Z |
| engineering-qa-engineer-wave-1 | Pass | dispatched | 2026-12-08T02:14:28Z |
| engineering-backend-developer-wave-1 | Pass | dispatched | 2026-12-08T06:21:27Z |
| utility-evidence-auditor | Pass | dispatched | 2026-12-08T06:28:21Z |
| utility-security-auditor-review | Pass | dispatched | 2026-12-08T06:25:15Z |
| engineering-qa-engineer-wave-2 | Pass | dispatched | 2026-12-08T06:25:28Z |
| engineering-code-reviewer | Pass | dispatched | 2026-12-08T06:25:31Z |

## Gate receipts

- utility-evidence-auditor: evidence-auditor session ses_1985eefea73959a5282a9a90bab5f89c1a77a4cb69ce40f83860d46eb5f262fb on 29726fa7abbeb84f14e5f2095ebe1e1a5fe12d56
- utility-security-auditor-review: security-auditor session ses_acf454044ea9cc806ff8571f0bc8d7562efb91ecfb8681d96116402238c08012 on 29726fa7abbeb84f14e5f2095ebe1e1a5fe12d56
- engineering-qa-engineer-wave-2: qa-engineer session ses_2a396cd9be3aa5f953f771cae4f2145cca8db1ecce869acdca75c98f65b2d561 on 29726fa7abbeb84f14e5f2095ebe1e1a5fe12d56
- engineering-code-reviewer: code-reviewer session ses_8bbacfc602f1a20851d6c0ae0256ef7973f0d81d182cd72ac39d10a0c52b2759 on 29726fa7abbeb84f14e5f2095ebe1e1a5fe12d56
- white-box gate: ran, green — cargo check --workspace --all-targets; cargo test -p qa-supervisor --test supervisor_lifecycle; pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py; pytest services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/test/acceptance/test_f007_repository_sop.py; pytest services/agent-orchestrator/tests/test/test_secret_masker.py; pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py; pytest services/agent-orchestrator/tests/test_test_architect.py

## Recommendations

The five items above (S-1/R-6, S-2, R-1, R-2, R-7) remain open and are tracked by the named owners (M-002 F-006; M-004 F-013/F-015; WO-f011).
