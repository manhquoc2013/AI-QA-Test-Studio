# Wave 1 — adaptive reasoning (M-017)

## Rework — wave-2 review findings, disposition on the current tree
| Finding | Status | Evidence |
|---|---|---|
| F-063-AC-3 scaled half (binding base came back unscaled) | **fixed** | `runtime.py:331` now calls `ceiling_for(base, level, explicit=False)` on the binding path, so `base_max_tokens=1024` at `medium` puts **1536** on the wire, in `token_ceiling` and in the charge (`estimate + 1536`); a budget of `estimate + 1535` is refused. An explicit `max_tokens` still passes through unchanged. |
| F-063-AC-2 ceiling clause (no level ceiling without declared support) | **fixed by the same line** | the ceiling is derived from the level alone and sent regardless of `declared_efforts`; `healing.plan` with `base_max_tokens=1024` now sends 1536 while `reasoning_effort` stays withheld. |
| F-062-AC-5, F-063-AC-6, `factors[]`, `POLICY_VERSION`, preview contract, `FallbackClient`, empty declared set | **closed upstream** | verified by the wave-2 battery; the AC-5 Node case is now unskipped and green. |
| BR-062-3 / D3 | **accepted QA's ruling** | `retry_escalation` is compared against `level(attempt 1)`, not the previous attempt; the consecutive-attempt conditional is not in the code. |

## Work orders delivered
- WO-m17-b1-score → implemented (`app/agents/complexity.py`): bands 15/35/60, caps 30/20/20/12/10/14/30, `factor_breakdown` + `factor_rows` (`{signal, points, capped}`), `remap_effort`, `declared_efforts` (an empty declared set stays empty), `ceiling_for` (multipliers 1.0/1.25/1.5/2.0, 2.0× cap), `POLICY_VERSION="m017.1"`.
- WO-m17-b1-settings → implemented (`app/agents/reasoning_settings.py`, NEW): `reasoning.override` enum key, `REASONING_SETTING_KEYS`, closed `ReasoningReason` (6), `read_override` ladder project › workspace › global (skips a layer whose `resolved.source` is shallower — F-062-AC-3), `ReasoningSettingsStore.put` refusing `invalid_effort_value` before `super().put`, `parse_reason` → `UnknownReasonError`.
- WO-m17-b2-enforce → implemented (`runtime.py`, `api/reasoning_router.py` NEW, `api/server.py`, `llm/factory.py`): per-attempt `ReasoningTrace`, kill switch, preview behind the token gate (`text` 1..100k masked, optional `scope`/`scope_id`/`reason` with 422 `unknown_reason`), binding-ceiling wire/charge, `FallbackClient` declaring the intersection of both clients.
- WO-m17-f1-line → implemented: dependency-free `ReasoningStatus.tsx` + `SettingsDialog.tsx` `useReasoningOverride()` (`is_set === true`, layer from `source.scope`), rendering `"<level> · <scope>"` or the automatic copy; no select/input/toggle.

## Files changed
`app/agents/complexity.py`, `app/agents/reasoning_settings.py` (NEW), `app/agents/runtime.py`, `app/api/reasoning_router.py` (NEW), `app/api/server.py`, `app/llm/factory.py`, `apps/desktop-ui/src/components/settings/ReasoningStatus.tsx` (NEW), `apps/desktop-ui/src/components/settings/SettingsDialog.tsx`, `apps/desktop-ui/tests/reasoning_status.test.ts` (NEW). This round: `app/agents/runtime.py` only.

## Tests owed
Four reasoning files (cwd `services/agent-orchestrator`). `test_reasoning_complexity.py:39-97` and `test_test_architect.py` untouched and green.

## Build, lint, typecheck
`pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` → **51 passed, 0 failed, 0 skip, exit 0** (`run_call_00_ET_YdevSfXmEhjXscGYbxZA0278`). `python -m ruff check app tests` → **All checks passed!, no violations, exit 0**. `python scripts/check_layers.py` → **OK, 123 file(s) scanned, imports clean, exit 0**. `node --test tests/reasoning_status.test.ts tests/reasoning_settings.test.ts` → **10 pass, 0 fail, 0 skip, exit 0** (`run_call_02_92cpfRqkVKeiH91KsrzJ8567`). `ai-kit verify --as-gate --module M-017` → **would_pass: true, blocking_findings: []**, only the 6 advisory `tests_call_production` rows. `tsc --noEmit` / `npm run typecheck` still cannot start: the engine's admission gate refuses for host memory ("Free memory reads 0.5–0.6 GiB", floor 1.9 GiB) — an environment refusal, not a diagnostic; the UI sources are unchanged since the last completed run (exit 0, no violations).

## Data and contract changes
None persisted. Wire surface: `POST /reasoning/preview` (8 keys; 422 `unknown_reason`) and one settings key `reasoning.override`. Rollback: delete the router mount and the key tuple; both additive.

## Method
Design plan §2 + DR-01 OD-1..OD-4. `assumption:` a runtime with neither an explicit `max_tokens` nor a binding base keeps the wire at `None` and the charge at `estimate + 0`, so the frozen M-004 budget oracle (`test_test_architect.py:399-407`) still holds; production always resolves a binding. `orchestrator` may overturn.

## Open risks
- TM-4 (FastAPI 422 echo), N-1 (`create_app` has no `settings_store_cls`) and N-2 (`read_override`'s broad `except`) from `security/06-security-review.md` remain open, all Low and non-blocking.
