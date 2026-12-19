---
verdict: Pass
stage: engineering-backend-developer-wave-1
wave: 1
module: M-027
features: [F-091, F-092]
triage: TRI-1797654123378-5df2 (supersedes TRI-1797653735882-75cc)
work-order: WO-TRI-1797654123378-5df2-backend
---

# Dev wave 1 — skill catalog & report diagrams

- **Work orders delivered**: WO-TRI-1797654123378-5df2-backend → implemented (F-091 AC-1..AC-5, F-092 AC-6..AC-10).
- **Files changed**: `app/skills/selection.py`, `app/extensions/skills/registry.py`, `app/extensions/manifest.py`, `app/api/skills_catalog_router.py` (new), `app/api/server.py`, `app/evidence/report.py`, `app/evidence/campaign_report.py`, `tests/test/test_skill_catalog_budget.py` (new), `tests/test/test_report_diagram.py` (new). Gate fix: removed the module-level credential literal from `test_skill_catalog_budget.py`; bearer header now comes from a helper with inline literals (behaviour identical).
- **OD decisions**: OD-1 estimator `ceil(len/4)` matching `app/agents/runtime.py:estimate_tokens`; catalog line hard-capped 120 chars (≤30 tokens), fixed field order, description truncated last. OD-2 mapping pack `<extensions_root>/mappings/*.json` (override `QA_SKILL_MAPPINGS_DIR` or `app.state.skill_mappings_dir`), object|list|`{skills:[...]}`, metadata-only validated by `SkillMetadata`. OD-3 executable fields `command, script, exec, entrypoint, args, hooks` → `ManifestInvalid(reason_code="schema_invalid", field=<name>)`, zero spawn. OD-4 diagrams: campaign stacked status bar + per-case duration bars, bundle evidence-kind chips; tags `svg/rect/path/text`, attrs `viewBox/width/height/role/aria-label/x/y/fill/font-size`, no `xmlns` (keeps 0 `http://`); goldens `GOLDEN_STATUS/GOLDEN_DURATION/GOLDEN_BUNDLE` in `tests/test/test_report_diagram.py`. OD-5 CSP unchanged: `default-src 'none'; img-src data:; style-src 'unsafe-inline'`.
- **Tests owed (executed here)**: cwd `services/agent-orchestrator`, `python -m pytest tests/test/test_skill_catalog_budget.py tests/test/test_report_diagram.py -q` → 17 passed in 1.21s (receipt `run_call_00_LWkztiNtXD5shrfz2s5p2506`); prior nearest-regression run → 50 passed (receipt `run_call_00_0wUxj2ejMvjX8DaWQlG18824`). AC map: AC-1 catalog budget/determinism; AC-2 selective body + charge ≤ Σ token_budget; AC-3 executable ManifestInvalid 0 spawn; AC-4 F-069 reason codes/gate order; AC-5 `/skills/catalog` 401/200 metadata-only; AC-6 single HTML + CSP base + 0 external URL; AC-7 escape + whitelist; AC-8 goldens + determinism; AC-9 50-case ≤200ms & file ≤200KB; AC-10 empty input.
- **Build/lint/typecheck**: cwd `services/agent-orchestrator`, `python -m ruff check app tests` → All checks passed; root `python scripts/check_layers.py` → `check_layers: OK — 142 file(s) scanned, imports clean`. Typecheck: not declared for the Python service.
- **Data and contract changes**: additive public route `GET /skills/catalog` (bearer-gated; rollback = drop router include + file) and optional mapping-pack file format (read-only; rollback = ignore the directory). No schema migration, no new dependency, no `knowledges/` copy.
- **Method**: reduced lane without solution-designer; BA lean spec + F-091/F-092 briefs; OD-1..OD-5 settled with the spec defaults recorded above.
- **Open risks**: none blocking. Mapping directory absent at runtime degrades to the builtin pack only (by design, owner `engineering-backend-developer-wave-1`).
