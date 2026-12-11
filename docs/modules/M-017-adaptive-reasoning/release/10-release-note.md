---
module-id: M-017
module-name: "Adaptive Reasoning"
slug: adaptive-reasoning
triage-ref: docs/intel/_intake/TRI-1796957745020-8837.json
candidate-revision: 022b9f51a
status: release-candidate-pending
released: false
---

# Release note — M-017 Adaptive Reasoning (F-061, F-062, F-063)

## Status: candidate signed through code review; release pending two operator actions

## Delivered
- F-061 Complexity signals — deterministic, model-free scoring in app/agents/complexity.py:
  7 clamped signals, band boundaries 15/35/60, policy_version "m017.1",
  factors[] = {signal, points, capped}, golden vectors, no network/DB/clock/random.
- F-062 Effort policy — closed effort set and closed 6-value reason set; precedence
  kill_switch > override_project > override_workspace > override_global > retry_escalation >
  auto_complexity resolved per step; reasoning.override is a typed, scoped, non-secret settings
  key delegating to the audited SettingsStore.put; escalation clamped to one band; the Settings
  line renders a read-only "Mức suy nghĩ" value fed by the new GET /reasoning/status route.
- F-063 Enforcement & explainability — reasoning_effort reaches the wire only for providers that
  declare support; the level-scaled ceiling reaches the wire, the trail and the charge; explicit
  max_tokens is forwarded unchanged; POST /reasoning/preview is token-gated, masks input and
  refuses an out-of-set reason with 422 unknown_reason; ReasoningTrace keeps (step_key, level,
  score) at indices 0/1/2.

## Stage verdicts
| Stage | Verdict | Artifact |
|---|---|---|
| engineering-business-analyst | Pass | ba/00-lean-spec.md |
| engineering-solution-designer | Pass | design/00-design-plan.md (+ DR-01) |
| utility-security-auditor-design | Pass | security/03-threat-model.md |
| engineering-qa-engineer-wave-1 | Pass | qa/07-qa-report-w1.md |
| engineering-backend-developer-wave-1 | Pass | dev/05-dev-w1-adaptive-reasoning.md |
| engineering-qa-engineer-wave-2 | Changes-requested (deferred) | qa/07-qa-report-w2.md |
| utility-security-auditor-review | Pass | security/06-security-review.md |
| engineering-code-reviewer | Pass | reviewer/08-review-report.md |
| utility-evidence-auditor | not run | — |
| release | not recorded | — |

## Verification (executed)
| Command | Result |
|---|---|
| pytest test_reasoning_complexity/signals/policy/runtime.py (4 files) | 51 passed, 0 failed (QA wave 2 on 1fcf35bda; 46+ on later bytes) |
| node --test reasoning_settings.test.ts reasoning_status.test.ts | 10 passed, 0 failed, 0 skip |
| python -m ruff check app tests | All checks passed |
| python scripts/check_layers.py | OK, 123 files |
| ai-kit-gate --module M-017 --scope white_box | FAIL — 1 red command outside M-017 (migrations.py:366, no such table: main.projects) |

## Open at release
1. `white_box_scopes.M-017` missing in docs/intel/_gates.json (operator-only file).
2. QA wave-2 Pass not recorded on 022b9f51a; the seat is unavailable (cooldown).
3. F-062-AC-5 end-to-end cases still to be added by qa-engineer (product behaviour is fixed
   and committed in 022b9f51a: GET /reasoning/status + Settings line consumption).
4. npm run typecheck: host-memory admission gap (0.6–1.7 GiB free vs 1.9 GiB floor); last
   completed run exit 0.

## Carried recommendations (non-blocking)
- Narrow the bare except Exception in read_override/active_scope_ids (security N-2).
- settings_store_cls default on create_app (security N-1).
- RequestValidationError handler so a rejected preview body is not echoed (TM-4, Low).
- retry_escalation labelling conditional on the band rising; clamp band from attempt 1 (R2/R3).
- Replace remaining source-regex UI oracles with a stubbed-fetch exercise.

## Rollback
Additive change: two new modules (app/agents/reasoning_settings.py, app/api/reasoning_router.py),
one new UI component, one registry key with no default, wiring in runtime.py/factory.py/server.py.
`git revert 022b9f51a` returns the tree to M-004/M-016 behaviour; SCHEMA_VERSION stays 6 and
WS_EVENT_NAMES stays 8, so no data rollback is required.
