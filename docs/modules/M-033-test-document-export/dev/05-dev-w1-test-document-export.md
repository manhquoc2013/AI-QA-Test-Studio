# Wave 1 dev — M-033 export docs + video report embedding (rework 2, re-verified)
## Work orders delivered
- WO-m033-export-docs → implemented (AC-1..AC-6); WO-m033-video-embed → implemented (AC-7..AC-11)
## Rework 2 — review/QA findings fixed (verified on current bytes)
- B1 md: `case.title`/`case.status` pass through `_md_line` (`services/agent-orchestrator/app/export/markdown.py:78,86,126`) — hostile HTML (`<img …>`) and newline heading breaks stay out of the `.md` deliverable.
- B2 pdf: lines wrap at 58 glyphs (x=50 + 58×9 pt = 572 < 595), 60 lines/page from y=780 (last baseline y=72) — all text inside the 595×842 MediaBox (`services/agent-orchestrator/app/export/pdf.py:22-23,30-38,182-187`).
- B3 route: `_project_slug` keeps ASCII alnum/`-`/`_` only (`services/agent-orchestrator/app/api/exports_router.py:31`) — non-latin-1 project id `dự-án` exports 200 with ASCII filename on all 4 formats.
- S1 visible `Generated at` in DOCX paragraph (`services/agent-orchestrator/app/export/ooxml.py:91`), XLSX Summary row (`services/agent-orchestrator/app/export/ooxml.py:220`), PDF page-1 header (`services/agent-orchestrator/app/export/pdf.py:219`); S2 `build_document(repository, project_id)` (`services/agent-orchestrator/app/export/document.py:330`); S3 recorded run `evidence_dir` used when inside root (`services/agent-orchestrator/app/export/document.py:223-227`); S4 fallback leaf sized via `_leaf_escapes` + `lstat` (`services/agent-orchestrator/app/evidence/report.py:93-100`, no full-file read).
## Files changed
- Rework 2: `services/agent-orchestrator/app/export/{document,markdown,pdf,ooxml}.py`, `services/agent-orchestrator/app/api/exports_router.py`, `services/agent-orchestrator/app/evidence/report.py`; earlier (unchanged): `services/agent-orchestrator/app/export/__init__.py`, `services/agent-orchestrator/app/api/server.py`, `services/agent-orchestrator/app/repository/repository.py`, `services/agent-orchestrator/app/evidence/campaign_report.py`.
## Tests owed (test seat; cwd `services/agent-orchestrator`)
- `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py -q` → AC-1..AC-6 — receipt `run_call_00_wNKkDkDaAQeoWmDa7W839028`: 6 passed (exit 0).
- `pytest tests/test/test_video_report_embedding.py tests/test/test_report_diagram.py tests/test/test_campaign_report.py tests/test/test_f118_video_evidence.py tests/test/test_f047_evidence_v2.py -q` → AC-7..AC-11 + F-047 regression — receipt `run_call_01_VdEPFPqbfPE3VEzC1jDD4597`: 42 passed (exit 0).
- QA grouping re-run: `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py tests/test/test_video_report_embedding.py -q` → 11 passed (`run_call_01_AhGUVfCqO8eQl3I7at269256`); `pytest tests/test/test_f047_evidence_v2.py tests/test/test_campaign_report.py tests/test/test_report_diagram.py tests/test/test_f118_video_evidence.py -q` → 37 passed (`run_call_02_Cy0t3v9fyVWcTT5Npa5G5187`).
- Builder probe (scratch `probe_m033_review.py`, cwd `services/agent-orchestrator`, python exit 0): B3 `dự-án` 200 + ASCII filename on 4 formats; B1 escaped, single heading line; B2 2 pages / 91 CID lines / max 54 chars, baselines inside MediaBox.
## Build, lint and typecheck
- `python -m ruff check app tests` (in `services/agent-orchestrator`): exit 0, "All checks passed!"; no separate build/typecheck declared for this Python service (typecheck: NONE).
## Data and contract changes
- 0 DDL, additive only (new package/route + one read); rollback = revert the listed files. Determinism unchanged: fixed ZIP `date_time=(1980,1,1,0,0,0)`; `generated_at` lives in ZIP comment / PDF Info / visible header only (body CIDs timestamp-free, AC-4).
## Method
- Design plan OD-1..OD-5: stdlib-only renderers over one Document; evidence only from `verify_bundle_dir` (`size>0`, single segment, sorted `(kind,file)`); `PENDING`/empty → `NOT_RUN`/"no run"; route guard order token → project 404 → format 422 `invalid_format`.
## Open risks
- R1 PDF embeds no font (extraction exact via `/ToUnicode`; page-1 header uses base-14 Helvetica; owner product owner). R2 AC-8 real-browser offline playback / Word-Excel-Acrobat open checks remain manual UAT (qa-engineer). NFR-1 1,000-case timing test `tests/test/test_m033_export_docs.py` not authored (QA deferred; owner qa-engineer). Journal entry owed to orchestrator (outside write scope): "2026-12-23 feat(M-033/F-110,F-111) ISO 29119 export (md/docx/xlsx/pdf, stdlib OOXML+PDF 1.4) + offline video embed under CSP `media-src 'self' file:`; 48 oracle tests green."
