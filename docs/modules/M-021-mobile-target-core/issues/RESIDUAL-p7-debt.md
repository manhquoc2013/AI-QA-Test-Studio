# M-021 — security residuals closed after release

Closure record for SEC-R-1, SEC-R-2, SEC-R-3 of `security/06-security-review.md`.
Recorded 2026-12-21; source change under intake
`docs/intel/_intake/TRI-1797851140362-03af.json`.

| ID | Finding | Closure | Evidence |
|---|---|---|---|
| SEC-R-1 | `/targets/snapshot` and `/targets/act` ran the sync adapter call on the uvicorn event loop | both handlers now `await run_in_threadpool(...)` for the core call (`app/api/targets_router.py`) | M-021 suite `test_target_adapter_core.py` |
| SEC-R-2 | `POST /targets/act` skipped project binding when `project_id` was omitted | `TargetCore.act` now requires an explicit `project_id` for a project-scoped snapshot (omitted ⇒ `INVALID_ARGS`; mismatch ⇒ `STALE_REF`); CLI passes its `--project` | `test_target_adapter_core.py` (act round-trip, cross-project `STALE_REF`) |
| SEC-R-3 | Android node extras `resource_id`/`class_name` bypassed `clean_scalar` | `envelope.sanitize_node` now runs every non-named extra scalar through `clean_scalar` (mask + strip markup) | `test_target_android.py` |

Still recorded (not code debt): out-of-security notes for code reviewer (looser
`_safe_path_segment`, `_run_allowlisted` busy-wait), live-tool coverage edges,
no advisory feed; reviewer S-8 test-only suggestion.
