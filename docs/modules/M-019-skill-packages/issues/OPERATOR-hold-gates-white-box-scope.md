# Operator hold — M-019 white-box scope missing from `docs/intel/_gates.json`

Status: **resolved 2026-12-14** — `docs/intel/_gates.json` now declares
`white_box_scopes["M-019"]`, so the white-box gate runs the module's own acceptance files
instead of the global list. The text below is kept as the record of the hold.
(Recorded by the M-019 lane at 2026-12-11.)

`docs/intel/_gates.json` carries `white_box_scopes` per module; M-019 has no entry
(`white_box_scopes.M-019` absent, see the JSON at `docs/intel/_gates.json:47-65`).
`ai-kit-gate --declare` accepts only the halves `white_box` / `black_box`
(`MCP_E_INVALID_INPUT: --declare takes white_box or black_box`), so a scoped entry cannot
be written from the orchestrator seat — `docs/intel/**` is operator-only for this lane.

## Exact JSON entry needed

Insert inside the `white_box_scopes` object (alphabetically after `"M-018"`, before the
closing `}` of that object at `docs/intel/_gates.json:64`):

```json
    "M-019": [
      "pytest services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py services/agent-orchestrator/tests/test/acceptance/test_f068_skill_scope_version.py services/agent-orchestrator/tests/test/acceptance/test_f069_skill_selection_runtime.py",
      "node --test apps/desktop-ui/tests/skills_settings.test.ts"
    ]
```

Add the module's seam-regression files too if the operator wants the scope to be the whole
white-box argument:

```json
      "pytest services/agent-orchestrator/tests/test/test_ext_loader.py services/agent-orchestrator/tests/test/test_ext_manifest.py services/agent-orchestrator/tests/test/test_ext_skill_registry.py"
```

Every path above exists on disk at revision `331c333a3` (the lane's validation candidate), so
the entry passes the stale-target check.

Until this entry lands, the M-019 verification evidence is the per-command receipts quoted in
`qa/07-qa-report-w2.md` (pytest, node --test, ruff, `scripts/check_layers.py`,
`npm run typecheck`), not a scoped gate run.
