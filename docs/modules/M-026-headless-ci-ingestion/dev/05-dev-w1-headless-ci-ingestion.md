# M-026 Wave 1 — Headless CI ingestion (backend developer)
## Work orders delivered
- WO-F089-CLI → implemented (AC-1..AC-6, D-1..D-4); WO-F090-INGEST → implemented (AC-7..AC-12, D-5..D-7).
## Files changed
- NEW `app/cli/{__init__,__main__,campaign_run}.py`: argparse error→CliError; read-only project/campaign checks; `run_campaign` once with N; `status` + authoritative `campaign_report.write`; one `mask_value` JSON stdout; exit 0 PASS / 1 other / 2 error.
- `pyproject.toml`: `[project.scripts] qa-studio = "app.cli:main"`.
- `app/ingestion/parsers/__init__.py`: closed set(8)→10_485_760 B cap→6 stdlib parsers, typed `SourceParseError`, one `mask` each, `csv.field_size_limit(MAX_SOURCE_BYTES)`.
- `app/ingestion/chunker.py`: heading-stack breadcrumb. NEW `app/api/ingestion_router.py` (`POST /ingestion/parse`, 422 codes). `app/api/server.py`: +1 import, +1 `include_router`.
- `tests/test/test_ingestion.py`: breadcrumb expectations + unsupported tuple (`code`, `image`, `yaml`, `exe`, `""`).
## Tests owed
- `pytest tests/test/test_headless_cli.py -q` (cwd `services/agent-orchestrator`) — AC-1..AC-6; receipt `run_call_01_NlkYzQNMLfw2ZnZGGLWO2620`: 6 passed, exit 0.
- `pytest tests/test/test_ingestion_multiformat.py tests/test/test_ingestion.py -q` (same cwd) — AC-7..AC-12; receipt `run_call_00_JOZ95MX8TgvCsAykP74H4851`: 97 passed, exit 0 (first run 96/97 red on csv field limit, fixed then green).
## Build, lint and typecheck you ran
- `python -m ruff check app tests` (services/agent-orchestrator): All checks passed, exit 0. `python scripts/check_layers.py` (root): OK — 141 files, imports clean, exit 0. typecheck: NONE declared for this Python slice.
## Data and contract changes
- No persisted data/schema change; route stateless. Additive contracts: `qa-studio` script, `POST /ingestion/parse`. Rollback: revert files; nothing to undo.
## Method
- Design plan D-1..D-7: argparse + single `mask_value` emit; `RunnerHealer` + `CampaignService.status` + second `campaign_report.write`; stdlib parsers + NOVEL YAML subset; heading stack. Thresholds 10_485_760 B, N 1..16 default 4, 300-char `report_error`.
## Open risks
- QA-owned `test_headless_cli.py` / `test_ingestion_multiformat.py` untouched and passing — owner `qa-engineer` for combined acceptance. YAML subset fails closed beyond design constructs — owner `solution-designer`.
