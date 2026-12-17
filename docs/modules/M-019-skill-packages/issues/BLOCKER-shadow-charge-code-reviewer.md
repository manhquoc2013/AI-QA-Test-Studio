# Blocker — code-reviewer stage cannot be recorded Pass (shared-tree mutation charge)

Recorded 2026-12-11 by the M-019 lane. Status: **resolved — M-019 released.** `_state.md` records `status: done`, `current-stage: closed`, `released: true`, `release-revision: a5a4c276311a78b3c08f78a8d9441d2b92f6ca68` (release commit `9062efb58`); `release/10-release-note.md` is present with all 9 stages Pass, including `engineering-code-reviewer` and `utility-evidence-auditor`. The shadow charge was a harness attribution issue, not a code finding; `white_box_scopes.M-019` now also exists in `docs/intel/_gates.json`.

## What happens

`sdlc_stage_done` for `engineering-code-reviewer` is refused with:

> Cannot record verdict "Pass" for stage "engineering-code-reviewer": the code-reviewer session that ran it —
> ses_c9d666fd4799c8123f1a3b2315fa5cf38a20cbd0aa63604940552dd272846115 — settled verdict
> "Changes-requested" (confidence low).

The seat's own `<verdict_envelope>` says **Pass** (three consecutive runs, `docs/modules/M-019-skill-packages/reviewer/08-review-report.md`
frontmatter `verdict: Pass`), and its last message states no blockers. The settle is downgraded by:

> [seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran
> inside its isolated view (`docs/modules/M-019-skill-packages/security/06-security-review.md`), and no other writer
> can be attributed, so the change is charged to this seat (mode=shadow).

The named file is **another seat's artifact** (security-auditor wrote `security/06-security-review.md` in the same
window). The code-reviewer never opens it. The charge is therefore a false attribution produced by two sibling
seats settling in parallel over one checkout.

## Recovery already attempted (all of it)

1. Re-ran the seat three times — every envelope Pass; settle stays `Changes-requested (low confidence)`.
2. Committed every lane artifact so the worktree has no uncommitted delivery (`68bc95b95`, `0fe5b6afc`, `5c5b13742`,
   `280bdaf53`) — the charge is raised by the file's mtime/bytes, not by index state.
3. `ai-kit-state-recover op=stage_rollback target_stage=engineering-code-reviewer` twice (attempt 2; a third is
   refused without `force=true`), then dispatched a **fresh** code-reviewer contract — the charge re-attached.
4. `ai-kit verify --as-gate --module M-019` (the runtime's own "a later ai-kit run adopts it" advice) — no adoption.
5. `ai-kit-state-recover op=defer_known_defects` — refused (`neither the stage record nor the reviewing seat's latest
   verdict envelope carries a blocker`), which is itself confirmation that no substantive finding is open.

## Effect on the lane

- Every other stage of the fitted queue is recorded **Pass** with its artifact: business-analyst, solution-designer,
  security-design, qa-wave-1, backend-dev-wave-1, security-review, qa-wave-2.
- `utility-evidence-auditor` cannot be dispatched: its `stage_after` edge requires a Pass from
  `engineering-code-reviewer`, which this charge prevents from being recorded.
- `ai-kit-state-recover op=released` has therefore not been attempted; M-019 stays `released: false`.

## What unblocks it

Either (a) the runtime clears the shadow stamp for
`ses_c9d666fd4799c8123f1a3b2315fa5cf38a20cbd0aa63604940552dd272846115` (its own note says a later write or ai-kit run
adopts the file and releases the charge), or (b) the operator records `engineering-code-reviewer` Pass against
`280bdaf53` citing `reviewer/08-review-report.md` (frontmatter verdict Pass), then the evidence audit and
`ai-kit-state-recover op=released` can run. No code change is implied by either route — the reviewed source is
byte-identical to the source that both the security review and QA passed.
