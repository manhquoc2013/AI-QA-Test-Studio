# Blocker: local provider admission exhausted — P9 optimization lanes (2026-12-23)

Status: BLOCKED on engine/provider capacity (not on code, requirements or git).

## Context

Program P9 (`docs/intel/_intake/TRI-1797929801218-4563.json`) converts the 6 optimization
objectives into 4 new modules + 7 feature lanes:

- Modules: M-032 test-suite-assertion, M-033 test-document-export, M-034 model-router, M-035 self-learning
- Features: F-105 (M-010), F-107 (M-011), F-120 (M-016), F-121 (M-020), F-122 (M-021), F-123 (M-022), F-124 (M-025)
- Plus earlier P9 lanes still in flight: M-002/F-106, M-004/F-117, M-013/F-118, M-013/F-119,
  M-028/F-125, M-029/F-126, M-030/F-127

Git metadata of the shared worktree was repaired earlier today
(`refs/heads/main` = afcf0ddf0 → rebuilt index → main now advancing normally);
JOURNAL entry committed as `9bad95803`; the ac17 test fix is on main and verified
(40 passed, receipt run_call_00_32YK2BDS44eKM8vU7F3b2694).

## Failure

After dispatching the 11 P9 optimization lanes at once, orchestrator (software-project-manager)
dispatches/resumes started failing before any provider request started:

> Subagent @software-project-manager (etc-ai/deepseek-flash) failed before producing a result
> [LLM.Error]: ProviderPhase.admission: Local provider admission exceeded
> worker_runtime.provider_admission_timeout_ms before any provider request started.
> Retry after capacity recovers, or ask the Engine operator to adjust that bound.
> Active requests retain their ownership.

Also seen: "The request sent to the AI provider was invalid." (M-034, F-121).

Dead orchestrators (state as observed 2026-12-23 ~09:00 local):
F-106, F-117, F-118, F-119, F-125, F-126, F-127, M-032, M-033, M-034, M-035,
F-105, F-107, F-120, F-121, F-122, F-123, F-124.

Resume attempts were refused (contract already settled `ready` → "Open a FRESH `task` dispatch
for this stage instead"); fresh dispatches were refused for missing intake pointer until the
literal `docs/intel/_intake/TRI-1797929801218-4563.json` was cited, then died on admission
(timeout + invalid provider request).

## What still runs

Child seats dispatched earlier (qa-engineer / solution-designer / backend-developer under the
P9 lanes) were still running and completing stages (e.g. QA wave-1 oracles authored for
F-105, F-107, F-120, F-121, F-122, F-123, F-124, M-033; backend-developer WO for F-118/F-120/F-123).

## Recovery options

1. Wait for admission capacity to recover, then re-dispatch software-project-manager per lane
   (brief must cite `docs/intel/_intake/TRI-1797929801218-4563.json`).
2. Engine operator raises `worker_runtime.provider_admission_timeout_ms`
   (currently unset → default 120000 ms; tier=confirm; applies after Engine restart)
   or lowers the number of concurrently active lanes.
3. Release the held batch `bat_b5718482fdcf88658d60622228501698fdd392d766a682ba23ea4ed2a92fbf3f`
   after predecessors are repaired.

After all lanes settle: final review against the 6 objectives, fix open issues, only then
release the new version.
