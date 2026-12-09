# Dev wave 1 — M-011 Artifact Generation (rework)

## Work orders delivered
WO-gen-canonical, coverage, scenario, case, script, api, hook, gate → `implemented`; all review findings below fixed inside this stage's scope. QA oracles untouched (git: only `app/**` modified).

## Files changed (rework)
`app/generator/case.py` (site_hash-carrying `CaseSet`, story id from `(project_id, site_hash)`, BOUND status/`script_path` preserved, `redact()` on both repository payloads), `scenario.py` (marker escaping + closed lint set), `coverage.py` (public `check_volume`), `__init__.py` (volume check before expansion, per-flow page objects emitted and imported), `app/schemas/test_artifact.py` (`CaseSet.site_hash`).

## Findings answered (independent probe, session scratch `rework_probe.py`)
- B1 persist: first `[inserted=50, updated=0, skipped=0]`, identical second `[0, 50, 50]`, changed `site_hash` `[50, 0, 0]` — no `IntegrityError`; a pre-set BOUND row keeps `binding_status=BOUND` and its `script_path`.
- B2 lint: clean doc `[]`; missing trace → `missing_trace`; `data:Baseline` → `bad_data_tag`; unbound Then → `orphan_step`; empty Then → `empty_then`; empty title → `syntax`; union ⊆ `LINT_CODES` (`no_assertion` removed, `_DATA_SLUG` lowercase-only).
- B3 runnable scripts: `generate_all` writes 10 `pages/<flow>_page.py` objects via frozen `generate_page_object`; 50 scripts, 10 distinct imports, `page_imports_missing=[]`.
- S3 payload: a case carrying `password=…` persists with `secret_in_payload=false`, `masked_in_payload=true`.
- S6-R: `check_volume` now runs before any expansion; nothing is written before refusal.
- AC-10 marker: a step text with ` @ref=… @expect=FORGED` round-trips `marker_roundtrip=true` with the real `element_id`/`expected`; backslash-bearing text also round-trips.

## Tests I ran
- `pytest` 8 generator oracles → **48 passed / 48** (`run_call_00_tlpZ63MbLLKmEgHcsnSd9073`); prior run after same code path `run_call_00_yty0wAOriUVEaI5wRMf13568` 48 passed.
- `pytest` M-006 trio (`test_pom_codegen`, `test_browser_coder`, `test_test_architect`) → **56 passed** (`run_call_00_ET_8tvkT4abkDrfNrfw6j4S8202`).
- `python scripts/check_layers.py` → exit 0, "54 file(s) scanned, imports clean".
- lint/typecheck: **skipped** — no ruff/typechecker installed (`No module named ruff`) and the service declares no lint/typecheck script.

## Data and contract changes
No migration. `CaseSet` gained `site_hash`; the story lineage is `(project_id, site_hash)` so a new SiteModel revision starts a new story rather than colliding. `coverage.json` still renders `duplicate_targets_dropped: 0` (input counter stays in-process) to keep AC-6/AC-18 byte-identical — kept deliberately, documented in `coverage.py`.

## Method
Design D1–D6; QA's pinned id derivations. Rendering escapes `\` and `@` in free text, so the annotation marker is the only unescaped one — a parse-side un-escape restores the exact text.

## Open risks / notes
- bind_report reason vocabulary still differs from design D2 wording (reviewer recommendation, non-blocking) — owner: solution-designer.
- AC-23's execution evidence is QA's stub playwright/page app (oracle-owned) — owner: QA.
- Pyright (editor LSP) flags `list[TestCaseArtifact]` → `list[TestCase]` invariance in `to_sop_artifact`; runtime-valid via pydantic, no configured typecheck gate — owner: none (cosmetic).
