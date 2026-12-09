# M-014 open residuals / debt register (post-release)

Release revision: `1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a` (released 2026-12-09).
The engine-generated `release/10-release-note.md` states "Known defects: None" and
"Recommendations: None recorded". That note only reflects gate-blocking findings; the
residuals below were recorded by the security review, code review and evidence audit and
are open debt. This register is authoritative for them.

## Verification gaps

| ID | Severity | Item | Owner | Closure |
|---|---|---|---|---|
| S-2 / T-01 / T-03 | Medium | Symlink-manifest and symlink-swap controls are **unverified** on this host: `test_ext_loader.py::test_symlink_manifest_rejected` and `test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes` self-skip with WinError 1314 (no SeCreateSymbolicLinkPrivilege). Not proven, not failed. | qa-engineer | Run both node ids on a POSIX runner and attach the receipt. |
| LINT | Low | `ruff` is not installed in the sandbox; Python lint of the new/changed files is unverified. `check_layers` (exit 0, 88 files) and pytest are the executed gates. | CI / backend-developer | Install `-e "services/agent-orchestrator[dev]"` or run ruff in CI. |

## Code-review / security-review recommendations (non-blocking, open)

| ID | Severity | Item | Owner |
|---|---|---|---|
| S-1 | Low | `loader._level_dirs`/`_scan` accept a linked `rules|skills|mcp` group directory (`is_dir()` follows links) — CWE-59 ingest provenance. | backend-developer |
| S-3 | Low | `permissions._open` falls back to `getattr(os, "O_NOFOLLOW", 0)` on win32 and does not check parent identity for a new leaf (CWE-367). | backend-developer |
| S-4 | Low | MCP `_fail` kills/closes the child before appending the `failed` row; an unwritable audit leaves that kill unrecorded (audit completeness only; fail-closed direction is safe). | backend-developer |
| ACT-1 | Medium (design) | The extension gate is armed only by the readiness CLI (`app/main.py:52`); `generate_all` and `app/api/server.py` do not call `load_extensions`, so `_ACTIVE` is `None` in real generation runs and the C6 rule / C7 skill gates are inert there. Wire the load into the run entry point or record an address-only activation decision. | solution-designer (ADR-013) |
| POST-RUN | Low | `post_run` / `write_extension_report` has no non-test caller — the C6 provenance seam never fires. | solution-designer |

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
