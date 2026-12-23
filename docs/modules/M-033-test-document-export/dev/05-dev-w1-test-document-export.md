# Wave 1 dev — M-033 export docs + video report embedding (rework 2)
## Work orders delivered
- WO-m033-export-docs → implemented (AC-1..AC-6); WO-m033-video-embed → implemented (AC-7..AC-11)
## Rework 2 — review findings fixed
- B1 md: `case.title`/`case.status` now pass through `_md_line` — hostile HTML (`<img …>`) and newline heading breaks no longer reach the `.md` deliverable.
- B2 pdf: lines wrap at 58 glyphs (x=50 + 58×9 pt = 572 < 595), 60 lines/page from y=780 (last baseline y=72), evidence label on its own line — all text sits inside the 595×842 MediaBox.
- B3 route: `_project_slug` keeps ASCII alnum/`-`/`_` only (non-latin-1 id `dự-án` → `d-n-test-document.<ext>` on all 4 formats), so Response headers stay latin-1 encodable and never raise 500.
- S1 `Generated at` now visible in DOCX paragraph, XLSX Summary row and PDF page-1 header (`/F2` Helvetica literal, body hex CIDs stay timestamp-free for AC-4); S2 `build_document(repository, project_id)`; S3 bundle dir uses the run's recorded `evidence_dir` when it resolves inside the root; S4 fallback uses `_leaf_escapes` + `lstat` size, no file read.
## Files changed
- Rework 2: `app/export/{document,markdown,pdf,ooxml}.py`, `app/api/exports_router.py`, `app/evidence/report.py`; attempt 2 (unchanged): `app/export/__init__.py`, `app/api/server.py`, `app/repository/repository.py`, `app/evidence/campaign_report.py`.
## Tests owed (test seat; cwd `services/agent-orchestrator`)
- `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py -q` → AC-1..AC-6 (`run_call_00_S5XgVaq6fitkCvOe1aNz1650`: 6 passed); `pytest tests/test/test_video_report_embedding.py tests/test/test_report_diagram.py tests/test/test_campaign_report.py tests/test/test_f118_video_evidence.py tests/test/test_f047_evidence_v2.py -q` → AC-7..AC-11 + F-047 (`run_call_01_U96GnSTPhL1ACisiJPzN3968`: 42 passed).
- Blocker probes (scratch script, cwd `services/agent-orchestrator`, build run exit 0): non-latin-1 project id 200 + ASCII filename on 4 formats; hostile `<img>`/newline title escaped and single heading line in md; PDF 2 pages, 91 CID lines, max 54 chars, all baselines inside MediaBox.
## Build, lint and typecheck
- `python -m ruff check app tests` (in `services/agent-orchestrator`): exit 0, "All checks passed!"; no separate build/typecheck declared for this Python service.
## Data and contract changes
- 0 DDL, additive only (new package/route + one read); rollback = revert the listed files. Determinism unchanged: fixed ZIP `date_time=(1980,1,1,0,0,0)`; `generated_at` normalized out of body text, ZIP comment, PDF Info and page-1 header literal.
## Method
- Design plan OD-1..OD-5: stdlib-only renderers over one Document; evidence only from `verify_bundle_dir` (`size>0`, single segment, sorted `(kind,file)`); `PENDING`/empty → `NOT_RUN`/"no run"; route guard order token → project 404 → format 422 `invalid_format`.
## Open risks
- R1 PDF embeds no font (extraction exact via `/ToUnicode`; page-1 header uses base-14 Helvetica; owner product owner). R2 AC-8 real-browser offline playback / Word-Excel-Acrobat open checks remain manual UAT (qa-engineer). `docs/JOURNAL.md` entry owed to orchestrator (outside write scope).
