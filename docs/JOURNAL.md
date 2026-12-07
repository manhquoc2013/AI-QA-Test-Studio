# Journal

2026-12-07  release(M-005): Rust MCP Servers & IPC Contract released — 3 std-only crates (qa-core-py lib, qa-runner-mcp, qa-workspace-mcp), 6-tool ipc.schema.json, 22 cargo tests + pytest oracle green, Phase-1 103 passed + check_layers exit 0. Lane refit to C2 reduced pipeline (dropped pre-dev QA wave, code-review, evidence-audit as un-owed). Permission wall (dispatch-scope narrowing denying crates/**) fixed via fresh per-wave intake records + write_scope (build seat TRI-1796606348905-9b28/6b28/de3b).

2026-12-07  feat(M-007/F-024): added std-only crate crates/qa-supervisor (§7.2 no-orphan supervisor: mandatory per-command timeout, whole-tree kill, Drop guard) as 4th workspace member; supervisor_lifecycle 4/4 green.

2026-12-07  feat(M-007/F-023+F-025): React+TS three-pane desktop shell (apps/desktop-ui) — Test Explorer, tabbed Workspace (ISO case / diff / evidence), Agent Stream + Quick Chat; §10.1 7-event WebSocket hook with backoff; tsc --noEmit green. HALTED at frontend-wave record: .gitignore write refused by permission layer (quoted verbatim to owner).
