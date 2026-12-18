# Full-system review 2026-12-17 — Python orchestrator coverage-gap analysis

- Repo: `D:\Works\Tools\AI-QA-Test-Studio`; HEAD `15f0184d6c366cdac18616aac45ea21fdcf35ca1` (analysis time; main later
  advanced to `c03a445a9` — see report revision note).
- Read-only analysis of `services/agent-orchestrator/app/**` vs `services/agent-orchestrator/tests/**`,
  `docs/MASTER_SPECIFICATION.md` (§3-§7, §10-§12), `docs/MODULE_PLAN.md`, feature briefs.
- Baseline: 1181 passed / 3 skipped; ruff and `check_layers.py` pass. No product source or existing test modified.

## Priority test ideas (new files under services/agent-orchestrator/tests/test/)

| Id | Test idea | Source | Nearest existing test | Disposition |
|---|---|---|---|---|
| SM-1 | `mask('{"password": {"hint": "hunter2"}}')` must redact whole value and stay valid JSON | `app/security/secret_masker.py:167-184`, `:257-267` | `test/test_secret_masker.py:119`, `:248` | test added (failing -> defect) |
| SM-2 | secret-named key holding an array (`{"token": ["a","b"]}`) must redact every element | `secret_masker.py:167-184` | `test_secret_masker.py:204` | test added (failing -> defect) |
| SM-3 | single-quoted KV pair keeps consistent quote style | `secret_masker.py:119-165` | `test_secret_masker.py:87` | test added (failing -> Low defect) |
| SM-4 | skill prompt appended after mask must still be masked before LLM call | `app/agents/runtime.py:341-347`, `:653-659` | `test_agent_runtime_contracts.py:79` | already masked by `_augment`; regression test added (pass) |
| SM-5 | provider `secret_refs` literal must be refused before write | `app/data/providers/__init__.py:64-71`, `:141-181` | `test_data_providers.py:356` | test added (failing -> defect) |
| SM-6 | scan refusal inside `write_tx` must not leave backend provisioned | `app/data/providers/__init__.py:141-181` | `test_data_providers.py:356`, `:320` | observation only |
| DB-1 | nested `write_tx` must fail fast or be reentrant, never deadlock | `app/repository/queue.py:30-44`, `repository.py:1238-1253` | `test_storage.py:104` | test added (failing -> defect) |
| DB-2 | `BaseException` in write callback must not kill worker / hang later writes | `queue.py:54-63`, `repository.py:1247-1252` | `test_f005_single_writer_queue.py:31` | test added (failing -> defect) |
| DB-3 | commit failure in `_write_tx` rolls back and next write sees clean state | `repository.py:1242-1253` | `test_review_api_storage_fixes.py:45` | test added (failing -> defect) |
| DB-4 | mid-ladder migration failure preserves earlier committed versions | `storage/migrations.py:440-461` | `test_f027_migration_rollback.py` | not added (already partially covered) |
| DB-5 | concurrent `migrate()` on same file serializes without lock error | `storage/db.py`, `migrations.py:440-461` | `test_migration_ladder_projects.py`, `test_storage.py:163` | not added |
| API-1 | `POST /projects` malformed/non-object JSON -> 422, never 500 | `app/api/runs_router.py:203-216` | `test/api/test_runs_api.py:169` | test added (passes; contract holds) |
| API-2 | workbench routes bound request body (413) like settings | `runs_router.py:203-216` vs `settings_router.py:411-453` | `test_review_api_storage_fixes.py:307` | observation (Low) |
| API-3 | malformed `If-Match` forms are 422 without writing | `app/api/settings_router.py:456-470` | `test/test_settings_api.py:257` | parser test added (canonical pass; loose forms failing -> Low defect) |
| API-4 | PUT/DELETE settings reject unknown scope/scope_id mismatch with 422/404 and zero audit | `settings_router.py:299-347`, `:373-392`, `:473-501` | `test_settings_resolve.py:380`, `test_settings_registry.py:297` | not added |
| API-5 | evidence listing cap 1000 and vanishing entries skip without 500 | `runs_router.py:122-178` | `test/api/test_runs_api.py:267`, `:344` | not added |
| MCP-1 | glob validation/matching boundary matrix | `app/mcp/globs.py:15-58` | `test_mcp_policy.py:126`, `:296` | not added |
| MCP-2 | rule with both `tool` and `tools`, duplicate ids | `app/mcp/policy.py` | `test_mcp_policy.py:126` | not added |
| MCP-3 | generic `gateway.call` exception refunds budget and records audit row | `app/api/mcp_policy_router.py:266-296` | `test_mcp_policy.py:251`, `:318` | observation (Low) |
| MCP-4 | `McpLifecycle.start()` twice closes previous child or is idempotent | `app/mcp/lifecycle.py:51-77`, `:88-98` | `test_mcp_lifecycle.py:178` | test added (failing -> defect) |
| MCP-5 | failed spawn status must not echo secret from exception text | `lifecycle.py:70-72` | `test_mcp_connections.py:283` | test added (failing -> defect) |
| CMP-1 | editing pinned case after design downgrades PASS to UNKNOWN | `app/campaigns/service.py:321-361`, `:403-413` | `test_f052_campaign_lifecycle.py:302`, `:382` | covered by existing stale plan test |
| CMP-2 | zero-case campaign is UNKNOWN; unknown verdict token normalizes safely | `campaigns/verdict.py:68-86`, `service.py:478-508` | `test_f053_verdict_rules.py:87` | covered by existing verdict table |
| GEN-1 | generator canonical redaction nested containers/unicode/idempotence | `app/generator/canonical.py` | `test_generator_canonical.py:133` | not added |
| GEN-2 | generated case payload with credential literal refused/ref-wrapped | `app/generator/case.py`, `canonical.py` | `test_generator_case_schema.py:155` | not added |
| EXP-1 | HAR capture never persists Authorization/Cookie/query secrets | `app/explorer/api_capture.py:54`, `:70-90` | `test_explorer_api_capture.py` | not added |

## Suspected product bugs (code reading; each must be confirmed by an executable test)

1. **Medium — Secret masker leaks nested plaintext under secret-named key in text JSON and corrupts JSON.**
   `app/security/secret_masker.py:167-184`, `:257-267`. Repro: `mask('{"password": {"hint": "hunter2"}}')`.
2. **Medium — Data provider `secret_refs` persisted without pre-write scan.** `app/data/providers/__init__.py:64-71`,
   `:151-159`, `:175`. Literal in `secret_refs` is stored verbatim in `datasets.secret_refs_json`.
3. **Medium — Nested `write_tx` hangs single-writer queue forever.** `app/repository/queue.py:30-44` +
   `app/repository/repository.py:1238-1253`.
4. **Medium/Low — `BaseException` in write callback kills queue worker; later writes hang.** `queue.py:54-63`,
   `repository.py:1247-1252`.
5. **Medium/Low — `McpLifecycle.start()` twice leaks first child + unmasked error text in status.**
   `app/mcp/lifecycle.py:67-72`.
6. **Low — `mask()` mixes quotes on single-quoted KV pairs.** `secret_masker.py:119-165`.
7. **Low — `_write_tx` commit failure has no rollback guard.** `repository.py:1242-1253`.
8. **Low — Workbench routes lack request-body size cap.** `runs_router.py:203-216` vs `settings_router.py:411-453`.
9. **Low — MCP generic call exception skips audit row while refunding budget.** `app/api/mcp_policy_router.py:288-296`.
10. **Low — `_parse_if_match` accepts `+5`, doubled quotes and padded digits** (`settings_router.py:456-470`).

## Corrections from direct code verification

- SM-4 as originally suspected is NOT a leak: `AgentRuntime._augment` calls `mask(prompt)`
  (`app/agents/runtime.py:341-347`), so the skill prompt is masked. Kept as a passing regression test.
- API-1 is already handled (`runs_router._body` maps parse errors and non-dict payloads to 422
  `invalid_body`); kept as regression coverage.
