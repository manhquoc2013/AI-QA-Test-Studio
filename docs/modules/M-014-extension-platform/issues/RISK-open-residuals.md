# M-014 open residuals / debt register (post-release)

Release revision: `1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a` (released 2026-12-09).
The engine-generated `release/10-release-note.md` states "Known defects: None" and
"Recommendations: None recorded". That note only reflects gate-blocking findings; the
residuals below were recorded by the security review, code review and evidence audit.
This register is authoritative for them.

**2026-12-10 update:** every code item below (S-1, S-3, S-4, ACT-1, POST-RUN) is closed by
`TRI-1796870308390-3f42` — code, regression tests in `tests/test/test_ext_hardening.py`
(13 passed, 1 host-skipped) and the ADR-013 `rev5` amendment. The two rows that stay open are
verification gaps that this host physically cannot close (S-2/T-01/T-03) and the repo-wide
lint rule set (LINT).

## Verification gaps

| ID | Severity | Item | Owner | Closure |
|---|---|---|---|---|
| S-2 / T-01 / T-03 | Medium | **Closed 2026-12-14 on a POSIX runner.** Symlink-manifest and symlink-swap controls are now proven: in `python:3.12-slim` (Linux) with the repo mounted, `pytest tests/test/test_ext_loader.py::test_symlink_manifest_rejected tests/test/test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes tests/test/test_ext_hardening.py::test_s1_real_symlink_group_directory_is_rejected -q` → **3 passed** (no WinError 1314 skip). Receipt: container run of `docker run --rm -v <repo>:/w -w /w python:3.12-slim` with `pip install pytest pydantic`; the three node ids are the exact closure the original row named. The win32 junction coverage recorded on 2026-12-10 still stands for the linked-directory path. | qa-engineer | Closed — POSIX receipt recorded in this row; re-run the same three node ids on CI/Linux when one exists. |
| LINT | Low | **Closed 2026-12-10.** `pip install -e "services/agent-orchestrator[dev]"` + `ruff` 0.17.6 (the `dev` extra does not ship ruff). The rule set is now pinned in `services/agent-orchestrator/pyproject.toml` (`[tool.ruff.lint] select = ["E4","E7","E9","F"]`, with two frozen-oracle F841 ignores), so **`python -m ruff check app tests` → All checks passed (exit 0)**. What remains is a style migration, not a gate: the ambient strict ruleset (UP/BLE/SIM/ISC/RUF…) still reports pre-existing findings across out-of-scope files. | CI / backend-developer | Open one optional lint-debt task for the strict ruleset if the team wants it. |

## Code-review / security-review recommendations — closed 2026-12-10

| ID | Severity | Item | Closed by |
|---|---|---|---|
| S-1 | Low | `loader._level_dirs`/`_scan` accepted a linked `rules|skills|mcp` group directory (`is_dir()` follows links) — CWE-59 ingest provenance. | `loader.py:51 _is_link`, `:73 _linked_directory`, `:182 _level_dirs`; a linked level/group directory now yields `RejectedPlugin(reason_code="symlink_manifest", detail="linked_directory: …")` and is never scanned. Tests: `test_s1_linked_group_directory_is_rejected_not_scanned` (junction + symlink modes), `test_s1_linked_level_directory_is_rejected`, `test_s1_real_symlink_group_directory_is_rejected`. |
| S-3 | Low | `permissions._open` fell back to `getattr(os, "O_NOFOLLOW", 0)` (0 on win32) and did not check parent identity for a new leaf (CWE-367). | `permissions.py:192 _linked_parent` (lstat walk below the realpath'd scope root, refused **before** `os.open`), `:218 _linked_leaf`, `:227 _parent_identity` compared before/after creating a leaf → `parent_replaced`. Existing refusals keep their order and reason strings. Tests: `test_s3_linked_parent_is_refused_before_open`, `test_s3_linked_leaf_is_refused`, `test_s3_parent_replaced_during_create_is_refused`. |
| S-4 | Low | MCP `_fail` killed/closed the child before appending the `failed` row; an unwritable audit left that kill unrecorded. | `registry.py:362 _fail` now records state + drops tools → appends the row → `:385 _stop_child`; a failing row write still kills the child and propagates. Tests: `test_s4_failed_row_is_appended_before_the_child_is_killed`, `test_s4_unwritten_row_still_kills_the_child_and_propagates`. |
| ACT-1 | Medium (design) | The extension gate was armed only by the readiness CLI (`app/main.py:52`), so `_ACTIVE` was `None` in real generation runs and the C6 rule / C7 skill gates were inert. | `hooks.py:206 ensure_loaded` (one load per process, fail-closed via `_UnavailableAudit`), wired into `app/generator/__init__.py:114-123` and `app/api/server.py:81 _arm_extensions` (`:192` in `create_app`); no MCP child started (ADR-012). ADR-013 `rev5` documents the load address and both call sites. Tests: `test_act1_generate_all_runs_the_gate_from_an_explicit_root`, `test_act1_generate_all_without_a_tree_is_unchanged`, `test_act1_ensure_loaded_is_idempotent_per_process`, `test_act1_api_server_arms_the_gate`. |
| POST-RUN | Low | `post_run` / `write_extension_report` had no non-test caller, so the C6 provenance seam never fired. | `hooks.py:386 post_run_after_generate`, called from `app/generator/__init__.py:213` after the gate verdict; keys `run_id=<site_hash>`, `case_id=generate`, store from the caller or `QA_EVIDENCE_ROOT`. Test: `test_post_run_files_the_load_report_after_the_gate_verdict`. |

Regression suite: `tests/test/test_ext_hardening.py` (13 passed, 1 host-skipped) plus the
untouched oracle set (53 passed, 3 skipped); `check_layers` exit 0.

## Newly found during the 2026-12-10 lint run (not M-014's code)

| ID | Severity | Item | Owner |
|---|---|---|---|
| F811 / store | Medium | **Closed 2026-12-10.** `services/agent-orchestrator/app/evidence/store.py` carried duplicated `verify_bundle`, `render_report` and `_case_path` definitions (ruff F811) left by a merge in the M-013 evidence work; the dead first copy was removed (the two blocks were byte-identical) and `ruff check --select E4,E7,E9,F app/evidence/store.py` is clean, with `test_f047_evidence_v2.py` still green. | M-013 owner (evidence store) |

## Accepted residuals (by design)

| ID | Item | Decision owner |
|---|---|---|
| R8 | F-051's guard is in-process and cannot constrain a spawned MCP child; the child is operator-trusted and opt-in only. An OS sandbox would be a scope expansion. | project owner |
| R10 | Windows stop uses `taskkill /T` on a PID snapshot (no Job Object); a re-parented grandchild could survive. | solution-designer |
| R9 | Anyone who can write `studio.db` can `DROP TRIGGER` + `DELETE`; mitigation is per-load `verify_triggers()` detection. | security review |
| R11 | A blocked artifact remains on disk; direct `artifact_root` readers bypass the gate. | code-reviewer |

## Release-note correction

`release/10-release-note.md` "Known defects: None / Recommendations: None recorded" understates
the above. This file should be read with it. A future touch of the release note should carry
these residuals forward.
