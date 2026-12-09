---
feature-id: M-009 (F-026, F-027, F-028, F-029)
stage: reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-09
---

## Gates cited
- QA w1 `ai-kit-gate --scope white_box --module M-009` → exit 0, `pass: true`, 11 commands, `2026-12-09T01:51:39.175Z`; dev's final exact-path run, 8 files → **40 passed, 2 xpassed, 0 failed, exit 0** (`run_call_00_C8lLAxGFZW4cqbqtBRXA5928`).
- `git status --porcelain` shows no change under `services/**` or `crates/**` → the receipt postdates the source; the 11 `white_box_scopes.M-009` commands (`_gates.json:17-28`) name files that exist and are exactly the 7 files `qa/acceptance-map.json` maps (24 AC rows).
- Scoped checks I ran on this tree: `cargo check -p qa-core-py -p qa-runner-mcp --all-targets` → exit 0 (445 ms); `python -m py_compile` over the 5 changed modules and the 7 oracles → exit 0. No suite re-run — this seat's grant has no test runner (`pytest` refused as policy); QA w2 on this revision is due at the release join.

## Scope inspected
All hunks of `7d69abd83..d7b8c43` in `app/api/server.py`, `app/api/events.py`, `app/storage/migrations.py`, `app/main.py`, `app/agents/orchestrator.py`, `crates/qa-core-py/src/lib.rs`, `crates/qa-runner-mcp/src/main.rs`, and the 7 relocated oracles — no sampling. Cross-read (unchanged): `repository.py`, `storage/db.py`, `_gates.json`, F-026/F-027 briefs. `main.py`, `orchestrator.py` and both crate hunks are docstring/comment-only (`M-008`→`M-009`): no behaviour change.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| AP-ORACLE-GAP F-027-AC-2 | medium × possible | `tests/test/acceptance/test_f027_project_lifecycle.py:65-71` | a regression that stops rewriting `updated_at` passes the mapped oracle; BR-3's `%Y-%m-%dT%H:%M:%SZ` clock also makes a same-second update store an identical value, so AC-2's "bump" is unobservable even when correct | oracle asserts name/workspace_path/target_url/created_at only; the code does write it (`repository.py:692,695`), stamped second-granular (`repository.py:29-30`); `grep updated_at tests/` finds only fixed-value INSERTs | assert `updated_at` after a clock advance (patch `_utcnow`) or `>= created_at`; BA rewords "bump" against BR-3 granularity | qa-engineer (oracle), business-analyst (AC wording) |
| AP-ORACLE-GAP F-027-AC-6 | medium × rare | `tests/test/acceptance/test_f027_project_lifecycle.py:152-183` | the AC's "PK rejects a duplicate row" clause has no oracle of its own | the CHECK case inserts `step_index 1` (no key clash), the FK case an orphan; PK presence is proven only transitively — `ON CONFLICT(run_id, step_index)` (`repository.py:793`) plus the zero-duplicate assertion (`test_orchestrator_resume.py:93-97`), which fails if the composite PK is absent | add `INSERT … ('R-V0', 0, …)` → `IntegrityError` | qa-engineer |
| nit — Origin close code | low × possible | `app/api/server.py:201-204` vs `test_f026_hardening.py:54` | `close()` before `accept()` sends no close frame, so a real client sees the handshake refused (HTTP), not `1008`; the oracle's code is TestClient-only | read: no accepted socket ⇒ no WS close frame reaches the network; the security property holds and the test also asserts `subscriber_count == 0` | reword `server.py:14`/design "closed with 1008 before the upgrade" → "handshake refused"; keep the code (accept-then-close would be weaker) | backend-developer (doc only) |
| nit — dead fail-closed branch | low × rare | `app/api/server.py:245-246` | unreachable: `:205-209` already refuses `auth_required and not auth_token`, and `""` is falsy, so `_authorized` always holds a non-empty `expected` | read of both call sites | drop the branch or assert the invariant | backend-developer |
| nit — two fences, one bound | low × possible | `app/api/events.py:51-53,62-74,165-168` | `reserve/pending` and `Queue(maxsize)/QueueFull` enforce the same 256-frame budget; a later edit to one silently diverges (bus path uses `reserve`, socket path `QueueFull`) | `hardening:123-137` proves `reserve` fires when the loop is starved; `_offer` still needs its `QueueFull` branch | one comment naming the owning fence, or drop `reserve` and re-verify the bus scenario | backend-developer |
| SPEC-DRIFT F-026 | low × likely | `server.py:179-182,294-300` vs `_features/F-026-ws-bridge/feature-brief.md` (Description, In-Scope "token tuỳ chọn", AC-5 Given) | the brief still calls the token gate conditional while an owned-connection app without a secret refuses every handshake | read of both; DR-7 records the deliberate strengthening | restate the mandatory default in the F-026 brief and lean-spec NFR-2 | business-analyst |

## Verdict
**Pass.** WO-1 as specified — Origin (`server.py:200-204`) → no-secret (`:205-209`) → accept (`:210`) → token (`:211-213`) → subscribe (`:215`), every refusal `1008` before subscribe with `subscriber_count == 0`; token mandatory by default, exemption keyed to the injected connection (`:179-182`), `run()` exits 2 (`:294-300`); filter installed (`:185`); non-UTF-8 / non-string token → `False` (`:247-256`); 256-frame budget → drop + `1013` (`events.py:62-74,161-174`). WO-2 as specified — `BEGIN IMMEDIATE`…`COMMIT` per step with the version bump inside (`migrations.py:108-119`), wrong-shape rebuild (`:64-69`), post-DDL column assertion (`:71-75`), idle-connection precondition (`:96-97`). The five remaining rows are coverage or wording, not wrong shipped behaviour, so none blocks.

## Untested edges
- No test boots uvicorn (`run()` is pragma-no-cover): TM-4 filter survival through uvicorn's own logging config, and the refusal shape a network client actually receives, are unexercised outside TestClient (owner qa-engineer).
- `migrate()`'s idle precondition has no oracle though all three call sites commit first (`db.py:96`, `main.py:35`, `server.py:162`); the wrong-shape `DROP` is reachable only from a shape no shipped DDL produces (v0→v1 is one atomic `CREATE`), and cannot lose data at v0 because any writer also bumped `user_version`. All code claims rest on reads plus QA's receipt on this byte-identical tree.
