---
id: AM-119b46d76608798b
kind: gotcha
topic: p9-shared-worktree-validator-candidate
tags: []
importance: 0.8
agent: 
created: 2026-12-23T04:02:50.281Z
updated: 2026-12-23T04:02:50.281Z
---

P9 shared main worktree: validator dispatch (qa-engineer wave-2 / code-reviewer etc.) is refused with 'The claim worktree holds no clean committed validation candidate' while ANY tracked file is uncommitted, including other lanes' state docs and code; M-004/F-117 qa-wave-2 r8-r10 refused 4x on 2026-12-23. Committing shared dirt does not hold: sibling P9 lanes rewrite state/code within seconds and the commit-capture gate blocks committing paths freshly written by live peers. Clear or quiesce sibling lanes (or isolate lane worktrees) before dispatching a validator; route the changed paths to their owning seat per the refusal text.
