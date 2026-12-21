# RESIDUAL-hardening-status — M-031 residual register (F-104 / BR-9)

Single source of truth for the hardening residuals tracked by M-031. Reference-only
for other modules: M-019 and M-014 files are **not** edited here; H-10 stays
out-of-scope until the product owner approves it.

| id | origin | status | evidence | owner | next_action |
|---|---|---|---|---|---|
| R-1 | M-020 reopen / M-031 F-104 (OD-6) | accepted (narrowed + tested) | `crates/qa-workspace-mcp/src/main.rs:1060-1089` `write_atomic` re-check block re-opens target bytes no-follow and returns `CHECKSUM_MISMATCH`; deterministic race test `crates/qa-workspace-mcp/tests/write_atomic_toctou.rs` + `tools_contract.rs` (`QA_WORKSPACE_TEST_RACE_WRITE`, debug builds only) | workspace-mcp maintainer + product owner | Accepted risk, not closed: closing needs an OS lock (LockFileEx on Windows / flock on Unix) or openat/dir-fd relative swap, which requires relaxing std-only + `#![forbid(unsafe_code)]`; revisit only with an approved design |
| S-1 | M-020 reopen / M-031 F-104 | verified, narrowed to a documented closure route | `services/agent-orchestrator/app/mcp/provision.py`: `UV_SHA256` / `NODE_SHA256` are 64-hex pins, `_SHA256_PIN` refuses malformed pins before any network call, digest checked before extract, `.part` removed on any failure, stamp shortcut bound to both version and sha; oracle `tests/test/test_provision_hash.py` + `tests/test/test_provision_integrity.py` | mcp provisioner maintainer | Keep pins moving only with upstream release digests; a pin bump is a deliberate code change, never "latest" |
| /healthz | M-029 (reference) / M-031 F-104 | verified degraded HTTP 200 with no secret, base_url or provider id | `app/llm/factory.py` `status()` reports deleted/disabled providers as missing; `app/api/server.py` `/healthz` readiness calls it; oracle `tests/test/test_healthz_provider_state.py` covers deleted, disabled and recovered states | orchestrator api maintainer | No open action; keep the response contract free of credential fields |
| R-I | M-019 (reference only; `docs/modules/M-019-skill-packages/issues/CARRIED-findings-at-release.md:48-95`) | open | No rendered desktop UI receipt for SkillsPanel; the UI half of the M-019 finding is verified by source-text contract only — rendered receipt still missing | M-019 owner + product owner | Capture a rendered desktop UI receipt (screenshot or accessibility-tree evidence) before closing the finding |
| R-J | M-014 (reference only; `docs/modules/M-014-extension-platform/issues/RISK-open-residuals.md`) | partially closed (POSIX half closed 2026-12-14; Windows and loader parts open) | POSIX portion is closed as measured in M-014; still open: win32 junction path (no symlink privilege on the runner), connection-injected app boot loader, `rolled_back` production path only via forced report, and the HTTP `dry_run: true` case | M-014 owner + product owner | Cover win32/junction, injected loader, `rolled_back` and HTTP `dry_run` with one measured receipt, then update this row |
| H-10 | M-031 module brief / MODULE_PLAN P8 §1.4 (Tauri handshake) | out-of-scope — pending user approval | Zero code and zero spec diff: `apps/desktop-ui/src-tauri/src/lib.rs` unchanged, no challenge-response artifact added in M-031 | product owner | Await user approval (product owner) before any design or code change; until then H-10 stays out-of-scope |

## Re-verification — 2026-12-21

Sweep of every `docs/modules/*/issues/` register (goal: SDLC backlog closed):

| Register | State confirmed |
|---|---|
| M-013 `RESTORE-RELEASE-RECORDS.md` | resolved; the only open note is release-run `contract-closure` metadata, not a defect |
| M-014 `RISK-open-residuals.md` | all code findings closed; residuals accepted by design; strict-lint ruleset is an optional task only |
| M-017 `DEF-evidence-audit-worktree-blocker.md` | resolved (M-017 released) |
| M-018 `OPEN-release-blockers.md` | resolved (M-018 released) |
| M-019 `CARRIED-findings-at-release.md` | S-1 documented amendment A-1; R-I open and R-J partially closed as recorded here |
| M-020 `README.md` | ISS-001..003 closed; ISS-004 platform observation only |
| M-031 `RESIDUAL-hardening-status.md` (this file) | rows unchanged: R-1 accepted, S-1 verified, /healthz verified, R-I open, R-J partial, H-10 pending product owner |

The P7/P8 non-blocking findings found in module `security/` + `reviewer/` reports
(not previously in any `issues/` file) are now tracked per module:
`issues/RESIDUAL-p7-debt.md` under M-021, M-023, M-026, M-027 (closed 2026-12-21);
M-024, M-025, M-028, M-029, M-030, M-031 report-only residuals remain as listed in
their security/reviewer reports.
