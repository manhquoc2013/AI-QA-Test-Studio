# Full-system review 2026-12-17 — baseline Python gates

- Repo: `D:\Works\Tools\AI-QA-Test-Studio`
- HEAD: `15f0184d6c366cdac18616aac45ea21fdcf35ca1`
- Executed: 2026-12-17
- Scope: baseline Python gates only; no product source was modified.
- Test enumeration: 117 files matching `services/agent-orchestrator/tests/**/test_*.py` (all tracked; fixtures/helpers such as `conftest.py`, `fixture_server.py`, `stub_playwright_mcp.py`, `fixture_site.py` excluded).

## Gate 1 — pytest (all exact test files, 5 batches)

Execution note: tests were run through the typed `test_runner` using the direct `pytest` runner with exact file paths and cwd `services/agent-orchestrator`. No directory, `tests`, glob, or `scripts/test-all.ps1` was passed. Each command line below is the exact runner invocation (`pytest <files> -q`).

### Batch 1/5 (25 files)

Command (cwd `services/agent-orchestrator`):

```cmd
pytest tests/browser/test_mcp_binding_adapter.py tests/explorer/test_api_capture_har.py tests/explorer/test_crawler_fixture.py tests/explorer/test_element_form_fixture.py tests/explorer/test_flow_graph_samples.py tests/explorer/test_site_model_store.py tests/test/acceptance/test_f005_single_writer_queue.py tests/test/acceptance/test_f006_sqlite_schema.py tests/test/acceptance/test_f007_repository_sop.py tests/test/acceptance/test_f027_migration_rollback.py tests/test/acceptance/test_f027_project_lifecycle.py tests/test/acceptance/test_f067_skill_package_install.py tests/test/acceptance/test_f068_skill_scope_version.py tests/test/acceptance/test_f069_skill_selection_runtime.py tests/test/api/test_catalog_api.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py tests/test/api/test_projects_api.py tests/test/api/test_runs_api.py tests/test/api/test_ws_bridge.py tests/test/test_account_lease.py tests/test/test_account_revoke.py tests/test/test_agent_runtime_contracts.py tests/test/test_builtin_skills_wired.py tests/test/test_campaign_evidence_root_binding.py -q
```

- Exit code: 0
- Summary: `191 passed in 26.54s`
- FAILED/ERROR test ids: none
- Traceback excerpts: none

### Batch 2/5 (25 files)

Command (cwd `services/agent-orchestrator`):

```cmd
pytest tests/test/test_campaign_report.py tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_explorer_api_capture.py tests/test/test_explorer_crawler.py tests/test/test_explorer_element_model.py tests/test/test_explorer_flow_graph.py tests/test/test_explorer_site_model_store.py tests/test/test_ext_audit.py tests/test/test_ext_builtin_samples.py tests/test/test_ext_hardening.py tests/test/test_ext_hooks.py tests/test/test_ext_loader.py tests/test/test_ext_manifest.py tests/test/test_ext_mcp_binaries.py tests/test/test_ext_mcp_registry.py tests/test/test_ext_migration_v4.py tests/test/test_ext_permissions.py tests/test/test_ext_rule_engine.py tests/test/test_ext_skill_registry.py tests/test/test_f045_runner_healer.py tests/test/test_f046_analyzer.py tests/test/test_f047_evidence_v2.py tests/test/test_f047_optimizer.py tests/test/test_f052_campaign_lifecycle.py -q
```

- Exit code: 0
- Summary: `174 passed, 3 skipped, 3 warnings in 34.39s`
- FAILED/ERROR test ids: none
- Traceback excerpts: none

Warnings output (verbatim):

```text
============================== warnings summary ===============================
tests/test/test_ext_builtin_samples.py::test_builtin_override_records_hash_and_one_row
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\extensions\hooks.py:197: ExtensionsWarning: plugin 'R-API-STATUS' shadows the builtin manifest
    outcome = load_extensions(

tests/test/test_ext_loader.py::test_override_three_levels_single_row
tests/test/test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\tests\test\test_ext_loader.py:104: ExtensionsWarning: plugin 'R-01' shadows the builtin manifest
    return loader.load_extensions(root, **kwargs)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
```

### Batch 3/5 (25 files)

Command (cwd `services/agent-orchestrator`):

```cmd
pytest tests/test/test_f053_frozen_oracle.py tests/test/test_f053_verdict_rules.py tests/test/test_freellmapi_provider.py tests/test/test_generator_api_test.py tests/test/test_generator_canonical.py tests/test/test_generator_case_schema.py tests/test/test_generator_coverage.py tests/test/test_generator_hook.py tests/test/test_generator_module_gate.py tests/test/test_generator_scenario.py tests/test/test_generator_script.py tests/test/test_ingestion.py tests/test/test_kilo_provider.py tests/test/test_llm_factory.py tests/test/test_mcp_binding.py tests/test/test_mcp_connections.py tests/test/test_mcp_defaults.py tests/test/test_mcp_lifecycle.py tests/test/test_mcp_policy.py tests/test/test_mcp_provision.py tests/test/test_mcp_runner_client_snapshot.py tests/test/test_mcp_tool_audit.py tests/test/test_mcp_tool_calling.py tests/test/test_migration_ladder_projects.py tests/test/test_model_bindings.py -q
```

- Exit code: 0
- Summary: `320 passed in 243.43s (0:04:03)`
- FAILED/ERROR test ids: none
- Traceback excerpts: none

### Batch 4/5 (25 files)

Command (cwd `services/agent-orchestrator`):

```cmd
pytest tests/test/test_model_catalog.py tests/test/test_model_connection_test.py tests/test/test_model_providers.py tests/test/test_orchestrator_resume.py tests/test/test_provider_models.py tests/test/test_provider_secret.py tests/test/test_provision_cli.py tests/test/test_provision_integrity.py tests/test/test_reasoning_complexity.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py tests/test/test_reasoning_signals.py tests/test/test_review_api_storage_fixes.py tests/test/test_review_browser_evidence_fixes.py tests/test/test_review_explorer_data_fixes.py tests/test/test_review_ext_fixes.py tests/test/test_review_llm_agent_fixes.py tests/test/test_review_mcp_fixes.py tests/test/test_review_provider_fixes.py tests/test/test_review_skills_fixes.py tests/test/test_runner_parallel.py tests/test/test_scan_chunks.py tests/test/test_secret_masker.py tests/test/test_secret_ref_scan.py tests/test/test_settings_api.py -q
```

- Exit code: 0
- Summary: `326 passed in 71.22s (0:01:11)`
- FAILED/ERROR test ids: none
- Traceback excerpts: none

### Batch 5/5 (17 files)

Command (cwd `services/agent-orchestrator`):

```cmd
pytest tests/test/test_settings_registry.py tests/test/test_settings_resolve.py tests/test/test_settings_ui_theme.py tests/test/test_skill_auto_select.py tests/test/test_sop_models.py tests/test/test_storage.py tests/test/test_storage_connection_threads.py tests/test/test_tool_call_wiring.py tests/test/test_tool_round_charge.py tests/test_a11y_snapshot.py tests/test_browser_coder.py tests/test_evidence_store.py tests/test_healing_patch_persistence.py tests/test_ipc_contract.py tests/test_pom_codegen.py tests/test_self_healing.py tests/test_test_architect.py -q
```

- Exit code: 0
- Summary: `170 passed in 6.28s`
- FAILED/ERROR test ids: none
- Traceback excerpts: none

### Pytest aggregate

- Batches executed: 5/5, all exit code 0
- Files covered: 117/117
- Passed: 1181
- Skipped: 3 (reported by pytest in batch 2; no failure/error)
- Failed: 0
- Errors: 0
- Collected/passed+skipped: 1184
- Sum of batch wall times: 381.86s
- Every FAILED/ERROR test id: none; no tracebacks present
- Per-batch summary: batch 1: 191 passed in 26.54s (exit 0); batch 2: 174 passed, 3 skipped, 3 warnings in 34.39s (exit 0); batch 3: 320 passed in 243.43s (0:04:03) (exit 0); batch 4: 326 passed in 71.22s (0:01:11) (exit 0); batch 5: 170 passed in 6.28s (exit 0)

## Gate 2 — ruff

Command (cwd `services/agent-orchestrator`):

```cmd
python -m ruff check app tests
```

- Exit code: 0
- Output: `All checks passed!`
- Violations: none

## Gate 3 — layer invariant check

Command (cwd repo root `D:\Works\Tools\AI-QA-Test-Studio`):

```cmd
python scripts/check_layers.py
```

- Exit code: 0
- Output: `check_layers: OK — 137 file(s) scanned, imports clean`
- Violations: none

## Gate summary

| Gate | Status | Result |
|---|---|---|
| pytest (117 exact files, 5 batches) | PASS | 1181 passed, 3 skipped, 0 failed/errors; 5/5 exit 0 |
| ruff (`python -m ruff check app tests`) | PASS | exit 0; All checks passed! |
| check_layers (`python scripts/check_layers.py`) | PASS | exit 0; 137 files scanned, imports clean |

Overall: PASS (no failing gates; no FAILED/ERROR tests).
