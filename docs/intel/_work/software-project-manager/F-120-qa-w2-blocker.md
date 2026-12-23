# F-120 / M-016 tier-routing-factory — blocker note (2026-12-23, ~08:55Z)

State (docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/_state.md):
- current-stage = engineering-qa-engineer-wave-2; stages-queue = [engineering-qa-engineer-wave-2] ONLY.
- Completed/recorded: BA, solution-designer (rev 2), QA wave-1, backend-developer wave-1, **engineering-code-reviewer Pass**
  (recorded on fresh seat ses_33408e21, candidate cbddbbe5c, reviewer/08-review-report.md rewritten there; docs committed
  a26edd067). QA wave-2 recorded Changes-requested by the engine (seat stamped Pass but seat-mutation shadow charges hit).
- Lead claim: tab-cf6d5bb94c3f9726 (M-016/F-120, attempt 11). Autopilot resumed backend-developer-wave-1
  (ses_ca74bca3c63c373b8934abdeb7198a653d904850237b8e407260a8ec4b87698c) after the QA wave-2 Changes-requested.

Why QA wave-2 Pass is not recorded — [seat-mutation] harness refusals on the fresh QA seat ses_16934658 (stamped Pass
at HEAD ea9a4661b, receipts run_call_00_cEX3B9e9qQKF4OsS0UDt7496 → 70 passed, run_call_01_Baj8pr4JvnDGqkLUZEMH9453 →
21 passed, ruff exit 0, check_layers exit 0):
1. "3 tracked file(s) that this seat's `edit` permission denies changed while its own shell commands ran
   (`docs/intel/knowledge/sdlc-run/m-011--790d31.md`, `m-016--4671c2.md`, `m-032--0e7979.md`), and no writer could be
   attributed" — these are the projection/daemon-written knowledge files; the seat cannot write them and they change
   on every projection rebuild.
2. "1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view
   (`docs/intel/_run-claim.json`) ... charged to this seat (mode=shadow)" — the shared claim ledger is rewritten by
   every live tab's heartbeat / sdlc call (M-032, M-011/F-107, M-020/F-121, M-035 were concurrently active).
These charges are not terminal: they release when the writer records / adopts the files, or on a fresh verifier.

What worked for the code-reviewer (repeat it): after committing docs/intel/_run-claim.json + _meta.json and the lane
docs (clean tracked tree), dispatching a FRESH code-reviewer (cold session; the reused one hit the resume ceiling)
straight into the scoped checks landed a Pass the engine recorded (cbddbbe5c, fresh seat ses_33408e21).

Next steps for software-project-manager:
1. Wait for the autopilot-resumed backend-developer ses_ca74bca3 to settle; if it passes, autopilot re-dispatches
   QA wave-2 (fresh seat; the prior contract settled verified). Record its Pass with sdlc_stage_done as soon as its
   envelope lands (fresh seat, short battery: pytest 4 files -q → 70 passed; test_usage_tier_ledger.py → 21 passed;
   ruff check app tests; check_layers.py).
2. If the re-dispatched QA wave-2 is again charged [seat-mutation] on docs/intel/knowledge/sdlc-run/*.md or
   docs/intel/_run-claim.json: commit those paths by pathspec (adopt), then dispatch ONE fresh qa-engineer at the then
   current HEAD during a quiet window on the ledger (fewer live PM tabs), and record Pass immediately at settle.
3. Then `ai-kit-state-recover op=released kind=module id=M-016/F-120`. The release gate requires the recorded
   engineering-code-reviewer Pass (present, cbddbbe5c) and a QA wave-2 Pass recorded on the current commit — if HEAD
   moved (docs/intel commits by other lanes) before op=released, requeue QA wave-2 with
   `ai-kit-state-recover op=stage_rollback target_stage=engineering-qa-engineer-wave-2` (force=true is past the
   rollback ceiling for this stage) and re-verify.
4. Append the F-120 release entry to docs/JOURNAL.md (an F-120 shipped-behaviour entry already exists from the
   backend-developer rework), commit post_release_paths (docs/modules/M-016-model-connections/**,
   docs/intel/_run-claim.json, docs/intel/_meta.json), then `sdlc_release status=done`.

Facts verified this session (child-reported receipts, read in envelopes; no pytest run by the PM seat):
- QA wave-2 fresh seat ses_16934658 at ea9a4661b: 70 passed (run_call_00_cEX3B9e9qQKF4OsS0UDt7496), 21 passed
  (run_call_01_Baj8pr4JvnDGqkLUZEMH9453), ruff exit 0, check_layers OK 235 files, 23/23 acceptance-map rows.
- code-reviewer fresh seat ses_33408e21 at cbddbbe5c: Pass recorded; ruff exit 0, check_layers exit 0.
- code/test tree unchanged since 722fbdc87 (empty git diff for services/agent-orchestrator/app and tests).
