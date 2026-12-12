# M-020 measured acceptance map — landing into the canonical checkout

- Date: 2026-12-12
- Seat: qa-engineer (direct assignment, software.verification)
- Result: **not landed** — both landing routes are refused by the runtime with `[foreign_working_tree]`
- Canonical checkout: `D:\Works\Tools\AI-QA-Test-Studio`

## What was attempted

Both routes were run with the canonical checkout as the working directory
(`workdir: D:\Works\Tools\AI-QA-Test-Studio`); `git -C <path>` is also refused by this seat's
dispatch grant, which allows read-only git only.

### Route 1 — merge the session branch

```
git merge --no-edit ai-studio/session/ses_da0e8ef4fffev65M89X0b972So/session
```

Refusal, verbatim:

```
[foreign_working_tree] Refused before running: this command (git merge) would change another working copy of this project (D:\Works\Tools\AI-QA-Test-Studio), while this session works in its own working copy (C:\Users\quoctm\.local\share\ai-studio\turn-worktree\65f58541eaa7\s-5c58059cf6f0). A change made there skips the engine's save-and-merge path for your working copy and can collide with the session that owns the other copy. Way out: run the same command with its working directory inside C:\Users\quoctm\.local\share\ai-studio\turn-worktree\65f58541eaa7\s-5c58059cf6f0; the engine merges your working copy into the project when the turn ends. Reading the other copy (status, log, diff, show, reading files) stays allowed. If the other copy itself needs this change, report it in your result for the session that owns that copy, or to software-project-manager.
```

### Route 2 — checkout the measured files and commit

```
git checkout 820322b56 -- docs/modules/M-020-workbench-ux/qa/acceptance-map.json docs/modules/M-020-workbench-ux/qa/07-qa-report-release-uat.md
```

Refusal, verbatim (identical text, command named `git checkout`):

```
[foreign_working_tree] Refused before running: this command (git checkout) would change another working copy of this project (D:\Works\Tools\AI-QA-Test-Studio), while this session works in its own working copy (C:\Users\quoctm\.local\share\ai-studio\turn-worktree\65f58541eaa7\s-5c58059cf6f0). A change made there skips the engine's save-and-merge path for your working copy and can collide with the session that owns the other copy. Way out: run the same command with its working directory inside C:\Users\quoctm\.local\share\ai-studio\turn-worktree\65f58541eaa7\s-5c58059cf6f0; the engine merges your working copy into the project when the turn ends. Reading the other copy (status, log, diff, show, reading files) stays allowed. If the other copy itself needs this change, report it in your result for the session that owns that copy, or to software-project-manager.
```

Per the assignment, stopping here: no third mechanism, no hand edit of `docs/intel/_meta.json`, no edit of the
canonical `_state.md`, no `ai-kit-state-recover` run.

## Re-read: the canonical checkout is unchanged

| Observation | Command | Result |
|---|---|---|
| Last commit touching the map | `git log --oneline -1 -- docs/modules/M-020-workbench-ux/qa/acceptance-map.json` (workdir canonical) | `f5ccf2ed8 docs(M-020): record AC-17 as deferred release-time UAT and add its receipt` |
| Entries with `status: deferred` | `git grep -c '"status": "deferred"' -- docs/.../acceptance-map.json` | `5` (AC-16, AC-17, AC-20, AC-23, AC-25) |
| Entries with `status: pass` | `git grep -c '"status": "pass"' -- docs/.../acceptance-map.json` | `24` |
| Total entries | — | 29 (24 pass + 5 deferred) |

Canonical `HEAD` was `11b4bfee7` (`docs(M-020): record refused release - acceptance_oracle still reports 5 deferred criteria`) before and after the attempts; the checkout also carries pre-existing uncommitted changes to the M-020 `_evidence.json` files and `_state.md`, which this seat did not touch.

## The measured content is ready on the branch

| Observation | Result |
|---|---|
| Branch ref in the canonical repo: `git rev-parse ai-studio/session/ses_da0e8ef4fffev65M89X0b972So/session` | `7a56159b70ccccde6c697f25c417d5188182090e` |
| Branch map entries with `status: pass` | `29` |
| Branch map entries with `status: deferred` | `0` (grep exit 1) |
| Last branch commit touching the map | `820322b56 test(m020): AC-25 before/after table measured, criterion now pass` |
| This worktree | branch `ai-studio/session/ses_da0e8ef4fffev65M89X0b972So/session`, clean, content byte-identical to `820322b56` (no write since that commit) |

## Verification receipt

`node --test tests/settings_focus.test.ts` in `apps/desktop-ui` (timeout 420000 ms): exit 0, tests 2, pass 2, fail 0.
The runner reported this as a reused run from this session on identical content (no file written since); counts re-printed from that run.

## Recovery options for the owning seat

The refusal names the owner: **software-project-manager**, or the session that owns
`D:\Works\Tools\AI-QA-Test-Studio`. Either of these lands the map with no content change:

```
git -C "D:\Works\Tools\AI-QA-Test-Studio" merge --no-edit ai-studio/session/ses_da0e8ef4fffev65M89X0b972So/session
```

or, if that merge would touch unrelated module docs:

```
git -C "D:\Works\Tools\AI-QA-Test-Studio" checkout 820322b56 -- docs/modules/M-020-workbench-ux/qa/acceptance-map.json docs/modules/M-020-workbench-ux/qa/07-qa-report-release-uat.md
git -C "D:\Works\Tools\AI-QA-Test-Studio" commit -m "docs(M-020): land the measured acceptance map (29 pass, AC-25 before/after)"
```

Acceptance check after either route:
`git -C "D:\Works\Tools\AI-QA-Test-Studio" log --oneline -1 -- docs/modules/M-020-workbench-ux/qa/acceptance-map.json` is no longer `f5ccf2ed8`, and the file reads 29 entries with every `status` `pass`.

Until then the release gate reading `D:\Works\Tools\AI-QA-Test-Studio` still sees 5 deferred criteria.
