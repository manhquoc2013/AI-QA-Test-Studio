---
feature-id: M-019
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-11
---

# M-019 — Evidence audit

**Sampling rule.** All 8 material claims audited (every AC Pass, both "fixed" claims, the security Pass, MF-4); zero commands executed because `docs/intel/_gates.json` declares no M-019 command and the gate refused the re-run (see Re-runs).

## Claim trace

| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "All seven commands exit 0 on `e3f780706`" | qa/07-qa-report-w2.md:11 | AC-1..17 | per-file pass counts (28/15/9/10) | suite green on the delivered tree | revision ≠ `e3f780706` — it is `62f9ef0c7`, +6 service files after it | unsupported (stale receipt) |
| C2 | "15 passed / 15" (f067) | qa/07-qa-report-w2.md:19 | AC-1 / MF-4 | `test_f067:774 assert "[REDACTED_" + "API_KEY]" not in excerpt` | consent excerpt has the placeholder removed | the fixture prompt at :756 already carries that literal and `mask` is idempotent (secret_masker.py:16; no rule matches the placeholder shape) | contradicted (static trace) |
| C3 | "28 passed / 28" (f068) | qa/07-qa-report-w2.md:18 | AC-10 | `test_f068:1125 assert len(uninstall_rows) == 1` | one audit row per uninstall; product appends after the loop (manage.py:595-599, `target=removed[-1]`) | a row per removed directory | corroborated (oracle discriminates; receipt stale per C1) |
| C4 | "AC9_PIN_NOT_APPLIED_AT_LOAD closed" | dev/05-dev-w1-skill-packages.md | AC-9 | none committed — `git grep apply_pins -- tests` = 0 hits | pinned copy loads; displaced copies `pinned`, miss = `pin_unavailable` (loader.py:672-717); `mask(selection.prompt)` at runtime.py:411, pins threaded hooks.py:332 | pin ignored at load, or an unmasked pinned prompt | corroborated (code) / oracle absent |
| C5 | "AC-9 Pass, with one named gap" | qa/07-qa-report-w2.md:11 | AC-9 | acceptance-map rows 87-104: inventory + pin-store only | pin governs what the step loads | no test exercises the load | unsupported |
| C6 | "SEC-1..SEC-5 and F-1 hold at source 5c5b13742" | security/06-security-review.md | SEC-1..5 | prose only — "nothing executed here" | capped reads, junction refusal, mask before LLM | 62f9ef0c7 adds loader.py +141 / runtime.py +62 the review never saw | corroborated + coverage gap |
| C7 | "MF-4 … due_stage: utility-evidence-auditor" | qa/acceptance-map.json:95-96 | MF-4 | f067:774 (red per C2) + skills_settings.test.ts:174-178, a regex over TSX *source* | consent renders a masked excerpt before Import | the component merely names the field | unsupported — cannot be closed |
| C8 | "Battery … exit 0" as gate evidence | qa/07-qa-report-w2.md:15-24 | — | none: `_gates.json` has no M-019 entry; no `_evidence.json` exists for the module | a recorded, re-runnable gate receipt | the command is not declared | unsupported (unrecorded) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `python -m pytest services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py -q` (via `ai-kit-gate --scope white_box --command`) | 62f9ef0c7, worktree clean under `services/**` (`git diff --numstat` empty) | 2026-12-11 (session; gate returned no timestamp) | "MCP_E_INVALID_INPUT: --command … is not a resolved white_box command; nothing was executed or written." | no — refused before execution | no |
| QA rows 1-4 (f068 28/28, f067 15/15, f069 9/9, node 10/10) | e3f780706 (QA receipt) | 2026-12-11T~11:53Z (QA stage start) | not re-run: same refusal; pytest/node outside the evidence-auditor grant | quoted from qa/07 | no — receipt predates `62f9ef0c7` |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | C1/C3 suite green for the release | The green run is on `e3f780706`; `62f9ef0c7` changes runtime.py +62, loader.py +141, manage.py +43, hooks.py +18, skills_router.py +12, factory.py +5 (`git diff --stat e3f780706 62f9ef0c7`) | qa-engineer | re-run rows 1-4 on `62f9ef0c7` and attach the new receipts |
| M2 | C2 f067 15/15 | By static trace the consent oracle cannot pass at :774: the fixture prompt carries the very placeholder it asserts absent, and `mask` leaves it (documented idempotence, no matching rule) | qa-engineer | re-run the file, quote line 774; then use a real key shape (`sk-live-…`) in the fixture or assert the masked output |
| M3 | C4/C5 pin-at-load | Code correct (loader.py:672-717), but no committed oracle and no acceptance-map row | qa-engineer | add the AC-9 load row + test (workspace 1.2 + project 1.3, pin 1.2 → prompt carries the 1.2 body) |
| M4 | C8 gate evidence | `white_box_scopes.M-019` absent from `_gates.json`; every M-019 command is unrecorded (issue OPERATOR-hold-gates-white-box-scope.md) | operator + qa-engineer | operator adds the scope; QA declares the four commands under it |

**MF-4 receipt not written.** The criterion is due at this stage, but its Python oracle is contradicted by static trace and its UI half asserts TSX source text, not rendering; a receipt would certify an unverified security control.
