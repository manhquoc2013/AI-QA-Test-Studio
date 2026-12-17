# Carried foreign dirty path — M-017 state backup (not this lane's)

**Status: resolved.** The backup is no longer untracked: `docs/modules/M-017-adaptive-reasoning/_state.md.bak.2026-12-11T08-07-48Z` is tracked in `main` (added by `d9d7bb30e`, alongside three sibling `_state.md.bak.*` snapshots); no working-tree dirt remains.

Recorded 2026-12-11 by the M-019 lane while clearing working-tree hygiene for its release gate.

- **Path:** `docs/modules/M-017-adaptive-reasoning/_state.md.bak.2026-12-11T08-07-48Z`
- **State:** untracked (`git status --porcelain -- docs/modules/M-017-adaptive-reasoning`
  reports `??`), zero bytes of content-level diff against HEAD because untracked files are not
  in the index.
- **Owner:** the M-017 Adaptive Reasoning lane (released at `e5c19ab83`, release commit
  `94ba7de0b`). It looks like a manual backup taken from a session that edited `_state.md`.
- **Why it matters here:** the M-019 release gate refuses with
  `MCP_E_VERIFICATION_FAILED … no clean committed delivery is available` when a tracked file is
  dirty. This path is untracked, so it does not by itself block the commit check — it is
  recorded because the M-019 lane must not commit or delete another lane's file.
- **Action for the M-017 owner (not M-019):** either `git add` it to M-017's own history, move
  it out of the workspace, or delete it once the backup is no longer needed. Do **not** expect
  M-019's commits to include it.

The other working-tree entries during M-019 were engine-owned (`docs/intel/_meta.json`,
`docs/intel/_run-claim.json`, the intake outcome files, `docs/modules/M-019-skill-packages/_state.md`);
the release flow commits those itself.
