---
module: M-033
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
features: "F-110 ISO 29119 Test Document Export; F-111 Video Evidence Report Embedding"
source: "ba/00-lean-spec.md (rework 2); qa/acceptance-map.json; qa/07-qa-report-w1.md; design/00-design-plan.md; dev/05-dev-w1-test-document-export.md; reviewer/08-review-report.md"
revision: "post-write re-run on HEAD f575ed8201c7026315dce8e56b599800cca5d0ed (assigned validation revision d9c197410a1e75736aa2214cdc78fd3fce172fc6); M-033 delivered code (80490f93f + predecessors) and oracle tests (92c17c396) byte-identical through HEAD (git diff 80490f93f..HEAD on the M-033 code/oracle paths is empty)"
---

# QA Wave 2 — verification of the delivered M-033 build (F-110, F-111)

## Verdict: Pass
All 11 oracles (AC-1..AC-11) GREEN on the delivered build; frozen evidence/report regression GREEN; ruff clean; wave-2 spot checks executed on the delivered code. No production, oracle test or acceptance-map file modified. Manual checks from wave 1 §6 stay deferred to UAT.

## Executed commands and receipts (cwd `services/agent-orchestrator`, post-write re-run on HEAD `f575ed820`)
| # | Command | Result | Receipt |
|---|---|---|---|
| 1 | `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py tests/test/test_video_report_embedding.py -q` | **11 passed / 11 total, exit 0** (3.75 s) | `run_call_00_xXouUc3dgrgJ8qvYveR41856` (re-run on identical content; first receipt `run_call_00_vNdp3XPajYVJYbEIitFV6116`, 11 passed in 6.06 s) |
| 2 | `pytest tests/test/test_f047_evidence_v2.py tests/test/test_campaign_report.py tests/test/test_report_diagram.py tests/test/test_f118_video_evidence.py -q` | **37 passed / 37 total, exit 0** (10.20 s) | `run_call_01_ABmOxdohhdqSnFguRYmf2266` (re-run on identical content; first receipt `run_call_01_DRvKBMGDl6THKXUnCC6Y7537`, 37 passed in 9.70 s) |
| 3 | `python -m ruff check app tests` | **All checks passed!, exit 0** | this seat (shell), re-run after report write |
| 4 | scratch `w2_spotcheck.py` (uncommitted, session scratch) | exit 0; see §Wave-2 spot checks | this seat |

Working-tree state at receipt time: only `docs/modules/M-033-test-document-export/qa/07-qa-report-w2.md` modified; `services/agent-orchestrator/app` and `services/agent-orchestrator/tests` clean. No separate build/typecheck gate declared for this Python service (`typecheck: NONE`).

## AC-1..AC-11 results
| AC | Oracle (tests/test/) | Result |
|---|---|---|
| AC-1 | `test_export_formats.py::test_f110_ac1_four_formats_valid_documents_mime_and_filename` | PASS — 4 formats 200, MIME, attachment+`filename*=UTF-8''`, valid OOXML/PDF |
| AC-2 | `test_export_document.py::test_f110_ac2_iso29119_case_spec_content_order_unicode` | PASS — ISO fields, ordered steps, Vietnamese/emoji, story→scenario→case order |
| AC-3 | `test_export_document.py::test_f110_ac3_execution_results_latest_run_evidence_and_status_counts` | PASS — latest run + tie-break, verified evidence only, "no run"/"no evidence", counts 1/1/1 total 3 |
| AC-4 | `test_export_formats.py::test_f110_ac4_cross_format_consistency_and_repeatability` | PASS — cross-format order parity, repeatability, fixed 1980-01-01 ZIP stamps, 0 DB writes |
| AC-5 | `test_export_route.py::test_f110_ac5_export_route_auth_not_found_bad_format_empty_project_read_only` | PASS — 401, 404 typed (guard order), 422 `invalid_format`+`allowed`, empty project 200 total 0, read-only |
| AC-6 | `test_export_formats.py::test_f110_ac6_hostile_text_escaped_xml_wellformed_no_secret_leak` | PASS — escaping per format, XML well-formed, no JS tokens, no env/tmp-path leak |
| AC-7 | `test_video_report_embedding.py::test_f111_ac7_video_controls_source_mime_and_csp_media_scope` | PASS — `<h2 id="video">`, `<video controls preload="none">`, extension MIME, CSP `media-src 'self' file:` |
| AC-8 | `test_video_report_embedding.py::test_f111_ac8_offline_video_scaffold_download_link_no_script_remote` | PASS (static) — download anchor, in-bundle targets, no script/remote; browser playback deferred |
| AC-9 | `test_video_report_embedding.py::test_f111_ac9_no_valid_video_keeps_report_intact_and_never_raises` | PASS — absent/deleted/tampered/zero-byte/corrupt manifest → no video, report intact, no raise |
| AC-10 | `test_video_report_embedding.py::test_f111_ac10_campaign_report_video_links_only_for_valid_videos` | PASS — links only on valid case, relative/in-bundle, CSP keeps media-src |
| AC-11 | `test_video_report_embedding.py::test_f111_ac11_hostile_manifest_names_never_reach_src_href` | PASS — hostile names/symlink never in src/href, no outside bytes; valid `good.mp4` has `type="video/mp4"` |

## Wave-2 spot checks (wave-1 §6)
- **AC-4 back-to-back bytes** (scratch `w2_spotcheck.py`, `TestClient` on seeded `P1`, two consecutive exports): `md` 1875/1875, `docx` 1759/1759, `xlsx` 3890/3890, `pdf` 8786/8786 — `exact_equal=True` and `norm_equal=True` (equal also after ISO-timestamp normalization) for all four formats in the same run; ZIP timestamps DOCX `[(1980,1,1,0,0,0)]` (3 entries), XLSX same (8 entries).
- **NFR-5 forced renderer failure** (scratch monkeypatch of `exports_router.render_document` raising `RuntimeError("INJECTED_RENDER_FAILURE_SECRET-xyz")` for `md`): `GET /projects/P1/exports/md` with `raise_server_exceptions=False` → HTTP **500** `text/plain; charset=utf-8` body `Internal Server Error`; no `Traceback`, injected secret absent; `GET /projects/P1/exports/pdf` immediately after still **200** `%PDF-1.4`. Frozen rework-2 NFR-5 pins typed 401/404/422 for input errors (AC-5 green) and "no crash / 0 unhandled exception" for render/evidence failures (AC-9/AC-10/AC-11 oracle green); it defines no separate 500 wire code. Recorded as residual note, not a blocker.

## Deferred / notes
- `deferred:` AC-8 real-browser offline playback (Chrome/Edge/Firefox) and opening DOCX/XLSX/PDF in Word/Excel/Acrobat — manual UAT evidence capture; static/structural oracles are green here. NFR-1 (1,000 cases ≤10 s) belongs to developer test `test_m033_export_docs.py`, not re-run here.
- `note:` `qa/acceptance-map.json` still carries wave-1 `red-expected`; current seam is green (§Executed commands and receipts). Refreshing the map is a QA-docs follow-up outside this stage's write scope.
- `note:` `ruff check app tests` returned "All checks passed!" (exit 0) on this revision; wave-1's older wording "No violations found" was a different ruff version message.
- No production, oracle test or acceptance-map file touched: `git status --porcelain` on `services/agent-orchestrator/app`, `services/agent-orchestrator/tests` and `qa/acceptance-map.json` is empty.
