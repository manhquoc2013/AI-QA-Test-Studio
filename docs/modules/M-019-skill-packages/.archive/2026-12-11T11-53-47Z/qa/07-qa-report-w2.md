# M-019 — Wave-2 verification battery (QA report)

## Grade 9 — `e3f78070648f9c2219fabba871a9a899fc6e08d9`

**Source revision:** `e3f78070648f9c2219fabba871a9a899fc6e08d9` ("test(M-019): AC-10 oracle asserts exactly one uninstall audit row"). Production behaviour is unchanged since `a0e0ec81d` / `f91969fed`; this grade's only code-tree change is the one-hunk oracle correction in §3.
**Author:** qa-engineer (wave 2) — sole owner of the suite run on this revision.
**Scope:** 17 ACs of F-067/F-068/F-069, the SEC-1/2/3 oracles, the eight `/skills` routes, the UI halves of AC-1/AC-7/AC-9.

## 1. Result

**Pass.** All seven assigned commands exit 0 (§2). **AC-10 is now Pass**: the product appends exactly one `uninstall` audit row per uninstall operation, however many declared level directories it removes (`app/skills/manage.py:569-576`), and the stale oracle that encoded the old per-copy cadence at `test_f068_skill_scope_version.py:1125` now asserts `== 1` (commit `e3f780706`). **AC-9 is Pass** on the two inventory-pin oracles; one named gap remains — multi-layer pin precedence is unproven (§4).

## 2. Commands and exit codes on `e3f780706`

| # | Command | cwd | Exit | Result | Receipt |
|---|---|---|---|---|---|
| B | `python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` *(baseline, before the edit)* | `services/agent-orchestrator` | **1** | **27 passed, 1 failed / 28** — red `test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` at `:1125`, `AssertionError: … got 1 for 2 copies … assert 1 == 2` | `run_call_00_7ElGdQpPOHMFBSQObnIn1961` |
| 1 | `python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **28 passed / 28** | `run_call_01_LQLOdnauTjWWtYdgu0ZQ5751` |
| 2 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -q` | `services/agent-orchestrator` | **0** | **15 passed / 15** | `run_call_00_jBq0Wyiu6tzwBg9zCh7o3070` |
| 3 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | **0** | **9 passed / 9** | `run_call_01_2elAdGLzUrZNUkjx0beA2062` |
| 4 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | **0** | **10 pass / 10** (`fail 0, skipped 0, todo 0`) | `run_call_02_sZG3QhywsA9OAWGXLt6T8450` |
| 5 | `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | `All checks passed!` | lint receipt |
| 6 | `python scripts/check_layers.py` | repo root | **0** | `check_layers: OK — 129 file(s) scanned, imports clean` | build receipt |
| 7 | `npm run typecheck --prefix apps/desktop-ui` | repo root | **0** | `tsc --noEmit`, no diagnostics | lint receipt |

Every assigned command ran; none was skipped for grant reasons. Row B is kept deliberately: it is the *before* measurement that isolates the edit's effect from the revision's general health, and it shows the red was the stale oracle alone (27 of 28 green with it).

**Not re-run this pass.** Grade 8's unit-test row (`test_ext_loader`, `test_ext_manifest`, `test_ext_skill_registry`, `test_settings_registry`, `test_settings_api`, `test_agent_runtime_contracts`, `test_reasoning_policy` — 63 passed, 1 skipped, `run_call_06_iHiaw3igu5dkSDYv7CVU7161`) is outside this pass's assignment and its sources are untouched since that receipt.

**Test counts.** `test_f068_skill_scope_version.py` collects **28** tests, not 52; the older "51 passed / 1 failed" figure came from running f067+f068 in one invocation (15 + 28 = 43 at Grade 8's split).

## 3. AC-10 — one audit row per uninstall operation (now Pass)

**The contract.** Design D-7 (`design/00-design-plan.md:15`) freezes, verbatim: "Cadence: exactly one row per mutating operation — one uninstall is one row", with `removed_paths` in `detail` listing every removed directory and `target`=`removed[-1]`, and "the acceptance oracle asserts `== 1` audit row and never one row per copy."

**The product.** `app/skills/manage.py:569-576` appends the single row after the directory loop:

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

Deny paths stay single-row by construction (`builtin_read_only`, `PackageRefused`, `path_escape` each append one deny row and raise), so a refused uninstall still writes exactly one row.

**The oracle.** `test_ac10_uninstall_writes_exactly_one_audit_row` is green in row 1. The stale assertion in `test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` was the only red:

```python
-            assert len(uninstall_rows) == len(copies), (
-                "D-7: one uninstall audit row per removed copy, got "
-                f"{len(uninstall_rows)} for {len(copies)} copies"
-            )
+            assert len(uninstall_rows) == 1, (
+                "D-7: one uninstall operation is exactly one audit row, with detail.removed_paths "
+                f"listing every removed dir; got {len(uninstall_rows)} rows for {len(copies)} copies"
+            )
```

One hunk, 3 insertions / 3 deletions; nothing else in the file changed, and `copies` stays referenced by the preceding `assert copies, …` guard. The baseline failure message (`got 1 for 2 copies … assert 1 == 2`) is the proof the product was already correct and the oracle was stale: two directories removed, one row written.

## 4. AC-9 — inventory pin oracles green, multi-layer precedence unproven

Two oracles added at Grade 8 and green in row 1:

- `test_ac9_workspace_pin_governs_the_inventory` — pin at the `workspace` layer keyed by `projects.workspace_path`, with 1.0.0 at project and 2.0.0 at workspace: `GET /skills` returns **2.0.0, `pinned=true`**.
- `test_ac9_global_pin_governs_the_inventory` — only a `global` pin: also **2.0.0, `pinned=true`**.

AC-9's other halves are green: the pin → preview 422 `pinned` → apply 422 → unpin → 200 chain, pin scope selection, and pin-without-project / pin-store-fault branches.

**Stated limitation, not a pass by omission:** the oracles prove each layer *on its own*. **No oracle covers precedence when two layers pin the same skill at different versions** (project vs workspace vs global with conflicting versions). AC-9 is therefore **Pass** on what is specified and oracled, with that case carried as residual risk R1 and gap W2-G5 (§6).

## 5. AC → test → verdict (17 ACs on `e3f780706`)

| AC | Verdict | Oracle(s) |
|---|---|---|
| AC-1 install/validate/consent | Pass | `test_f067…::test_ac1_*` (5, incl. dry-run consent + secret masking MF-4) , UI consent (2) |
| AC-2 zip-slip | Pass | `test_ac2_*` (4) |
| AC-3 caps | Pass | byte/entry boundaries, lying-zip SEC-1 |
| AC-4 checksum | Pass | 2 |
| AC-5 rollback/staging | Pass | duplicate rollback, staging/old-tree sweep |
| AC-6 scope/read model/routes | Pass | inventory row + shadowed copy, unregistered root, route mount, traversal |
| AC-7 preview/apply | Pass | preview diff, apply token binding, apply gate over HTTP, UI body, no-write-until-applied |
| AC-8 upgrade rollback | Pass | upgrade failure rollback, `path_escape` refusal |
| AC-9 pin | **Pass (precedence unproven)** | pin→preview 422→apply 422→unpin→200; pin scope; workspace + global pin in inventory; **missing**: multi-layer precedence (§4, R1) |
| AC-10 uninstall/create | **Pass** | `test_ac10_uninstall_writes_exactly_one_audit_row`; junction/create/builtin branches; rollback sweep; **and** the corrected `== 1` assertion at `test_f068:1125` |
| AC-11 list determinism | Pass | `test_ac11_two_builds_with_same_inputs_yield_identical_rows`, `test_ac11_unloadable_skill…` |
| AC-12 selection `when` | Pass | `test_ac12_when_mismatch_skips_skill_and_missing_when_is_eligible`; UI reason labels |
| AC-13 requires/mcp | Pass | `test_ac13_unavailable_requires_mcp_is_rejected_with_server_name_and_no_charge`, `test_ac13_shipped_prepare_still_refuses_before_the_llm`; UI labels |
| AC-14 token budget | Pass | `test_ac14_token_budget_boundary_equal_selected_over_rejected`; UI labels |
| AC-15 decision table | Pass | `test_ac15_decision_table_gives_every_skill_a_closed_reason`, `test_ac15_unknown_skill_is_reported_not_raised`; UI labels |
| AC-16 precedence of violations | Pass | `test_ac16_when_wins_over_mcp_and_budget_when_several_violated` |
| AC-17 trace/determinism | Pass | bounded 500 (`PROCESS_TRAIL.max_entries`), per-app trail isolation, route reads trail, determinism, each-mutation-audits (**row 1, post-edit**) |

`qa/acceptance-map.json` is unchanged this pass and remains valid: **69** `(ac_id, file, test_name)` rows over **62** distinct tests and **18** ac ids (AC-1…AC-17 plus MF-4). Both **MF-4** rows are intact with `due_stage: "utility-evidence-auditor"` (lines 95-96), as required.

## 6. Defects and owners

| ID | Severity | Owner | Evidence / next action |
|---|---|---|---|
| ~~AC10_AUDIT_ROW_PER_COPY~~ | **Closed** | backend-developer | Product writes one row per operation (`manage.py:569-576`); oracle `test_ac10_uninstall_writes_exactly_one_audit_row` green; stale witness corrected at `e3f780706`. |
| ~~stale oracle `== len(copies)` at `test_f068:1125`~~ | **Closed** | qa-engineer | Fixed in `e3f780706`; baseline red → green in §2 rows B and 1. |
| W2-G5 — multi-layer pin precedence unoracled | Low | solution-designer → qa-engineer | Design must state the precedence rule (D-2/D-5 area); QA then adds the oracle. Until then AC-9 is Pass layer-by-layer only (§4). |
| W2-D2 — WO-01 "refused at cap+1" vs reachable `io_error` | Low | solution-designer | Oracle pins `{size_exceeded, io_error}`; wording vs reachable code divergence. |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 key names | Low | solution-designer | Doc ↔ code divergence; no behaviour risk observed. |
| G4-O1 — `GET /skills?project_id=<unknown>` may 500 | Low | backend-developer | Unoracled; unchanged this pass. |

## 7. Residual risk

1. **Pin precedence across layers** (project/workspace/global pinning different versions) has no oracle; AC-9 is proven only layer-by-layer.
2. **win32 has no symlink privilege** — the SEC-2 oracle exercises the junction branch only; the `os.symlink` branch needs a Linux CI.
3. **Boot → audit not end-to-end**: a `create_app(connection=…)` app does not boot the extension loader, so the audit sink is injected at the same seam the boot uses.
4. **`POST /skills/install {dry_run:true}`** has no full HTTP case (dry-run is covered at the seam, not over the wire).
5. **G4-O1** untested.
6. The production `rolled_back` path (failed rollback) is covered only by a forced report.
7. **Receipt-revision caveat (resolved, recorded for audit):** after `e3f780706` the working tree reports many `M` entries under `services/**`. Classified, not assumed: `git diff --numstat` on the key files prints nothing and `git diff --ignore-cr-at-eol --stat -- services/agent-orchestrator` is empty — the entries are a `core.autocrlf` line-ending artifact of the commit, with **zero content change**. The receipts in §2 therefore describe the committed content of `e3f780706`.

## 8. History

Grades 1–4 (331c333a3 → 1f72e5970) live in `.archive/2026-12-11T10-41-21Z/qa/07-qa-report-w2.md`. Summarised: 331c333a3 exposed W2-D1 (junction escape on uninstall, red); 0edeee9c4 closed it and exposed W3-D1/W3-D2; 1f72e5970 closed those and graded Pass. Grade 5 (`c66b7307b`) added the per-app trail, rolled_back, pin-without-project and pin-store-fault oracles (40 + 9 pytest, 10 UI, green). Grade 7 (`5c5b13742`) added the pin → preview 422 `pinned` → apply 422 → unpin → 200 chain. Grade 8 (`9493bf1dd`) re-signed with AC-10 red and named the stale per-copy assertion as the defect's witness. **Grade 9 (`e3f780706`)** closes AC-10: product one-row cadence frozen in D-7, oracle corrected to `== 1`, seven commands green, AC-9 Pass with precedence explicitly unproven.

## 9. Write boundary

Only QA-owned files were written on this revision: the single assertion at `services/agent-orchestrator/tests/test/acceptance/test_f068_skill_scope_version.py:1125` (committed as `e3f780706`) and this report. `qa/acceptance-map.json` was read and left untouched (both `MF-4` rows keep `due_stage: utility-evidence-auditor`). No production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, design or BA files were touched.
