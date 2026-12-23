---
module: M-033
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
features: "F-110 ISO 29119 Test Document Export; F-111 Video Evidence Report Embedding"
source: "ba/00-lean-spec.md (rework 2); qa/acceptance-map.json; qa/07-qa-report-w1.md; design/00-design-plan.md; dev/05-dev-w1-test-document-export.md"
revision: "re-verified after rollback; receipts on HEAD 46221e58c4fd05624bbbd58ad7c0e551022fa047, content-identical through HEAD 42db993e9bdfb0ead57992981dc2e1a08a66b1bc (git diff 46221e58c..42db993e9 on app/, tests/, _gates.json, acceptance-map.json is empty; code c32387df0/7c1ed4f64/17b0eabd7/80490f93f, oracle tests 92c17c396)"
---

# QA Wave 2 — re-verification of delivered M-033 (F-110, F-111)

## Verdict: Pass
All 11 oracle criteria (AC-1..AC-11) GREEN on the current delivered build; frozen evidence/report regression GREEN; ruff clean. Re-queued by rollback: every receipt below was re-executed on the current revision. No production, oracle test, `qa/acceptance-map.json` or `docs/intel/_gates.json` file modified.

## White-box gate note
The white-box gate finding is resolved: `docs/intel/_gates.json` now carries `white_box_scopes["M-033"]` with the two bounded pytest commands below (commit `652619fa0`), and `ai-kit-gate --scope white_box --module M-033` ran green (11/11 oracle + 37/37 frozen regression). This report cites the same two commands re-executed fresh; `_gates.json` and test files untouched.

## Executed commands and receipts (cwd `services/agent-orchestrator`, HEAD `46221e58c`)
| # | Command | Result | Receipt |
|---|---|---|---|
| 1 | `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py tests/test/test_video_report_embedding.py -q` | **11 passed / 11 total, exit 0** (3.28 s) | `run_call_00_CeLrP1jFc0hw0uJkVSs68618` |
| 2 | `pytest tests/test/test_f047_evidence_v2.py tests/test/test_campaign_report.py tests/test/test_report_diagram.py tests/test/test_f118_video_evidence.py -q` | **37 passed / 37 total, exit 0** (5.72 s) | `run_call_01_MocUeVgqhlQhuNzPi1MB7249` |
| 3 | `python -m ruff check app tests` | **All checks passed!, exit 0** | this seat (shell) |

Receipts ran on HEAD `46221e58c` (assigned validation revision) against delivered code `c32387df0`, `7c1ed4f64`, `17b0eabd7`, `80490f93f` and oracle tests `92c17c396`; later commits to `42db993e9` touched docs only (empty diff on `app/`, `tests/`), so receipts hold for current HEAD. `git status --porcelain` on `app/`, `tests/`, `_gates.json`, `acceptance-map.json` is empty. No separate build/typecheck gate for this Python service (`typecheck: NONE`).

## AC-1..AC-11 results
| AC | Oracle (tests/test/) | Result |
|---|---|---|
| AC-1 | `test_export_formats.py::test_f110_ac1_four_formats_valid_documents_mime_and_filename` | PASS — 4 formats 200, MIME, `attachment` + `filename*=UTF-8''`, valid OOXML/PDF |
| AC-2 | `test_export_document.py::test_f110_ac2_iso29119_case_spec_content_order_unicode` | PASS — ISO fields, ordered steps, Vietnamese/emoji, story→scenario→case order |
| AC-3 | `test_export_document.py::test_f110_ac3_execution_results_latest_run_evidence_and_status_counts` | PASS — latest run + rowid tie-break, verified evidence only, "no run"/"no evidence", counts 1/1/1 total 3 |
| AC-4 | `test_export_formats.py::test_f110_ac4_cross_format_consistency_and_repeatability` | PASS — cross-format order parity, repeatability, fixed 1980-01-01 ZIP stamps, 0 DB writes |
| AC-5 | `test_export_route.py::test_f110_ac5_export_route_auth_not_found_bad_format_empty_project_read_only` | PASS — 401, 404 typed (guard order token→project→format), 422 `invalid_format`+`allowed`, empty project 200 total 0, read-only |
| AC-6 | `test_export_formats.py::test_f110_ac6_hostile_text_escaped_xml_wellformed_no_secret_leak` | PASS — escaping per format, XML well-formed, no JS tokens, no env/tmp-path leak |
| AC-7 | `test_video_report_embedding.py::test_f111_ac7_video_controls_source_mime_and_csp_media_scope` | PASS — `<h2 id="video">`, `<video controls preload="none">`, extension MIME, CSP `media-src 'self' file:` |
| AC-8 | `test_video_report_embedding.py::test_f111_ac8_offline_video_scaffold_download_link_no_script_remote` | PASS (static) — download anchor, in-bundle targets, no script/remote; browser playback deferred |
| AC-9 | `test_video_report_embedding.py::test_f111_ac9_no_valid_video_keeps_report_intact_and_never_raises` | PASS — absent/deleted/tampered/zero-byte/corrupt manifest → no video, report intact, no raise |
| AC-10 | `test_video_report_embedding.py::test_f111_ac10_campaign_report_video_links_only_for_valid_videos` | PASS — links only on valid case, relative/in-bundle, CSP keeps media-src |
| AC-11 | `test_video_report_embedding.py::test_f111_ac11_hostile_manifest_names_never_reach_src_href` | PASS — hostile names/symlink never in src/href, no outside bytes; valid `good.mp4` emits `type="video/mp4"` |

## Deferred / notes
- `deferred:` AC-8 real-browser offline playback (Chrome/Edge/Firefox) and office-app open of DOCX/XLSX/PDF (Word/Excel/Acrobat) are manual UAT items; machine oracles are static/structural and GREEN. NFR-1 (1,000 cases ≤10 s) belongs to developer test `test_m033_export_docs.py`, not re-run here.
- `note:` `qa/acceptance-map.json` still records wave-1 `red-expected`; current seam is green per receipts above (QA-docs follow-up outside this stage's write scope).
- `note:` No production, oracle test, acceptance-map or gates file modified; only this report file authored.
