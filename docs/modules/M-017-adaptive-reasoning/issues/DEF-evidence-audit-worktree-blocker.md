# BLOCKER — evidence audit cannot be dispatched (M-017)

**Status: resolved — M-017 released.** The Rust lane's nine files were committed; `utility-evidence-auditor` recorded **Pass** (`evidence-audit/09-evidence-audit-report.md`, commit `e5c19ab83`) and the module was released at `e5c19ab83c98dde668bb2d5480f0e67533a3fe81` (`release/10-release-note.md`, release commit `94ba7de0b`). `_state.md` records `status: done`, `current-stage: closed`, `released: true`.

Recorded by: software-project-manager (M-017 lane) — 2026-12-11
Stage blocked: `utility-evidence-auditor` (M-017, all prior stages recorded Pass)

## Refusal (verbatim, three dispatches)

> The claim worktree holds no clean committed validation candidate, so no validator is dispatched.
> The engine commits the lane's declared delivery when its producing stage records Pass; that
> record's validation_candidate names the changed paths outside the delivery and the seat that
> owns them.

## Exact dirty paths (content, not porcelain churn)

`git diff --stat -- crates` → 9 files changed, 133 insertions(+), 75 deletions(-):

- crates/qa-core-py/src/json.rs
- crates/qa-core-py/src/lib.rs
- crates/qa-core-py/src/sha256.rs
- crates/qa-core-py/tests/contract_shape.rs
- crates/qa-core-py/tests/workspace_contract.rs
- crates/qa-supervisor/src/bin/sup_helper.rs
- crates/qa-supervisor/src/lib.rs
- crates/qa-supervisor/tests/supervisor_lifecycle.rs
- crates/qa-workspace-mcp/src/main.rs

These are another lane's in-progress Rust work. The M-017 lane committed everything it owns
(`22ff8926d` review re-issues, `375b69733` intel bookkeeping) and must not commit or revert
another lane's `crates/**`.

## Next action (single)

The owning Rust lane (or the operator) commits or stashes those nine files. Then:

1. dispatch and record `utility-evidence-auditor` (its `stage_after` edges are satisfied);
2. `ai-kit-state-recover op=released id=M-017` bound to `e48505f9d`;
3. `powershell -NoProfile -File scripts/rebuild-projection.ps1` → expect M-017 `verified`.

## Lane state at record time

Recorded Passes: business-analyst, solution-designer, security design, QA wave 1,
backend dev wave 1, QA wave 2 (`e51953017`), security review (`e48505f9d`),
code review (`e48505f9d`). White-box scope green: 53 pytest + 13 node, exit 0 each.
Release not recorded; release note frontmatter still owned by the root session.
