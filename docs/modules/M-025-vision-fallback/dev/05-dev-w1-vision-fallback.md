# 05 — Dev wave 1: vision fallback (M-025)
## Work orders delivered
- WO-vision-policy → implemented (AC-1..AC-7); WO-vision-capture → implemented (AC-8..AC-13); WO-vision-guard → implemented (AC-14..AC-20); review blocker **B-1 reworked** (D2 hook contract); white-box gate fix: `test_f045_runner_healer.py:383` canary run_id uniquified (`RUN-CANARY-{uuid4}`), assertions unchanged.

## B-1 rework (code-review 08)
- `app/agents/runner_healer.py`: vision hook reads `vision_context["a11y_text"]` (legacy `text` fallback) and accepts `viewport` as `{"width","height"}` or 2-sequence, normalized to `(w, h)` for `VisionRequest`; malformed → `(300, 200)`. RESOLVED → HEALED/proposal None; refusal falls through to heal loop; no `build_patch`.
- NEW durable test `tests/test/test_runner_healer_vision_hook.py` (3 tests): D2 payload RESOLVED→HEALED without heal_provider/diff; REJECTED→existing heal loop; `a11y_matches==1` skips hook + legacy shapes parse.

## Files changed (wave 1 + rework + gate fix)
- NEW source: `app/vision/{__init__,outcomes,settings,policy,png_codec,redact,capture,grounding,fallback}.py`; `app/settings/registry.py` (`SettingKey.minimum`, int→422 `out_of_range`); `app/api/server.py` (`SHIPPED_SETTING_KEYS` += `VISION_SETTING_KEYS`, `DEFAULT_SETTING_KEYS` stays `()`); `app/llm/adapter.py` (`mask_messages`, `build_vision_messages`, `chat_vision`); `app/agents/runner_healer.py` (reworked hook); `tests/test/test_f045_runner_healer.py` (unique canary run_id only).

## Tests owed (cwd services/agent-orchestrator via test_runner)
- Full verify slice: `pytest tests/test/test_runner_healer_vision_hook.py tests/test/test_vision_{policy_budget,redacted_capture,zero_leak,grounding_guard}.py tests/test/test_f045_runner_healer.py -q` → **36 passed / 36, exit 0** (`run_call_00_ysWkrlLFMjx68LmkcnsD6345`).
- White-box declared command from workspace root, run twice back-to-back: `pytest -q services/agent-orchestrator/tests/test/test_runner_healer_vision_hook.py services/agent-orchestrator/tests/test/test_f045_runner_healer.py` → **15 passed / 15, exit 0** (`run_call_00_6d8tzr5FpJeUbZZpmMIs2400`) and **15 passed / 15, exit 0** (`run_call_00_ET_oU36qACnAGvRs9SP1xMO3851`, fresh); `ruff check` on the edited test → All checks passed (0).

## Build, lint and typecheck
- `cargo build -p qa-runner-mcp` → exit 0 (rebuilt shared binary compiled in stale worktree l-322bb0); `python -m ruff check app tests` → All checks passed (0); `python scripts/check_layers.py` → OK, 178 files (0).

## Data and contract changes
- No migration (`SCHEMA_VERSION` 7). Additive: 6 settings keys, `SettingKey.minimum`, optional `RunnerHealer.vision_locator`; rollback = revert edits + delete `app/vision/` and the new hook test.

## Method
- D1–D6 followed; rework aligned `vision_context` parsing to D2 (`a11y_text` + viewport mapping). Assumption kept: DOM tags in text are stripped (AC-8 allows; AC-19 needs RESOLVED with `<div>keep?</div>`).
- Open: review B-2 (M-023 exact-set assertion in `test_context_compression.py:976`) outside M-025 write scope → owner qa-engineer; review suggestions S-1..S-4 non-blocking.
