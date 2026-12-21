# 05 — Dev wave 1: vision fallback (M-025)
## Work orders delivered
- WO-vision-policy → implemented (AC-1..AC-7); WO-vision-capture → implemented (AC-8..AC-13); WO-vision-guard → implemented (AC-14..AC-20); review blocker **B-1 reworked** (D2 hook contract).

## B-1 rework (code-review 08)
- `app/agents/runner_healer.py`: vision hook reads `vision_context["a11y_text"]` (legacy `text` fallback) and accepts `viewport` as `{"width","height"}` or 2-sequence, normalized to `(w, h)` for `VisionRequest`; malformed → `(300, 200)`. RESOLVED → HEALED/proposal None; refusal falls through to heal loop; no `build_patch`.
- NEW durable test `tests/test/test_runner_healer_vision_hook.py` (3 tests): D2 payload RESOLVED→HEALED without heal_provider/diff; REJECTED→existing heal loop; `a11y_matches==1` skips hook + legacy shapes parse.

## Files changed (wave 1 + rework)
- NEW source: `app/vision/{__init__,outcomes,settings,policy,png_codec,redact,capture,grounding,fallback}.py`; `app/settings/registry.py` (`SettingKey.minimum`, int→422 `out_of_range`); `app/api/server.py` (`SHIPPED_SETTING_KEYS` += `VISION_SETTING_KEYS`, `DEFAULT_SETTING_KEYS` stays `()`); `app/llm/adapter.py` (`mask_messages`, `build_vision_messages`, `chat_vision`); `app/agents/runner_healer.py` (reworked hook).

## Tests owed (cwd services/agent-orchestrator via test_runner)
- Full verify slice: `pytest tests/test/test_runner_healer_vision_hook.py tests/test/test_vision_{policy_budget,redacted_capture,zero_leak,grounding_guard}.py tests/test/test_f045_runner_healer.py -q` → **36 passed / 36, exit 0** (`run_call_00_ysWkrlLFMjx68LmkcnsD6345`).
- Rework slice alone: 24 passed / 24 (`run_call_01_6MbWjHdCj5HNjs4AKBnj3666`); f045 alone: 12 passed / 12 (`run_call_00_ET_NS90mwb4adztdaKxb77t2368`). Env fix: rebuilt shared `qa-runner-mcp` via `cargo build -p qa-runner-mcp` (CARGO_TARGET_DIR=D:\Cache\cargo-target held a binary compiled in stale worktree l-322bb0 embedding its old ipc.schema.json path).

## Build, lint and typecheck
- `cargo build -p qa-runner-mcp` → exit 0; `python -m ruff check app tests` → All checks passed (0); `python scripts/check_layers.py` → OK, 178 files (0).

## Data and contract changes
- No migration (`SCHEMA_VERSION` 7). Additive: 6 settings keys, `SettingKey.minimum`, optional `RunnerHealer.vision_locator`; rollback = revert edits + delete `app/vision/` and the new hook test.

## Method
- D1–D6 followed; rework aligned `vision_context` parsing to D2 (`a11y_text` + viewport mapping). Assumption kept: DOM tags in text are stripped (AC-8 allows; AC-19 needs RESOLVED with `<div>keep?</div>`).
- Open: review B-2 (M-023 exact-set assertion in `test_context_compression.py:976`) outside M-025 write scope → owner qa-engineer; review suggestions S-1..S-4 non-blocking.
