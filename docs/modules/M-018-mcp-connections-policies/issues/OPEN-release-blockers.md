# M-018 — open items at hand-off (release not closed)

**Status: resolved — M-018 released (2026-12-11).** `_state.md` records `status: done`, `current-stage: closed`, `released: true`, `release-revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45`; release commit `5ebf58ca6`. All four items below are closed:
1. `release/10-release-note.md` exists (commit `5ebf58ca6`) with every stage verdict Pass.
2. No acceptance receipt was owed: `evidence-audit/09-evidence-audit-report.md` records that no criterion is deferred to the evidence-audit stage (map carries no `due_stage`), so `acceptance-receipts.json` is intentionally absent.
3. `utility-evidence-auditor` is recorded **Pass** at `evidence-audit/09-evidence-audit-report.md`.
4. The cross-module ladder reds (`projects_clear_app_settings` trigger, M-012 ladder pin) were fixed in `main`; the full Python gate batches now pass.

**Recorded:** 2026-12-10 · **Lane head:** `73dc5cf3d` · **Code head:** `f465a823a`

The lane reached the release gate with every engineering stage recorded **Pass** and the module's own evidence green. It was **not** released. Two blockers need a seat or a decision this lane's project manager does not hold; a third is another module's debt.

## 1. Release note cannot be written from the PM seat

`write_artifact stage=engineering-release-manager` → `policyBlocked` on
`docs/modules/M-018-mcp-connections-policies/06b-engineering-release-manager-report.md`:
the PM's `edit` grant covers only `docs/JOURNAL.md`, `docs/modules/**/issues/*.md`
and `docs/intel/_work/software-project-manager/*.md`.

**Fix:** dispatch a release seat (or `build`) with
`docs/modules/M-018-mcp-connections-policies/release/10-release-note.md` as its
output artifact. The full note text is composed in the lane's final report:
gate verdict table, verification commands with results, invariants, and the five
known issues carried forward.

## 2. Four F-064-AC-7 acceptance receipts are unwritten

`docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json`
is writable only by an `evidence-auditor` dispatch whose declared output is that
path. Every attempt failed on a dirty worktree (now resolved) or the 3-failure
dispatch cooldown, which re-arms on every resume; the last refusal named
`2026-12-10T13:37:50.046Z` and then the resume path returned
"Session … no longer carries the current task-contract publication capability".

The verified payload is committed at
`docs/intel/_work/evidence-auditor/m018-f064-ac7-acceptance-receipts.md`
(array of four, revision `f465a823a`, `node --test apps/desktop-ui/tests/mcp_connections.test.ts`
pass 4 / fail 0).

**Fix:** after the cooldown, one fresh `evidence-auditor` dispatch with
`output_artifact` = that JSON path, copying the staged array verbatim; then resume
`utility-evidence-auditor` and record its Pass.

## 3. `utility-evidence-auditor` is halted

Its contract `tct_b75ba381-a4f2-4718-8757-38367ef549f2` settled Changes-requested on
item 2, not on a red check — the audit reproduced every module command itself and
attributed the only remaining reds to other lanes. `op=released` names this contract
among four open work items.

## 4. Cross-module white-box red (not M-018's code)

`_evidence.json` reads `white_box: false` because the *global* half is red:

- `test_f035_ac4_*ladder*` (40/1) and its `tests/explorer/` twin (26/1) →
  `sqlite3.OperationalError: no such table: main.projects` at `migrations.py:366`,
  v6 trigger `projects_clear_app_settings` — owner: M-015 lane.
- M-012 `test_account_lease.py::test_migration_three_extends_the_ladder…` — owner: M-012 lane.

Confirmed pre-existing: `f465a823a` touches no `migrations.py`, whose last change is
M-015's `50e046e72`. M-018's own declared scope is green:

```
pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py \
       services/agent-orchestrator/tests/test/test_mcp_policy.py      → 36 passed
pytest services/agent-orchestrator/tests/test/test_mcp_connections.py → 22 passed
node --test apps/desktop-ui/tests/mcp_connections.test.ts             → 4 passed
```

## What is done

Eight stages Pass (BA, designer, security design, QA wave 1, backend wave 1,
frontend wave 1, security review round 2, code review round 2) plus QA wave 2 Pass.
Two defects found by the gates were fixed, not shipped: the Critical
caller-manifest-becomes-argv path, and the boot regression that made a default
`create_app()` raise `UnknownSettingKey` (41 white-box assertions red → 18 passed).
