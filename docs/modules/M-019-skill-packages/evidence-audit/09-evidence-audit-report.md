---
feature-id: M-019
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-11
---

# M-019 — Evidence audit (re-audit, revision 500ff5726)

**Sampling rule.** All re-audited: the three earlier blockers, both "fixed" claims, the security Pass and MF-4; no M-019 command is declared, so I executed the one declared command that decides MF-4's masking semantics and lean on QA's receipt otherwise.

## Claim trace

| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "All seven commands exit 0" — battery re-run on `62f9ef0c7` | qa/07-qa-report-w2.md:24-36 | AC-1..17 | 29/29, 15/15, 9/9, node 10/10 | suite green on the delivered tree | any file red, or the delta to 500ff5726 touching code | corroborated (reused QA receipt) |
| C2 | "CONTRADICTED_CLAIM … Rejected with evidence" | qa/07-qa-report-w2.md:15,35 | AC-1 / MF-4 | `test_f067:774` asserts the fixture key (`sk-live…`) absent; masker rule 4 maps it to the placeholder | the excerpt carries the placeholder, not the key | the raw bytes held the literal tag | corroborated — **my earlier finding withdrawn** |
| C3 | "New committed oracle `test_ac9_pin_governs_the_load_path_and_the_step_prompt`" | test_f068:1678-1776 | AC-9 load | control step carries `BODY-1-3`; pinned step carries `BODY-1-2` and not `BODY-1-3`, on `ScriptedLLM.calls`; displaced project copy `pinned`; `finally: hooks.deactivate()` | a step loads the pinned copy, not the tree winner | the pinned prompt still carried `BODY-1-3` | corroborated (oracle read; 29/29 receipt) |
| C4 | "`test_ac10_uninstall_writes_exactly_one_audit_row` green" | test_f068:1587-1591 | AC-10 | `assert len(uninstall_rows) == 1` | one audit row per uninstall (manage.py:595-599, after the loop) | one row per removed directory | corroborated |
| C5 | "SEC-1..SEC-5 and F-1 hold at source 5c5b13742" | security/06-security-review.md | SEC-1..5 | prose, nothing executed; predates the `loader.py` +141 / `runtime.py` +62 of 62f9ef0c7 | capped reads, junction refusal, mask before LLM | the new pin path skipped masking — it does not (`mask(selection.prompt)`, runtime.py:411) | corroborated + coverage gap |
| C6 | "MF-4 … due_stage: utility-evidence-auditor" | qa/acceptance-map.json:95-96 | MF-4 | Python half green (row 8, 1 passed); UI half is a source contract | consent surface shows the masked excerpt | the excerpt carried the key | corroborated → closed by receipt |
| C7 | M-019 command declared in the gate manifest | docs/intel/_gates.json | — | none — no `white_box_scopes.M-019`, no f067/f068/f069 row, no `_evidence.json` | a re-runnable gate receipt | the command is undeclared | unrecorded (operator) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `python -m pytest services/…/test_f068_skill_scope_version.py -q` (via `ai-kit-gate --scope white_box --command`) | 500ff5726; `git diff --numstat -- services apps/desktop-ui` empty | 2026-12-11 (session; gate returned no timestamp) | "MCP_E_INVALID_INPUT: --command … is not a resolved white_box command; nothing was executed or written." | no — refused before execution | no (unrecorded, not red) |
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py` (declared; `ai-kit-gate --command`) | 500ff5726 | 2026-12-11T12:29:53.905Z | "14 passed in 0.11s" — exit 0, fail 0, skip 0, todo 0 | no — executed | yes: the masker rules hold, so f067:774 can be satisfied |
| QA rows 1-4 + targeted row 8 | 62f9ef0c7 worktree = 500ff5726 code+test bytes (delta: docs, map, this test only) | 2026-12-11 (QA signing) | "29 passed / 29", "15 passed / 15", "9 passed / 9", "10 pass / 10", `-k consent_masks_secrets` "1 passed" | quoted from qa/07 §2 | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | reviewer/08 "deferred · no committed oracle exercises the pin at load" (verdict line: "plus the deferred oracle above") | The oracle exists at `test_f068:1678` and its map row at `acceptance-map.json:106`; the reviewer row is stale in the committed blob (the file is archived out of the worktree) | code-reviewer | drop or mark the deferred row resolved; doc-only |
| M2 | MF-4 UI half | `skills_settings.test.ts:174-178` asserts TSX source names, not a render — QA records the same (its §7.6) | qa-engineer | render assertion when the panel mounts in F-072 |
| M3 | AC-9 pin-vs-pin across layers | Still unoracled (W2-G5); pin-versus-tree-winner is now proven | solution-designer → qa-engineer | state which layer's pin wins, then oracle it |

**C2 correction (mine).** `git grep -n "REDACTED_"` over f067 exits 1 (no literal tag in the bytes) while `git grep -n "sk-live"` hits `:756` and `:774`: the display masker had rewritten a real key on its way to me, and I graded the rendered text as the source. Withdrawn. Also withdrawn: my `:1125` note — `git grep -n "def test_…"` puts test_ac17 at `:1078`, the `== 1` assert at `:1125` inside it, and test_ac10 at `:1558`.

**MF-4 receipt payload.** `evidence-audit/acceptance-receipts.json` is outside this dispatch's write grant, so the entry is carried here for the release seat to materialise:
`{"ac_id":"MF-4","stage":"utility-evidence-auditor","acting_agent":"evidence-auditor","evidence":{"claim":"Dry-run consent masks secrets before the surface shows them (AC-1/SEC-4)","test_file":"services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py","test_name":"test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements","test_run":"pytest tests/test/acceptance/test_f067_skill_package_install.py -q — exit 0, 15/15 on 62f9ef0c7 (= 500ff5726 f067 bytes), run_call_01_xitmz1SrwnABOvHTQcdP9076; -k consent_masks_secrets — exit 0, 1 passed, run_call_00_eMPxA6Ut09qtCB1urjBy2926","auditor_check":"git grep REDACTED_ → exit 1; git grep sk-live → :756, :774","reuse":"corroborated from QA, not reproduced — no M-019 gate entry","ui_half":"skills_settings.test.ts:174-178 is a source contract, not a render"}}`
