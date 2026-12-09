---
feature-id: M-009 (F-026, F-027, F-028, F-029)
stage: reviewer
agent: code-reviewer
verdict: Pass
revision: 1543a25d3
last-updated: 2026-12-09
---

## Gates cited
- Auditor's receipt (on `831c486d2`, `git status --porcelain -- services crates` empty): 19-command white-box gate exit 0, battery **42 passed, 0 skipped, 0 failed** (1+10+5+3+5+3+6+9), three cargo targets exit 0.
- Scoped checks I ran on this tree: `cargo check -p qa-core-py -p qa-runner-mcp --all-targets` → **exit 0** (25.4 s, compiles the new `tools_list.rs` symlink target); `python -m py_compile` over the 5 changed modules and the lifecycle/rollback/resume oracles → **exit 0**. No suite re-run — no test runner in this seat's grant (`pytest` refused as policy); the 42-pass battery is the receipt on these bytes.

## Scope inspected
This revision's whole delta, `d7b8c433..1543a25d`, is 4 test files (`tools_list.rs +93`, lifecycle `+25/−13`, rollback `−37/+20`, resume `+8`) plus docs; `git diff d7b8c433..HEAD -- services/agent-orchestrator/app crates/*/src` is empty, so the WO-1/WO-2 source hunks and their anchors still hold verbatim. Re-read every changed test body, the map rows they anchor, and the source they exercise.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| CLOSED — both oracle gaps and the xfail masking | — | `lifecycle:65-93`, `lifecycle:198-203`, `rollback:48-70` | — | AC-2 now pins the row to `2020-01-01`, re-reads, then asserts `updated_at != before` + `ISO_UTC.match` + `created_at` unchanged, so a no-op update fails; AC-6 now rejects a duplicate `('R-V0', 0, 'DONE')` (CHECK-legal, so the composite key alone rejects it); both `strict=False` markers are gone, so a regression re-FAILS instead of staying green | none | — |
| nit — map row misses the symlink oracle | low × possible | `qa/acceptance-map.json:24` | the AC-5 "kể cả qua symlink" clause is pinned by `snapshot_fixture_through_a_symlink_out_of_the_root_is_refused` but the row names only its sibling | read: the new test exists and compiles (`tools_list.rs:447-511`), the row does not point at it | add the symlink test to the F-029-AC-5 row | qa-engineer |
| nit — fix misattributed | low × rare | `test_f027_migration_rollback.py:6-16` | a future reader is told M-009-F027-01 was "fixed by QA's relocation wave"; the fix is the developer's `BEGIN IMMEDIATE` (`migrations.py:108-119`), the relocation was a byte-identical move | read of both | correct the provenance sentence | qa-engineer |
| nit — three carried from the source diff | low × possible | `server.py:201-204` vs `hardening.py:54`; `server.py:245-246`; `events.py:51-53,62-74,165-168` | (a) Origin refusal precedes `accept()`, so a real client sees a refused handshake, not `1008` — the oracle's code is TestClient-only and `server.py:14` overstates it; (b) the `_authorized` fail-closed branch is unreachable (`:205-209` already refuses); (c) `reserve/pending` and `QueueFull` are two fences for one 256-frame budget | read of each site; the security property in (a) holds (`subscriber_count == 0`) | (a) doc wording only; (b) drop or assert the invariant; (c) name the owning fence in one comment | backend-developer |
| SPEC-DRIFT F-026 | low × likely | `server.py:179-182,294-300` vs `_features/F-026-ws-bridge/feature-brief.md` (Description, In-Scope "token tuỳ chọn", AC-5 Given) | the brief still calls the token gate conditional while an owned-connection app without a secret refuses every handshake; no feature-brief change landed in this window | read of both | restate the mandatory default in the F-026 brief and lean-spec NFR-2 | business-analyst |

## Verdict
**Pass.** The source is unchanged since my first pass, so both work orders stand re-verified against `1543a25d3`: WO-1 — Origin (`server.py:200-204`) → no-secret (`:205-209`) → accept (`:210`) → token (`:211-213`) → subscribe (`:215`), every refusal `1008` before subscribe; token mandatory by default with the exemption keyed to the injected connection (`:179-182`); `run()` exits 2 (`:294-300`); filter on `uvicorn.access/error` (`:185`); non-UTF-8 token → `False` (`:247-256`); 256-frame budget → drop + `1013` (`events.py:62-74,161-174`). WO-2 — `BEGIN IMMEDIATE`…`COMMIT` per step with the bump inside (`migrations.py:108-119`), wrong-shape rebuild (`:64-69`), post-DDL assertion (`:71-75`). Both earlier oracle gaps and the xfail masking are closed by this delta; the rest is pointers, wording and provenance.

## Untested edges
- The symlink oracle pins only the refusal half — an implementation refusing every reparse point would also pass, and a positive control (in-root link to an in-root file accepted) is absent. No test boots uvicorn (`run()` is pragma-no-cover), so TM-4's filter survival and the real refusal shape rest on reasoning, not a receipt.
- `migrate()`'s idle precondition (`migrations.py:96-97`) has no oracle although all three call sites commit first (`db.py:96`, `main.py:35`, `server.py:162`); the wrong-shape `DROP` is reachable only from a shape no shipped DDL produces and cannot lose data at v0.
