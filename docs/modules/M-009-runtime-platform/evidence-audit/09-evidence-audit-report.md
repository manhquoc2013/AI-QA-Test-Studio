---
feature-id: M-009
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09T02:52:00Z
---
## Sampling rule
All 24 ACs graded from a check re-executed in this pass at `da8b767b8` (tree clean for `services/ crates/ apps/`); acceptance map has 24 entries and no `due_stage`. Residual risks: NFR-1 boot-level bind has no oracle (`ws_bridge` docstring :8-9 drives TestClient in-process); TM-7 redaction unproven under real uvicorn; F-029 literal file symlink needs a privileged host (junction branch exercised); ruff/clippy not installed on this box.
## Claim trace — per-AC grades
| AC | Claim | Source | Deciding assertion | Observable effect | Would fail if | Command · time | Grade |
|---|---|---|---|---|---|---|---|
| F-026-AC-1 | healthz 200, `service`, `schema_version` | w2 §2 | `oracle_gaps:46-53` asserts body fields and `SCHEMA_VERSION` | body names service, pins version | field missing or wrong version | `oracle_gaps` · 02:50:48Z | reproduced |
| F-026-AC-2 | published event reaches the socket | w2 §2 | `ws_bridge:58-66` `publish(...) == 1` and exact envelope | one frame per publish | no fan-out or wrong envelope | `ws_bridge` · 02:50:40Z | reproduced |
| F-026-AC-3 | 7 names round-trip, equal to sop.ts | w2 §2 | `ws_bridge:69-77` order+payload; `:87-96` parses `WS_EVENT_NAMES` from sop.ts (10 passed, 0 skip) | full tuple round-trips | name drift vs the UI tuple | `ws_bridge` · 02:50:40Z | reproduced |
| F-026-AC-4 | invalid name raises, no frame delivered | w2 §2 | `oracle_gaps:56-64`: raise, then the next frame is the valid event | nothing queued for the bad name | bad name forwarded | `oracle_gaps` · 02:50:48Z | reproduced |
| F-026-AC-5 | missing/wrong token → 1008, no subscription | w2 §2 | `ws_bridge:99-150`; `hardening:44-71` (foreign origin, no secret); `oracle_gaps:67-76` count 0 | close 1008, count stays 0 | token optional / leak | `ws_bridge` · 02:50:40Z, `hardening` · 02:50:42Z | reproduced |
| F-026-AC-6 | default DB path is a file, env override wins | w2 §2 | `ws_bridge:154-162` not `:memory:`, name `studio.db`, `QA_DB_PATH` override | file path, overridable | memory default / override ignored | `ws_bridge` · 02:50:40Z | reproduced |
| F-027-AC-1 | create: `P-[0-9a-f]{32}`, trim, ISO stamps, FK on | w2 §2 | `lifecycle::test_create_read_list_update_delete` | id shape, trim, stamps, FK=1 | bad id, untrimmed, FK off | `lifecycle` · 02:50:50Z | reproduced |
| F-027-AC-2 | update bumps `updated_at`, keeps `created_at` | **former gap** | `lifecycle:65-93` pins row to `2020-01-01`, re-reads, asserts bump + `created_at` kept | stale stamp would fail | no-op update keeps 2020 | `lifecycle` · 02:50:50Z | reproduced |
| F-027-AC-3 | invalid inputs raise ValueError/KeyError | w2 §2 | `lifecycle::test_validation_refuses_empty_name_and_unknown_fields` | every bad shape refused | bad input accepted | `lifecycle` · 02:50:50Z | reproduced |
| F-027-AC-4 | delete cascades runs and steps | w2 §2 | `lifecycle::test_delete_cascades_runs_and_task_steps` (0 step rows left) | children gone | orphan rows survive | `lifecycle` · 02:50:50Z | reproduced |
| F-027-AC-5 | project survives reopening; `migrate()` stays 1 | w2 §2 | `lifecycle::test_project_survives_reopening_the_file_database` | re-read after reopen | data lost / version drift | `lifecycle` · 02:50:50Z | reproduced |
| F-027-AC-6 | v0 → v1: 7 columns, PK dup, FK, CHECK | **former gap** | `lifecycle:198-205` duplicates `('R-V0',0,'DONE')` → `IntegrityError`; CHECK/FK cannot fire | key alone rejects | PK absent / dup accepted | `lifecycle` · 02:50:50Z | reproduced |
| F-028-AC-1 | crash → `FAILED`, step 2, step 4 PENDING, run row FAILED | **former gap** | `resume:81-82` stored `execution_runs.status == FAILED`, `:89` `DONE` after resume | durable row, not `RunReport` | write skipped, report green | `resume` · 02:50:57Z | reproduced |
| F-028-AC-2 | resume: skipped/executed, attempts, one row per key | w2 §2 | `resume::test_resume_skips_done_steps_and_completes_the_rest` | attempts `[1,1,2,1]`, no dup | re-run of DONE steps | `resume` · 02:50:57Z | reproduced |
| F-028-AC-3 | step keys `<run>:<NN>` reused on retry | w2 §2 | `resume::test_step_keys_are_run_scoped_and_reused_after_resume` | same key replays | new key on retry | `resume` · 02:50:57Z | reproduced |
| F-028-AC-4 | event sequence: started … completed(run_id) | w2 §2 | `resume::test_events_are_published_on_every_state_change` (4 agent.status, 4 progress) | frame order and counts | missing/extra frame | `resume` · 02:50:57Z | reproduced |
| F-028-AC-5 | cancel: steps CANCELLED, `session.error`, no revive | w2 §2 | `resume::test_cancel_marks_remaining_steps_and_publishes_session_error` | run CANCELLED, reason "cancelled" | resume revives / wrong frame | `resume` · 02:50:57Z | reproduced |
| F-028-AC-6 | unknown run → KeyError; no project → ValueError | w2 §2 | `resume:167-177` | both raises | silent acceptance | `resume` · 02:50:57Z | reproduced |
| F-029-AC-1 | schema declares exactly 7 tools, required pinned | w2 §2 | `contract_shape:32-111` set equality + required; `ipc_contract` 1 passed | constant set = schema set | extra/missing tool or param | `contract_shape` · 02:51:35Z, `ipc` · 02:50:37Z | reproduced |
| F-029-AC-2 | tools/list: schema order, ends with snapshot | w2 §2 | `tools_list:222-260` order, `required=["url"]`, description "accessibility" | 3 runner tools in order | order or params drift | `tools_list` · 02:51:34Z | reproduced |
| F-029-AC-3 | 200-node fixture capped to 150 with meta | w2 §2 | `tools_list:315-380` 150 nodes, `total_nodes 200`, `truncated true` | cap and meta correct | cap off / meta wrong | `tools_list` · 02:51:34Z | reproduced |
| F-029-AC-4 | missing url → -32602; no backend → is_error | w2 §2 | `tools_list:285-312` typed tool error, server answers after | error shape + liveness | crash or wrong code | `tools_list` · 02:51:34Z | reproduced |
| F-029-AC-5 | outside-root fixture refused, incl. symlink | **former gap** | `tools_list:439-511` link inside root → outside target; `is_error` names "outside", server alive | outside content never returned | canonical prefix check removed | `tools_list` · 02:51:34Z | reproduced |
| F-029-AC-6 | client: ValueError first, `McpToolError`, no raw HTML | w2 §2 | `client` 9 tests (blank url, declared args, error translation) | client seam closed | blank url sent / HTML returned | `client` · 02:50:58Z | reproduced |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| 8 pytest files, one `--command` call each | da8b767b8 | 02:50:37–02:50:58Z | "1 passed in 0.03s"; "10 passed in 0.93s"; "5 passed in 0.59s"; "3 passed in 0.89s"; "5 passed in 0.30s"; "3 passed in 0.11s"; "6 passed in 0.43s"; "9 passed in 0.07s" → 42 passed, 0 skipped | no | yes |
| 3 cargo targets, then `ai-kit-gate --scope white_box --module M-009` | da8b767b8 | 02:51:33–02:51:40Z | tools_contract exit 0 (31.3 s recompile, 9 `#[test]`); tools_list exit 0 (6); contract_shape exit 0 (2); full half `white_box: true`, `commands: 11`, `failed: []`, `gateFindings: []` | cargo no; full half yes (memo 24.6 min, inputs unchanged) | yes |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | QA wave-2 stage record "Changes-requested" | not an AC failure: `SEAT_MUTATION_SHADOW` — the runtime refuses that seat's Pass when an unattributable writer touches `security/06-security-review.md` in its isolated view, while the shared tree is clean at `da8b767b8`; the evidence is green and recorded | `software-project-manager` (routing) | deferred infrastructure defect; no AC action |
