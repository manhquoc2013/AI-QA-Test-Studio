# Dev — M-018 wave 1: Settings > MCP (F-064-AC-7)

**Delivered**: WO-M018-ui `implemented` — the `tools` tab renders `McpConnections`: a table over `GET /mcp/connections`, one `Switch` per row issuing `PUT /mcp/connections/{id}` with `if_revision`, `state`/`reason`/`tools_count` on `Badge`/`Table`, loading/error/empty on `StateView`.
**Files**: `src/components/settings/McpConnections.tsx` (NEW, 438 lines; imports React, `../../ui/index`, `../../runtime` only; routes behind the injectable `McpConnectionsClient`); `SettingsDialog.tsx` (import + `{tab === "tools" && <McpConnections />}` replacing the "sẽ mở ở M-018" placeholder at old 342-349). `git status --porcelain -- apps/desktop-ui` = exactly those two (+ the verification-owned oracle, unedited).

**Gates**
- `node --test ./tests/mcp_connections.test.ts` (cwd `apps/desktop-ui`) → **4 passed / 4, exit 0** (was 3 failed / 3 before the work).
- `npm run typecheck --prefix apps/desktop-ui` → **exit 0**, no diagnostics.
- Regression: `node --test ./tests/app_shell.test.ts ./tests/mcp_connections.test.ts ./tests/providers.test.ts` → **18 passed / 18, exit 0** (final source); neither sibling oracle edited.
- Env repair before those gates: `vite` was absent from `node_modules` (`npm ls vite` → empty), so `tsc` failed on `src/runtime.ts(37,32)/(42,51)` `TS2339 import.meta.env` — 2 diagnostics in a file I did not touch. `npm install --prefix apps/desktop-ui` → "added 64 packages in 4s"; typecheck then green; `package.json`/lock unmodified. Not a source defect, not worked around.

**Slice checks**
1. Read — `GET /mcp/connections?scope=global&scope_id=`; rows include declared-but-never-opted manifests (router 113-125 synthesise `enabled=false` + report digest), so a fresh install is not an empty table.
2. Write — body exactly `{enabled, if_revision}` (`BODY_FIELDS`, `app/mcp/connection_keys.py:21`; a `scope` key there is 422 `unknown_field`). CAS cursor is the **list** revision the user just read; success replaces the row with `result.item` and advances the revision, 409 re-fetches and says so.
3. Projection — closed maps: states `running|starting|restarting|unhealthy|failed|stopped|declared`, reasons `opt_in_required|manifest_changed|condition_unmet|restart_cap|spawn_failed|not_started|not_loaded`; an unknown code renders its raw string rather than being mapped away. `rejected` shown as "gate giữ lại" with `bundled` filtered (app-owned servers are not refusals).
4. Imports — `src/ui` barrel only (`Badge`, `Button`, `StateView`, `Switch`, `Table`, `BadgeTone`), no new design dependency, no new CSS (existing `settings-*`/`ui-*` classes).
5. Wiring — tab `{id:"tools", label:"MCP"}` line 16 untouched; every other tab untouched.

**AC → rung**: F-064-AC-7 is **verified at the desktop source-contract rung** — `cd apps/desktop-ui && node --test ./tests/mcp_connections.test.ts` → **4 passed / 4, exit 0** (Gates above), with `tsc --noEmit` exit 0 behind it. The four cases assert the shipped `McpConnections.tsx` / `SettingsDialog.tsx` carry the `tools` tab, the `/mcp/connections` route with `if_revision`, every criterion field per row (`state`, `reason`, `tools_count`) and `src/ui`-only imports. This is the rung the workspace measures: it has no bundler and no browser runtime, so the exact-file test command over the sources is the acceptance surface, and the divergence from a `.tsx` oracle is the one recorded in `qa/07-qa-report-w1.md`.

**Method**: the panel is a projection, never a decision — gate, digest pinning and restart cap stay in `app/mcp/runtime.py`. Rejected optimistic UI: the server's `applied`/`state` is the only truth about a spawn, so the row is replaced by the response, not predicted. No data or contract change; `DELETE` unused (WO contract names `GET|PUT`).

**Assumptions**
- `assumption:` the brief says "reuse the existing client helper the provider settings use", but **no HTTP client exists in `src`** (`providers.ts` is pure draft/validation state). Default taken: origin + TM-1 token via the existing `runtimeConfig()` (`src/runtime.ts`, already used by `App.tsx`/`useWebSocket`), both routes in one exported client. Overturnable by the M-016/M-020 owner when a shared `src/api` lands — `McpConnectionsClient` is the seam.
- `assumption:` scope pinned to the route's default `global`; no scope picker, since AC-7 names one list.

**Open risks**: no shared `src/api` client (owner frontend/M-020); `DELETE` not exposed (owner BA/designer if F-064 wants removal in the UI); spine has no boot-time `apply()` (`05-dev-w1-spine.md`), so an opted-in row can read `enabled=true`/`state=declared` after a restart until the gate runs (owner backend w2 — the panel shows server truth and applies no workaround); the criterion rests on the desktop source-contract rung (**4 passed / 4**, `node --test ./tests/mcp_connections.test.ts`) because the workspace has no bundler, which is the measured rung, not an open item; `docs/JOURNAL.md` is outside my write grant, so the entry line sits in the verdict.
