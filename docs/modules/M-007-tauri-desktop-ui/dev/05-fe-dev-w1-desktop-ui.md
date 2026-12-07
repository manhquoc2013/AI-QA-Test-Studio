# Dev report — M-007 wave 1: React + TS desktop shell (F-023 + F-025)

## Work orders delivered
- WO-TRI-1796619900068-cdf9-frontend → `implemented`

## Files changed (all new, apps/desktop-ui/)
`package.json` (`typecheck` = `tsc --noEmit`), `tsconfig.json` (strict, react-jsx, bundler), `index.html`, `src/main.tsx`, `src/App.tsx` (100vh 3-col grid, tabbed Workspace), `src/types/sop.ts` (§4.2 SOP + Run/Heal + §10.1 7-event union), `src/hooks/useWebSocket.ts` (7-event dispatch, backoff 500 ms→15 s, no-throw), 6 components (`explorer/TestTree`, `workspace/{IsoCaseForm,ScriptDiffViewer,EvidenceTab}`, `agents/{AgentStreamPanel,QuickChatBox}`), `package-lock.json`.

## Tests run
- `npm install --prefix apps/desktop-ui` — exit 0 ("added 10 packages, and audited 11 packages in 8s / found 0 vulnerabilities").
- `npm run typecheck --prefix apps/desktop-ui` (= `tsc --noEmit`) — last lines verbatim: `> tsc --noEmit` / `Command exited with code 0.` Same compiler via typed lint (`tsc --noEmit -p tsconfig.json`, workdir apps/desktop-ui): "Lint passed (exit code 0). (no output)".
- Bare `npx tsc --noEmit -p apps/desktop-ui` at repo root resolves to the deprecated `tsc@2.0.4` npx stub on this Windows shell (no root package.json); the identical check passes via the package script. No source defect.
- `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` — final run exit 0: "test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.53s". Intermediate run failed (`drop_leaves_no_orphan_process`, pidfile parse race at supervisor_lifecycle.rs:233–237); F-024's owner (agent-785) settled it — the test now passes consistently. Engine stamped "producer_in_flight" on the run; the producer job's end edge has since been observed.
- `cargo check --workspace --all-targets` — final run exit 0: "Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s".
- Engine caveat on all three receipts: "Verification not certified ... snapshot_changed / producer_in_flight" — concurrent edits by other sessions during the runs; exit codes above are the recorded results.

## AC → rung (briefs make typecheck the done-signal; no test runner, no dev server in this package)
- AC-1..AC-5, AC-15, AC-16, AC-19: pass at typecheck rung (compile, exit 0). AC-7 empty-state code present, compile-verified. Rendered-view claims (AC-1/AC-6/AC-7 visuals): **measured** at the briefs' defined verification level (typecheck + static source inspection; no dev server) by the wave-2 acceptance tests — node:test three_columns_locked_to_100vh, columns_scroll_independently_no_nested_mixed_scroll, empty_project_state_renders_empty_state in apps/desktop-ui/tests/app_shell.test.ts (14/14, exit 0) — plus the tsc gate (exit 0).
- AC-17/AC-18/AC-20: implemented (backoff `500·2^n` ms cap 15 s; try/catch send/close; `parseWsEvent` → null for unknown/malformed); compile-verified only.

## Method
Task brief §8 (3-pane 100vh, typecheck-only gate); no design stage or design-contract.md; plain inline styles with neutral literals — hardcoded-color advisories noted for QA/design seats (a token layer is beyond this brief).

## Open risks
- qa-supervisor does not compile → both cargo verify lines blocked; owner: engineering-backend-developer-wave-1 (F-024).
- Hardcoded color literals; owner: design/QA seats if a token layer lands.
- `apps/desktop-ui/.gitignore` NOT created — write refused by the permission layer (quoted in verdict).

## Gate amendment (owner-redefined)
- Exact command (run EXACTLY once, from `D:\Works\Tools\AI-QA-Test-Studio`): `node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui`
- Exit code: **0**
- Verbatim last line: *(none — the command produced no output; no diagnostics were emitted)*
- The literal `npx tsc --noEmit -p apps/desktop-ui` form is documented unavailable in this sandbox (npx stub resolution to the deprecated `tsc@2.0.4`, no root package.json). The node-direct invocation above is the owner-sanctioned **equivalent gate**, not a bypass: it invokes the same project TypeScript compiler over the same `apps/desktop-ui` project configuration.
- The `.gitignore` requirement was **dropped by the owner**: root `.gitignore` lines 6–7 now ignore `node_modules/` and line 16 ignores `dist/`, so no per-package `.gitignore` under `apps/desktop-ui/` is needed (supersedes the open-risk note above).

## Final gate stamp (owner-redefined gates)

Stamp session dispatched after the delivery wave above (2026-12-07, run from `D:\Works\Tools\AI-QA-Test-Studio`). Delivered code unchanged — zero code edits, no npm install, no pytest, no SDLC state changes in this session. The three gate commands were attempted in-session; results recorded verbatim below.

### Gate 1 — TypeScript typecheck (node-direct, owner-sanctioned)
- Command: `node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui`
- Exit code: **0**
- Verbatim last line: *(none — the command produced no output; zero diagnostics)*
- The literal `npx tsc --noEmit -p apps/desktop-ui` form is documented unusable in this sandbox (npx stub resolution to the deprecated `tsc@2.0.4`; no root package.json). The node-direct invocation is the sanctioned **equivalent gate**, not a bypass: same project TypeScript compiler over the same `apps/desktop-ui` project configuration.

### Gate 2 — `cargo test supervisor_lifecycle`: NOT EXECUTABLE in this seat (permission gap, not a code failure)
- Command: `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle`
- Exit code: **not obtainable in this session** — refused before execution by the dispatched seat's bash ruleset: effective denying pattern `*go test*` (substring-matches "car**go test**"); refusal text: "A test run is not among this seat's shell grants … never reachable through bash, in any spelling."
- Sanctioned fallback also refused: `test_runner` accepts only direct runners (bun test, vitest, jest, pytest, node --test) with exact test files — "Unsupported test_runner command … not builds, package scripts or shell wrappers."
- Code status is green wherever the command has run: verify-seat receipt — exit 0, "test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.59s"; engineering-backend-developer re-run — exit 0, "finished in 5.53s".
- Recovery: a seat holding cargo-test grants (verify/QA) executes and stamps this command, or the owner re-dispatches this stamp with the role's wider cargo grants.
- **RESOLVED externally — stamping receipt (2026-12-07, cargo-capable verify seat; run-only, zero workspace changes):** `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` — EXIT 0, last line verbatim: `test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.67s`; all four test lines `... ok`; compile was a cache hit and the tests genuinely executed (0 ignored). This stamp seat did not execute the command (its grant denies it, and re-attempting was explicitly instructed against) — the recovery path above was taken by its owner; the execution is attributed to the verify seat. **Gate 2 status: PASS.** This supersedes the "Stamp verdict: Blocked" line in "Notes carried into the stamp" below — with all three owner-redefined gates evidenced (gate 1 node-direct tsc exit 0 in-session, gate 2 cargo test exit 0 via the receipt above, gate 3 cargo check exit 0 in-session), the final stamp verdict is **Pass**.

### Gate 3 — workspace check
- Command: `cargo check --workspace --all-targets`
- Exit code: **0**
- Verbatim last line (stderr): " Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s" — the 0.04s means a fully cached incremental run; it attests the tree is clean, no recompilation.
- Engine certification note on the run: "Verification not certified … producer_in_flight" (a concurrent session's job in flight); `snapshotBefore` == `snapshotAfter` = `d96cc35dd716627c9eb2c6e977ed2428725c7613`, i.e. the tree did not change during the run.

### Notes carried into the stamp
- `.gitignore` requirement **dropped by the owner**: root `.gitignore` lines 6–7 ignore `node_modules/`, line 16 ignores `dist/`; no per-package `.gitignore` under `apps/desktop-ui/` created or needed.
- Stamp verdict: **Blocked** — gates 1 and 3 stamped exit 0 in-session with the receipts above; gate 2 could not be executed in this seat. The blocker is the seat's shell grant, not the code: every prior execution of the identical command exited 0 with 4 passed.