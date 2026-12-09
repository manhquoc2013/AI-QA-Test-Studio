# Dev wave 1 — runtime platform (M-009)

**Work orders delivered**
- WO-1-bridge → implemented. `server.py`: Origin allowlist gate before accept, token mandatory by default (`run()` exits 2; a boot with no secret refuses the upgrade), UTF-8 byte `compare_digest` (non-ASCII → 1008), `token=` redaction filter on `uvicorn.access`/`uvicorn.error`. `events.py`: 256-frame undelivered budget per subscription; the 257th frame drops it and its `on_overflow` hook closes the socket 1013.
- WO-2-lifecycle → implemented. `migrations.py`: each ladder step is `BEGIN IMMEDIATE … DDL … COMMIT` (DDL transactional), idle-connection precondition, wrong-shape `task_steps` at v0 rebuilt, post-DDL column assertion. `repository.py`/`queue.py`/`main.py` verified as-built — no behaviour change needed.
- WO-3-dag → implemented (verified as-built; docstring swept only).
- WO-4-snapshot → implemented (verified as-built: 7-name schema, `MAX_SNAPSHOT_NODES=150`, backend seam, client); M-008 comments swept to M-009.

**Files changed** — `app/api/server.py`, `app/api/events.py`, `app/storage/migrations.py`, `app/main.py`, `app/agents/orchestrator.py` (docstring), `crates/qa-runner-mcp/src/main.rs`, `crates/qa-core-py/src/lib.rs` (comments), plus the F-026 hardening oracle this seat authored (`tests/api/test_f026_hardening.py`, since relocated).

**Test relocation (dev-wave anchor floor, executed by qa-engineer)** — `tests/api/test_ws_bridge.py → tests/test/api/test_ws_bridge.py`; `tests/api/test_f026_hardening.py → tests/test/api/…`; `tests/api/test_f026_oracle_gaps.py → tests/test/api/…`; `tests/acceptance/test_f027_project_lifecycle.py → tests/test/acceptance/…`; `tests/acceptance/test_f027_migration_rollback.py → tests/test/acceptance/…`; `tests/test_orchestrator_resume.py → tests/test/…`; `tests/test_mcp_runner_client_snapshot.py → tests/test/…`; `tests/test_ipc_contract.py` stays at the `tests/` root and is registered as-is. `docs/intel/_gates.json` `white_box_scopes["M-009"]` now holds 11 commands on the new paths with the 6 old ones retired; the shared `white_box` list is untouched.

**Tests** — from the relocated paths, 8 files → **40 passed, 2 xpassed, 0 failed, exit 0** (`run_call_00_qdeiQv5mSzcvcUZFtW6S8023`); the two xpass are F-027's former defect markers. The five required hardening cases, run by node id pre-relocation: 5 passed, exit 0 (`run_call_00_WhBSHrysEbVq0JCABRyQ8642`), and they pass again inside the 40 above.
- `test_a_foreign_origin_is_refused_before_subscribe` — F-026 AC-1/TM-1: foreign Origin → 1008 before the upgrade, `subscriber_count == 0`; a Tauri origin still connects.
- `test_no_token_configured_refuses_the_handshake` — TM-2: no token/env refuses the upgrade; `run()` → `SystemExit(2)`.
- `test_no_secret_reaches_the_access_log` — TM-4: no `?token=` value in the formatted `uvicorn.access` record.
- `test_a_non_ascii_token_closes_with_1008` — TM-2: non-ASCII first-frame token → 1008, no subscriber.
- `test_a_stalled_subscriber_is_dropped` — TM-3: the 257th undelivered frame drops the subscriber and closes 1013 (bus and real-ASGI variants).

**Build, lint, typecheck** — pytest 40 passed / 2 xpassed (receipt above). `cargo check --all-targets` exit 0 for `qa-core-py` (673 ms) and `qa-runner-mcp` (954 ms). Python `ruff` is not installed, so no Python lint ran — absent tool, not a finding. `ai-kit-gate` is not on this seat's PATH; qa-engineer's receipt for `--scope white_box --module M-009` is exit 0, 11 commands, `pass: true` (2026-12-09T01:51:39.175Z).

**Data and contract changes** — none in shape: v1 `task_steps` columns, order and FK are byte-identical; only the ladder's transaction discipline changed. Rollback = revert `migrations.py` (v0→v1 becomes non-atomic again but stays idempotent).
**Method** — design plan (DR-4 exclusive transaction per step, DR-7 Origin→accept→token→subscribe, DR-3 bounded per-subscription queue). Rejected: token optional by default (must fail closed), rejecting an absent Origin (breaks non-browser loopback clients), silent drop with no close code.
**Open risks** — `test_f026_hardening.py` was authored here and should be adopted as an owned QA case (owner: qa-engineer). Cargo test targets stay unreachable from this seat (test_runner takes pytest/JS runners only; build/bash refuse test commands) → WO-4's 5 cargo cases rest on qa-engineer wave 1's green receipt (owner: verify). Python lint unverified (owner: environment). R-5's remaining name sweep (`test_ipc_contract.py::…six_tools…`, `tools_list.rs:2`) sits in QA-owned files (owner: qa-engineer).
**Journal for `docs/JOURNAL.md`** — `2026-12-09 — M-009 W1: WS bridge gated by Origin allowlist + mandatory first-frame token, access log redacted, 256-frame subscriber budget closing 1013; migration ladder now atomic per step and repairs a stranded v0 task_steps, so F-027's two defect markers xpass; M-009 oracles relocated under tests/test/ for the dev-wave anchor floor.`
