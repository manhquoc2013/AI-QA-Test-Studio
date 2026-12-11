# M-019 — Wave-2 verification battery (QA report)

## Grade 9 — `e3f78070648f9c2219fabba871a9a899fc6e08d9`

**Source revision:** `e3f78070648f9c2219fabba871a9a899fc6e08d9` — product `manage.uninstall_skill` appends exactly one `uninstall` audit row per operation; `test_f068_skill_scope_version.py:1125` asserts `== 1`; design D-7 (line 15) freezes the cadence.
**Author:** qa-engineer (wave 2) — sole owner of the suite run on this revision.
**Scope:** 17 ACs of F-067/F-068/F-069, SEC-1/2/3 oracles, the eight `/skills` routes, the UI halves of AC-1/AC-7/AC-9.

## 1. Result

**Pass.** All seven commands exit 0 on `e3f780706`. **AC-10 Pass** (one audit row per uninstall operation, `removed_paths` in `detail`). **AC-9 Pass**, with one named gap: multi-layer pin precedence is unproven (§4, R1/W2-G5).

## 2. Commands and exit codes on `e3f780706`

| # | Command | cwd | Exit | Result | Receipt |
|---|---|---|---|---|---|
| B | `python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` *(pre-fix baseline, kept for attribution)* | `services/agent-orchestrator` | **1** | 27 passed, 1 failed / 28 — red `test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` at `:1125`, `got 1 for 2 copies … assert 1 == 2` | `run_call_00_7ElGdQpPOHMFBSQObnIn1961` |
| 1 | `python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **28 passed / 28** | `run_call_01_bnretcnpCqs3Ti8hveiS9536` |
| 2 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -q` | `services/agent-orchestrator` | **0** | **15 passed / 15** | `run_call_02_LYXqmKwEtjMxTgSODviJ4358` |
| 3 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | **0** | **9 passed / 9** | `run_call_03_BmbYV2m3OCWFGvl7vyfl8791` |
| 4 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | **0** | **10 pass / 10** (`fail 0, skipped 0, todo 0`) | `run_call_04_EdHK9YI8X006nc8Criu78803` |
| 5 | `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | `All checks passed!` | lint receipt |
| 6 | `python scripts/check_layers.py` | repo root | **0** | `check_layers: OK — 129 file(s) scanned, imports clean` | build receipt |
| 7 | `npm run typecheck --prefix apps/desktop-ui` | repo root | **0** | `tsc --noEmit`, no diagnostics | lint receipt |

Rows 1–7 were re-measured on `e3f780706` for this signing; an earlier run of the same battery on the same commit produced identical outcomes (`run_call_01_LQLOdnauTjWWtYdgu0ZQ5751` for row 1). Row B is the pre-fix measurement: it isolates the oracle correction's effect and shows the red was the stale oracle alone.

**Test counts.** `test_f068_skill_scope_version.py` collects **28** tests. The older "51 passed / 1 failed" figure came from running f067+f068 in one invocation (15 + 28 = 43).

## 3. AC-10 Pass — one row per uninstall operation

**Contract.** Design D-7 (`design/00-design-plan.md:15`): "exactly one row per mutating operation — one uninstall is one row", `removed_paths` in `detail` listing every removed directory, `target`=`removed[-1]`, and "the acceptance oracle asserts `== 1` audit row and never one row per copy".

**Product.** `app/skills/manage.py:569-576` appends the single row *after* the removal loop:

```python
    # AC-10: one uninstall operation is exactly one audit row, however many
    # declared level directories the operation removed (a project-scope install
    # writes two, so the row is appended after the loop, not inside it).
    audit_row(
        audit, "uninstall", scope, skill_id, str(removed[-1]), "allow",
        operation="uninstall",
        removed_paths=[str(path) for path in removed],
    )
```

Deny paths stay single-row: `builtin_read_only` appends one deny row then raises (`:541-546`), the `PackageRefused` branch (covers `path_escape`) ditto (`:562-567`).

**Oracle.** `test_ac10_uninstall_writes_exactly_one_audit_row` is green (row 1). The stale witness at `test_f068:1125` was the only red and now reads:

```python
            assert len(uninstall_rows) == 1, (
                "D-7: one uninstall operation is exactly one audit row, with detail.removed_paths "
                f"listing every removed dir; got {len(uninstall_rows)} rows for {len(copies)} copies"
            )
```

Baseline message `got 1 for 2 copies … assert 1 == 2` proves the product was already right: two directories removed, one row written.

## 4. AC-9 Pass — inventory pin oracles green, multi-layer precedence unproven

Green in row 1: `test_ac9_workspace_pin_governs_the_inventory` (workspace pin keyed by `projects.workspace_path`, 1.0.0 project vs 2.0.0 workspace → `GET /skills` returns **2.0.0, `pinned=true`**) and `test_ac9_global_pin_governs_the_inventory` (global pin → **2.0.0, `pinned=true`**). Also green: pin → preview 422 `pinned` → apply 422 → unpin → 200, pin scope selection, pin-without-project, pin-store-fault.

**Stated gap, not a silent pass:** the oracles prove each layer *on its own*. No oracle covers **precedence when two layers pin the same skill at different versions**. Carried as residual risk R1 and Low W2-G5 (§5, §6).

## 5. AC → test → verdict (17 ACs)

| AC | Verdict | Oracle(s) |
|---|---|---|
| AC-1 install/validate/consent | Pass | `test_f067…::test_ac1_*` (5, incl. dry-run consent + secret masking MF-4), UI consent (2) |
| AC-2 zip-slip | Pass | `test_ac2_*` (4) |
| AC-3 caps | Pass | byte/entry boundaries, lying-zip SEC-1 |
| AC-4 checksum | Pass | 2 |
| AC-5 rollback/staging | Pass | duplicate rollback, staging/old-tree sweep |
| AC-6 scope/read model/routes | Pass | inventory row + shadowed copy, unregistered root, route mount, traversal |
| AC-7 preview/apply | Pass | preview diff, apply token binding, apply gate over HTTP, UI body, no-write-until-applied |
| AC-8 upgrade rollback | Pass | upgrade failure rollback, `path_escape` refusal |
| AC-9 pin | **Pass (precedence unproven)** | pin→422→422→unpin→200 chain; pin scope; workspace + global pin in inventory; **missing**: multi-layer precedence (§4, R1/W2-G5) |
| AC-10 uninstall/create | **Pass** | `test_ac10_uninstall_writes_exactly_one_audit_row`; junction/create/builtin branches; rollback sweep; single-row `== 1` witness at `test_f068:1125` |
| AC-11 list determinism | Pass | `test_ac11_two_builds_with_same_inputs_yield_identical_rows`, `test_ac11_unloadable_skill…` |
| AC-12 selection `when` | Pass | `test_ac12_when_mismatch_skips_skill_and_missing_when_is_eligible`; UI reason labels |
| AC-13 requires/mcp | Pass | `test_ac13_unavailable_requires_mcp_is_rejected_with_server_name_and_no_charge`, `test_ac13_shipped_prepare_still_refuses_before_the_llm`; UI labels |
| AC-14 token budget | Pass | `test_ac14_token_budget_boundary_equal_selected_over_rejected`; UI labels |
| AC-15 decision table | Pass | `test_ac15_decision_table_gives_every_skill_a_closed_reason`, `test_ac15_unknown_skill_is_reported_not_raised`; UI labels |
| AC-16 precedence of violations | Pass | `test_ac16_when_wins_over_mcp_and_budget_when_several_violated` |
| AC-17 trace/determinism | Pass | bounded 500 (`PROCESS_TRAIL.max_entries`), per-app trail isolation, route reads trail, determinism, each-mutation-audits |

`qa/acceptance-map.json` is unchanged: **69** rows over **62** distinct tests and **18** ac ids (AC-1…AC-17 + MF-4). Both **MF-4** rows remain with `due_stage: "utility-evidence-auditor"` (lines 95-96).

## 6. Defects and owners

| ID | Severity | Owner | Evidence / next action |
|---|---|---|---|
| ~~AC10_AUDIT_ROW_PER_COPY~~ | **Closed** | backend-developer | One row per operation (`manage.py:569-576`); oracle green; stale witness corrected at `e3f780706`. |
| ~~stale oracle `== len(copies)` at `test_f068:1125`~~ | **Closed** | qa-engineer | Corrected at `e3f780706`; baseline red → green (rows B, 1). |
| W2-G5 — multi-layer pin precedence unoracled | Low | solution-designer → qa-engineer | Design must state the precedence rule (D-2/D-5 area); QA then adds the oracle. |
| W2-D2 — WO-01 "refused at cap+1" vs reachable `io_error` | Low | solution-designer | Oracle pins `{size_exceeded, io_error}`; wording vs reachable code. |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 key names | Low | solution-designer | Doc ↔ code divergence; no behaviour risk observed. |
| G4-O1 — `GET /skills?project_id=<unknown>` may 500 | Low | backend-developer | Unoracled; unchanged. |

## 7. Residual risk

1. **Pin precedence across layers** (project/workspace/global pinning different versions) has no oracle; AC-9 is proven only layer-by-layer.
2. **win32 has no symlink privilege** — the SEC-2 oracle exercises the junction branch only; `os.symlink` needs a Linux CI.
3. **Boot → audit not end-to-end**: a `create_app(connection=…)` app does not boot the extension loader, so the audit sink is injected at the same seam the boot uses.
4. **`POST /skills/install {dry_run:true}`** has no full HTTP case (covered at the seam, not over the wire).
5. **G4-O1** untested.
6. Production `rolled_back` (failed rollback) is covered only by a forced report.

## 8. History and write boundary

Grades 1–4 live in `.archive/2026-12-11T10-41-21Z/qa/07-qa-report-w2.md`; Grade 9's prior signing is archived at `.archive/2026-12-11T11-53-47Z/qa/07-qa-report-w2.md` (same verdict, earlier receipts). Grade 5 (`c66b7307b`) added per-app trail / rolled_back / pin-fault oracles; Grade 7 (`5c5b13742`) added the pin→422→422→unpin→200 chain; Grade 8 (`9493bf1dd`) signed with AC-10 red and named the stale per-copy assertion; **Grade 9 (`e3f780706`)** closes AC-10.

This signing wrote only this report. The oracle correction lives in `e3f780706`. No production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, `acceptance-map.json`, design or BA files were touched — `git diff --numstat -- services/agent-orchestrator apps/desktop-ui` is empty.
