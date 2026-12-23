# Wave 1 dev — M-033 export docs + video report embedding

## Work orders delivered
- WO-m033-export-docs → implemented (AC-1..AC-6); WO-m033-video-embed → implemented (AC-7..AC-11)

## Files changed
- NEW `app/export/{__init__,document,markdown,ooxml,pdf}.py` + NEW `app/api/exports_router.py`: one shared `Document`, 4 stdlib renderers, `GET /projects/{project_id}/exports/{format}` behind `_require_settings_token`; guard order token → project 404 `not_found` → format 422 `invalid_format` (`field`, `allowed`); `attachment; filename="<slug>-test-document.<ext>"; filename*=UTF-8''<pct>`.
- `app/api/server.py`: import + mount `exports_router`; `app/repository/repository.py`: read-only `latest_case_runs(project_id)` (`created_at DESC, rowid DESC`, one query).
- `app/evidence/report.py`: CSP gains `media-src 'self' file:`; `_valid_video` (verified entry, single segment, `size>0`) → `<h2 id="video">`, `<video controls preload="none"><source type=…>`, download link; corrupt-manifest static fallback via `_read_regular_leaf` never recovers video.
- `app/evidence/campaign_report.py`: per-case `#video` + video-file links via `verify_bundle_dir`; CSP meta emitted raw.

## Tests owed (test seat; cwd `services/agent-orchestrator`)
- `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py -q` → AC-1..AC-6 (`run_call_00_UAojRm2EkFboQlEKHgjN1772`: 6 passed); `pytest tests/test/test_video_report_embedding.py tests/test/test_report_diagram.py tests/test/test_campaign_report.py tests/test/test_f118_video_evidence.py tests/test/test_f047_evidence_v2.py -q` → AC-7..AC-11 + F-047 regression (`run_call_01_fRSLOqypv1rFFZuwFtm52559`: 42 passed).

## Build, lint and typecheck
- `python -m ruff check app tests` (in `services/agent-orchestrator`): exit 0, "All checks passed!"; no separate build/typecheck declared for this Python service.

## Data and contract changes
- 0 DDL, additive only (new package/route + one read); rollback = revert the listed files. Determinism: fixed ZIP `date_time=(1980,1,1,0,0,0)`; `generated_at` only in ZIP archive comment / PDF Info literal (outside CRC-covered XML and hex `Tj` text).

## Method
- Design plan OD-1..OD-5: stdlib-only renderers over one Document; evidence only from `verify_bundle_dir` (`size>0`, single segment, sorted `(kind,file)`); `PENDING`/empty → `NOT_RUN`/"no run"; 422 `invalid_format` after the project 404 guard.

## Open risks
- R1 PDF embeds no font (extraction exact via `/ToUnicode`; owner product owner). R2 attempt-1 code was reverted by a shared-worktree sweep; this attempt re-landed it on current HEAD and re-ran the current oracle (owner orchestrator). `docs/JOURNAL.md` entry owed to orchestrator (outside write scope).
