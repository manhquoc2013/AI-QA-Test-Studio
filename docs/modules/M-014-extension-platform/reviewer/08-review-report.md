---
feature-id: M-014
stage: code-review
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-09T14:05:00Z
---

## Gates cited
| Gate | Command | Outcome | Revision |
|---|---|---|---|
| QA ext suite (upstream) | `pytest tests/test/test_ext_*.py -q` (`run_call_00_9xLWPfhFJqNXoSQXX5bT2104`) | 55 passed, 2 skipped, exit 0 | pre-candidate bytes; wave-2 re-run on `c97b99f` due at release |
| Static reachability | `grep -rn "load_extensions\|from app.extensions.hooks import" services/agent-orchestrator/app` | only `app/main.py:22,52` | `c97b99f` |
| Audit-path check | `pytest -k audit` on the MCP registry — no such case exists; this seat's grants refuse arbitrary process execution and expose no `test_runner`, so the reproduction below is source-level | — | `c97b99f` |

Scope: `app/extensions/{loader,hooks,audit,mcp/*,rules/*,skills/registry}.py`, `app/main.py`, `app/generator/__init__.py`, `app/agents/runtime.py`, `app/evidence/store.py`, `app/storage/migrations.py`; full diff `950d67ea2^..c97b99f` (62 files).

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| MCP restart/failed audit rows never written | high × likely (**blocking**) | `app/extensions/mcp/registry.py:346`, `:314`, `:336`, `:352-353`; `app/extensions/audit.py:84,114` | `_audit_row` puts a *state* string (`"info"`/`"warn"`/`"spawn"`) in the `level` slot; `_require(level, LEVELS)` raises `ValueError`, which `except Exception` swallows into `audit_errors`. AC-F050-3's "mỗi lần restart/failed có đúng một audit row" is therefore never met, and BR-6's fail-closed is inverted — the restart proceeds unaudited. | `audit.py:84` `raise ValueError(f"{field} {value!r} is outside the closed enum")`; `registry.py:346` `"info" if decision != "failed" else "warn"`; `registry.py:352` swallow. `test_ext_mcp_registry.py:144` builds `McpRegistry(audit=None)`, so no test can catch it. | Pass a real level (plugin level or `None`); let `AuditWriteFailed` refuse the restart; add the restart-cap row test. | backend-developer |
| Extension gate never armed where generation runs | high × likely (recommendation) | `app/main.py:52`, `app/extensions/hooks.py:100-114,157,197`, `app/generator/__init__.py:195` | `after_generate`/`before_step` resolve `report=None` → process-global `_ACTIVE`; only the readiness CLI (`main.py`, which generates nothing) calls `load`. `TestArchitect`→`generate_all` and the API server keep `_ACTIVE=None`, so the C6 rule gate and C7 skill gate are inert for real runs and AC-F048-3 holds only under in-process tests. D3/D9 froze the seam at `main.py:36-37`, which is not a stage runner in this repo. | grep returns no caller outside `main.py`/tests; `generator/__init__.py:195` `after_generate(None, result)`. | Wire `hooks.load` into the run entry point (server lifespan or `TestArchitect` before `generate_all`), or record an address-only activation decision in the design plan. | solution-designer |
| Fourth hook has no caller | low × certain (suggestion) | `app/extensions/hooks.py:237`, `app/evidence/store.py:123` | `post_run`/`write_extension_report` are new product code with zero call sites; the evidence-provenance seam never writes. | grep `post_run\|write_extension_report` → definitions only. | Call it from the run/evidence path or drop it. | backend-developer |
| Dead helpers | low × certain (nit) | `app/extensions/mcp/registry.py:120-126,356-365` | `python_command_ok`, `current_interpreter`, `start_servers`, `now()` have no product caller. | grep: definition-only. | Remove or justify in the work order. | backend-developer |

## Verdict
**Changes-requested** — one blocking defect: the MCP registry's audit writes always fail validation and are swallowed, so `restart`/`failed` events (AC-F050-3, C4, BR-6) never reach `plugin_audit`. Everything else conforms: loader fail-closed on audit with `append_once` dedupe, `RuleEngine.enforce` one-deny-row-then-raise, `SkillRegistry` order `requires.mcp`→budget→call with `>` boundary, restart clamp 0..3 / backoff 500..30 000, tree-kill + minimal child env, migration v4 without `IF NOT EXISTS`, runtime hook placed before the runtime's own budget check with no double charge, and no out-of-scope edits in the four seams.

## Untested edges
`app/extensions/{mcp_registry,rule_engine,skill_registry}.py` shims unread; `permissions.py`/`manifest.py` deferred to the security pass. Live pytest not executed here (grants). The MCP audit path is untested by the suite — the only green run passes `audit=None`. Two symlink skips are host-bound (allowed).
