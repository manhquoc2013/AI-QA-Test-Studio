# M-018 — acceptance-map rows owed by the closure-oracle task

My dispatch scope allowed writes only to
`services/agent-orchestrator/tests/test/test_mcp_policy.py`; `edit` on
`docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json` was refused
(`policyBlocked`: authored `docs/modules/**/qa/**` overridden by the session's
declared write surface). The three rows below are therefore UNWRITTEN and must be
appended by a session whose scope covers that path.

## Append after the current last row (line 48, `...test_persisted_opt_in_resumes_on_boot"}`)

Add a trailing comma to the current last row, then:

```json
  {"ac_id": "M18-4", "file": "services/agent-orchestrator/tests/test/test_mcp_policy.py", "test_name": "test_call_refuses_a_tool_name_outside_the_grammar"},
  {"ac_id": "M18-2", "file": "services/agent-orchestrator/tests/test/test_mcp_policy.py", "test_name": "test_call_budget_binds_without_a_run"},
  {"ac_id": "S2", "file": "services/agent-orchestrator/tests/test/test_mcp_policy.py", "test_name": "test_wildcard_when_connection_means_any"}
```

No-absent-function property holds: all three names are `def test_` nodes in that
file as landed (see the run receipt `run_call_00_0ccSRR2Sh66BDNuWyB3V8114`, 3 passed /
19 deselected) — verify with `grep -n '^def test_call_refuses_a_tool_name_outside_the_grammar\|^def test_call_budget_binds_without_a_run\|^def test_wildcard_when_connection_means_any'`.

Non-AC `ac_id` values follow existing precedent in this workspace
(`M-011/qa/acceptance-map.json` carries `S1-hostile-text`).
