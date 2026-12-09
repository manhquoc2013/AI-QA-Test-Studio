---
feature-id: M-014 (F-048..F-051)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09
revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
---

# Evidence audit — M-014 Extension Platform

**Sampling rule.** Every AC Pass and both "fixed"/"closed" claims re-run or re-read at their deciding assertion; non-AC collateral (3-file green, `check_layers` receipt) sampled and left as recommendations.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "73 passed, 2 skipped, exit 0 (75 collected)" | `docs/modules/M-014-extension-platform/qa/07-qa-report-w2.md:147` | all 20 | pytest summary line over 10 covering + 3 collateral files | my two runs of the declared 10 files: "57 passed, 2 skipped", exit 0; collateral adds 6+5+5 def-test_ = 73 | any covering test red, or a 3rd skip | reproduced |
| C2 | "exactly three `restart` rows … exactly one `failed` row (`target="restart_cap"`) … spawns == 4" | `docs/modules/M-014-extension-platform/qa/acceptance-map.json:70` → `services/agent-orchestrator/tests/test/test_ext_mcp_registry.py:341` | AC-F050-3 | real `PluginAuditWriter` on a migrated DB; `SELECT` counts + spawn ledger | assertions executed green in both runs | state word in `level` slot ⇒ `ValueError`, 0 rows | reproduced |
| C3 | "state `failed` … `list_tools() == []` … spawn ledger stays at 1" | `services/agent-orchestrator/tests/test/test_ext_mcp_registry.py:392` | AC-F050-3 | raising writer on `restart` only; `_spawns(ledger)==1` after 0.5 s | same, executed green | a respawn behind the refusal | reproduced |
| C4 | "AC-F051-1 … **GREEN** on 2 of 3 executed; 1 covering test **unverified**" | `docs/modules/M-014-extension-platform/qa/07-qa-report-w2.md:137,143` | AC-F051-1 | `test_symlink_swap_after_check_denied_zero_bytes` → `pytest.skip` on `OSError` (`services/agent-orchestrator/tests/test/test_ext_permissions.py:107-110`) | skipped on this host; symlink leg of "symlink trỏ ra ngoài gốc" has no executed oracle | n/a — no evidence either way | reproduced-as-stated (gap disclosed) |
| C5 | "`_audit_row` (`registry.py:390`) passes `level=spec.level` positionally into `append(event, level, kind, plugin_id, target, decision)`" | `docs/modules/M-014-extension-platform/reviewer/08-review-report.md:18,24` | AC-F050-3 | code read `services/agent-orchestrator/app/extensions/mcp/registry.py:409-416` vs `services/agent-orchestrator/app/extensions/audit.py:96-110` | slot order matches; `_require(level, LEVELS)` sees `None`/level | wrong slot ⇒ every restart row raises | corroborated |
| C6 | "no Critical or High open … T-03 **Unverified on host**"; S-2 closure = two POSIX node ids | `docs/modules/M-014-extension-platform/security/06-security-review.md:11,45,49` | F-051 | skip sites `services/agent-orchestrator/tests/test/test_ext_loader.py:231-234`, `services/agent-orchestrator/tests/test/test_ext_permissions.py:107-110` | matches the two skips both runs reported; disclosure accurate | a High left open or a 3rd skip | corroborated (medium) |
| C7 | "`assumption:` candidate `a61571efe` is the artefact under validation" | `docs/modules/M-014-extension-platform/qa/07-qa-report-w2.md:198` | provenance | `docs/modules/M-014-extension-platform/_state.md` receipt names `1d9a6dd2073c` | `a61571ef..1d9a6dd` = that test file +117/−0 + docs; product bytes identical | a product byte change in the delta | reproduced (byte-equivalent; pin stale) |
| C8 | "`check_layers: OK · 88 file(s) scanned, imports clean`" | `docs/modules/M-014-extension-platform/dev/05-dev-w1-extension-platform.md` | — (invariant) | command absent from `docs/intel/_gates.json` | not re-run (no `python` grant) | an import violation | unsupported (unrecorded, non-AC) |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --command "pytest services/agent-orchestrator/tests/test/test_ext_{manifest,loader,permissions,audit,migration_v4,rule_engine,skill_registry,mcp_registry,hooks,builtin_samples}.py"` (declared M-014 entry, `docs/intel/_gates.json:40-41`) | `1d9a6dd2073c`; `git diff` empty for `services/agent-orchestrator/app/extensions` and `services/agent-orchestrator/tests`, worktree dirty in docs only | 2026-12-09T13:11:23.718Z (earlier identical run 13:09:24.950Z) | `================= 57 passed, 2 skipped, 3 warnings in 11.80s ==================` — exit 0, pass 57 / fail 0 / skip 2, white_box null (filtered run) | no — fresh, executed twice | yes: subset of 73/2/0, same 2 host-bound skips |

## Residual risks and recommendations
| ID | Finding | Owner | Action |
|---|---|---|---|
| R-1 | AC-F051-1's symlink clause and T-01's manifest-symlink leg have no executed oracle: `test_symlink_swap_after_check_denied_zero_bytes` and `test_symlink_manifest_rejected` self-skip ("this filesystem cannot create symlinks without elevation"); the `..`/lookalike legs of AC-F051-1 do pass | qa-engineer / software-project-manager | run both node ids on POSIX (or `SeCreateSymbolicLinkPrivilege`) and attach the receipt before release; otherwise record the accepted exception against security S-2 |
| R-2 | QA `assumption:` pins `a61571efe`; state receipt and this audit are at `1d9a6dd2073c` | qa-engineer | restate the pin as `1d9a6dd` + byte-equivalence, or re-run |
| R-3 | Collateral 3-file green and `check_layers` OK are not declared `_gates.json` entries; collateral counts inferred (6+5+5) | backend-developer / qa-engineer | declare `python scripts/check_layers.py` in `white_box`, or cite as unrecorded |
| R-4 | docstring at `services/agent-orchestrator/tests/test/test_ext_mcp_registry.py:341` says `decision=restart_cap`; assertions and `services/agent-orchestrator/app/extensions/mcp/registry.py:372` use `target="restart_cap"`/`decision="failed"` | qa-engineer | fix the wording (cosmetic) |

**Verdict:** 19 of 20 AC decisions reproduced at the declared gate, AC-F050-3's owed coverage executed and discriminating, and the attempt-1 audit-slot blocker is closed at its definition site. The one unexecuted leg is disclosed by QA and the security review with a named closure, so it stands as a release risk, not a contradicted claim.
