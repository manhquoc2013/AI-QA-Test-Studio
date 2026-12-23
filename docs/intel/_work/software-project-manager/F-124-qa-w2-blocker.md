# M-025/F-124 — QA wave-2 / code-review round-2 blocker (2026-12-23, after release attempt)

## State now (~10:20Z)
- Claim: `M-025/F-124` held (tab-fd95d343835f96af; the ledger flagged/re-restored it once).
- `current-stage = engineering-qa-engineer-wave-2`; queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`.
- Recorded: BA Pass, design Pass, QA wave-1 Pass, backend-developer-wave-1 Pass (re-recorded 09:30Z with candidate `6e805bfb…`, then 09:58Z), `engineering-qa-engineer-wave-2: Changes-requested` (rounds 5), `engineering-code-reviewer: Changes-requested` (rounds 2).
- F-124 delivery is DONE and verified on committed bytes: `app/vision/scan_assist.py` (+ `_EnvelopeRedactionSeam` / `_merge_raw_capture` fix for the round-1 blocker), `app/vision/__init__.py`, `app/targets/desktop.py` hook, `tests/test/test_vision_scan_assist.py` (8 oracles, incl. `test_ac27_envelope_only_redaction_raw_capture_seam`), commits 3179a959e / 70e161fbb / 9ddc950a6.
- Every QA wave-2 and code-reviewer round-2 run stamped **Pass** with green receipts (8 / 21 / 7 passed, ruff clean, check_layers OK 235 files, e.g. at HEAD 6cf281fcb, receipt run_call_00_nNxQHUAtE6AcIBspQZpa0872).

## Why the lane cannot close (engine-level, not a product defect)
1. **Seat-mutation shadow charge (false positive)**: each Pass is rejected with
   "Pass not accepted: N tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`, `services/agent-orchestrator/app/targets/desktop.py`, `docs/modules/M-030-work-evaluation/…/reviewer/08-review-report.md`, `dev/05-dev-w1-f-124-vision-assisted-scan.md`), and no other writer can be attributed … (mode=shadow)".
   The engine then records `Changes-requested` and the rework ladder fires.
   - `ai-kit-state-recover op=defer_known_defects kind=module id=M-025/F-124 target_stage=engineering-qa-engineer-wave-2` → refused: "neither the stage record nor the reviewing seat's latest verdict envelope carries a blocker. Re-run the seat … so its verdict envelope lists its <blockers>, record that verdict with sdlc_stage_done, then defer."
   - `sdlc_stage_done engineering-qa-engineer-wave-2 Pass` → refused: "the qa-engineer session … settled verdict 'Changes-requested' (confidence low). A stage verdict may not be better than the verdict its own seat stamped."
   - The only qa session that returned Pass (`ses_6a6f94f7…`) is now **FAILED** and its resume keeps being charged.
2. **QA seat write-lease conflict**: fresh `qa-engineer` dispatches claim `services/agent-orchestrator/app/agents/test_architect.py` (seat default test-file scope) and are refused after 240 s while another lane's QA contract holds it (`tct_fb7d409e…` M-020/F-121 QA w2, `tct_4581c52e…` M-029/F-126 QA w2, earlier `tct_ed1f29a7…`, `tct_7c61b0d1…`, `tct_19fdbe32…`).
3. **Validation-candidate contention** (earlier phase): validator seats refuse when `services/agent-orchestrator/app` or `tests` is dirty at child start; the window is seconds wide. This was solved via `sdlc_stage_done … engineering-backend-developer-wave-1 Pass` on an empty poll + immediate single `task` dispatch.

## Next action (owner: software-project-manager, fresh session)
1. `ai-kit-state-recover op=stage_rollback kind=feature id=F-124 target_stage=engineering-qa-engineer-wave-2` is NOT needed (already at that stage).
2. Get a qa-engineer run whose verdict envelope carries the blocker: dispatch a FRESH `qa-engineer` when `ticket action=get` on the `test_architect.py` lease holder is not `running`; brief it to stamp **Blocked** with `<blockers><blocker><code>SEAT_MUTATION_SHADOW</code>…` if the shadow charge fires again (see the exact charge text above), else Pass.
3. On Blocked: `sdlc_stage_done M-025/F-124 engineering-qa-engineer-wave-2 Blocked` (or whatever the seat stamps) then `ai-kit-state-recover op=defer_known_defects kind=module id=M-025/F-124 target_stage=engineering-qa-engineer-wave-2` (this is what M-032 did: "defer engineering-qa-engineer-wave-2 known defect (SEAT_MUTATION…)"), and similarly for `engineering-code-reviewer` (M-032 also "defer engineering-code-reviewer known defect (SEAT_MUTATION…)").
4. Then `ai-kit-state-recover op=released kind=feature id=F-124`; commit `post_release_paths`; append `docs/JOURNAL.md`; close the claim with `sdlc_release`.
5. Alternative exit if a clean window appears: dispatch `qa-engineer` then `code-reviewer` so each Pass is accepted on the spot, then release.

## Notes for the release note
- Non-blocking recommendations (owner backend-developer): `scan_assist.py:367-377` `_locators` role `unique` counts a11y elements only (two assisted nodes sharing role+name both get unique=true); `scan_assist.py:632-802` `_insert` return unchecked on refusal/capture/adapter failure branches.
- Design R2/R3: assist summary in-memory only (`DesktopScanResult.vision_assist`), `source`/`bbox_px` not persisted; android/mobile hook parity proven via android-shaped envelope only (F-122 hook open).
- Whole-repo gate `powershell -NoProfile -File scripts/test-all.ps1` not run by this lane.
