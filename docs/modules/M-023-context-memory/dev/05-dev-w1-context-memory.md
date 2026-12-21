# Dev wave 1 — F-080 Context Compression (M-023)

## Work orders delivered
- WO-f080-context-compression → implemented (F-080-AC-1..AC-7).

## Files changed
- `services/agent-orchestrator/app/agents/context_compression.py` (NEW): stdlib-only greedy LZ77 back-reference (`[[CTX:B:<offset>:<length>]]`, escape `[[CTX:ESC]]`, `MIN_MATCH=24`, `WINDOW=16` prefix index), placeholder/escape islands non-compressible; `compress`/`restore`/`compress_pair`/`verify`/`read_mode`, `CompressionTrace`, `CONTEXT_COMPRESSION_SETTING_KEYS` (`context_compression.mode`, enum off|lossless, default off).
- `services/agent-orchestrator/app/agents/runtime.py`: `compression_traces` (+ `compression_metrics`/`compression_decisions` aliases), `_compression_mode()` (read fault ⇒ off), per-attempt hook after M-017 signals and before charge/budget/`_ext_before_step`/adapter; fail-open fallback to masked pair with `event="compression.failed"`.
- `services/agent-orchestrator/app/api/server.py`: registers `CONTEXT_COMPRESSION_SETTING_KEYS` in `SHIPPED_SETTING_KEYS`.

## Tests owed
- Oracle (QA-owned, unchanged): `pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` (cwd `services/agent-orchestrator`) → 29 passed, receipt `run_call_00_ET_Hdb3oRTDlty06REr1TG61903`, after QA expected-red `run_call_02_KUOWoAzDjhLfmsIFq2Ta6670`; proves F-080-AC-1..AC-7.
- Regression: `pytest tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py tests/test/test_settings_api.py tests/test/test_settings_registry.py tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py tests/test/test_settings_ui_theme.py -q` → 76 passed, receipt `run_call_00_WQ0Dq8D2HWdp8Dmh3ZSD2194`.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → All checks passed (exit 0); `python scripts/check_layers.py` → OK, 138 files, imports clean (exit 0). No separate Python typecheck/build declared.

## Data and contract changes
- None persisted; additive settings key defaults to `off` (old behaviour byte-identical); `mode=off` no-op, `mode=lossless` only shortens the masked pair; rollback = set mode `off` or revert the three files.

## Method
- ADR-020 order mask → compress → budget → adapter; `WINDOW=16` is the prefix-index key length, offsets index the escaped text. Rejected: model summarization (non-deterministic, extra call), pre-mask compression (would corrupt placeholders). Thresholds from design plan OD-2.
- assumption: prefix-indexed first-occurrence lookback read from OD-2 "dict giữ vị trí đầu"; analyst/architect may overturn.

## Open risks
- Adversarial long near-matches (<24) pay a linear factor in the greedy loop; `SIMPLIFICATION:` marker at `context_compression.py` names suffix-array upgrade path (owner: engineering-backend-developer). F-081 stays deferred per analyst.

## Rework (post security + code review, TRI-1797650030486-a282)
- SR2/B1 `verify()`: imports `mask` from `app.security.secret_masker`; rejects unless `mask(out_system) == out_system and mask(out_user) == out_user` and ordered `_REDACTED_TAG_RE` (`\[REDACTED_[A-Z_]+\]`) tag lists equal originals on both sides. Counterexample `S+"postgres://[[CTX:B:0:37]]"` now falls back with `compression.failed` + baseline tokens.
- SR4/B2 `restore()`: rejects marker fields >9 digits, requires `offset + length <= len(chars)` measured before the marker's append, and caps restored output at `_MAX_RESTORE_CHARS = 4_000_000` (ValueError before any append, literals included); `restore("a[[CTX:B:0:999999999]]")` and `restore("ab[[CTX:B:0:50]]")` raise ValueError immediately.
- Decision: `compress()` now caps match length at `min(limit - index, index - source)` (non-overlapping back-references). Previously it emitted self-overlapping run markers (e.g. `x`*30 → `x[[CTX:B:0:29]]`), which cannot satisfy the strict pre-loop `offset + length <= len(chars)` bound; round-trip and marker/escape grammar are unchanged, AC-2 ratio fixture still ≤0.80.
- Optional debt cleared: `runtime.py` caps `compression_traces` at 500 entries (newest kept, mirrors `SelectionTrail(max_entries=500)`); no deferred debt for this item.
- Files: `services/agent-orchestrator/app/agents/context_compression.py`, `services/agent-orchestrator/app/agents/runtime.py`. Oracle tests untouched.
- Verification: oracle `pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` → 29 passed (`run_call_00_SqL5run0z4hFyYIdk5S96620`); regression 7 files → 76 passed (`run_call_00_q1qQ3JssS7tok5wgQ5ot7807`); scratch negative controls (verify mask-unstable, restore huge/out-of-range, round-trip) → 4 passed (`run_call_00_ET_Ny8P2ghN0NlXpdCZzTTG0634`); `python -m ruff check app tests` → All checks passed; `python scripts/check_layers.py` → OK, 138 files.
