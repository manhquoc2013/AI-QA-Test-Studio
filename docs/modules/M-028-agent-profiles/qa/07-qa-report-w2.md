---
module: M-028
feature-name: Agent Profiles & Role Catalog
stage: engineering-qa-engineer-wave-2
verdict: Pass
date: 2026-12-21
revision: 097f40fb81a19820639639a3acddfe23a9d0ad62
source-revision: 671cf17d40d825bff1143255b7950563b542bb80
criteria: 18
passed: 18
failed: 0
---

# QA Wave 2 Validation Report (reopen re-validation) — M-028 Agent Profiles & Role Catalog

## Verdict

**Pass.** All 18 acceptance criteria (F-093-AC-1..AC-6, F-094-AC-7..AC-12,
F-095-AC-13..AC-18) are green on validation revision
`097f40fb81a19820639639a3acddfe23a9d0ad62` (HEAD on main). The source under test is
unchanged since `671cf17d40d825bff1143255b7950563b542bb80`
(`fix(M-028): reviewer blockers B1/B2 and QA wave-2 evidence (F-093..F-095)`):
`git diff --stat 671cf17d4..097f40fb8 -- services/agent-orchestrator` is empty; the
commits in between (`2d72c8942`, `01d42ae5f`, `afd279f86`, `05053ae38`, `097f40fb8`)
are docs / `docs/intel/` / release-record only.

The module was reopened and raised to risk **L**; the earlier wave-2 report and review
report were archived to `docs/modules/M-028-agent-profiles/.archive/2026-12-21T04-59-57Z/`
and this fresh report re-runs the full battery on current main. Security review is
**Pass** (`security/06-security-review.md`): no Critical/High/Medium findings; three Low,
should-fix, **non-blocking** findings (SEC-M028-01 `temperature` NaN, SEC-M028-02
`skill_allowlist` fail-open, SEC-M028-03 profile `budget_tokens` in tool rounds) are
deferred to `engineering-backend-developer` and do not alter the AC verdicts. QA did
not modify product source or oracle tests.

## Environment and runner versions

- Validation revision: `097f40fb81a19820639639a3acddfe23a9d0ad62` (HEAD on main)
- Source revision under test: `671cf17d40d825bff1143255b7950563b542bb80` (unchanged)
- Python 3.12.3 (`python --version`)
- pytest 9.2.0 (`python -m pip show pytest`)
- ruff 0.17.6 (`python -m ruff --version`)
- Working directory for Python tests/lint: `services/agent-orchestrator`
- Working directory for `check_layers.py`: `.` (workspace root)

## Executed commands and results (revision 097f40fb8)

### 1. White-box gate scope group 1 — 8-file QA oracle set (18 AC oracles + supporting)

```text
python -m pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py \
  tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py \
  tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py -q
```

- **68 passed, exit 0** (9.71s; post-doc-write re-run: 68 passed, exit 0).
- All 18 AC oracle test functions verified present by name and passing:
  - `test_agent_profiles.py`: AC-1, AC-2, AC-3, AC-5, AC-6
  - `test_agent_profiles_api.py`: AC-4
  - `test_role_catalog.py`: AC-7, AC-8, AC-10, AC-11, AC-12
  - `test_role_readiness.py`: AC-9
  - `test_prompt_templates.py`: AC-13..AC-18

### 2. White-box gate scope group 2 — 6-file runtime/settings regression

```text
python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py \
  tests/test/test_settings_registry.py tests/test/test_settings_api.py \
  tests/test/test_settings_resolve.py tests/test/test_agent_runtime_contracts.py -q
```

- **72 passed, exit 0** (26.87s; post-doc-write re-run: 72 passed, exit 0).

### 3. MCP regression battery (4 exact files)

```text
pytest tests/test/test_mcp_lifecycle.py tests/test/test_mcp_policy.py \
  tests/test/test_mcp_connections.py tests/test/test_mcp_tool_calling.py -q
```

- Receipt `run_call_02_TV44SW0R1t3PAfzYYifd0787`: **74 passed, 74 total, exit 0** (169.87s).
- Note: the brief expected 68, which was the count of the earlier
  `policy + lifecycle + connections + binding` set; the named 4-file set
  (`... + test_mcp_tool_calling.py`) contains 74 tests. All passed, none skipped.

### 4. Runtime / agent / settings regression (9 exact files)

```text
pytest tests/test_test_architect.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_tool_call_wiring.py tests/test/test_mcp_tool_calling.py \
  tests/test/test_orchestrator_resume.py tests/test/test_settings_resolve.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_migration_ladder_projects.py -q
```

- Receipt `run_call_03_JA7lO3evebUSWq8HOucX1347`: **116 passed, 116 total, exit 0** (7.86s).

### 5. M-023 released-module battery (9 exact files)

```text
pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py \
  tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_settings_ui_theme.py -q
```

- Receipt `run_call_04_BnmiYOJKECIpzmpjkJBz5880`: **109 passed, 109 total, exit 0** (27.40s).

### 6. M-024 released-module battery (8 exact files)

```text
pytest tests/test/test_scan_scope_opt_in.py tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py tests/test/test_active_scan_adapter.py \
  tests/test/test_target_adapter_core.py tests/test/test_f052_campaign_lifecycle.py \
  tests/test/test_campaign_evidence_root_binding.py tests/test/test_f047_evidence_v2.py -q
```

- Receipt `run_call_05_Fk2Vrs2uXOtOegdIfOAO2042`: **70 passed, 70 total, exit 0** (7.83s).

### 7. M-025 released-module battery (8 exact files)

```text
pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py \
  tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py \
  tests/test/test_runner_healer_vision_hook.py tests/test/test_f045_runner_healer.py \
  tests/test_self_healing.py tests/test_healing_patch_persistence.py -q
```

- Receipt `run_call_06_OXRCpINDeyeEefSDb2Rr9732`: **65 passed, 65 total, exit 0** (8.62s).

### 8. Lint and invariant checks

- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): **exit 0**, "All checks passed!"
- `python scripts/check_layers.py` (cwd `.`): **exit 0**, `check_layers: OK — 182 file(s) scanned, imports clean`

## Rework blocker re-verification — B1 / B2 on 097f40fb8

The code reviewer's two blockers (`F094_ROLE_WIRING_MISSING`, `F095_FAILED_PROMPT_REF_MISSING`)
remain resolved on the unchanged source; re-checked by an independent scratch probe
(`w2_rework_probe.py`, cwd `services/agent-orchestrator`, exit 0, **15/15 checks PASS /
ALL_OK**):

- **B1** — `AgentRuntime.run_step` signature includes `role` and `prompt_values`;
  `test_architect.py` (2 call sites) passes `role="test_architect"`,
  `browser_coder.py` passes `role="optimizer"`; `run_step(role=..., prompt_values=...)`
  rendered a v-probe template `"Hi QA"` with profile temperature 0.3 and recorded
  `last_prompt_ref == {step_key, prompt_id, prompt_version}`; real
  `TestArchitect.generate_from_chat` sent the golden prompt with temperature 0.3;
  `BrowserCoderAgent._plan` passed `role="optimizer"` + `mcp_role="browser_coder"`.
- **B2** — FAILED `StepRecord` (budget path) carries `prompt_id="test_architect"`,
  `prompt_version="1"`; `Orchestrator` FAILED checkpoint carries `prompt_id` +
  `prompt_version` when the runtime step_key matches
  (`{"error": "RuntimeError: boom", "prompt_id": "test_architect", "prompt_version": "1"}`);
  a later FAILED step without its own LLM call does not inherit an earlier step's ref.

Note (non-blocking): the committed oracle files do not pin real
`TestArchitect`/`BrowserCoderAgent` wiring or the FAILED-checkpoint prompt ref
end-to-end; the scratch probe covers both. Recorded for the oracle owner.

## Black-box / observable behaviour verification

- **HTTP routes via FastAPI test client** (oracle tests, group 1): 401 token gate on
  `/agents/roles`, `/agents/profiles`, `/mcp/policy/simulate`; 422 typed validation
  with zero rows; 409 stale revision on PUT `/agents/profiles`; 503 `not_registered`
  on a bare app with 401/403 token gate checked before key logic.
- **Default prompt SHA-256 golden** (independent script re-run on 097f40fb8, exit 0,
  `ALL_OK`): `test_architect`
  `8001bc152dc4231c503c753792572ac649b45f9307d9b087dd00af1be8539597`, `optimizer`
  `22d5025c880aedf7536e1d911e2a77681681376ab02e1c7f07b22f651f6a98b7` — byte-identical
  to the pre-M-028 golden literals.
- **`models.bindings` 5 keys unchanged**: key `models.bindings`, roles
  `('test_architect', 'analyzer', 'optimizer', 'runner_healer', 'orchestrator')`,
  count 5; `GET /models/bindings` shape `{bindings, revision, etag, missing_roles}`
  preserved.

## AC-9 readiness contract (2 LLM roles)

`test_role_readiness.py::test_f094_ac9_readiness_requires_only_the_two_llm_roles`
passed; readiness/missing_roles are limited to
`LLM_ROLES = ("test_architect", "optimizer")` while the map-level `/models/bindings`
keeps all 5 keys. The three updated existing tests (`test_llm_factory.py`,
`test_model_bindings.py`, `test_review_llm_agent_fixes.py`) match the 2-LLM-role
readiness contract and passed in group 1.

## Security findings (non-blocking)

Per `security/06-security-review.md` (verdict Pass): **no Critical/High/Medium
open; no release blocker**. SEC-M028-01 (`temperature: NaN` accepted), SEC-M028-02
(`skill_allowlist: []` fail-open), SEC-M028-03 (profile `budget_tokens` not enforced
in tool rounds) are all **Low, should-fix, non-blocking**, owner
`engineering-backend-developer`; closure oracles are named in the security review.
They are hardening gaps outside the frozen AC text; no AC fails because of them, and
QA does not alter product source.

## Acceptance-map

`docs/modules/M-028-agent-profiles/qa/acceptance-map.json` carries all 18 rows with
`status: "pass"`, unchanged AC→test mapping, and evidence updated to validation
revision `097f40fb8` (group 1: 68 passed in 9.71s, exit 0; group 2: 72 passed in
26.87s, exit 0).

## Notes for the orchestrator

- Prior report archived by the reopen at
  `docs/modules/M-028-agent-profiles/.archive/2026-12-21T04-59-57Z/qa/07-qa-report-w2.md`.
- Uncommitted changes from this re-run: `qa/07-qa-report-w2.md` (recreated) and
  `qa/acceptance-map.json` (evidence revision updated).
- Suggested journal line: M-028 reopened (risk L) re-validated on `097f40fb8`
  (source = `671cf17d4`): gate group 1 68/68; gate group 2 72/72; MCP 74/74;
  runtime/settings 116/116; M-023 109/109; M-024 70/70; M-025 65/65; ruff +
  check_layers exit 0; security Pass with 3 Low non-blocking items.
