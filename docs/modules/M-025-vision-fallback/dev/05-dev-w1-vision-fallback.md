# 05 — Dev wave 1: vision fallback (M-025)
## Work orders delivered
- WO-vision-policy → implemented (AC-1..AC-7); WO-vision-capture → implemented (AC-8..AC-13); WO-vision-guard → implemented (AC-14..AC-20)

## Files changed
- NEW durable source: `services/agent-orchestrator/app/vision/{__init__,outcomes,settings,policy,png_codec,redact,capture,grounding,fallback}.py`
- `app/settings/registry.py` (`SettingKey.minimum`; int → 422 `out_of_range`); `app/api/server.py` (`SHIPPED_SETTING_KEYS` += `VISION_SETTING_KEYS`, `DEFAULT_SETTING_KEYS` stays `()`); `app/llm/adapter.py` (`mask_messages`, `build_vision_messages`, `chat_vision`; chat uses `mask_messages`); `app/agents/runner_healer.py` (optional `vision_locator` hook; no `build_patch` in `app/vision/`)

## Tests owed (QA-owned; executed via test_runner, cwd services/agent-orchestrator)
- `pytest tests/test/test_vision_{policy_budget,redacted_capture,zero_leak,grounding_guard}.py -q` → **21 passed / 21 total, exit 0** (`run_call_00_2ngK9GAKYDUPNIAddoaF8784`), after qa-engineer corrected the 4 oracle defects (OA-1..OA-4); red baseline was `run_call_01_RNX6IfC6ejBV3BSNwhKt8830` (14P/7F).
- Neighbour regression (pre-oracle-fix tree): `test_settings_registry/resolve/api.py` pass; `test_llm_factory, test_review_llm_agent_fixes, test_mcp_tool_calling, test_tool_call_wiring` → 63 passed (`run_call_00_DFc72Gi3pPSBJ8WQGOM10057`). `test_f045_runner_healer.py`: 9 env failures (sidecar points to stale worktree, missing `ipc.schema.json`); hook inert with `vision_locator=None`.

## Build, lint and typecheck
- `python -m ruff check app tests` → All checks passed (0); `python scripts/check_layers.py` → OK, 178 files (0).

## Data and contract changes
- No migration (`SCHEMA_VERSION` stays 7). Additive: 6 settings keys, `SettingKey.minimum`, optional `RunnerHealer.vision_locator`; rollback = revert additive edits + delete `app/vision/`.

## Method
- D1–D6 followed: stateless gate over `vision_traces`; ≤1 row/attempt, RESOLVED only after row commit; redaction fail-closed; hit-test element via `selector_matches`. Assumption: DOM tags in text are stripped (AC-8 allows; AC-19 needs RESOLVED with `<div>keep?</div>`).

## Open risks (owner)
- none blocking wave 1; `test_f045_runner_healer.py` environment sidecar-path failures pre-date this change (owner qa-engineer/verify).
