# M-013 / F-119 — open blockers (orchestrator record)

Recorded 2026-12-23 by the F-119 software-project-manager at `current-stage: engineering-qa-engineer-wave-2`.

## B1 — shared repository corruption (primary, blocks every validator dispatch)

- `git status` → `error: bad signature 0x00000000` / `fatal: index file corrupt`
- `git show-ref --heads` → `fatal: git show-ref: bad ref refs/heads/main (0000000000000000000000000000000000000000)`
- `git rev-parse HEAD` → `fatal: ambiguous argument 'HEAD': unknown revision or path not in the working tree.`
- Consequence: fresh qa-engineer dispatch for `engineering-qa-engineer-wave-2` refused verbatim:
  "The claim worktree holds no clean committed validation candidate, so no validator is dispatched."
- Last lane commits landed before the corruption: `176797335` (recurrent_healer.py, repository.py hunks, oracle test),
  `52327d73d` (AC-65 oracle `signature=` fix + F-119 SDLC artifacts), `3b6335226` (shared-worktree clear of F-117/F-126 paths).
  Validation revision used by QA wave-2: `d68d261e9`.
- Recovery: restore `.git/refs/heads/main` from `.git/logs/refs/heads/main` (or packed-refs), rebuild the index
  (`git reset` / `git read-tree`), no history rewrite. Owner: human operator / build lead.

## B2 — QA wave-2 record refused by gate `acceptance_oracle` (`acceptance_criterion_deferred`)

- QA wave-2 (ses_4e6459c3, 74 passed, receipt `run_call_00_8QFdFhsJzyrZgGIDx3kD9844`, revision `d68d261e9`) settled Pass,
  but `sdlc_stage_done` refused the record on the AC-65 and AC-67 bullets of `qa/07-qa-report-w2.md`
  (the word `PENDING` in those bullets is read as a deferred criterion; AC-64 also mentions it and was not flagged).
- Fix: fresh qa-engineer dispatch, output_artifact `qa/07-qa-report-w2.md`, reword AC-65/AC-67 to measured PASS with
  concrete oracle test names and no deferral keyword; then record wave-2 Pass.

## B3 — code-reviewer Pass not accepted (seat-mutation shadow)

- `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/ba/00-lean-spec.md` changed in the shared tree
  while the isolated code-reviewer ran; its Pass (evidence in `reviewer/08-review-report.md`) was not accepted.
- Fix: dispatch a fresh code-reviewer after wave-2 records.

## Remaining queue

`engineering-qa-engineer-wave-2` → `engineering-code-reviewer` → release (`current-stage=released` not reached).
