# M-019 — Wave-2 verification battery (QA report)

## Grade 8 — `9493bf1dd188d24abcbccd7c7c08c5e56877a877`

**Source revision:** `9493bf1dd188d24abcbccd7c7c08c5e56877a877` (production `a0e0ec81d`); stage re-queued after rollback.
**Author:** qa-engineer (wave 2) — sole owner of the suite run on this revision.
**Scope:** 17 ACs of F-067/F-068/F-069, the SEC-1/2/3 oracles, the eight `/skills` routes, the UI halves of AC-1/AC-7/AC-9.

## 1. Result

**Changes-requested.** The battery is green except one oracle: `test_ac10_uninstall_writes_exactly_one_audit_row` is **red** — one uninstall operation writes **two** `uninstall` audit rows, where AC-10 freezes exactly one. AC-9 is green for each pin layer on its own; the multi-layer precedence case is not yet oracled (see §6).

## 2. Commands and exit codes on `9493bf1dd`

| # | Command | cwd | Exit | Result | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **1** | **42 passed, 1 failed / 43** — red `test_ac10_uninstall_writes_exactly_one_audit_row` | `run_call_00_oK8er81mlk9K8XVF3bq83779` |
| 2 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | 0 | 9 passed / 9 | `run_call_01_AevbQkghVMsN63VtzYZh6127` |
| 3 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | 0 | **10 pass / 10** | `run_call_02_yNGSqUtJaEGh4O0TfZGK3914` |
| 4 | `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | `All checks passed!` | lint receipt |
| 5 | `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 129 file(s) scanned, imports clean` | bash exit 0 |
| 6 | `npm run typecheck --prefix apps/desktop-ui` (literal) | repo root | 0 | `> tsc --noEmit`, no diagnostics | lint receipt |
| 7 | `python -m pytest tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_skill_registry.py tests/test/test_settings_registry.py tests/test/test_settings_api.py tests/test/test_agent_runtime_contracts.py tests/test/test_reasoning_policy.py -q` | `services/agent-orchestrator` | 0 | **63 passed, 1 skipped / 64** (includes the F-062-AC-6 `DEFAULT_SETTING_KEYS == ()` pin) | `run_call_06_iHiaw3igu5dkSDYv7CVU7161` |

## 3. The two review-deferred defects — measured

**AC10_AUDIT_ROW_PER_COPY — CONFIRMED RED.** `test_ac10_uninstall_writes_exactly_one_audit_row` installs SK-9 at project scope (two declared project dirs), clears the sink, calls `DELETE /skills/SK-9` and counts `uninstall` rows: **2** rows, one per removed directory (`app/skills/manage.py:552-563`), while AC-10 freezes one row per uninstall. The existing test at `test_f068_skill_scope_version.py:1125` asserts `len(uninstall_rows) == len(copies)`, which encodes the defect instead of catching it; the new oracle supersedes it as the AC-10 witness. Fix is product-side (one row per operation); the oracle stays red until then.

**AC9_WORKSPACE_PIN_NOT_IN_INVENTORY — NOT REPRODUCED on this revision.** Two new oracles:
- `test_ac9_workspace_pin_governs_the_inventory` — pin at the `workspace` layer keyed by `projects.workspace_path`, copies 1.0.0 (project) and 2.0.0 (workspace): `GET /skills` returns **2.0.0, `pinned=true`**.
- `test_ac9_global_pin_governs_the_inventory` — only a `global` pin: also **2.0.0, `pinned=true`**.

Both green in command 1. The claimed invisibility does not reproduce here, so AC-9 is not marked Fail; what remains uncovered is **precedence when several layers pin the same skill at different versions** (§6).

## 4. AC → test → verdict (17 ACs on `9493bf1dd`)

| AC | Verdict | Oracle(s) |
|---|---|---|
| AC-1 install/validate/consent | Pass | `test_f067…::test_ac1_*` (5), UI consent (2) |
| AC-2 zip-slip | Pass | `test_ac2_*` (4) |
| AC-3 caps | Pass | byte/entry boundaries, lying-zip SEC-1 |
| AC-4 checksum | Pass | 2 |
| AC-5 rollback/staging | Pass | duplicate rollback, staging sweep |
| AC-6 scope/read model/routes | Pass | inventory, unregistered root, route mount, traversal |
| AC-7 preview/apply | Pass | preview diff, token binding, apply gate over HTTP, UI body |
| AC-8 upgrade rollback | Pass | upgrade failure rollback |
| AC-9 pin | **Pass (partial)** | pin→preview 422→apply 422→unpin→200 chain; pin scope; workspace/global pin in inventory; **missing**: multi-layer precedence |
| AC-10 uninstall/create | **Fail** | **red `test_ac10_uninstall_writes_exactly_one_audit_row`** (AC10_AUDIT_ROW_PER_COPY); junction/create/builtin branches green |
| AC-11 list determinism | Pass | 2 |
| AC-12..AC-16 selection | Pass | 7 |
| AC-17 trace/determinism | Pass | bounded 500, per-app trail, route reads trail |

## 5. Defects and owners

| ID | Severity | Owner | Evidence |
|---|---|---|---|
| AC10_AUDIT_ROW_PER_COPY | High (AC-10 not met) | backend-developer | red `test_ac10_uninstall_writes_exactly_one_audit_row`: 2 rows for one `DELETE` |
| W2-D2 — WO-01 "refused at cap+1" vs reachable `io_error` | Low | solution-designer | oracle pins `{size_exceeded, io_error}` |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 key names | Low | solution-designer | doc ↔ code divergence |
| G4-O1 — `GET /skills?project_id=<unknown>` may 500 | Low | backend-developer | unoracled |

## 6. Residual risk

1. **Pin precedence across layers** (project/workspace/global pinning different versions) has no oracle; AC-9 is proven only layer-by-layer.
2. **win32 has no symlink privilege** → the SEC-2 oracle exercises the junction branch only; the `os.symlink` branch needs a Linux CI.
3. **Boot → audit not end-to-end**: a `create_app(connection=…)` app does not boot the extension loader, so the audit sink is injected at the same seam the boot uses.
4. **`POST /skills/install {dry_run:true}`** has no full HTTP case.
5. **G4-O1** untested.
6. The production `rolled_back` path (failed rollback) is covered only by a forced report.

## 7. History

Grades 1–4 (331c333a3 → 1f72e5970) live in `.archive/2026-12-11T10-41-21Z/qa/07-qa-report-w2.md`. Summarised: 331c333a3 exposed W2-D1 (junction escape on uninstall, red); 0edeee9c4 closed it and exposed W3-D1/W3-D2; 1f72e5970 closed those and graded Pass. Grade 5 (`c66b7307b`) added the per-app trail, rolled_back, pin-without-project and pin-store-fault oracles (40 + 9 pytest, 10 UI, all green). Grade 7 (`5c5b13742`) added the pin → preview 422 `pinned` → apply 422 → unpin → 200 chain. This section re-signs the stage for `9493bf1dd`, where AC-10 is red.

## 8. Write boundary

Only QA-owned files were written: the three acceptance test files, `apps/desktop-ui/tests/skills_settings.test.ts`, `qa/acceptance-map.json` (both `MF-4` rows keep `due_stage: utility-evidence-auditor`; new rows added for the AC-9/AC-10 oracles) and this report. No production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, design or BA files were touched.
