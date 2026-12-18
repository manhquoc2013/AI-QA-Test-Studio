# Baseline desktop UI gates — full-system-review-20261217

Campaign: `full-system-review-20261217` (test-campaign lane, seat `test-manager`).
Repo: `D:\Works\Tools\AI-QA-Test-Studio`; cwd for every command below: `apps/desktop-ui` (cmd.exe / win32).
HEAD at start of run: `15f0184d6c366cdac18616aac45ea21fdcf35ca1` (`git rev-parse HEAD`).
`node_modules` present (`apps/desktop-ui/node_modules/.package-lock.json` exists).
No product source or test files were modified by this run; `apps/desktop-ui/dist` is gitignored (`.gitignore:20`).

## Gate summary

| # | Gate | Exact command (cwd `apps/desktop-ui`) | Exit | Result |
|---|---|---|---|---|
| 1 | Typecheck | `npm run typecheck` → `tsc --noEmit` | 0 | PASS — no diagnostics |
| 2 | Unit/contract tests | `node --test <22 exact tests/**/*.test.ts paths>` | 0 | PASS — 134/134 pass, 0 fail, 0 skip, 0 todo, 0 cancelled |
| 3 | Build | `npm run build` → `tsc --noEmit && node scripts/check-tokens.mjs && vite build` | 0 | PASS — token check OK, 76 modules transformed, 3 dist assets emitted |

## 1) Typecheck

Command: `npm run typecheck` (workdir `apps/desktop-ui`)

```
> desktop-ui@0.2.8 typecheck
> tsc --noEmit
```

Exit code: **0**. Zero TS diagnostics.

## 2) Tests — `node --test` (exact-file invocation only, no dirs/globs)

Runner run id: `run_call_00_VowO3ZSXlIDqRv9z4DyE5129`.

Command:

```
node --test tests/workbench_states.test.ts tests/workbench_data_paths.test.ts tests/workbench_a11y.test.ts tests/use_web_socket.test.ts tests/supervisor_suite_gate.test.ts tests/sop_types.test.ts tests/skills_settings.test.ts tests/skills_panel.test.ts tests/settings_focus.test.ts tests/review_shell_fixes.test.ts tests/review_settings_fixes.test.ts tests/reasoning_status.test.ts tests/reasoning_settings.test.ts tests/providers.test.ts tests/mcp_provision.test.ts tests/mcp_connections.test.ts tests/f070_f071_contract.test.ts tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/bindings.test.ts tests/app_shell.test.ts tests/acceptance/workbench-ux/ac13_secret_negative.test.ts
```

Files included (22, matching `tests/**/*.test.ts` enumeration):

1. tests/workbench_states.test.ts
2. tests/workbench_data_paths.test.ts
3. tests/workbench_a11y.test.ts
4. tests/use_web_socket.test.ts
5. tests/supervisor_suite_gate.test.ts
6. tests/sop_types.test.ts
7. tests/skills_settings.test.ts
8. tests/skills_panel.test.ts
9. tests/settings_focus.test.ts
10. tests/review_shell_fixes.test.ts
11. tests/review_settings_fixes.test.ts
12. tests/reasoning_status.test.ts
13. tests/reasoning_settings.test.ts
14. tests/providers.test.ts
15. tests/mcp_provision.test.ts
16. tests/mcp_connections.test.ts
17. tests/f070_f071_contract.test.ts
18. tests/design_tokens_contract.test.ts
19. tests/configuration_center.test.ts
20. tests/bindings.test.ts
21. tests/app_shell.test.ts
22. tests/acceptance/workbench-ux/ac13_secret_negative.test.ts

Node test-runner totals (verbatim tail):

```
ℹ tests 134
ℹ suites 0
ℹ pass 134
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 12717.5081
```

Exit code: **0**. Failing tests: **none** (no assertion failures).

Note: `tests/supervisor_suite_gate.test.ts` invokes the Rust supervisor suite as part of its assertion; the runner transcript shows the nested cargo build/test output (`Compiling qa-supervisor v0.1.0`, `Running tests\supervisor_lifecycle.rs`, `test result: ok. 15 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.93s`). This is expected output from that test, not a separate gate.

## 3) Build

Command: `npm run build` (workdir `apps/desktop-ui`, node_modules present)

```
> desktop-ui@0.2.8 build
> tsc --noEmit && node scripts/check-tokens.mjs && vite build

check-tokens: F-070 theme token contract (§5)
  src scanned         : 53 files under src/**
  namespace           : every declaration and var() is --theme-*
  colour roles        : 20 × 3 theme blocks (+ :root base)
  non-colour roles    : 17 × once in :root
  dark media selector : :root:not([data-theme="light"])
  colour literals     : 0 outside tokens.css

  contrast floor      : 4.5:1
  pair                              |            light |             dark
  ----------------------------------+------------------+------------------
  fg-1 on bg-canvas                 | 16.44:1  #16191d on #f6f7f8 | 16.07:1  #e8ecf1 on #0d1014
  fg-1 on bg-panel                  | 17.63:1  #16191d on #ffffff | 15.02:1  #e8ecf1 on #14181d
  fg-1 on bg-inset                  | 15.71:1  #16191d on #f0f2f4 | 13.80:1  #e8ecf1 on #1b2027
  fg-2 on bg-canvas                 | 7.59:1  #4a5058 on #f6f7f8 | 8.98:1  #a9b3bf on #0d1014
  fg-2 on bg-panel                  | 8.14:1  #4a5058 on #ffffff | 8.39:1  #a9b3bf on #14181d
  fg-2 on bg-inset                  | 7.25:1  #4a5058 on #f0f2f4 | 7.71:1  #a9b3bf on #1b2027
  fg-1 on accent-soft               | 15.60:1  #16191d on #e6f4f1 | 11.34:1  #e8ecf1 on #123431
  accent-fg on accent               | 5.47:1  #ffffff on #0f766e | 9.09:1  #04211e on #2dd4bf
  danger on bg-panel                | 6.57:1  #b42318 on #ffffff | 7.07:1  #ff7b72 on #14181d
  warning on bg-panel               | 5.43:1  #b54708 on #ffffff | 7.89:1  #e3a008 on #14181d
  success on bg-panel               | 5.69:1  #067647 on #ffffff | 7.02:1  #3fb950 on #14181d
  danger on danger-soft             | 5.75:1  #b42318 on #fdecea | 6.43:1  #ff7b72 on #3a1512
  warning on warning-soft           | 4.88:1  #b54708 on #fdf1e3 | 6.14:1  #e3a008 on #3a2a0a
  success on success-soft           | 5.10:1  #067647 on #e7f6ee | 5.79:1  #3fb950 on #0f2e1c

check-tokens: OK — namespace, roles, selector and contrast hold in both themes.
vite v6.4.6 building for production...
transforming...
✓ 76 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                 0.51 kB │ gzip:  0.32 kB
dist/assets/index-CUQTVYcu.css 33.98 kB │ gzip:  5.20 kB
dist/assets/index-BIvb51tI.js 262.11 kB │ gzip: 81.54 kB
✓ built in 1.05s
```

Exit code: **0**. Build duration ~20.4 s (includes `tsc --noEmit` + token check + Vite).

## Observations / caveats

- Gate verdicts for the UI layer at HEAD `15f0184d6`: typecheck PASS, node --test PASS (134/134), build PASS (token contract OK + vite production bundle).
- `git status` taken just before the runs showed a clean tracked tree (only 2 untracked `docs/intel/_work/...` files). A later `git status` (after the gates finished) showed many ` M` entries with only CRLF (`LF will be replaced by CRLF`) stat/line-ending churn and empty `git diff` content — concurrent peer sessions were rewriting files in the shared checkout during the campaign. Content diffs vs HEAD were empty for sampled files; no source/test content was changed by this run.
- Build wrote only gitignored output (`apps/desktop-ui/dist/`).
- Not covered by this record: Rust/Python gates, `cargo fmt/clippy`, ruff, check_layers (other seats / other baseline records).
