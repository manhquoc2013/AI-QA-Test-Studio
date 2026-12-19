---
stage: engineering-qa-engineer-wave-1
status: complete
verdict: Pass
confidence: high
module: M-026
module-name: Headless CI & Multi-format Ingestion
features: [F-089, F-090]
generated: 2026-12-19
---

# M-026 Headless CI & Multi-format Ingestion — QA wave 1 report

- **Stage:** `engineering-qa-engineer-wave-1` (wave P7.1)
- **Verdict:** **Pass** — the executable acceptance oracle for AC-1..AC-12 is authored, bound in `qa/acceptance-map.json`, and runs on this revision. All 12 AC oracles are **expected-red** because neither `app/cli` nor the six new parsers exist yet; every red is a real pre-implementation product gap, not a broken case.
- **Contract of record:** `design/00-design-plan.md` (D-1..D-7) + `ba/00-lean-spec.md` + the two feature briefs (F-089 AC-1..AC-6, F-090 AC-7..AC-12).
- **Production source modified by this seat:** none. Write boundary held to the two new test files, `qa/acceptance-map.json` and this report.

## 1. Oracle inventory

| File | Feature | AC coverage | Cases |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_headless_cli.py` | F-089 | AC-1..AC-6 | 6 |
| `services/agent-orchestrator/tests/test/test_ingestion_multiformat.py` | F-090 | AC-7..AC-12 | 6 |
| `docs/modules/M-026-headless-ci-ingestion/qa/acceptance-map.json` | F-089, F-090 | AC-1..AC-12 bound to file + test_name + status | 12 entries |

Test-to-AC binding (also in `acceptance-map.json`):

| AC | Test | What the oracle pins |
|---|---|---|
| AC-1 | `test_ac1_cli_invokes_run_campaign_once_with_expected_parallelism` | `[project.scripts] qa-studio` → `app.cli*` and importable; `python -m app.cli` calls `RunnerHealer.run_campaign(campaign_id, max_parallel=N)` exactly once with N = 4 (omitted), 1, 8, 16; stdout one JSON object with `counts`/`verdict`/`evidence`. |
| AC-2 | `test_ac2_verdict_and_counts_match_campaign_status_and_exit_codes` | Real `qa-runner-mcp` run via subprocess CLI: PASS campaign → exit 0 / verdict PASS; FAIL campaign → exit 1 / verdict FAIL; stdout `counts` and `verdict` equal `CampaignService.status(campaign_id)` (same source), verdict in the closed set. |
| AC-3 | `test_ac3_config_errors_exit_2_single_masked_json_and_no_side_effects` | 9 config errors (missing/unknown project & campaign, `--max-parallel` `abc`/`0`/`17`, `QA_RUNNER_MCP_BIN` unset / nonexistent) → exit 2, one JSON error object with non-empty `code`+`message` (accepts design D-2 nested `{"error": {...}}` and flat), campaign stays `designed`, 0 runs, no report file. |
| AC-4 | `test_ac4_campaign_report_files_match_stdout_and_report_error_is_evidence_only` | Mixed PASS+FAIL run: `<evidence_root>/<project>/<campaign>/campaign-report.html` + `campaign-summary.json` exist, absolute paths in `evidence.report_html`/`report_summary`, only those two files (no temp leftovers), summary counts/cases/failures coherent with stdout verdict/counts. Report write raising → `evidence.report_error` present, `report_html`/`report_summary` null, verdict PASS and exit 0 unchanged. |
| AC-5 | `test_ac5_incomplete_evidence_bundle_through_cli_downgraded_to_unknown` | Passing child run with `EvidenceStore.record_text` dropped (bundle lacks its log) through the CLI path → gate downgrades persisted `execution_runs.verdict` to `UNKNOWN`, stdout `counts.unknown >= 1`, `counts.pass == 0`, verdict != PASS, exit 1, stdout equals `CampaignService.status`. |
| AC-6 | `test_ac6_cli_masks_secrets_in_stdout_stderr_and_keeps_single_json_object` | Report error carrying JWT + API key + conn string + password → stdout JSON `report_error` has `secret_masker` placeholders, zero raw secret bytes in stdout/stderr. A real case printing secrets to stdout/stderr → CLI stdout still one JSON object, zero raw secrets in stdout/stderr and masked evidence log. |
| AC-7 | `test_ac7_parse_source_dispatches_every_supported_kind_and_refuses_unknown` | All six valid fixtures → exactly `{kind, content}` with `kind` == source type, readable content; chat/markdown unchanged; unknown (`exe`, `yaml`, `unknown-format`, `""`) → `UnsupportedSourceError.source_type`; no DB migration needed; `POST /ingestion/parse` (discovered from OpenAPI) accepts valid markdown (2xx) and refuses `exe` with 422 with no text fallback and no stored row. |
| AC-8 | `test_ac8_chunk_markdown_nested_breadcrumb_is_deterministic_and_fence_aware` | Nested headings → `""`, `# Tiêu đề`, `# Tiêu đề/## Mục 1`, `# Tiêu đề/## Mục 1/### Mục 1.1`, `# Tiêu đề/## Mục 2`; `# not a heading` inside a code fence stays in its section; preamble `""`; repeated calls identical (paths/content/token_estimates); parse→chunk same paths. |
| AC-9 | `test_ac9_parser_fails_closed_on_corrupt_empty_oversize_and_zip_bomb` | 19 malformed/empty fixtures across the six formats → typed `app.*Error` (never `UnsupportedSourceError`, never a partial dict); 10 MiB boundary: 10_485_760-byte CSV accepted, +1 byte CSV and +1 byte docx refused with size error before parse; 11 MiB uncompressed zip entry refused; `tempfile.tempdir` stays empty. |
| AC-10 | `test_ac10_batch_and_step_keys_and_chunker_are_byte_stable_and_existing_tests_kept` | `batch_key`/`step_key` match pinned sha256 frames twice; `chunk_markdown` output unchanged before/after parsing every new format; existing chunker test functions still present in `tests/test/test_ingestion.py` while the stale flat-path expectation and stale unsupported-format tuple are gone. |
| AC-11 | `test_ac11_parsers_handle_external_refs_locally_without_network_or_subprocess` | HTML img/link URLs + OpenAPI `servers.url` and external `$ref` parse locally to `{kind, content}` with `socket.socket`/`create_connection`/`getaddrinfo`/`gethostbyname`, `subprocess.Popen`/`run`, `os.system`, `urllib.request.urlopen` all armed to fail if touched; zero attempts recorded. |
| AC-12 | `test_ac12_secrets_in_every_format_are_masked_and_never_sent_out` | Each of the six formats carries a raw secret (JWT / API key / Bearer / conn string) → 0 raw secret substrings in output, expected `secret_masker` placeholder present, metamorphic check: parsing a pre-masked fixture yields identical content; chunking masked docx keeps no raw secret; offline guards record zero attempts. |

## 2. Receipts — exact commands and outcomes

### R1 — the two wave-1 oracle files (expected-red) → exit 1

Workdir `services/agent-orchestrator`, direct runner `pytest`:

```
pytest tests/test/test_headless_cli.py tests/test/test_ingestion_multiformat.py -q
FFFFFFFFFFFF                                                             [100%]
12 failed in 1.18s
```

receipt `run_call_00_7RLJ2IlcFLbYSt9ilyD35995`

Failure reasons (all pre-implementation gaps, no broken assertions):

| AC | Failure at HEAD | Classification |
|---|---|---|
| AC-1 | `AssertionError: pyproject.toml [project.scripts] must register the qa-studio console script` (`scripts == {}`) | expected-red (device not built) |
| AC-2 | `No module named app.cli` (subprocess exit 1) | expected-red |
| AC-3 | `ImportError: No module named app.cli` (in-process `runpy`) | expected-red |
| AC-4 | stdout empty because `python -m app.cli` is missing | expected-red |
| AC-5 | `ImportError: No module named app.cli` | expected-red |
| AC-6 | `ImportError: No module named app.cli` | expected-red |
| AC-7 | `UnsupportedSourceError: Unsupported source_type 'docx'` | expected-red |
| AC-8 | flat paths `['', '# Tiêu đề', '## Mục 1', ...]` vs breadcrumb `'# Tiêu đề/## Mục 1'` | expected-red |
| AC-9 | `UnsupportedSourceError` instead of a typed parse error | expected-red |
| AC-10 | `UnsupportedSourceError` for `'docx'` on the first new-format parse | expected-red |
| AC-11 | `UnsupportedSourceError` for `'docx'` | expected-red |
| AC-12 | `UnsupportedSourceError` for `'docx'` | expected-red |

### R2 — existing ingestion suite baseline (must stay green until dev touches it) → exit 0

```
python -m pytest tests/test/test_ingestion.py -q
91 passed in 2.04s
```

### R3 — lint on the two new oracle files → exit 0

```
python -m ruff check tests/test/test_headless_cli.py tests/test/test_ingestion_multiformat.py
All checks passed!
```

### R4 — `tests/test/test_ingestion.py` was NOT edited by this seat (per brief).

## 3. Expected-red split and handoff to developer / wave 2

**Expected-red now (12/12):** every AC is red because the product code is not written yet. None of the 12 failures is a test bug (collection succeeds, fixtures construct, assertions target pin-specific behaviour; ruff clean).

**Dev actions required for these oracles to turn green (outside this seat's write boundary):**

1. **F-089** — add `app/cli` (`python -m app.cli` + `qa-studio = "app.cli:main"` in `services/agent-orchestrator/pyproject.toml`), implementing design D-1..D-4:
   - `campaign run --project --campaign [--max-parallel N in 1..16] --json`, default `max_parallel = 4`, single `RunnerHealer.run_campaign(campaign_id, max_parallel=N)` call, then `CampaignService.status`, then `campaign_report.write` (design D-3).
   - stdout exactly one JSON object: success `{counts, verdict, evidence}`; error `{error: {code, message}}` (flat `{code, message}` also accepted by the oracle); exit `0` iff PASS else `1`, `2` for config errors. Config errors (including argparse missing required args) must still print the JSON object on stdout.
   - Mask every string channel (`evidence.report_error`, diagnostics) with `app.security.secret_masker.mask` / `mask_value`; diagnostics only on stderr.
   - `evidence` keys `report_html`, `report_summary` (absolute paths) and `report_error` only when the report write fails; on report failure both paths are `null`, verdict and exit code unchanged.
2. **F-090** — extend `app/ingestion/parsers` per design D-5/D-6:
   - `parse_source(source_type, content)` accepting `str | bytes`; closed set adds `docx/pdf/xlsx/csv/html/openapi`; return exactly `{kind, content}` with `kind == source_type` (chat keeps `"text"`, markdown unchanged byte-for-byte).
   - typed errors under `app.ingestion.*` (`MalformedSourceError`/`SourceTooLargeError`): corrupt/empty/truncated/missing-part containers, over-cap (> 10_485_760 bytes) before parse, zip entry uncompressed size > cap; no temp files; no network/subprocess; SSE/XML external entities and external `$ref` never fetched.
   - mask every parsed `content` through `app.security.secret_masker.mask` (idempotent).
   - `POST /ingestion/parse` in `app/api/server.py` (or a router included there): valid `{"source_type":"markdown","content":...}` → 2xx; unsupported source_type → 422.
   - `chunk_markdown` section_path: `"/"`-joined breadcrumb including heading markers (`# A/## B/### C`), preamble `""`, fence-aware (design D-7).
3. **Existing `tests/test/test_ingestion.py` edit dev must make** (this wave is barred from editing it; design WO assigns it to dev):
   - `test_chunk_markdown_splits_on_headings_with_section_paths` (lines ~96-98): replace flat expectations `["", "# Tiêu đề", "## Mục 1", "### Mục 1.1", "## Mục 2"]` with the AC-8 breadcrumb values `["", "# Tiêu đề", "# Tiêu đề/## Mục 1", "# Tiêu đề/## Mục 1/### Mục 1.1", "# Tiêu đề/## Mục 2"]`.
   - `test_parse_source_refuses_unsupported_formats` (lines ~245-253): shrink the refused tuple to types still closed (`code`, `image`, `yaml`, …) and assert the six M-026 formats now parse; `test_ac24_persisted_source_type_enforces_closed_set` stays as-is (no schema migration in M-026 per OD-2).

## 4. Assumptions recorded

- `assumption:` AC-1 "clamp 1..16" vs AC-3 "non-integer in 1..16 → exit 2" is resolved by design D-1: the CLI validates `--max-parallel` as an int in `1..16` (out of range/non-int → exit 2) and passes a value already inside `1..16` to `RunnerHealer.run_campaign`, whose own clamp remains in `runner_healer.py:148`. Oracle tests omitted→4, 1, 8, 16 as accepted and `abc`/`0`/`17` as exit 2. Solution designer / product owner can overturn.
- `assumption:` AC-4 "summary khớp counts/verdict của stdout" is checked semantically against the frozen `campaign_report.write` payload (which has no `verdict` field): summary `counts.passed/failed/unknown` equal stdout `pass/fail/unknown`, summary `total` equals the stdout case total, `failures` agrees with the stdout verdict, and per-case statuses match. `campaign_report.py` is frozen and out of scope.
- `assumption:` AC-9 cap boundary is inclusive at 10_485_760 bytes (over-cap only refused), matching the 10 MiB default from BA OD-1 and design D-5.
- `assumption:` error JSON shape follows design D-2 (`{"error":{"code","message"}}`); the AC-3 oracle accepts the flat shape too so the criterion's "JSON lỗi có code/message" holds under either serialization.
- `assumption:` HTTP 422 test discovers `POST /ingestion/parse` from the app's own OpenAPI schema by path tokens (`document`/`ingest`/`source`), matching design D-6 without hard-coding a route name.
- `note:` secret fixtures are assembled from string fragments and placeholder assertions read `app.security.secret_masker` constants, so no literal credential or redaction tag lives in the test source.
- `note:` the runner binary is resolved from `CARGO_TARGET_DIR` / repo `target/debug/qa-runner-mcp(.exe)` (present on this machine) with a `cargo build -p qa-runner-mcp` fallback, so the CLI tests drive the real runner.
- `deferred:` wave-2 full-suite run (`tests/test/test_ingestion.py` update + developer implementation) belongs to the developer's wave and the next QA validation seat.
