---
feature-id: M-014 (F-048..F-051)
stage: code-review
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-09 (rev 1d9a6dd2)
---

## Gates cited
- QA wave-2 on `1d9a6dd2`: battery `73 passed, 2 skipped`, exit 0; both skips are host-bound symlink cases the work order allows (`qa/07-qa-report-w2.md`) — cited, not re-run by me. Scoped run by this seat: **unavailable**, the `code-reviewer` ruleset refuses `pytest` (`policyBlocked`); every runtime claim below is traced against `1d9a6dd2` bytes plus that receipt, none is my own execution.

## Scope inspected
Delta `c97b99f72..1d9a6dd2` = `app/extensions/mcp/registry.py` (+79/−13) plus tests and pipeline docs only; `app/main.py`, `app/generator/__init__.py`, `app/agents/runtime.py`, `app/evidence/store.py`, `hooks.py` and `audit.py` are byte-identical to the attempt-1 revision. Read in full: `registry.py`, `audit.py:92-125`, `main.py`, the new tests, `acceptance-map.json`.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| closed | — | `app/extensions/mcp/registry.py:326-420` | attempt-1 blocker: a state word passed in `append()`'s `level` slot made every `restart`/`failed` row raise `ValueError`, losing the audit rows AC-F050-3 requires | `_audit_row` (`app/extensions/mcp/registry.py:390`) now passes `level=spec.level` (`None` or `builtin`/`workspace`/`project`) positionally into `append(event, level, kind, plugin_id, target, decision)` — order matches `services/agent-orchestrator/app/extensions/audit.py:96-114`, `_require(level, LEVELS)` accepts `None`, and `restart`/`failed` are in `EVENTS` (`services/agent-orchestrator/app/extensions/audit.py:27`) | none — verified closed | — |
| closed | — | `tests/test/test_ext_mcp_registry.py:341,392` | blocker could have been closed by a mock-only test | both tests open a real migrated DB with `PluginAuditWriter(repo.write_tx)` and assert persisted `event/target/decision/level`: `max_restarts=3` ⇒ `attempt=1..3` + one `failed(restart_cap)` and 4 spawns; failing only the `restart` write traces `_restart_or_fail`⇒`_refuse("audit_failed")`⇒`FAILED`, `list_tools()==[]`, no respawn | none — fail-closed semantics confirmed fail-able | — |
| recommendation | medium × possible | `app/generator/__init__.py:195` | `after_generate(None, result)` resolves the process-global `_ACTIVE`, which only `main()` arms (`main.py:52`); `app/api/server.py` never calls `load_extensions`, so on the server path the rule gate no-ops in production | grep for `load_extensions` across `app/` matches `main.py`, `loader.py`, `hooks.py`, packages and tests only | record the server arming point in ADR-013/design D3, or load extensions where the server generates | solution-designer |
| suggestion | medium × possible | `app/extensions/hooks.py:237`, `app/evidence/store.py:123` | `post_run`/`write_extension_report` (C6 seam 4, provenance per D9) has zero non-test call sites — extension provenance is never persisted in a real run | no caller of `post_run` outside hooks/tests | wire it at the evidence write, or drop the seam | backend-developer |
| suggestion | low × likely | `app/extensions/{rule_engine,skill_registry,mcp_registry}.py` | three product modules whose only importers are the acceptance oracles (flat alias of a package) — reads as speculative surface | each docstring states the oracles import the flat name | record it as the oracle seam in the design, or point tests at the packages | solution-designer |
| suggestion | low × possible | `registry.py:256-261`, `:329-333` | `_spawn` failure and `_fail` still swallow the audit exception, so the `failed` row can be lost | mitigated: `_audit_row` records the error in `audit_errors` before re-raising, so the loss is observable, not silent | surface `audit_errors` in server status (no AC requires it) | backend-developer |
| note | — | `tests/test/test_ext_mcp_registry.py:341` | the `level is None` assertion covers only the neutral branch: `_specs` hands `to_spec` the bare manifest, so `spec.level="project"` propagation into rows is unasserted | `to_spec` reads `level` (`registry.py:90,95`) but the oracle payload carries none; AC-F051-4 does not require `level` | none — coverage note only | qa-engineer |

## Verdict
**Pass** — the attempt-1 AC_COVERAGE_GAP is genuinely closed by two declared tests that drive the real writer, and no new blocker exists on `1d9a6dd2`; the rows above are recommendations under this verdict.

## Untested edges
Server-path generation with an active extension set; `spec.level` propagation into `restart`/`failed` rows; a non-MCP exception escaping `_refresh_tools` inside the monitor thread (`registry.py:285-301`).
