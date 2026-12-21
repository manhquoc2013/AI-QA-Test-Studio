---
stage: engineering-backend-developer-wave-1
module: M-028
wave: 1
verdict: Pass
---
## Work orders delivered
- WO-m028-f094-role-catalog → implemented: catalog single source, readiness over `LLM_ROLES`, alias normalisation, `GET /agents/roles` 401/200/503, AC-8 catalog half (prompt registry half = wave 2).
## Files changed
- `app/agents/catalog.py` (NEW): `CATALOG`/`ROLES`/`LLM_ROLES`/`ROLE_ALIASES`, frozen `RoleCatalogEntry(role,uses_llm,mcp_policy_role,prompt_id,prompt_version)`, `normalize_role`/`is_known_role`/`entry`/`default_prompt_id`/`mcp_policy_role`.
- `app/models/bindings.py`: `ROLES` re-exported from catalog (5-key map, binding shape unchanged). `app/llm/factory.py`: readiness over `LLM_ROLES`, shared `binding_usable()`, `runtime_for` passes `role=normalize_role(role)` once wave 2 adds the ctor param.
- `app/mcp/policy.py`: `when.role` canonicalised on validate + in `_when_holds` (legacy alias rules match both spellings, unknown names kept). `app/mcp/runtime.py`: canonical `begin_run`, alias-aware `_when_satisfiable`, `connection_condition_met` False for a declared policy with no covering allow rule (empty policy still True).
- `app/api/agents_router.py` (NEW) + `app/api/server.py`: `GET /agents/roles` behind the token gate, 503 `not_registered` without `models.bindings`, rows `{role,uses_llm,mcp_policy_role,prompt_id,prompt_version,binding{bound,provider_id,model}}` + `missing_roles`/`revision`/`etag`.
## Tests owed
- Slice `run_call_00_Clxu1wxJBLSDhKDAt7Qd1444` (5 files): 52 passed, 4 failed; readability/bindings/factory/review suites green. Failures: `ac8` needs `app.agents.prompts` (wave 2), `ac11`/`ac12` need `app.agents.profiles` + `/agents/profiles` (wave 3).
- `test_role_catalog.py::test_f094_ac7_…` fails on a QA oracle defect (line 115): `put_provider("p1", if_revision=0)` then `seed_llm` PUTs `p1` again at `if_revision=0` → 409; every AC-7 assertion before it passes. Scratch `check_ac7_ac8.py` (exit 0) proves the binding-state and AC-8 catalog halves.
- Regression `run_call_01_PZoL3rqTnWEW86Vtf7os2696`: `test_mcp_policy.py`, `test_mcp_lifecycle.py`, `test_mcp_connections.py`, `test_mcp_binding.py` — 68 passed, exit 0.
## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed, exit 0. `python scripts/check_layers.py` (cwd `.`): OK, 180 files, exit 0. No python build/typecheck step.
## Data and contract changes
- No schema/persisted change (`SCHEMA_VERSION=7`). Contract tightened: declared MCP policy with no covering allow rule no longer spawns that connection (AC-10); rollback = restore `return True` in `connection_condition_met`.
## Method
- Design plan seams followed as written; pure catalog normalisation; minimal-code ladder, no new deps.
## Open risks with an owner
- AC-7 oracle fix → `qa-engineer`; `runtime_for role=` effective after wave 2 adds the `AgentRuntime` param → `backend-developer-wave-2`; `/agents/roles` profile overrides + `/agents/profiles` → `backend-developer-wave-3`.
