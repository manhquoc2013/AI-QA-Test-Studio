---
module: M-028
feature-name: Agent Profiles & Role Catalog
stage: engineering-qa-engineer-wave-2
verdict: Pass
date: 2026-12-21
revision: 05053ae38a772f5e11aa5923305374baec3c103d
source-revision: 671cf17d40d825bff1143255b7950563b542bb80
criteria: 18
passed: 18
failed: 0
---

# QA Wave 2 Validation Report — M-028 Agent Profiles & Role Catalog (F-093, F-094, F-095)

## Verdict

**Pass.** All 18 acceptance criteria (F-093-AC-1..AC-6, F-094-AC-7..AC-12,
F-095-AC-13..AC-18) are green on validation revision
`05053ae38a772f5e11aa5923305374baec3c103d` (HEAD: gate-scope commits only; the source
revision under test is unchanged at
`671cf17d40d825bff1143255b7950563b542bb80` — `fix(M-028): reviewer blockers
B1/B2 and QA wave-2 evidence (F-093..F-095)` on top of `27a252709`; `git diff --stat
671cf17d4..05053ae38 -- services/agent-orchestrator` is empty). The exact 8-file
QA oracle set ran 68 passed / 68 total (exit 0), the broader MCP/runtime and
released-module regression batteries are green, `ruff` and `check_layers` exit 0,
and both code-reviewer blockers (B1 `F094_ROLE_WIRING_MISSING`, B2
`F095_FAILED_PROMPT_REF_MISSING`) are verified resolved by the rework probe below.

Prior revision `27a252709b291b1f93c2012d83746771011b580b` carried two resolved
non-product findings (kept for traceability):

- **B-1 (environment, resolved by rebuild)** — `test_f045_runner_healer.py` failed
  9/65 on 27a252709 because the cached `qa-runner-mcp` binary in
  `D:\Cache\cargo-target\debug` (built 09:44, before HEAD 11:06) had a compile-time
  schema path baked from the deleted M-025 lane worktree. `cargo build -p qa-runner-mcp`
  rebuilt it from the current checkout; the M-025 battery has been green since
  (65/65 again on 671cf17d4).
- **B-2 (`M023_ORACLE_RED_ON_MERGE`, reconciled additively)** —
  `test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
  hard-coded the pre-M-028 key union and failed on the two new shipped keys
  (`agents.profiles`, `agents.prompts`). Minimal 2-line additive reconciliation
  (import `AGENT_SETTING_KEYS` from `app.agents.profiles`, append
  `*AGENT_SETTING_KEYS`), mirroring M-024 (`SECURITY_SETTING_KEYS`) and M-025
  (`VISION_SETTING_KEYS`, commit `7b14f5be2`); the equality assertion is intact.
  Reconciliation is in `671cf17d4`; production source was not touched by it.

## Environment and runner versions

- Revision: `671cf17d40d825bff1143255b7950563b542bb80` (clean tree for all QA/test files)
- Python 3.12.3 (`python --version`)
- pytest 9.2.0 (`python -m pip show pytest`)
- ruff 0.17.6 (`python -m ruff --version`)
- Working directory for Python tests/lint: `services/agent-orchestrator`
- Working directory for `check_layers.py`: `.` (workspace root)

## Executed commands and results (all on revision 671cf17d4)

### 1. Exact 8-file QA oracle set (18 AC oracles + supporting oracles)

```text
python -m pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py \
  tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py \
  tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py -q
```

- Receipt `run_call_00_hKXMmH2dtwuLEaenmDQA0337` (test_runner, fresh, cwd
  `services/agent-orchestrator`): **68 passed, 68 total, exit 0** (8.67s).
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

- Receipt `run_call_01_AOwKZGevxjffoXNdhH9t9620`: **68 passed, 68 total, exit 0** (170.66s).

### 3. Runtime / agent / settings regression (9 exact files)

```text
pytest tests/test_test_architect.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_tool_call_wiring.py tests/test/test_mcp_tool_calling.py \
  tests/test/test_orchestrator_resume.py tests/test/test_settings_resolve.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_migration_ladder_projects.py -q
```

- Receipt `run_call_02_vK0uUD3LdDglhIQR59MT5189`: **116 passed, 116 total, exit 0** (5.99s).

### 4. M-023 released-module battery (9 exact files)

```text
pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py \
  tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py \
  tests/test/test_settings_api.py tests/test/test_settings_registry.py \
  tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py \
  tests/test/test_settings_ui_theme.py -q
```

- Receipt `run_call_03_B9o5HVe8MHlFczGb87cm2924`: **109 passed, 109 total, exit 0** (24.93s).

### 5. M-024 released-module battery (8 exact files)

```text
pytest tests/test/test_scan_scope_opt_in.py tests/test/test_passive_finding_engine.py \
  tests/test/test_finding_gate_evidence.py tests/test/test_active_scan_adapter.py \
  tests/test/test_target_adapter_core.py tests/test/test_f052_campaign_lifecycle.py \
  tests/test/test_campaign_evidence_root_binding.py tests/test/test_f047_evidence_v2.py -q
```

- Receipt `run_call_04_bquG9xqbNUcl0A3uKEfS1851`: **70 passed, 70 total, exit 0** (8.14s).

### 6. M-025 released-module battery (8 exact files)

```text
pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py \
  tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py \
  tests/test/test_runner_healer_vision_hook.py tests/test/test_f045_runner_healer.py \
  tests/test_self_healing.py tests/test_healing_patch_persistence.py -q
```

- Receipt `run_call_05_YH6jy7sOnhJyRUSX2pBF3377`: **65 passed, 65 total, exit 0** (9.74s).

### 7. Lint and invariant checks

- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): **exit 0**, "All checks passed!"
- `python scripts/check_layers.py` (cwd `.`): **exit 0**, `check_layers: OK — 182 file(s) scanned, imports clean`

## Rework re-verification — reviewer blockers B1 / B2 on 671cf17d4

The code reviewer's two blocking findings from `08-review-report.md` were re-checked
by source inspection and by an independent scratch probe
(`w2_rework_probe.py`, cwd `services/agent-orchestrator`, exit 0, **15/15 checks
PASS / ALL_OK**):

### B1 `F094_ROLE_WIRING_MISSING` — run_step accepts `role`+`prompt_values`; callers pass `role`

- `AgentRuntime.run_step` signature (`app/agents/runtime.py:746-764`) includes `role`
  and `prompt_values` — probe B1a PASS.
- Call sites pass `role` at every `run_step` call:
  `app/agents/test_architect.py` (2 call sites) pass `role="test_architect"`;
  `app/browser/browser_coder.py` (1 call site) passes `role="optimizer"` — probe B1b PASS
  (AST check).
- Behavioural probe (runtime constructed with no instance role):
  - `run_step(..., role="test_architect", prompt_values={"name": "QA"})` against a
    temporary v-probe template `"Hi {name}"` selected through a profile
    `prompt_version="vp"` sent system `"Hi QA"`, temperature `0.3`, and
    `last_prompt_ref == {"step_key": "probe-pv", "prompt_id": "test_architect", "prompt_version": "vp"}` — probes B1c–B1f PASS.
  - Real `TestArchitect.generate_from_chat` on a runtime with `role=None` sent the
    golden `test_architect` prompt, used profile temperature `0.3`, and recorded
    `prompt_id="test_architect"` — probes B1g–B1i PASS.
  - Real `BrowserCoderAgent._plan` passed `role="optimizer"` + `mcp_role="browser_coder"`
    to `run_step` (spy runtime) — probe B1j PASS.

### B2 `F095_FAILED_PROMPT_REF_MISSING` — FAILED checkpoint carries prompt_id/prompt_version

- `AgentRuntime` FAILED `StepRecord` (budget-exceeded path, `token_budget=1`,
  `role="test_architect"`): status `FAILED` with `prompt_id="test_architect"`,
  `prompt_version="1"` — probe B2a PASS.
- `Orchestrator` FAILED step whose action ran `run_step` with the step key the
  orchestrator supplied (`R-PROBE-FAIL:00`, matching `last_prompt_ref.step_key`):
  `task_steps.state = FAILED`, checkpoint JSON
  `{"error": "RuntimeError: boom", "prompt_id": "test_architect", "prompt_version": "1"}`
  — probe B2b PASS.
- A later FAILED step that did not run its own LLM call does not inherit the earlier
  step's prompt ref: step 0 DONE checkpoint carries `prompt_id`, step 1 FAILED
  checkpoint is `{"error": "RuntimeError: no llm in this step"}` with no `prompt_id`
  — probe B2c PASS.

Note: the committed oracle files do not pin the real `TestArchitect`/`BrowserCoderAgent`
role wiring or the FAILED-checkpoint prompt ref end-to-end (AC-18 oracle covers only
the DONE checkpoint); the scratch probe above covers both. This QA seat's boundary
forbids editing oracle tests, so the recommendation to add a permanent oracle for
real-agent wiring and FAILED checkpoints is recorded for the oracle owner rather than
applied.

## Black-box / observable behaviour verification

- **HTTP routes via FastAPI test client** (oracle tests, receipt
  `run_call_00_hKXMmH2dtwuLEaenmDQA0337`):
  - 401 token gate on `/agents/roles`, `/agents/profiles`, `/mcp/policy/simulate`
    (`test_role_catalog.py` lines 89-90, 252; `test_agent_profiles_api.py` 173-174).
  - 422 typed validation with zero rows on invalid profiles and prompt overrides
    (`test_agent_profiles.py` 259/274/282/319/333; `test_prompt_templates.py`
    250/313; unknown_role 422 in `test_role_catalog.py` 414).
  - 409 stale revision on PUT `/agents/profiles` (`test_agent_profiles_api.py` 130).
  - 503 `not_registered` on a bare app for `/agents/roles` and `GET/PUT /agents/profiles`,
    with 401/403 token gate checked before key logic (`test_role_catalog.py` 440-454).
- **Default prompt SHA-256 golden** (independent wave-2 script re-run on 671cf17d4,
  cwd `services/agent-orchestrator`, exit 0, `ALL_OK`): shipped defaults are
  byte-identical to the pre-M-028 golden literals —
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
`run_call_00_hKXMmH2dtwuLEaenmDQA0337` (revision 671cf17d4) plus the independent
checks above.

## Gate scope settlement (validation revision 05053ae38)

The dispatcher trimmed `white_box_scopes.M-028` in `docs/intel/_gates.json` (commit
`05053ae38`, HEAD on main) to two groups; `671cf17d4..05053ae38` changes no file under
`services/agent-orchestrator`. Both declared gate commands were re-run exactly as
declared on `05053ae38`, cwd `services/agent-orchestrator`, `python -m pytest <files> -q`
(pytest 9.2.0 / Python 3.12.3):

1. **Group 1 — 8-file QA oracle set:**

```text
python -m pytest tests/test/test_agent_profiles.py tests/test/test_agent_profiles_api.py \
  tests/test/test_role_catalog.py tests/test/test_role_readiness.py tests/test/test_prompt_templates.py \
  tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py -q
```

Result: **68 passed in 9.79s, exit 0** (18/18 AC oracle tests green).

2. **Group 2 — 6-file runtime/settings regression:**

```text
python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py \
  tests/test/test_settings_registry.py tests/test/test_settings_api.py \
  tests/test/test_settings_resolve.py tests/test/test_agent_runtime_contracts.py -q
```

Result: **72 passed in 24.65s, exit 0**.

Frontmatter verdict stays **Pass**; the earlier per-suite receipts on source revision
`671cf17d4` remain valid because the source bytes are identical. Both gate commands fit
the gate runner's ~120 s budget (9.79 s and 24.65 s) and require no `tsc`.

## Notes for the orchestrator

- Both reviewer blockers (B1, B2) are verified resolved on 671cf17d4; no product
  defect found in the rework.
- Non-blocking oracle gap for the oracle owner: add permanent oracle assertions for
  real `TestArchitect`/`BrowserCoderAgent` role wiring and FAILED-checkpoint
  `prompt_id`/`prompt_version` (currently covered only by the QA scratch probe).
- Suggested journal line: M-028 wave 2 re-validated rework revision `671cf17d4`:
  8-file oracle set 68/68; MCP 68/68; runtime/settings 116/116; M-023 109/109;
  M-024 70/70; M-025 65/65; ruff and check_layers exit 0; reviewer blockers B1/B2
  verified by probe (15/15).
