# M-013 — release records dropped from the main working copy (resolved 2026-12-10)

## Status: resolved

Both halves of the incident are closed on `main`:

| Half | Restored by | Evidence |
|---|---|---|
| Release documents (`release/`, `evidence-audit/`, `dev/`, `_evidence.json`, feature-briefs, `_state.md` frontmatter) | `ba626acf0`, `6690d55f3` | `_state.md` carries `released: true` and `release-revision: b00b5f6fa…`; no `[CẦN BỔ SUNG]` left in `_features/*/feature-brief.md` |
| Source + tests + migration step | `132e96688` (from the release candidate `effd08655`) | `app/campaigns/{__init__,service,verdict}.py`, `app/agents/{analyzer,optimizer,runner_healer}.py`, 7 `tests/test/test_f0{45,46,47,52,53}*` files, and `_v4_campaigns` at `services/agent-orchestrator/app/storage/migrations.py:295` |
| White-box gate declaration + receipt | `64d8fd083` | gate re-ran green; `pytest` on the 7 M-013 files → 83 passed (2026-12-10) |

`ai-kit query --preset module-snapshot --module M-013` reads `verified`. The one item still
outstanding is not this incident: `contract-closure` on `_state.md` lists orchestrator run
contract `tct_dc88504a-…` as deferred until that run ends.

Opened 2026-12-09 by the roadmap session. Correction (2026-12-10): **the merge dropped the
module's code too**, not just its documents. `main` has no `app/campaigns/`, no
`app/agents/{analyzer,optimizer,runner_healer}.py` and none of the seven `tests/test/test_f0{45,46,47,52,53}*.py`
files, and its migration ladder jumps from `_ACCOUNT_DATA_V3` (M-012) straight to
`_v4_plugin_audit` (M-014) — the `campaigns` schema step is gone. 13 code/test files are
missing; `git diff --name-status 8f29f9477 effd08655 -- services/agent-orchestrator` lists
them as `A`.

Consequence: `ai-kit sdlc gate --module M-013 --declare white_box "<7 pytest files>"` is
refused with `unbounded-test-command` / `empty-scope` precisely because those files do not
exist in `main`. The gate cannot be declared until the code is back.

The release record below is missing as well — that is the smaller half of the same incident.

## What is missing

`effd08655 chore(release): record M-013` and `8a7e211ce chore(gates): declare M-013 …` are
ancestors of `main` HEAD `8f29f9477`, yet the tree no longer carries their content:

```
git diff --stat HEAD effd08655 -- docs/modules/M-013-execution-healing
 42 files changed, 5129 insertions(+), 96 deletions(-)
```

- `release/10-release-note.md`, `evidence-audit/09-…`, `dev/05-…` and `_evidence.json`
  (module + 5 features) are absent from the directory entirely.
- The five `_features/*/feature-brief.md` are back to scaffold placeholders — the real
  AC-29..AC-54 text is gone.
- `_state.md` reads `status: in-progress` with no `release-revision` / `released: true`.
- `docs/intel/_gates.json` carries none of the three M-013 commands added by `8a7e211ce`.
- `docs/JOURNAL.md` has no `- Released M-013 at b00b5f6fa…` line.
- `ai-kit query --preset module-snapshot --module M-013` → `proposed`.

M-009, M-010, M-011 and M-012 still hold `release-revision` plus `released: true`, so the
damage is scoped to M-013.

## Cause (measured, not assumed)

The release commit is an ancestor, so nothing was reverted deliberately: a merge resolved the
`docs/modules/M-013-execution-healing/**` paths toward the side that had deleted them.

## Why it is still open

Every agent seat is blocked from writing the main working copy:

```
[foreign_working_tree] Refused before running: this command (git checkout) would change
another working copy of this project (D:\Works\Tools\AI-QA-Test-Studio), while this session
works in its own working copy (...\turn-worktree\65f58541eaa7\s-33cafac2c353).
```

```
[selection-mismatch] The direct implementation has no active intake accounting owner for
triage TRI-1796822347584-bde4: no session above this dispatch holds an armed lane for that
record (superseded, disarmed, or not restored after a restart).
```

Hand-writing `_state.md` / `_evidence.json` is not an option: those are CLI-owned ledgers and
every writer tool refuses the path — verbatim:

```
State files are mutated only via ai-kit-state-update / the claim ledger — never raw writes
(docs/modules/M-013-execution-healing/_state.md is CLI-owned). Do not retry with another
writer tool; every one refuses this path.
```

So the state half needs a seat that holds `ai-kit-state-recover` **and** runs in the main
working copy: that seat runs `ai-kit-state-recover op=released id=M-013` (or `op=field kind=module
id=M-013 field=clarification-notes`) after the `git checkout` above, and the projection follows.

## Recovery (run in `D:\Works\Tools\AI-QA-Test-Studio`, byte-exact)

```bat
git checkout effd08655 -- docs/modules/M-013-execution-healing
git commit -m "docs(M-013): restore release records dropped by a merge resolution"
ai-kit-gate --declare white_box --module M-013 "pytest services/agent-orchestrator/tests/test/test_f045_runner_healer.py services/agent-orchestrator/tests/test/test_f046_analyzer.py services/agent-orchestrator/tests/test/test_f047_optimizer.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py services/agent-orchestrator/tests/test/test_f053_verdict_rules.py services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py"
```

Then append to `docs/JOURNAL.md`:

```
- Released M-013 at b00b5f6fa6a712597f986880065ba03535f326ec.
```

Finally refresh the projection (`ai-kit-state-recover op=released id=M-013`, or the
`ai-kit-state-update op=field … clarification-notes` nudge proven on M-004) and confirm
`module-snapshot --module M-013` reads `verified`.

## Verification after recovery

- `git diff --stat effd08655 -- docs/modules/M-013-execution-healing` shows only the
  `.archive/**` and `_state.md.bak.*` snapshots, no release content.
- `_state.md` carries `released: true` and `release-revision: b00b5f6fa…`.
- No `[CẦN BỔ SUNG]` remains in `_features/*/feature-brief.md`.
- `module-snapshot --module M-013` → `verified`.
