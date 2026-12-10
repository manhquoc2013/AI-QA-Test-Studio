# M-018 / F-064-AC-7 acceptance receipts — staged by evidence-auditor

This dispatch's write surface denies `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json`
(the deny rule `*evidence-audit/acceptance-receipts.json` overrides the role grant), so the four receipts below could not be
applied by this seat. They are reproduced-and-verified at revision `f465a823aab24a5b77f0338213f525265ef6154e`; append the
array verbatim to `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json` (the file does not
exist yet, so the array is the whole file).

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
      "revision": "f465a823aab24a5b77f0338213f525265ef6154e",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:14:17.334Z",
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
      "oracle": "assert.match(panel, /\\/mcp\\/connections/), /if_revision/ and /state|reason|tools_count/ over McpConnections.tsx; corroborated by McpConnections.tsx:197 body {enabled, if_revision}",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "f465a823aab24a5b77f0338213f525265ef6154e",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:14:17.334Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5, C7)"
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
      "oracle": "for each of name, level, state, tools_count, restarts, reason, last_error assert.match(panel, /row\\.<field>/); assert.match(panel, /<Switch[\\s\\S]{0,200}ariaLabel=/)",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "f465a823aab24a5b77f0338213f525265ef6154e",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:14:17.334Z",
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
      "oracle": "assert.match(panel, /from\\s+[\"'][^\"']*ui\\//) and assert.doesNotMatch(panel, /from\\s+[\"'](?:@radix-ui|@headlessui|lucide-react)[\"']/)",
      "command": "node --test apps/desktop-ui/tests/mcp_connections.test.ts",
      "run": "ai-kit-gate --scope white_box --command 'node --test apps/desktop-ui/tests/mcp_connections.test.ts'",
      "revision": "f465a823aab24a5b77f0338213f525265ef6154e",
      "result": "pass 4, fail 0, skip 0, todo 0 (216 ms), exit 0, gate at 2026-12-10T13:14:17.334Z",
      "report_ref": "docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md (C5)"
    }
  }
]
```

Oracle class note: the desktop oracle is a source-contract oracle (regexes over `SettingsDialog.tsx` / `McpConnections.tsx`);
`node --test` cannot render JSX in this repo, and the four assertions still discriminate on any dropped field, route or
`if_revision`. Apply the array only after the review seat has read it against
`docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json:18-21`.
