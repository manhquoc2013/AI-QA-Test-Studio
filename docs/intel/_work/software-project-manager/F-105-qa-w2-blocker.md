# M-010/F-105 — QA wave-2 / code-reviewer blocker (shared-main validation revision race)

## State now (2026-12-23 ~07:40Z)
- Claim: `M-010/F-105` held (tab-f1e4e6e258d41aba).
- `_state.md` (worktree, modified at `2026-12-23T07:33:12Z` by `stage_rollback`): `current-stage = engineering-qa-engineer-wave-2`; queue `[engineering-qa-engineer-wave-2, engineering-code-reviewer]`; `qa/07-qa-report-w2.md` and `reviewer/08-review-report.md` moved to `.archive/2026-12-23T07-33-12Z/`.
- Recorded Pass: BA, solution-designer, QA wave-1 (`Pass`, 06:56:46Z), backend-developer wave-1 (`Pass`, 07:02:56Z, re-recorded with BLOCK-1 email-sample fix + R-9 cleanup committed `f193d4c7d`).
- Recorded Changes-requested (known infra defect, deferred): engineering-code-reviewer `SHADOW_CHARGE_INFRA` (round 5; code review substantively Pass).
- HEAD at 07:40Z: `1f5cfa8ec` (shared `main`).

## Why it is blocked
The seats now PASS, but the engine refuses to record the release-bound Pass:

1. `engineering-qa-engineer-wave-2` fresh session `ses_cfcf579ca6530a54dbb575c4823c9bbd186e83fb53abe4fbd5487a65fdf57fa3` (attempt 8) returned `<verdict>Pass</verdict>` with receipts on HEAD `1f5cfa8ec`: exact-file 16/16, explorer slice 43/43, legacy+MCP 41/41, white-box gate `white_box: true` (16/43/41), ruff exit 0. Record refused:
   > MCP_E_VERIFICATION_FAILED: Validation for engineering-qa-engineer-wave-2 cannot certify this release: the approved commit or verification inputs have changed. (gate=release_revision, reason=inputs-changed, revision=1f5cfa8ec6bebcba153e1181324caf977cae93b8)
2. Earlier the same refusal (revision `f436d0ef9...`) was recovered per its `fix_hint` with `ai-kit-state-recover op=stage_rollback target_stage=engineering-qa-engineer-wave-2`; the rollback archived `qa/07-qa-report-w2.md` and `reviewer/08-review-report.md`, re-queued both stages, and the same race repeated on the next run.
3. `engineering-code-reviewer` `ses_8fefc26097032061aae8662b76aeb899a0aecc7f3a1d20905b80fb448bb9c51e` returned `<verdict>Pass</verdict>` (BLOCK-1/R-9 resolved, ruff exit 0) but was again shadow-charged for `docs/modules/M-034-model-router/reviewer/08-review-report.md` written by another lane during its run, so the engine stamped Changes-requested; not recorded because the QA Pass record was refused first.
4. Cause of the race: other lanes (M-021/F-122, M-032, M-033, M-034, M-016) commit to shared `main` every few minutes (`docs/intel/_run-claim.json`, lane docs, merge commits). Any QA/review run of 5–10 min is guaranteed to end on a revision different from the one minted at the last producing-stage `sdlc_stage_done`, so the `release_revision` gate reports `inputs-changed` and no Pass can be recorded on this shared worktree.
5. Also observed at 07:35Z and 07:40Z: the shared worktree briefly reported ~250 `M` files under `services/agent-orchestrator/app|tests` and `apps/desktop-ui` with an EMPTY `git diff` (stat/line-ending churn from a concurrent shared-tree operation, not F-105 edits); it clears after the concurrent P9 commit. At the same time F-105 `qa/07-qa-report-w2.md` and `reviewer/08-review-report.md` show `D` in the worktree because the rollback archived them and the refused records did not re-materialize them.

## Exact dirty paths (07:40Z, F-105-relevant)
- `D docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/qa/07-qa-report-w2.md` (archived copy: `.archive/2026-12-23T07-33-12Z/qa/07-qa-report-w2.md`)
- `D docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/reviewer/08-review-report.md` (archived copy: `.archive/2026-12-23T07-33-12Z/reviewer/08-review-report.md`)
- `M docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/_state.md` (rollback state, uncommitted)
- `?? docs/modules/M-010-page-analysis/_features/F-105-context-aware-crawler/.archive/2026-12-23T07-33-12Z/`
- Whole `services/agent-orchestrator/app|tests` + `apps/desktop-ui` stat-churn `M` list (empty content diff; other lanes' operation).

## Next action
1. **Stop running QA/review on the shared `main` worktree.** The `release_revision` race cannot be won while peer lanes commit every few minutes.
2. Run the F-105 lane on an isolated worktree/branch bound to its own validation candidate (the original lane branch `ai-studio/lane/TRI-1797929801218-4563-mxzgqg0l` already holds QA wave-2 Pass at `705598a29`; it needs a session bound to `.../turn-worktree/65f58541eaa7/l-101540-mxzgqg0l` to `git merge main` and resolve 4 conflicts keeping lane versions, then `session action=merge_lane`).
3. On that isolated tree: re-run QA wave-2 + code-reviewer Passes against the stable candidate, `ai-kit-state-recover op=released kind=feature id=F-105`, commit reports by pathspec, append the release entry to `docs/JOURNAL.md`, `sdlc_release(done)`.
4. Do NOT dispatch a verify seat for M-010 (module contract `tct_18ee3bc4` is `verification_pending`; module release is certified by `ai-kit-state-recover op=released id=M-010` when all stages pass).
5. Code-side status: F-105 implementation is complete and committed in `main` (`e4acca770` + BLOCK-1 fix `f193d4c7d`, oracle updated `tests/explorer/test_context_aware_crawler.py:40`, `white_box_scopes["M-010/F-105"]` in `docs/intel/_gates.json`). Only the release-record step is blocked.
