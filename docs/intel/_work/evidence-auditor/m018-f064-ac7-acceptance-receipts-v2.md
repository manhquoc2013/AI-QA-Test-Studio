# M-018 / F-064-AC-7 acceptance receipts v2 — staged by evidence-auditor (second pass)

This dispatch's write surface denies `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json`
(the deny rule `*evidence-audit/acceptance-receipts.json` overrides the role grant), so the four receipts below could not be
applied by this seat. They are **reproduced by this seat** at revision `6b1f1218ed35f01f2448df61f959ea0e6a5027b5`
(the v1 file recorded `f465a823a`; this revision is the one under release validation). The gate run was
`ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'` at
2026-12-10T13:45:55.370Z: `pass 4, fail 0, skip 0, todo 0 (216 ms)`, exit 0.

Replace the whole content of `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json`
with the array below (the file currently does not exist at HEAD; `git ls-tree HEAD …/evidence-audit/` shows only `.gitkeep`).

```json
[
  {
    "ac_id": "F-064-AC-7",
    "stage": "utility-evidence-auditor",
    "acting_agent": "evidence-auditor",
    "evidence": {
      "claim": "The tools tab of the settings dialog renders the MCP connections panel",
      "test_file": "apps/desktop-ui/tests/mcp_connections.test.ts",
      "test_name": "F-064-AC-7: the tools tab renders the MCP connections panel",
      "oracle": "assert.match(dialog, /id:\\s*[\"']tools[\"']/) and /McpConnections/ over SettingsDialog.tsx (source-contract oracle; the .tsx cannot be rendered under node --test)",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "6b1f1218ed35f01f2448df61f959ea0e6a5027b5",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:45:55.370Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5)"
    }
  },
  {
    "ac_id": "F-064-AC-7",
    "stage": "utility-evidence-auditor",
    "acting_agent": "evidence-auditor",
    "evidence": {
      "claim": "The panel drives the connection routes and the PUT carries if_revision",
      "test_file": "apps/desktop-ui/tests/mcp_connections.test.ts",
      "test_name": "F-064-AC-7: the panel drives the connection routes and sends if_revision",
      "oracle": "assert.match(panel, /\\/mcp\\/connections/) and /if_revision/ over McpConnections.tsx (source-contract oracle)",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "6b1f1218ed35f01f2448df61f959ea0e6a5027b5",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:45:55.370Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5)"
    }
  },
  {
    "ac_id": "F-064-AC-7",
    "stage": "utility-evidence-auditor",
    "acting_agent": "evidence-auditor",
    "evidence": {
      "claim": "Every field the criterion names is rendered per row, with one start/stop control per row",
      "test_file": "apps/desktop-ui/tests/mcp_connections.test.ts",
      "test_name": "F-064-AC-7: every field the criterion names is rendered per row",
      "oracle": "for each of name, level, state, tools_count, restarts, reason, last_error assert.match(panel, /row\\.<field>/); assert.match(panel, /<Switch[\\s\\S]{0,200}ariaLabel=/); source-contract oracle",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "6b1f1218ed35f01f2448df61f959ea0e6a5027b5",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:45:55.370Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5)"
    }
  },
  {
    "ac_id": "F-064-AC-7",
    "stage": "utility-evidence-auditor",
    "acting_agent": "evidence-auditor",
    "evidence": {
      "claim": "The panel stays on the existing src/ui primitives and adds no design-system dependency",
      "test_file": "apps/desktop-ui/tests/mcp_connections.test.ts",
      "test_name": "F-064-AC-7: the panel stays on existing src/ui primitives",
      "oracle": "assert.match(panel, /from\\s+[\"'][^\"']*ui\\//) and assert.doesNotMatch(panel, /from\\s+[\"'](?:@radix-ui|@headlessui|lucide-react)[\"']/); source-contract oracle",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "6b1f1218ed35f01f2448df61f959ea0e6a5027b5",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:45:55.370Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5)"
    }
  }
]
```
