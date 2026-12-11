---
module-id: M-017
module-name: "Adaptive Reasoning"
slug: adaptive-reasoning
triage-ref: docs/intel/_intake/TRI-1796957745020-8837.json
candidate-revision: ac795467e
status: release-candidate-pending
released: false
---

# Release note — M-017 Adaptive Reasoning (F-061, F-062, F-063)

## Status: candidate complete and 19/19 green; release blocked by a cross-module red suite

## Delivered
- F-061 Complexity signals — deterministic, model-free scoring in app/agents/complexity.py:
  7 clamped signals, band boundaries 15/35/60, policy_version "m017.1",
  factors[] = {signal, points, capped}, golden vectors, no network/DB/clock/random.
- F-062 Effort policy — closed effort set and closed 6-value reason set; precedence
  kill_switch > override_project > override_workspace > override_global > retry_escalation >
  auto_complexity resolved per step; reasoning.override is a typed, scoped, non-secret settings
  key delegating to the audited SettingsStore.put; escalation clamped to one band; the Settings
  line renders a read-only "Mức suy nghĩ" value fed by the new GET /reasoning/status route,
  which resolves the row at the session's active project/workspace scope.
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
| engineering-qa-engineer-wave-2 | Pass (seat) — record refused on the workspace suite | qa/07-qa-report-w2.md |
| utility-security-auditor-review | Pass | security/06-security-review.md |
| engineering-code-reviewer | Pass | reviewer/08-review-report.md |
| utility-evidence-auditor | not run — its stage_after edge needs the QA-wave-2 record | — |
| release | not recorded | — |

## Verification (executed, candidate ac795467e / 022b9f51a)
| Command | Result |
|---|---|
| pytest test_reasoning_complexity/signals/policy/runtime.py | 53 passed, 0 failed (7 / 12 / 13 / 21) |
| node --test reasoning_settings.test.ts reasoning_status.test.ts | 13 passed, 0 failed, 0 skip |
| python -m ruff check app tests | All checks passed |
| python scripts/check_layers.py | OK, 123 files |
| npm run typecheck (tsc --noEmit) | exit 0 |
| ai-kit sdlc verify --as-gate --module M-017 --stage engineering-qa-engineer-wave-2 | refused: white_box_suite red ×3, all outside M-017 |

## Open at release
1. Workspace white-box reds owned by other lanes: `no such table: main.projects` at
   app/storage/migrations.py:366 (M-015 `_v6_app_settings` FK) and the M-012 `_v4_campaigns`
   `CREATE TABLE IF NOT EXISTS` oracle.
2. `white_box_scopes.M-017` absent from docs/intel/_gates.json in the candidate checkout
   (operator-only file). The declaration is authored on the session branch as
   `white_box_scopes.M-017` with the four pytest files and the two desktop node tests; it must
   reach the candidate tree before the gate can certify M-017 alone.
3. Rendered capture of the Settings line owned by utility-evidence-auditor (`due_stage` on the
   F-062-AC-5 rows).

## Carried recommendations (non-blocking)
- Narrow the bare except Exception in read_override/active_scope_ids (security N-2).
- settings_store_cls default on create_app (security N-1).
- RequestValidationError handler so a rejected preview body is not echoed (TM-4, Low).
- retry_escalation labelling conditional on the band rising; clamp band from attempt 1 (R2/R3).
- AgentRuntime.preview() factors shape alignment (cosmetic).

## Rollback
Additive change: two new modules (app/agents/reasoning_settings.py, app/api/reasoning_router.py),
one new UI component, one registry key with no default, wiring in runtime.py/factory.py/server.py.
`git revert ac795467e..022b9f51a` returns the tree to M-004/M-016 behaviour; SCHEMA_VERSION stays 6
and WS_EVENT_NAMES stays 8, so no data rollback is required.
