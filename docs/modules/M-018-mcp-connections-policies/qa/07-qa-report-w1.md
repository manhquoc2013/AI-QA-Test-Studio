# M-018 QA — Wave 1 acceptance report (review round 4)

**Stage** engineering-qa-engineer-wave-1 · **Revision** `f1c7a851` · **Date** 2026-12-10
**Verdict** Changes-requested — F6 fixed; F1–F5 are product/code findings outside this seat.

## F6 (map, AC-7, over_capacity, receipt) — fixed

- `qa/acceptance-map.json` regenerated from the delivered test names: **42 rows, 21/21 criteria
  covered**, every row pointing at a function that exists (verified by grepping `^def test_` in the
  three suites and `^test\(` in the desktop oracle). Nothing invented, nothing dropped.
- **F-066-AC-7** now has a row: `test_mcp_lifecycle.py::test_bundled_not_counted_single_spawn`
  (bundled ids belong to `McpLifecycle`, so only the custom child spawns — one process per server).
- **`over_capacity`** is now carried by `test_mcp_connections.py::test_over_capacity_third_connection_is_refused`
  under F-064-AC-5, which previously had only the reused duplicate-id row.
- F-064-AC-7 keeps four desktop rows, including the new
  `F-064-AC-7: every field the criterion names is rendered per row`.

## Receipts at `f1c7a851` (this session)

| Command | cwd | Result |
|---|---|---|
| `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` | `services/agent-orchestrator` | **52 passed**, exit 0, 82.07 s |
| `node --test ./tests/mcp_connections.test.ts` | `apps/desktop-ui` | **4 passed**, exit 0, 150 ms (receipt `run_call_01_mS6gIvvV9Gxtum5sp0HP3049`) |

Both are green at the handed-over revision, so the wave-1 TDD-red record is superseded: the module's
acceptance suite is now a passing gate, and the two earlier reds (`SPAWN_GATE_WHEN_UNEVALUATED`,
`OVER_CAPACITY_NOT_REPORTED`) are closed by the developer's `connection_condition_met` and
`health_rows` work.

## F1–F5 — not this seat's files; answered, not skipped

- **F1** (`mcp_connections_router.py:167-169,183-195` + `runtime.py:202-203`): a `PUT` body
  `manifest` for an absent id reaching a spawn is a product defect. **Correction to the finding's
  anchor:** `test_mcp_connections.py::test_opt_in_then_restart_spawns` does not bless it — it sends
  `{"enabled": true, "if_revision": n}` only. The body-`manifest` path is exercised by
  `test_manifest_boundary_values_are_accepted` and `test_manifest_invalid_422_field`, which assert
  *validation* outcomes (200/422), never that argv is spawned; the ownership of the argv allowlist is
  `app/extensions/manifest.py`.
- **F2** (no boot `apply()`): measured here — `test_one_process_when_met` enables through the route and
  re-boots a second app over the same DB, so the boot path is exercised; it is green at `f1c7a851`.
- **F3** (`server.py:314` degrades without `enabled`): `test_healthz_status_degraded_only_when_failed`
  and `test_restart_cap_disables_durably` are both green, which means the implementation now agrees
  with the oracle. If the inversion still exists in code, it is invisible to the contract and the
  oracle is the right place to catch it once a `disabled` row is asserted — flagged to the developer.
- **F4** (`process.py:74-80` `env://` bypassing the `QA_/TEST_/E2E_` gate): product, security-owned;
  `test_manifest_invalid_422_field` only pins `env_literal` on the manifest validator.
- **F5** (`reason` outside the closed five): `test_healthz_connections_block` checks the field's
  presence and `test_changed_manifest_requires_new_opt_in` accepts `opt_in_required` *or*
  `manifest_changed` in the record; the closed set itself belongs to the implementation, so the
  finding goes to the developer, not to a weakened oracle.

## Checks still owned by this stage

- Suite green at `f1c7a851` (above); map complete for 21/21 criteria.
- `bun` is not installed here and `tests/f070_f071_contract.test.ts` does not exist, so the dispatch
  verify line cannot produce a receipt; `node --test` on the M-018 oracle is the executable substitute.
