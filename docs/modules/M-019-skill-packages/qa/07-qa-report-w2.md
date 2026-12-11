# M-019 — Wave-2 verification battery (QA report)

## Grade 10 — `62f9ef0c7ff6020166e5a4d615bffb2fa98e2cc4`

**Source revision:** `62f9ef0c7` ("feat(M-019): apply skill pins in the load path and per step (AC-9 load clause)") — six production files changed after the Grade-9 commit `e3f780706`: `loader.py`, `runtime.py`, `manage.py`, `hooks.py`, `skills_router.py`, `factory.py`.
**Author:** qa-engineer (wave 2), sole owner of the suite run on this revision.
**Trigger:** the evidence audit returned Changes-requested on Grade 9 (STALE_RECEIPT, ORACLE_ABSENT, CONTRADICTED_CLAIM).

## 0. Response to the review

| Finding | Verdict | Evidence |
|---|---|---|
| **STALE_RECEIPT** — Grade 9's receipts predate `62f9ef0c7` | **Fixed** | Whole battery re-run on `62f9ef0c7` (§2). New receipts: f068 `run_call_00_YXCBRYzMjewdB8qrXb5s5234`, f067 `run_call_01_xitmz1SrwnABOvHTQcdP9076`, f069 `run_call_02_K5WcLS6zbhmSm6ULQswi7991`, node `run_call_03_ySqHAAebKbK37DRkf6eQ6972`, plus ruff / check_layers / typecheck. |
| **ORACLE_ABSENT** — AC-9's load clause had no committed oracle | **Fixed** | New committed oracle `test_ac9_pin_governs_the_load_path_and_the_step_prompt` (`test_f068:1678`) + map row; it is green in the 29/29 run. Detail in §4. |
| **CONTRADICTED_CLAIM** — "f067 15/15" cannot be green because `test_f067:774` asserts a placeholder absent that the fixture at `:756` contains | **Rejected with evidence** | The file passes, and the premise is a masking artifact of tool output, not the bytes. Measured: `:756` holds a **real key shape** (`real_key_shape=True` against `sk-…/ghp_…/AIza…`), and `:774`'s asserted string is **that same real key**, not the placeholder. `SecretMasker` rule group 4 maps `sk-…` → the placeholder, so the excerpt carries the placeholder and the assertion passes. Executed: `pytest … -k consent_masks_secrets` → **1 passed** (`run_call_00_eMPxA6Ut09qtCB1urjBy2926`); full file **15/15** (§2). No fixture change is needed or was made. |
| **note** — "`:1125` is inside `test_ac10_uninstall_writes_exactly_one_audit_row`" | **Rejected with evidence** | `:1125` lies between `def test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` (`:1078`) and the next `def` (`:1288`); `test_ac10_uninstall_writes_exactly_one_audit_row` starts at `:1558`. Pytest's own baseline report also named `::test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` as the failing test. Row B's label was correct as written. |

On the CONTRADICTED_CLAIM: this seat initially reproduced the same false reading — a probe that substituted the literal placeholder for the key "failed" the assertion, because `mask` is idempotent over an existing placeholder. Reading the raw bytes (`literal_tag=False`, `real_key_shape=True`) settled it. Anyone re-deriving this from displayed source will hit the same trap: **the display masks the fixture key, so `:756` looks like it already contains the placeholder.** `MF-4`'s Python oracle is real and green.

## 1. Result

**Pass on `62f9ef0c7`.** All seven commands exit 0. AC-10 Pass (one audit row per uninstall operation). AC-9 Pass, now including the **load-path clause**: a step carrying `skill_pins` loads the pinned copy and the displaced copy is reported `pinned`. AC-9's remaining gap is narrowed (§4, R1): pin-versus-tree-winner is now proven; **which layer's pin wins when two layers pin the same skill differently** is still unoracled.

## 2. Commands and exit codes on `62f9ef0c7`

| # | Command | cwd | Exit | Result | Receipt |
|---|---|---|---|---|---|
| 1 | `python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q` | `services/agent-orchestrator` | **0** | **29 passed / 29** (28 + the new AC-9 load oracle) | `run_call_00_YXCBRYzMjewdB8qrXb5s5234` |
| 2 | `python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -q` | `services/agent-orchestrator` | **0** | **15 passed / 15** | `run_call_01_xitmz1SrwnABOvHTQcdP9076` |
| 3 | `python -m pytest tests/test/acceptance/test_f069_skill_selection_runtime.py -q` | `services/agent-orchestrator` | **0** | **9 passed / 9** | `run_call_02_K5WcLS6zbhmSm6ULQswi7991` |
| 4 | `node --test apps/desktop-ui/tests/skills_settings.test.ts` | repo root | **0** | **10 pass / 10** (`fail 0, skipped 0, todo 0`) | `run_call_03_ySqHAAebKbK37DRkf6eQ6972` |
| 5 | `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | `All checks passed!` | lint receipt |
| 6 | `python scripts/check_layers.py` | repo root | **0** | `check_layers: OK — 129 file(s) scanned, imports clean` | build receipt |
| 7 | `npm run typecheck --prefix apps/desktop-ui` | repo root | **0** | `tsc --noEmit`, no diagnostics | lint receipt |
| 8 | `pytest …test_f067… -k consent_masks_secrets` *(targeted check for the C2 claim)* | `services/agent-orchestrator` | **0** | **1 passed** — `test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements`, i.e. the `:774` assertion | `run_call_00_eMPxA6Ut09qtCB1urjBy2926` |
| B | *(Grade 9 baseline, pre-fix)* `pytest …test_f068… -q` on `e3f780706` | `services/agent-orchestrator` | **1** | 27 passed, 1 failed — `test_ac17_selection_route_reads_the_trail_and_each_mutation_audits` at `:1125`, `got 1 for 2 copies` | `run_call_00_7ElGdQpPOHMFBSQObnIn1961` |

Row B is retained as the *before* measurement for the AC-10 oracle correction; it no longer describes the delivered revision.

## 3. AC-10 Pass — one row per uninstall operation

Design D-7 (`design/00-design-plan.md:15`) freezes "exactly one row per mutating operation — one uninstall is one row", `removed_paths` in `detail`, `target`=`removed[-1]`. Product: `app/skills/manage.py` appends the single row after the directory loop; deny paths (`builtin_read_only` ~`:541-546`, `PackageRefused` ~`:562-567`) each append one row and raise. Oracle: `test_ac10_uninstall_writes_exactly_one_audit_row` green, plus the `== 1` witness at `test_f068:1125` inside the AC-17 mutation-audit test. Unchanged by `62f9ef0c7` except `manage.py`'s pin plumbing; still green (row 1).

## 4. AC-9 — load clause now oracled

**New oracle:** `test_ac9_pin_governs_the_load_path_and_the_step_prompt` (`test_f068:1678`; map row added).

Fixture: workspace copy **1.2.0**, project copy **1.3.0**, so the project copy wins the tree. Assertions:

1. Unpinned tree loads the **1.3.0** project copy — the control that makes the pin meaningful.
2. `load_extensions(..., pins={"SK-9": "1.2.0"})` loads the **1.2.0 workspace** copy.
3. The displaced project copy appears in `report.rejected` with `reason_code == "pinned"`.
4. The **step prompt**: the load is published via `hooks.activate`, an unpinned `AgentRuntime.run_step` sends a system prompt containing the 1.3.0 body; the same step with `skill_pins={"SK-9": "1.2.0"}` sends the **1.2.0 body and not the 1.3.0 body** (observed on `ScriptedLLM.calls`, i.e. the text actually sent).

This is the production seam: the runtime prefers `hooks.active()` and applies the step's pins through `apply_pins`, so the assertion observes the pinned view, not a test-only path. The test deactivates in a `finally`.

**Narrowed gap (R1 / W2-G5):** the pin-versus-tree-winner precedence is now proven. Still unoracled: **two layers pinning the same skill to different versions** (which layer's pin governs). Owner: solution-designer to state the rule, then qa-engineer to oracle it.

Inventory halves remain green: workspace-pin and global-pin inventory oracles, the pin → preview 422 `pinned` → apply 422 → unpin → 200 chain, pin scope selection, pin-without-project, pin-store-fault.

## 5. AC → verdict (17 ACs on `62f9ef0c7`)

| AC | Verdict | Oracle(s) |
|---|---|---|
| AC-1 install/validate/consent | Pass | `test_f067…::test_ac1_*` (5, incl. dry-run consent; the `sk-…` redaction at `:774` verified green), UI consent (source contract, see R6) |
| AC-2 zip-slip | Pass | `test_ac2_*` (4) |
| AC-3 caps | Pass | byte/entry boundaries, lying-zip SEC-1 |
| AC-4 checksum | Pass | 2 |
| AC-5 rollback/staging | Pass | duplicate rollback, staging/old-tree sweep |
| AC-6 scope/read model/routes | Pass | inventory row + shadowed copy, unregistered root, route mount, traversal |
| AC-7 preview/apply | Pass | preview diff, apply token binding, apply gate over HTTP, UI body, no-write-until-applied |
| AC-8 upgrade rollback | Pass | upgrade failure rollback, `path_escape` refusal |
| AC-9 pin | **Pass (one narrowed gap)** | pin→422→422→unpin→200 chain; pin scope; workspace + global pin in inventory; **load clause: `test_ac9_pin_governs_the_load_path_and_the_step_prompt`**; missing: two-layer pin-vs-pin precedence (R1/W2-G5) |
| AC-10 uninstall/create | **Pass** | `test_ac10_uninstall_writes_exactly_one_audit_row`; junction/create/builtin branches; rollback sweep; `== 1` witness at `test_f068:1125` |
| AC-11 list determinism | Pass | `test_ac11_two_builds_with_same_inputs_yield_identical_rows`, `test_ac11_unloadable_skill…` |
| AC-12 selection `when` | Pass | `test_ac12_when_mismatch_skips_skill_and_missing_when_is_eligible`; UI labels |
| AC-13 requires/mcp | Pass | `test_ac13_unavailable_requires_mcp_is_rejected_with_server_name_and_no_charge`, `test_ac13_shipped_prepare_still_refuses_before_the_llm`; UI labels |
| AC-14 token budget | Pass | `test_ac14_token_budget_boundary_equal_selected_over_rejected`; UI labels |
| AC-15 decision table | Pass | `test_ac15_decision_table_gives_every_skill_a_closed_reason`, `test_ac15_unknown_skill_is_reported_not_raised`; UI labels |
| AC-16 precedence of violations | Pass | `test_ac16_when_wins_over_mcp_and_budget_when_several_violated` |
| AC-17 trace/determinism | Pass | bounded 500, per-app trail isolation, route reads trail, determinism, each-mutation-audits |

`qa/acceptance-map.json`: **70** rows over **63** distinct tests, 18 ac ids (AC-1…AC-17 + MF-4). Both **MF-4** rows keep `due_stage: "utility-evidence-auditor"` (lines 95-96). One row added this pass: AC-9 → `test_ac9_pin_governs_the_load_path_and_the_step_prompt`.

## 6. Defects and owners

| ID | Severity | Owner | Evidence / next action |
|---|---|---|---|
| ~~AC10_AUDIT_ROW_PER_COPY~~ | Closed | backend-developer | One row per operation; oracle green. |
| ~~stale oracle `== len(copies)` at `test_f068:1125`~~ | Closed | qa-engineer | Corrected at `e3f780706`; green on `62f9ef0c7`. |
| ~~AC-9 load clause unoracled~~ | **Closed** | qa-engineer | New oracle (§4), green. |
| W2-G5 — pin-vs-pin across layers unoracled | Low | solution-designer → qa-engineer | State which layer's pin wins, then oracle it. |
| W2-D2 — WO-01 "refused at cap+1" vs reachable `io_error` | Low | solution-designer | Oracle pins `{size_exceeded, io_error}`. |
| W2-D3 — D-7 `/skills/trace` vs `/skills/selection`; D-2 key names | Low | solution-designer | Doc ↔ code divergence. |
| G4-O1 — `GET /skills?project_id=<unknown>` may 500 | Low | backend-developer | Unoracled. |

## 7. Residual risk

1. **Pin-vs-pin precedence across layers** — narrowed to this case; the pin-versus-tree-winner case is now proven (§4).
2. **win32 has no symlink privilege** — the SEC-2 oracle exercises the junction branch only.
3. **Boot → audit not end-to-end** — a `create_app(connection=…)` app does not boot the extension loader; the sink is injected at the same seam.
4. **`POST /skills/install {dry_run:true}`** has no full HTTP case.
5. **G4-O1** untested.
6. **MF-4's UI half is a source contract, not a rendering assertion.** `skills_settings.test.ts` asserts the consent component references `prompt_excerpt`/`requires_mcp`/`permissions`; it does not render. MF-4's *Python* half is proven green (§0), but the rendered consent surface is unverified — recorded, not certified.
7. **Operator recommendation:** no M-019 command is declared in `docs/intel/_gates.json`, so `ai-kit-gate` refuses a `--command` re-run of this battery. Receipts here come from the direct runners. Declaring the M-019 white-box scopes is outside this seat's write boundary.

## 8. History and write boundary

Grades 1–4: `.archive/2026-12-11T10-41-21Z/qa/07-qa-report-w2.md`; Grade 9: `.archive/2026-12-11T11-53-47Z/qa/07-qa-report-w2.md`. Grade 8 (`9493bf1dd`) signed AC-10 red; Grade 9 (`e3f780706`) corrected the stale oracle; **Grade 10 (`62f9ef0c7`)** re-measures the battery on the delivered revision and closes the AC-9 load-clause gap.

Files written this pass: `services/agent-orchestrator/tests/test/acceptance/test_f068_skill_scope_version.py` (one appended test, `:1678`), `qa/acceptance-map.json` (one AC-9 row), and this report. No production code, `app_shell.test.ts`, `docs/intel/**`, `_state.md`, design or BA files were touched.
