---
feature-id: M-022
stage: engineering-code-reviewer
module: M-022 Desktop App Target
verdict: Pass
---

# Code Review — M-022 Desktop App Target

## Scope reviewed

Commit `1da95b660b65388a506c4fac1d0d3411bb3af38f` (6 files, +2040/−17) in full:
`app/targets/desktop.py` (new), `app/targets/core.py`,
`app/evidence/store.py`, `app/campaigns/service.py`,
`tests/test/test_target_desktop.py`, `tests/test/test_target_desktop_evidence.py`.

Scope confirms:
- No Rust change and `ipc.schema.json` untouched;
- No schema migration (schema remains v9, no new `_LADDER` step);
- No new runtime dependency;
- No code copied from `knowledges/` (D-10);
- No vision/screenshot-as-decision source (ADR-003); a11y tree only;
- Evidence profile/constants for web/android/ios unchanged.

## Prior findings

The earlier AC-1/AC-2 findings raised during verify (missing/non-runnable
`agent-desktop` binary not mapping to `TOOL_UNAVAILABLE` on both snapshot and act;
`TargetCore.act` lacking the opt-in `TARGET_DISABLED` gate) are **closed in rework**:
`_usable_executable` + `Popen` `OSError` mapping and the `act` opt-in gate are present
in source, and the four added tests (`test_ac2_probed_missing_or_non_executable_path_tool_unavailable_503`,
`test_ac2_act_missing_binary_tool_unavailable_503_zero_spawn`,
`test_ac2_spawn_oserror_maps_to_tool_unavailable_503`,
`test_ac1_core_act_refuses_when_targets_enabled_revoked_zero_spawn`) pass in the
18-test suite.

## Findings

| severity | path | note | owner |
|---|---|---|---|
| non-blocking | `docs/modules/M-022-desktop-target/_features/F-079-desktop-evidence-checks/feature-brief.md` AC-8 | Literal `SCHEMA_VERSION == 7` / no `_LADDER >= 8` wording predates repo v9. Operative invariant "F-079 adds no migration" holds (stays 9, no new step). Recommend amending the AC-8 literal to the current schema version. | business-analyst |
| non-blocking | `app/targets/desktop.py` `_usable_executable` | `tool_probe` path on Windows should reject non-PE placeholders (e.g. `.sh` fixture) consistently; current tests cover missing/non-runnable paths. Note the Windows non-PE tool_probe mapping for the next iteration. | backend-developer |

No blocking findings.

## Verdict

**Pass** on `1da95b660b65388a506c4fac1d0d3411bb3af38f` — prior AC-1/AC-2 findings
closed, scope boundaries respected, non-blocking observations only.
