---
stage: engineering-qa-engineer-wave-2
status: complete
verdict: Pass
confidence: high
module: M-026
module-name: Headless CI & Multi-format Ingestion
features: [F-089, F-090]
revision: f5207d79baf435d405645320da1173ae21438376
report-version: 2
generated: 2026-12-19
---

# M-026 Headless CI & Multi-format Ingestion — QA wave 2 report (validation, re-signed)

- **Stage:** `engineering-qa-engineer-wave-2` (wave P7.1, requeued 2026-12-19T03:55:59Z)
- **Verdict:** **Pass (re-signed, report v2)** — every assigned acceptance oracle is green on the current validation revision `f5207d79baf435d405645320da1173ae21438376`; all AC-1..AC-12 are covered and non-vacuous, all commands are clean, and independent CLI/parser probes agree with the oracles.
- **Triage record (verbatim):** `docs/intel/_intake/TRI-1797650025975-2d1d.json` — change_type implementation, target_module M-026.
- **Validation revision (this signature):** `f5207d79baf435d405645320da1173ae21438376` (HEAD at dispatch; commits `873cd7dfa` + `f5207d79b` are SDLC bookkeeping only). `git diff --stat 4d511f204 f5207d79b -- services/agent-orchestrator/app services/agent-orchestrator/tests services/agent-orchestrator/pyproject.toml` was **empty** — product source and tests are byte-identical to `4d511f204`; `git status --porcelain -- services/agent-orchestrator` was empty while the fresh receipts below were taken.
- **Previous signature (kept for traceability):** report v1 validated `4d511f20466225639606e629b664b1f611a5b6db`; those receipts are retained in §4.
- **Inputs read:** `ba/00-lean-spec.md`, `design/00-design-plan.md`, `_features/F-089-headless-campaign-cli/feature-brief.md`, `_features/F-090-multiformat-ingestion/feature-brief.md`, `qa/acceptance-map.json`, `qa/07-qa-report-w1.md`, `dev/05-dev-w1-headless-ci-ingestion.md`, `reviewer/08-review-report.md`, `_state.md`, the two oracle test files, `app/cli/**`, `app/api/ingestion_router.py`, `app/ingestion/**`.
- **Production source modified by this seat:** none. Files written: `qa/acceptance-map.json` (statuses/receipts) and this report only.
- **Project shape note:** the brief's auto-detected stack was Rust (Cargo.toml at repo root), but the M-026 deliverable is the Python slice under `services/agent-orchestrator`; per the runtime test-scope note the exact-file Python commands from the brief were run. `typecheck: NONE` for this Python slice.

## 1. Fresh command receipts on `f5207d79b`

### 1.1 Exact-file acceptance command — `cwd services/agent-orchestrator`

```
python -m pytest tests/test/test_headless_cli.py tests/test/test_ingestion_multiformat.py tests/test/test_ingestion.py -q
```
```
........................................................................ [ 69%]
...............................                                          [100%]
103 passed in 14.02s
```
`Command exited with code 0.`

Verifier-tool receipt (`test_runner`, command `pytest`, same files + `-q`, workdir `services/agent-orchestrator`): **`run_call_00_brP0P0kGi7p89ZPDaqgC7863` → 103 passed, 103 total, exit 0** (`103 passed in 15.99s`). No `s`/`f`/`x` markers in any progress output, so all 103 cases executed (6 CLI + 6 multiformat + 91 existing ingestion tests).

### 1.2 Per-AC oracle node ids (all 12 ACs in one run) — `cwd services/agent-orchestrator`

```
pytest \
  tests/test/test_headless_cli.py::test_ac1_cli_invokes_run_campaign_once_with_expected_parallelism \
  tests/test/test_headless_cli.py::test_ac2_verdict_and_counts_match_campaign_status_and_exit_codes \
  tests/test/test_headless_cli.py::test_ac3_config_errors_exit_2_single_masked_json_and_no_side_effects \
  tests/test/test_headless_cli.py::test_ac4_campaign_report_files_match_stdout_and_report_error_is_evidence_only \
  tests/test/test_headless_cli.py::test_ac5_incomplete_evidence_bundle_through_cli_downgraded_to_unknown \
  tests/test/test_headless_cli.py::test_ac6_cli_masks_secrets_in_stdout_stderr_and_keeps_single_json_object \
  tests/test/test_ingestion_multiformat.py::test_ac7_parse_source_dispatches_every_supported_kind_and_refuses_unknown \
  tests/test/test_ingestion_multiformat.py::test_ac8_chunk_markdown_nested_breadcrumb_is_deterministic_and_fence_aware \
  tests/test/test_ingestion_multiformat.py::test_ac9_parser_fails_closed_on_corrupt_empty_oversize_and_zip_bomb \
  tests/test/test_ingestion_multiformat.py::test_ac10_batch_and_step_keys_and_chunker_are_byte_stable_and_existing_tests_kept \
  tests/test/test_ingestion_multiformat.py::test_ac11_parsers_handle_external_refs_locally_without_network_or_subprocess \
  tests/test/test_ingestion_multiformat.py::test_ac12_secrets_in_every_format_are_masked_and_never_sent_out -q
```
Fresh verifier-tool receipt: **`run_call_00_jir61An1CUCYAQR8Ercb0728` → 12 passed, 12 total, exit 0** (`12 passed in 13.79s`).

### 1.3 Ruff — `cwd services/agent-orchestrator`

```
python -m ruff check app tests
```
```
All checks passed!
```
`Command exited with code 0.` (fresh run via the `lint` tool on `f5207d79b`).

### 1.4 Layer invariants — `cwd services/agent-orchestrator`

```
python ../../scripts/check_layers.py
```
```
check_layers: OK — 141 file(s) scanned, imports clean
```
`Command exited with code 0.` (the Windows console rendered the em dash as `?` in raw output; the same script from repo root reports identical output).

## 2. Per-AC results on `f5207d79b`

All 12 entries in `qa/acceptance-map.json` are `status: "pass"`, each bound to its oracle and to fresh receipt `run_call_00_jir61An1CUCYAQR8Ercb0728` (full-file receipt `run_call_00_brP0P0kGi7p89ZPDaqgC7863`). Every AC is covered by exactly one bound oracle; none is uncovered.

| AC | Feature | Oracle test | Result | Evidence / vacuity check |
|---|---|---|---|---|
| AC-1 | F-089 | `test_headless_cli.py::test_ac1_cli_invokes_run_campaign_once_with_expected_parallelism` | **pass** | Asserts `[project.scripts] qa-studio` resolves to an importable `app.cli*` target; `python -m app.cli` invokes `run_campaign(campaign_id, max_parallel=N)` once for omitted→4, 1, 8, 16; stdout one JSON object with `counts`/`verdict`/`evidence`. |
| AC-2 | F-089 | `test_headless_cli.py::test_ac2_verdict_and_counts_match_campaign_status_and_exit_codes` | **pass** | Real `qa-runner-mcp` subprocess runs: PASS→exit 0, FAIL→exit 1; stdout `counts`/`verdict` equal `CampaignService.status(campaign_id)`. |
| AC-3 | F-089 | `test_headless_cli.py::test_ac3_config_errors_exit_2_single_masked_json_and_no_side_effects` | **pass** | 9 config errors → exit 2, one JSON error object with non-empty `code`/`message`, campaign stays `designed`, 0 runs, no report file. |
| AC-4 | F-089 | `test_headless_cli.py::test_ac4_campaign_report_files_match_stdout_and_report_error_is_evidence_only` | **pass** | Mixed PASS+FAIL run writes `campaign-report.html` + `campaign-summary.json`, absolute paths in `evidence`, no temp leftovers; report-write failure surfaces `report_error` only and leaves verdict/exit unchanged. |
| AC-5 | F-089 | `test_headless_cli.py::test_ac5_incomplete_evidence_bundle_through_cli_downgraded_to_unknown` | **pass** | Dropped evidence log → persisted verdict downgraded `UNKNOWN`, stdout counts/verdict equal `CampaignService.status`, exit 1. |
| AC-6 | F-089 | `test_headless_cli.py::test_ac6_cli_masks_secrets_in_stdout_stderr_and_keeps_single_json_object` | **pass** | Secret-bearing report error and case output: zero raw JWT/API-key/conn-string/password bytes in stdout/stderr; `secret_masker` placeholders present; stdout still one JSON object. |
| AC-7 | F-090 | `test_ingestion_multiformat.py::test_ac7_parse_source_dispatches_every_supported_kind_and_refuses_unknown` | **pass** | All six formats parse to `{kind, content}` with `kind == source_type`; chat/markdown unchanged; unknown refused via `UnsupportedSourceError`; `POST /ingestion/parse` 2xx for markdown and 422 for `exe` with no text fallback and no stored row. |
| AC-8 | F-090 | `test_ingestion_multiformat.py::test_ac8_chunk_markdown_nested_breadcrumb_is_deterministic_and_fence_aware` | **pass** | Exact breadcrumb list, code-fence heading stays in section, preamble `""`, repeated calls byte-identical, parse→chunk same paths. |
| AC-9 | F-090 | `test_ingestion_multiformat.py::test_ac9_parser_fails_closed_on_corrupt_empty_oversize_and_zip_bomb` | **pass** | 19 malformed/empty fixtures raise typed `app.*Error`; 10_485_760-byte CSV accepted, +1 byte CSV/docx refused with size error; 11 MiB zip entry refused; no temp files. |
| AC-10 | F-090 | `test_ingestion_multiformat.py::test_ac10_batch_and_step_keys_and_chunker_are_byte_stable_and_existing_tests_kept` | **pass** | `batch_key`/`step_key` match pinned sha256; chunker output identical before/after parsing every new format; existing tests present in `tests/test/test_ingestion.py` with stale flat-path/unsupported-tuple expectations removed (diff reviewed at `4d511f204`, unchanged since). |
| AC-11 | F-090 | `test_ingestion_multiformat.py::test_ac11_parsers_handle_external_refs_locally_without_network_or_subprocess` | **pass** | URL-bearing fixtures for all six formats parse locally; socket/subprocess/`os.system`/`urlopen` guards raise on any attempt and `attempts == []`. |
| AC-12 | F-090 | `test_ingestion_multiformat.py::test_ac12_secrets_in_every_format_are_masked_and_never_sent_out` | **pass** | Each format masks raw secrets to `secret_masker` placeholders, no raw secret in output, pre-mask/post-parse metamorphic equality, masked chunking keeps zero raw secrets, offline guards empty. |

**No uncovered AC; no vacuous AC found.** Two observations recorded as `note:` (not failures):

- `note:` AC-11's content assertion is `content.strip()` non-empty per format; the decisive oracle for "without network or subprocess" is the armed socket/subprocess guard raising on any attempt. It does not assert that a remote `$ref`'s body is omitted (it is never fetched), but the combined guard + local parse is non-vacuous.
- `note:` AC-9's in-test size-error check uses a marker heuristic on the exception text; the direct probe in §3.3 pins the exact `SourceTooLargeError(10485761, 10485760)` boundary independently.

## 3. Independent CLI and parser probes re-run on `f5207d79b` (`cwd services/agent-orchestrator`)

### 3.1 Real CLI error paths

```
python -m app.cli campaign run --json
{"error": {"code": "usage_error", "message": "the following arguments are required: --project, --campaign"}}
Command exited with code 2.
```
```
python -m app.cli campaign run --project p --campaign c --max-parallel 17 --json
{"error": {"code": "invalid_max_parallel", "message": "--max-parallel must be within 1..16, got 17"}}
Command exited with code 2.
```
```
python -m app.cli bogus
{"error": {"code": "usage_error", "message": "argument command: invalid choice: 'bogus' (choose from 'campaign')"}}
Command exited with code 2.
```
All three print exactly one JSON error object (`{error:{code,message}}`) on stdout and exit 2, matching design D-2 / AC-3.

### 3.2 Real CLI success path (subprocess `python -m app.cli campaign run --project proj-probe --campaign <id> --json`, real `target/debug/qa-runner-mcp.exe`, scratch SQLite, scratch evidence root)

```
returncode: 0
stderr: ''
stdout: {"counts": {"pass": 1, "fail": 0, "blocked": 0, "indeterminate": 0, "unknown": 0, "stale": 0, "missing": 0}, "verdict": "PASS", "evidence": {"report_html": "...\\proj-probe\\CMP-fb302bb15a8f4617b5b433dda576a17d\\campaign-report.html", "report_summary": "...\\proj-probe\\CMP-fb302bb15a8f4617b5b433dda576a17d\\campaign-summary.json"}}
body keys: ['counts', 'evidence', 'verdict']
files: ['campaign-report.html', 'campaign-summary.json']
summary verdict/counts: None {'passed': 1, 'failed': 0, 'unknown': 0, 'skipped': 0, 'total': 1}
```
Single JSON object, exit 0 iff PASS, both report artefacts written; `campaign-summary.json` carries counts but no top-level `verdict` (frozen `campaign_report.write` payload, matching the wave-1 AC-4 assumption of semantic count/verdict agreement). The `qa-studio` console script itself is not installed into this sandbox's Python environment; the binding is verified by the AC-1 test resolving `[project.scripts]` to an importable module target and by the `python -m app.cli` runs above.

### 3.3 Parser and HTTP probes

```
== valid formats ==
docx -> docx | 'Quy trinh hoan tien\nBuoc 1'
pdf -> pdf | 'Refund Policy\nRefund within 7 days'
csv -> csv | 'Mã đơn | Tên hàng\nSP-1 | Bánh trung thu'
html -> html | '# Hoàn tiền\n7 ngày'
openapi -> openapi | '{\n  "openapi": "3.0.0", "paths": {\n    "/orders": {\n      "get": {}\n    }\n  }\n'
== unknown ==
'yaml' -> UnsupportedSourceError source_type= 'yaml'
'exe' -> UnsupportedSourceError source_type= 'exe'
'' -> UnsupportedSourceError source_type= ''
== malformed ==
docx -> app.ingestion.parsers.MalformedSourceError | Malformed docx source: not a valid zip container: File is not a zip file
pdf -> app.ingestion.parsers.MalformedSourceError | Malformed pdf source: missing %PDF- header
csv -> app.ingestion.parsers.MalformedSourceError | Malformed csv source: no extractable text
html -> app.ingestion.parsers.MalformedSourceError | Malformed html source: no extractable text
openapi -> app.ingestion.parsers.MalformedSourceError | Malformed openapi source: flow collections are not supported
== size cap boundary ==
len at_cap: 10485760
at_cap accepted: csv 10485760
over cap -> SourceTooLargeError 10485761 10485760
== http 422 ==
ok: 200 {'kind': 'markdown', 'content': '# hi'}
bad: 422 {'detail': {'code': 'unsupported_source_type', 'source_type': 'exe'}}
unauth: 401
```
`xlsx` was exercised by the AC-7/AC-9/AC-10/AC-11/AC-12 oracle run (the probe omitted it); every other format was probed live, including the inclusive cap boundary (10_485_760 accepted, 10_485_761 refused) and the HTTP 422 refusal.

## 4. Earlier evidence on `4d511f204` (report v1, superseded as signature)

Kept for traceability; source bytes are identical to `f5207d79b`.

- `python -m pytest tests/test/test_headless_cli.py tests/test/test_ingestion_multiformat.py tests/test/test_ingestion.py -q` → `103 passed in 15.92s`, exit 0; `test_runner` receipt `run_call_00_KoJoG7y23fQnJ1wvA0QQ0858` → 103 passed, 103 total, exit 0 (`103 passed in 17.86s`).
- Per-AC node-id run receipt `run_call_00_ydd6E0ggzaOXqphmUzes9177` → 12 passed, 12 total, exit 0 (`12 passed in 15.84s`).
- `python -m ruff check app tests` → `All checks passed!`, exit 0; `python scripts/check_layers.py` (repo root) → `check_layers: OK — 141 file(s) scanned, imports clean`, exit 0.
- Independent CLI/parser probes on `4d511f204` matched §3 (temp paths and CAMPAIGN id differed only by temp dir).

## 5. Red classification

No red in the assigned battery on `f5207d79b`: 103/103 exact-file tests passed, 12/12 AC node ids passed, ruff clean, `check_layers.py` exit 0. No flake, oracle, environment or product failure to classify. No product or test file was edited by this seat during validation; the requeue was purely a re-signing requirement after the bookkeeping commits moved HEAD.

## 6. Assumptions

- `assumption:` the current validation revision is `f5207d79baf435d405645320da1173ae21438376` as named by the brief; the two commits since `4d511f204` touch only SDLC records (`docs/intel/**`, `_state.md`, `qa/**`, `reviewer/**`), and product source/tests are byte-identical. The orchestrator/project manager can overturn if a different revision is intended.
- `assumption:` `typecheck: NONE` for the Python slice; Rust workspace gates are not part of M-026's assigned commands and no Rust source changed.
