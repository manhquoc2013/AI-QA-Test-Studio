# M-020 — issue log (owned by the M-020 project-manager lane)

**Status after cleanup (2026-12-15):** ISS-001 closed — `white_box_scopes.M-020` is present in `docs/intel/_gates.json` (added 2026-12-12). ISS-002 closed — the tracked dirt was committed by the release flow; the working tree is clean. ISS-003 closed — M-020 is released at `dbb75a547ff5f20a48af78f0f90e1165d81464f0` (`release-revision` in `_state.md`, release commit `c3c6b3a0a`). ISS-004 stays a recorded platform observation only (the `raise_risk` workaround restored the scrutiny stages; no repo action open).

Recorded during the M-020 pipeline run on 2026-12-11. Both items are **outside the
lane's write grant**; the lane continues around them.

## ISS-001 — `white_box_scopes.M-020` missing from `docs/intel/_gates.json`

- **Owner:** root session / operator (`docs/intel/**` is engine-owned).
- **Observed:** `docs/intel/_gates.json` declares `white_box_scopes` entries for
  `M-016`, `M-017`, `M-018`, `M-019` and no `M-020` key. Confirmed by grep of the
  file: `"M-01[6-9]"` matches at lines 53/56/60, no `"M-020"` key exists.
- **Effect:** M-020's white-box gate has no per-module command, so the release
  gate cannot run the desktop-UI oracle for this module.
- **Exact JSON entry requested** (same shape and root-relative form as M-017/M-018,
  exact test files, direct `node --test` runner, no package script):

```json
"M-020": [
  "node --test apps/desktop-ui/tests/app_shell.test.ts apps/desktop-ui/tests/f070_f071_contract.test.ts"
]
```

Add it inside the existing `white_box_scopes` object. Adjust the file list only if
this lane's delivery adds further acceptance test files.

## ISS-002 — foreign-lane tracked dirt in the working tree

- **Owner:** the root session that merged the gate receipts (timestamp
  `2026-12-11T12:29:53.905Z` is recorded inside the changed files).
- **Observed:** `git diff --numstat` reports real tracked modifications (not CRLF
  drift) in `_evidence.json` files of **already-released** modules — M-001..M-006
  and M-010 — plus `docs/intel/_run-claim.json`. The diff is a `--scope white_box
  --command <one command>` merge: each file gained
  `merged_commands`, `merged_at`, `partial: true`, and its `failed[]` /
  `commands` block was reordered. No M-020 path is involved.
- **Why not committed here:** those files belong to other lanes and to the root
  session; this lane neither commits nor reverts them.
- **Risk:** the M-020 release gate refuses on real tracked dirt
  (`MCP_E_VERIFICATION_FAILED … no clean committed delivery is available`). If it
  refuses and blames these paths, the root session must commit or revert them
  before M-020 can be released.

## ISS-003 — BLOCKER: `engineering-ui-ux-designer` has no seat in this crew

The fitted lane's first stage cannot be executed, so M-020 cannot advance past
`current-stage: engineering-ui-ux-designer`. The BA stage is the only stage
recorded (Pass, `ba/00-lean-spec.md`).

- **Stage:** `engineering-ui-ux-designer`, canonical artifact
  `designer/01-designer-report.md` (from `resolve_artifact_path`).
- **Seat roster available to this session:** `business-analyst`,
  `solution-designer`, `frontend-developer`, `backend-developer`, `qa-engineer`,
  `code-reviewer`, `security-auditor`, `evidence-auditor`, `verify`,
  `intelligence-extractor`. **None owns the `designer/` folder.**
- **Three dispatch attempts, all refused verbatim on the same cause:**
  1. `subagent_type=solution-designer` → "Seat does not match the stage: … which is
     the \"designer\" stage folder, but @solution-designer owns \"design\"."
  2. `subagent_type=business-analyst` → "… but @business-analyst owns \"ba\"."
  3. `suite {capability: software.design}` (resolved by the engine to
     `solution-designer`) → same refusal as attempt 1.

  The suggested "Dispatch one of: @<seat>" always echoes the seat just refused, so
  the refusal never names the seat that would actually own `designer/`.
- **Recovery needed (owner decision):** either the platform gains a
  `ui-ux-designer` seat that owns `designer/`, or the owner clears
  `agent_flags.designer.screen_count` and re-derives the lane so the stage is
  shed and the five-screen UI/UX design folds into `solution-designer`'s
  `design/00-design-plan.md`. This lane did **not** clear that flag itself: the
  module genuinely has five screens, and falsifying the flag to route around a
  missing seat would make the state untrue.

## ISS-004 — `refit_lane` shed four scrutiny stages contrary to its documented guard

Executed during this run to correct a mis-minted lane (a `backend-developer-wave-1`
for a `dev_footprint: frontend` record).

- **Documented guard:** "it REFUSES any refit that would drop a scrutiny stage
  (QA/security/reviewer)".
- **Observed:** `op=refit_lane` returned `ok: true` and listed as
  `dropped_stages`: `engineering-solution-designer`,
  `utility-security-auditor-design`, `engineering-qa-engineer-wave-1`,
  `engineering-backend-developer-wave-1`, `engineering-code-reviewer`,
  `utility-evidence-auditor` — i.e. it shed the security-design gate, the
  acceptance-authoring QA wave, the code reviewer and the evidence auditor.
- **Repair applied:** `op=raise_risk target_risk_path=L` restored five of them
  (`added_stages`: solution-designer, security-auditor-design, qa-engineer-wave-1,
  code-reviewer, evidence-auditor) and correctly replaced the backend wave with
  `engineering-frontend-developer-wave-1`. Net effect is an improvement on the
  original lane: same L scrutiny, correct frontend footprint.
- **Reported for the platform:** `refit_lane` should have refused, or at minimum
  named the scrutiny stages it was shedding.
