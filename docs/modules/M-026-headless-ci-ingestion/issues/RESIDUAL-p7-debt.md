# M-026 — reviewer Medium/Low residuals closed after release

Closure record for R1–R4 of `reviewer/08-review-report.md`. Recorded 2026-12-21;
source change under intake `docs/intel/_intake/TRI-1797851067935-25d6.json`.

| ID | Finding | Closure | Evidence |
|---|---|---|---|
| R1 (Medium) | PDF stream regex quadratic on `stream` without `endstream` | `app/ingestion/parsers/__init__.py` `_pdf_streams()` single forward scan replaces `_PDF_STREAM_RE` | `tests/test/test_ingestion_residuals.py` |
| R2 (Medium) | zip could expand entries × 10 MiB | `_zip_data` now enforces a total uncompressed ceiling of `MAX_SOURCE_BYTES` across all entries | `tests/test/test_ingestion_residuals.py` |
| R3 (Medium) | `ensure_ascii=False` stdout write raised `UnicodeEncodeError` on non-UTF-8 Windows pipe | `app/cli/campaign_run.py` `_emit` falls back to an ASCII-escaped JSON line on `UnicodeEncodeError` | `tests/test/test_ingestion_residuals.py` |
| R4 (Low) | `csv.field_size_limit` mutated process-global state and never restored | `_parse_csv` saves and restores the previous limit in `finally` | `tests/test/test_ingestion_residuals.py` |

Not debt (accepted by design): R5 OpenAPI YAML subset fail-closed risk R-1 (design),
D-2 `_diag` helper (stderr never written — stronger), D-4 schema-before-project check.
