# Release note — M-014

Release revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a

## Known defects

None that blocks the release: every finding raised by the security review, code review and
evidence audit during the lane was closed before the gate ran. The open residuals below are
debt recorded after those reviews; `issues/RISK-open-residuals.md` is their authoritative
register.

| ID | Severity | Item | Owner |
|---|---|---|---|
| S-2 / T-01 / T-03 | Medium | Symlink-manifest and symlink-swap controls are **unverified** on win32: `test_ext_loader.py::test_symlink_manifest_rejected` and `test_ext_permissions.py::test_symlink_swap_after_check_denied_zero_bytes` self-skip with WinError 1314 (no SeCreateSymbolicLinkPrivilege). Not proven, not failed. | qa-engineer |
| ACT-1 | Medium (design) | The extension gate is armed only by the readiness CLI (`app/main.py:52`); `generate_all` and `app/api/server.py` never call `load_extensions`, so the C6 rule gate and C7 skill gate are inert in real generation runs. Recorded as a design decision under ADR-013, but neither wired nor formally accepted as activation-address-only. | solution-designer |
| S-1 | Low | `loader._level_dirs` and `_scan` accept a linked rules/skills/mcp group directory (`is_dir()` follows links) — CWE-59 ingest provenance. | backend-developer |
| S-3 | Low | `permissions._open` falls back to `getattr(os, "O_NOFOLLOW", 0)` on win32 and does not check parent identity for a new leaf — CWE-367. | backend-developer |
| S-4 | Low | MCP `_fail` kills and closes the child before appending the `failed` row, so an unwritable audit leaves that kill unrecorded. Audit completeness only; the fail-closed direction is safe. | backend-developer |
| POST-RUN | Low | `post_run` and `write_extension_report` have no non-test caller, so the C6 provenance seam never fires. | solution-designer |
| LINT | Low | `ruff` is not installed in this sandbox, so Python lint of the new files is unverified. `check_layers` (exit 0, 88 files) and pytest are the executed gates. | CI / backend-developer |

Accepted by design, not to be fixed without a scope expansion: R8 the F-051 guard is
in-process and cannot constrain a spawned MCP child, which stays operator-trusted and opt-in;
R10 Windows stop uses `taskkill /T` on a PID snapshot with no Job Object; R9 anyone able to
write `studio.db` can drop the trigger and delete, mitigated by the per-load
`verify_triggers()` check; R11 a blocked artifact stays on disk and direct `artifact_root`
readers bypass the gate.

## Stage verdicts

| Stage | Verdict | Performed | Completed |
|---|---|---|---|
| consulting-intelligence-extractor | Ready for BA | — | 2026-12-08T12:05:32Z |
| engineering-business-analyst | Pass | dispatched | 2026-12-09T12:00:59Z |
| engineering-solution-designer | Pass | dispatched | 2026-12-09T12:11:49Z |
| utility-security-auditor-design | Pass | dispatched | 2026-12-09T12:13:52Z |
| engineering-qa-engineer-wave-1 | Pass | dispatched | 2026-12-09T12:20:25Z |
| engineering-backend-developer-wave-1 | Pass | dispatched | 2026-12-09T13:02:35Z |
| engineering-qa-engineer-wave-2 | Pass | dispatched | 2026-12-09T13:06:03Z |
| utility-security-auditor-review | Pass | dispatched | 2026-12-09T13:08:23Z |
| engineering-code-reviewer | Pass | dispatched | 2026-12-09T13:08:26Z |
| utility-evidence-auditor | Pass | dispatched | 2026-12-09T13:11:40Z |

## Gate receipts

- engineering-qa-engineer-wave-2: qa-engineer session ses_490b405bc169cc95dde7a9043870bfac1bbccf51beec1af970c9aaf0ca9c87d5 on 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
- utility-security-auditor-review: security-auditor session ses_3daa2e7146062c06c4643f50deba68f13b10a9dc5f71a516284a384c22197731 on 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
- engineering-code-reviewer: code-reviewer session ses_fae1d9a22f9bb2eaab5c20e47889d1bac3abbebe0c96d748f37e7fd52655e9a1 on 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
- utility-evidence-auditor: evidence-auditor session ses_899dedab9022709e7de084fe1b06631955ae4e5efe898b2a80be6f2911d24637 on 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
- white-box gate: ran, green — pytest services/agent-orchestrator/tests/test/test_ext_manifest.py services/agent-orchestrator/tests/test/test_ext_loader.py services/agent-orchestrator/tests/test/test_ext_permissions.py services/agent-orchestrator/tests/test/test_ext_audit.py services/agent-orchestrator/tests/test/test_ext_migration_v4.py services/agent-orchestrator/tests/test/test_ext_rule_engine.py services/agent-orchestrator/tests/test/test_ext_skill_registry.py services/agent-orchestrator/tests/test/test_ext_mcp_registry.py services/agent-orchestrator/tests/test/test_ext_hooks.py services/agent-orchestrator/tests/test/test_ext_builtin_samples.py

## Recommendations

1. Run the two symlink node ids on a POSIX runner and attach the receipt — that is the only
   way S-2 / T-01 / T-03 become proven rather than host-skipped.
2. Settle ACT-1 before any run relies on the rule gate: either call `load_extensions` from the
   run entry point (`generate_all`, `app/api/server.py`) or amend ADR-013 to state that
   activation is address-only, because the gate is currently inert outside the readiness CLI.
3. Install `services/agent-orchestrator[dev]` (ruff) in CI so lint stops being an unverified
   dimension for every lane, not only this one.
4. Reviewers should read this note together with `issues/RISK-open-residuals.md`: the engine
   regenerates the "Known defects" list from gate-blocking findings only, so residuals that
   were accepted or deferred do not appear there on their own.
