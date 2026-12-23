# F-120 / M-016 tier-routing-factory — blocker note (2026-12-23, ~09:20Z)

State (docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/_state.md):
- current-stage = engineering-qa-engineer-wave-2; stages-queue = [engineering-qa-engineer-wave-2] ONLY.
- Recorded: BA, solution-designer rev 2, QA wave-1, backend-developer wave-1, **engineering-code-reviewer Pass**
  (fresh seat ses_33408e21, candidate cbddbbe5c, committed a26edd067).
- QA wave-2: three fresh seats (ses_16934658, ses_9c59a7bf) each stamped verdict Pass on the code (70 passed + 21 passed,
  ruff exit 0, check_layers exit 0, 23/23 acceptance-map rows) and each time the engine recorded **Changes-requested**
  because of a [seat-mutation] harness charge. Last round (ses_9c59a7bf, revision 54130da32, receipts
  run_call_00_OrM0TMSzjYaa1OMu3vU05430 → 70 passed, run_call_01_9TrROI5VCsG4cawBL9kD2213 → 21 passed):
  "[seat-mutation] Pass not accepted: 2 tracked file(s) in the SHARED tree changed while this seat's command ran inside
  its isolated view (`apps/desktop-ui/src/components/settings/ModelRecommendations.tsx`,
  `apps/desktop-ui/src/components/workbench/SuiteTree.tsx`), and no other writer can be attributed".
  Those two UI files belong to another live lane (desktop UI work in progress) — do NOT commit them mid-edit.
- Earlier charges that were adopted and committed by this PM: docs/intel/_run-claim.json (670a3fb45, cbddbbe5c,
  a26edd067, 2287e6841, 54130da32), docs/intel/knowledge/sdlc-run/m-011--790d31.md, m-016--4671c2.md,
  m-032--0e7979.md (2287e6841).
- After the last Changes-requested the autopilot resumed backend-developer-wave-1 (ses_ca74bca3) again; it settles Pass
  with no code change (F-120 source/tests byte-identical to 722fbdc87), then QA wave-2 is re-dispatched.

Why it loops: every QA (or code-reviewer) seat runs its shell commands in the shared main worktree; while it runs,
any other live lane's file changes (UI edits, docs/intel ledger heartbeats, projection-written knowledge files) are
charged to the seat, the seat's Pass is refused, and the engine re-queues the stage.

What worked once (code-reviewer, cbddbbe5c): dispatch a FRESH seat at a moment when the worktree is quiet and commit
docs/intel/_run-claim.json + _meta.json first; the Pass was then recorded cleanly.

Next steps for software-project-manager:
1. Find a quiet window on `git status --porcelain -- services/agent-orchestrator apps/desktop-ui` (no other lane
   mid-edit) and commit shared intel/ledger/docs first; then dispatch ONE fresh qa-engineer for
   engineering-qa-engineer-wave-2 (output qa/07-qa-report-w2.md; battery pytest test_llm_tier_routing + test_llm_factory
   + test_model_bindings + test_budget_guard -q → 70 passed; test_usage_tier_ledger.py -q → 21 passed; ruff; check_layers).
2. If its Pass is accepted, IMMEDIATELY `ai-kit-state-recover op=released kind=module id=M-016/F-120` (the release gate
   needs the recorded code-reviewer Pass — present — plus a QA wave-2 Pass on the current commit; if HEAD moved,
   requeue QA wave-2 with `op=stage_rollback target_stage=engineering-qa-engineer-wave-2` force=true and re-verify).
3. Then append the F-120 release entry to docs/JOURNAL.md, commit post_release_paths
   (docs/modules/M-016-model-connections/**, docs/intel/_run-claim.json, docs/intel/_meta.json), `sdlc_release status=done`.
