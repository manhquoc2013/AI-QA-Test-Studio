---
module: M-028
feature-name: Agent Profiles & Role Catalog
stage: engineering-qa-engineer-wave-2
verdict: Pass
date: 2026-12-21
revision: 27a252709b291b1f93c2012d83746771011b580b
criteria: 18
passed: 18
failed: 0
---

# QA Wave 2 Validation Report — M-028 Agent Profiles & Role Catalog (F-093, F-094, F-095)

## Verdict

**Pass.** All 18 acceptance criteria (F-093-AC-1..AC-6, F-094-AC-7..AC-12,
F-095-AC-13..AC-18) are green on delivered revision
`27a252709b291b1f93c2012d83746771011b580b` (HEAD, implementation commit for
F-093..F-095 on top of candidate `260a4a629`). The exact 8-file QA oracle set ran
68 passed / 68 total (exit 0), the broader MCP/runtime and released-module
regression batteries are green, `ruff` and `check_layers` exit 0.

Two non-product findings were raised and resolved/classified during this battery:

- **B-1 (environment, resolved by rebuild)** — `test_f045_runner_healer.py` failed
  9/65 because the cached `qa-runner-mcp` binary in `D:\Cache\cargo-target\debug`
  (built 09:44, before HEAD 11:06) had a compile-time schema path baked from the
  deleted M-025 lane worktree. `cargo build -p qa-runner-mcp` rebuilt it from the
  current checkout; the same 8-file M-025 battery then passed 65/65.
- **B-2 (`M023_ORACLE_RED_ON_MERGE`, reconciled additively)** —
  `test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
  hard-coded the pre-M-028 key union and failed on the two new shipped keys
  (`agents.profiles`, `agents.prompts`). Minimal 2-line additive reconciliation
  (import `AGENT_SETTING_KEYS` from `app.agents.profiles`, append
  `*AGENT_SETTING_KEYS`), mirroring M-024 (`SECURITY_SETTING_KEYS`) and M-025
  (`VISION_SETTING_KEYS`, commit `7b14f5be2`); the equality assertion is intact.
  Production source untouched. M-023 battery then 109/109.

## Environment and runner versions

- Python 3.12.3 (`python --version`)
- pytest 9.2.0 (`python -m pip show pytest`)
- ruff 0.17.6 (`python -m ruff --version`)
- Working directory for Python tests/lint: `services/agent-orchestrator`
- Working directory for `check_layers.py`: `.` (workspace root)

## Executed commands and results (all on revision 27a252709 + 2-line oracle reconciliation)

### 1. Exact 8-file QA oracle set (18 AC oracles + supporting oracles)

```text
python -m pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py \
  tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py \
  tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py -q
```

- Receipt `run_call_00_nZsrdXm8ugJ8ZFxyIc1i5549` (test_runner, post-reconciliation):
  **68 passed, 68 total, exit 0** (8.44s).
- Same command re-run directly with `python -m pytest ... -q` (post-reconciliation):
  **68 passed in 8.32s, exit 0**.
- Pre-reconciliation fresh run receipt `run_call_00_RtuVgsUp37jDWBRSgK4s8750`:
  68 passed / 68 total, exit 0.
- All 18 AC oracle test functions verified present by name and passing:
  - `test_agent_profiles.py`: AC-1, AC-2, AC-3, AC-5, AC-6
  - `test_agent_profiles_api.py`: AC-4
  - `test_role_catalog.py`: AC-7, AC-8, AC-10, AC-11, AC-12
  - `test_role_readiness.py`: AC-9
  - `test_prompt_templates.py`: AC-13..AC-18

### 2. MCP regression (4 exact files)

```text
pytest tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py \
  tests/test/test_mcp_connections.py tests/test/test_mcp_binding.py -q
```

- Receipt `run_call_00_7raH1P6yj8jX0kAI3Ebf0129`: **68 passed, 68 total, exit 0** (161.92s).

### 3. Runtime / agent / settings regression (9 exact files)

```text
pytest tests/test_test_architect.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_tool_call_wiring.py tests/test/test_mcp_tool_calling.py \
  tests/test/test_orchestrator_resume.py tests/test/test_settings_resolve.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_migration_ladder_projects.py -q
```

- Receipt `run_call_01_zuAFF019D4QgfnFzZEyA4498`: **116 passed, 116 total, exit 0** (5.97s).

### 4. M-023 released-module battery (9 exact files, after B-2 reconciliation)

```text
pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py \
  tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_settings_ui_theme.py -q
```

- Pre-reconciliation run `run_call_02_JS9SG1AZ092AJ37j5xlm0768`: 77 passed, 1 failed
  (78 total) — only `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
  (extra items `agents.profiles`, `agents.prompts`).
- Post-reconciliation receipt `run_call_01_CR91GiGxUbM6TZoGfXtI9718`:
  **109 passed, 109 total, exit 0** (19.46s).
- Focused re-run `pytest "tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression" -q`:
  **1 passed in 1.40s, exit 0**.

### 5. M-024 released-module battery (8 exact files)

```text
pytest tests/test/test_scan_scope_opt_in.py tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py tests/test/test_active_scan_adapter.py \
  tests/test/test_target_adapter_core.py tests/test/test_f052_campaign_lifecycle.py \
  tests/test/test_campaign_evidence_root_binding.py tests/test/test_f047_evidence_v2.py -q
```

- Receipt `run_call_01_mlU1Gv1D77dr9y79tYHd2834`: **70 passed, 70 total, exit 0** (6.65s).

### 6. M-025 released-module battery (8 exact files)

```text
pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py \
  tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py \
  tests/test/test_runner_healer_vision_hook.py tests/test/test_f045_runner_healer.py \
  tests/test_self_healing.py tests/test_healing_patch_persistence.py -q
```

- First run `run_call_01_3R9ZxjppXzfMLXKPPosE2551`: 56 passed, 9 failed, 65 total —
  all 9 failures in `test_f045_runner_healer.py` with
  `schema unavailable: read C:\Users\quoctm\.local\share\ai-studio\turn-worktree\65f58541eaa7\l-3b49fc-mxwn1jfg\crates\qa-runner-mcp/../qa-core-py/contracts/ipc.schema.json: The system cannot find the path specified.`
  Root cause: stale cached binary from the merged M-025 lane worktree (mtime 09:44,
  before HEAD commit 11:06), not M-028 code. `cargo build -p qa-runner-mcp` (exit 0,
  2.6s) refreshed `D:\Cache\cargo-target\debug\qa-runner-mcp.exe` from the current
  checkout.
- Post-rebuild receipt `run_call_00_133KdtZ7DvVqlf7KBc5k3763`: **65 passed, 65 total, exit 0** (8.83s).

### 7. Lint and invariant checks

- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): **exit 0**, "All checks passed!"
- `python scripts/check_layers.py` (cwd `.`): **exit 0**, `check_layers: OK — 182 file(s) scanned, imports clean`

## Black-box / observable behaviour verification

- **HTTP routes via FastAPI test client** (oracle tests, receipt
  `run_call_00_nZsrdXm8ugJ8ZFxyIc1i5549`):
  - 401 token gate on `/agents/roles`, `/agents/profiles`, `/mcp/policy/simulate`
    (`test_role_catalog.py` lines 89-90, 252; `test_agent_profiles_api.py` 173-174).
  - 422 typed validation with zero rows on invalid profiles and prompt overrides
    (`test_agent_profiles.py` 259/274/282/319/333; `test_prompt_templates.py`
    250/313; unknown_role 422 in `test_role_catalog.py` 414).
  - 409 stale revision on PUT `/agents/profiles` (`test_agent_profiles_api.py` 130).
  - 503 `not_registered` on a bare app for `/agents/roles` and `GET/PUT /agents/profiles`,
    with 401/403 token gate checked before key logic (`test_role_catalog.py` 440-454).
- **Default prompt SHA-256 golden** (independent wave-2 script, cwd
  `services/agent-orchestrator`, exit 0): shipped defaults are byte-identical to the
  pre-M-028 golden literals —
  `test_architect` `8001bc152dc4231c503c753792572ac649b45f9307d9b087dd00af1be8539597`,
  `optimizer` `22d5025c880aedf7536e1d911e2a77681681376ab02e1c7f07b22f651f6a98b7`.
  Oracle AC-13 also asserts rendered default == golden and the step payload carries
  exactly those bytes.
- **`models.bindings` 5 keys unchanged** (independent check + oracle AC-6/AC-7):
  key `models.bindings`, roles `('test_architect', 'analyzer', 'optimizer', 'runner_healer', 'orchestrator')`,
  count 5; `GET /models/bindings` shape `{bindings, revision, etag, missing_roles}` preserved.

## AC-9 readiness contract (2 LLM roles) check

`test_role_readiness.py::test_f094_ac9_readiness_requires_only_the_two_llm_roles`
passed; readiness/missing_roles are limited to `LLM_ROLES = ("test_architect", "optimizer")`
while the map-level `/models/bindings` keeps all 5 keys. The three updated existing
tests from candidate `260a4a629` all match this 2-LLM-role contract and passed in the
8-file receipt:

- `test_llm_factory.py`: malformed primary secret ref now asserts `"test_architect" in status["missing_roles"]` (was `"analyzer"`).
- `test_model_bindings.py`: readiness assertion aligned to the 2 LLM roles.
- `test_review_llm_agent_fixes.py`: readiness/status assertion aligned to the 2 LLM roles.

## Acceptance-map

`docs/modules/M-028-agent-profiles/qa/acceptance-map.json` carries all 18 rows with
`status: "pass"` and wave-2 receipt evidence from
`run_call_00_nZsrdXm8ugJ8ZFxyIc1i5549` plus the independent checks above.

## Notes for the orchestrator

- Two files changed outside `qa/**` for the verification battery: the 2-line additive
  oracle reconciliation in `services/agent-orchestrator/tests/test/test_context_compression.py`
  (B-2; no production source, no assertion weakened). The stale `qa-runner-mcp` binary
  is a gitignored build artifact under `D:\Cache\cargo-target`.
- Suggested journal line: M-028 wave 2 validated revision `27a252709`: 8-file oracle set
  68/68; MCP 68/68; runtime/settings 116/116; M-023 109/109 (after enabling
  `AGENT_SETTING_KEYS` in the M-023 shipped-composition oracle); M-024 70/70; M-025
  65/65 (after rebuilding stale qa-runner-mcp); ruff and check_layers exit 0.
