# Assessment snapshot — full-system-review-20261217

Campaign key: `full-system-review-20261217` (work_stream `test-campaign/full-system-review-20261217`,
routing record `docs/intel/_intake/LANE-1797469483497-c892.json`, lane `test-studio`, dispatch_target `test-manager`).

## Intake read (2026-12-17)

| Fact | Value |
|---|---|
| Workspace | `D:\Works\Tools\AI-QA-Test-Studio` — monorepo Python FastAPI orchestrator + Rust workspace (4 crates) + Tauri v2/React desktop UI |
| HEAD / branch (per brief) | `15f0184d6`, `main` |
| Test Studio suite | canonical `docs/intel/_tests/suite.json`, revision 18; scope is existing M-002 / M-020 UAT campaigns (unrelated to this repo-gate campaign) |
| Stamped results / live claims | `_results/` has no suite.json (no stamped latest results); `_claims/suite.json` has `claims: {}` (no live lease) |
| Run history | `_runs/` holds the earlier M-020 UAT campaign records (2026-12-12); no run for this campaign |
| Target of this campaign | repository source itself (Python tests via pytest, Ruff, layer check, Cargo fmt/clippy/test, desktop UI typecheck/node --test/build) — no browser/URL target |
| Environment | local checkout (`D:\Works\Tools\AI-QA-Test-Studio`); `apps/desktop-ui/node_modules` present; managed `test-environment` not used (not a web target) |
| Control input | `docs/MASTER_SPECIFICATION.md`, `docs/MODULE_PLAN.md`, feature briefs under `docs/modules/M-NNN-*/` |
| Prior context | `ra-soat-logic-toan-he-thong-2026-12-15.md` (logic review + fixes landed 2026-12-15), `docs/JOURNAL.md` entries at 2026-12-15 (v1.1.0 closed on `743b6105f`) |

## Risk rating (impact × likelihood → tier)

This campaign tests the whole repository, so tiers are per test layer/area rather than per new feature.

| Area | Impact if it fails | Likelihood | Tier | Reason |
|---|---|---|---|---|
| Security & secret masking (`app/security/**`, SecretMasker, leak scan) | High — zero-leak outbound (KB-006/ADR-006) is a hard security duty | Medium — rewritten 2026-12-15 | **High** | Secret leak to LLM/DB/logs is irreversible |
| Storage / transactions / SQLite (`app/storage/**`, `app/repository/**`, F-005/F-006/F-027) | High — data loss / corruption; single-writer queue is a core invariant | Medium — many recent SQL/migration changes | **High** | Persisted data loss and migration rollback failures |
| Orchestrator run state machine & campaign verdict (`app/agents/orchestrator.py`, `app/campaigns/**`) | High — wrong DONE/PASS verdicts, CANCELLED overwritten | Medium — changed 2026-12-15 | **High** | Wrong verdict misreports test results |
| MCP policy / connections / tool calling (`app/mcp/**`, `app/extensions/**`) | High — command execution, consent bypass, audit gap | Medium — security-sensitive, recently changed | **High** | Unconsented MCP spawn / policy bypass |
| Rust MCP servers (`crates/qa-runner-mcp`, `qa-workspace-mcp`, `qa-core-py`, `qa-supervisor`) | High — IPC/JSON/argv parsing, process lifecycle, path safety | Medium — fixes landed 2026-12-15 | **High** | Panic/UTF-8 mojibake/orphan process/PID misuse |
| API error paths & settings validation (`app/api/**`, `app/settings/**`) | Medium — 4xx vs 500, validator drift | Medium | **Medium** | User-visible errors; validated by existing suites |
| Desktop UI state & contracts (`apps/desktop-ui/src/**`, tests) | Medium — config center, focus, token contracts | Medium | **Medium** | UI regressions caught by node --test/typecheck/build |
| Generator / explorer / evidence / data (`app/generator/**`, `app/explorer/**`, `app/evidence/**`, `app/data/**`) | Medium — artifact correctness, evidence integrity | Low–Medium | **Medium** | Covered by existing unit/acceptance tests |
| Lint / layer invariants / build (`ruff`, `check_layers`, `cargo fmt/clippy`, `tsc`, `vite build`, `check-tokens`) | Medium — gate hygiene, layer boundary violations | Low | **Medium** | Cheap full-coverage gates |

## Coverage axes

| Axis | Target | How measured |
|---|---|---|
| Item | every existing test file + new cases for identified gaps | exact-file test runs with exit code and counts |
| Feature | in-scope modules M-001..M-020 against `MASTER_SPECIFICATION.md` / `MODULE_PLAN.md` / feature briefs | requirement-to-test cross-check by layer explorers |
| Risk | High-tier areas (security, storage/transactions, orchestrator state, MCP/extensions, Rust IPC/supervisor) carry boundary + negative probes | new tests authored for gaps, existing suites mapped |
| Change (regression) | whole repo at HEAD `15f0184d6` (all gates + smoke) | full gate table PASS/FAIL |

## Environments / commands

- Python: cwd `services/agent-orchestrator`, direct exact-file `python -m pytest tests/.../test_x.py -q` (no aggregate script); `python -m ruff check app tests`; root `python scripts/check_layers.py`.
- Rust: root `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace` (fallback to exact `--test <target>` if the scope parser refuses).
- UI: cwd `apps/desktop-ui`, `npm run typecheck`, `node --test <exact test files>`, `npm run build`.
- Constraint: **no product source edits** (`app/**`, `crates/*/src/**`, `apps/desktop-ui/src/**`); test files only.

## Progress

1. intake — done
2. baseline gates on HEAD (python pytest exact files, ruff, check_layers, cargo fmt/clippy/test, UI typecheck/node --test/build) — pending
3. coverage review against MASTER_SPECIFICATION.md + MODULE_PLAN.md + feature briefs — pending
4. add missing tests (test files only) and run them — pending
5. defect triage + defect flow handoff — pending
6. final report — pending

## Latest statuses (stamped, per case)

No stamped Test Studio suite results for this campaign. Gate results appended below as layers complete.
