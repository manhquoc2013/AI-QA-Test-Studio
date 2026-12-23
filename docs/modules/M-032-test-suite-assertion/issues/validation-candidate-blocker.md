# M-032 — validation-candidate blocker (shared worktree contention)

Date: 2026-12-23
Stage at block: `engineering-backend-developer-wave-1` recorded Pass (05:58/06:01Z), current-stage `engineering-qa-engineer-wave-2`.

## Symptom

- `sdlc_stage_done` for `engineering-backend-developer-wave-1` returns
  `validation_candidate.revision = null`, reason:
  "changed paths outside this lane's declared delivery keep the claim worktree from a clean commit".
- Every ready validator (`engineering-qa-engineer-wave-2`, `utility-security-auditor-review`,
  `engineering-code-reviewer`) refuses at dispatch with:
  "The claim worktree holds no clean committed validation candidate, so no validator is dispatched."

## Blocking dirty paths (other lanes, at last check)

- `services/agent-orchestrator/app/api/server.py` (held by M-033)
- `services/agent-orchestrator/app/evidence/campaign_report.py` (held by M-002/F-106)
- `services/agent-orchestrator/app/evidence/report.py` (held by M-002/F-106)
- `services/agent-orchestrator/app/repository/repository.py` (held by M-002/F-106)
- `services/agent-orchestrator/app/generator/coverage.py` (M-011/F-107 lane)
- `services/agent-orchestrator/app/generator/oracle_gen.py` (M-011/F-107 lane)
- plus other modules' `_state.md`, `docs/intel/_meta.json`, `docs/intel/_run-claim.json`, intake outcomes

## What is already delivered (clean on main)

- BA/design/threat-model docs; QA wave-1 oracle (12/12 green, c2d9b1c8c)
- Implementation `adb550a4a`: `app/suites/{__init__,router,service}.py`, `app/generator/assertions.py`,
  `pom_codegen.py`, `api_test.py`, `case.py`, `repository.add_suite_cases`, 11-value `AssertionKind`,
  slice tests (`test_suites_api.py`, `test_assertion_library.py`)
- Dev re-verification (ses_70e9e059): ruff exit 0, 26 passed across the 4 M-032 test files, check_layers OK
- Feature source-paths anchors for F-108/F-109 (2873fccb8)

## Next action

Open a clean worktree window (all other lanes' dirty source paths committed), then:
1. `sdlc_stage_done` `engineering-backend-developer-wave-1` Pass again → candidate revision is minted.
2. Dispatch the ready batch: QA wave-2, security review, code review.
3. Record those passes, run evidence-auditor, release with `ai-kit-state-recover op=released id=M-032`,
   append `docs/JOURNAL.md`.
