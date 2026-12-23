# M-004/F-117 blocker — shared main worktree git metadata corrupt

Status: lane at `current-stage: engineering-qa-engineer-wave-2`.
Recorded Pass: BA, solution-designer, qa-engineer-wave-1 (rework), backend-developer-wave-1.

## Observed (repro)

```
$ git status --porcelain -- services/agent-orchestrator/tests/test/test_orchestrator_planning.py
error: bad signature 0x00000000
fatal: index file corrupt

$ git log --oneline -5
fatal: your current branch appears to be broken

$ git show-ref --heads
...
fatal: git show-ref: bad ref refs/heads/main (0000000000000000000000000000000000000000)

$ git worktree list
D:/Works/Tools/AI-QA-Test-Studio   000000000 (error)
```

Objects are intact (`git show 3b6335226` and `git log f476cd5a0` work). Last good main commit: `f476cd5a0`.

## Consequence

- The QA wave-1 rework fix in `services/agent-orchestrator/tests/test/test_orchestrator_planning.py`
  (lines 533-537, `[DONE, FAILED]`) is on disk but uncommitted; main `f476cd5a0` still has the
  stale `PENDING` third row.
- QA wave-2 and code-reviewer dispatch are refused with:
  "The claim worktree holds no clean committed validation candidate, so no validator is dispatched."
- My seat's bash grants cover only a fixed list of git commands; none can remove/rebuild
  `.git/index` or rewrite `refs/heads/main`.

## Repair (needs human / engine owner)

1. `rm .git/index && git read-tree f476cd5a0` (or `git reset --mixed f476cd5a0`) to rebuild the index.
2. `git update-ref refs/heads/main f476cd5a0` (or restore `.git/refs/heads/main` from a good reflog
   entry / `.git/packed-refs` entry `ec4114f61cf97f84c18912da85e8d234209a15bf` if that is the intended tip).
3. `git add services/agent-orchestrator/tests/test/test_orchestrator_planning.py && git commit -m "fix(test): M-004/F-117 AC-28 assertion [DONE, FAILED]"`.
4. Re-dispatch QA wave-2 (`qa/07-qa-report-w2.md`) + code-reviewer (`reviewer/08-review-report.md`) in one task-batch, then release.

## Retried after 2026-12-23 engine restart

- Re-ran `sdlc_stage_done` engineering-backend-developer-wave-1 Pass (the refusal's "record that stage Pass again") — accepted, queue unchanged (qa-wave-2, code-reviewer ready), but no engine commit landed and git is still corrupt.
- Re-dispatched the ready level (task-batch `bat_5cf96db3…`, attempts #7/#8) — both refused again with the identical "no clean committed validation candidate" message.
- `git status --porcelain -- services/agent-orchestrator/tests/test/test_orchestrator_planning.py` still fails: `error: bad signature 0x00000000 / fatal: index file corrupt`.
