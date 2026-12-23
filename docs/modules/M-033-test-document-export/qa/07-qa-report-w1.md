---
module: M-033
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-23
features: "F-110 ISO 29119 Test Document Export; F-111 Video Evidence Report Embedding"
source: "ba/00-lean-spec.md (AC-1..AC-11; rework 2 — NFR-5 aligned with frozen design); _features/F-110-test-doc-export/feature-brief.md; _features/F-111-video-report-embedding/feature-brief.md; design/00-design-plan.md (frozen in tree, committed at c0e2b7628/865ffce2c)"
revision: "HEAD 8bbd5d750 (close-out round; oracle tests committed at 92c17c396; QA docs at 2103ddee6 / 904ce9505; fresh receipts in §4)"
---

# QA Wave 1 — acceptance oracle for M-033 (F-110, F-111)

## 1. Scope and oracle authority

Wave 1 owns the **executable acceptance oracle** for AC-1..AC-11. This report and
`qa/acceptance-map.json` map every acceptance criterion of the frozen requirement source
(`_features/F-110-test-doc-export/feature-brief.md` AC-1..AC-6,
`_features/F-111-video-report-embedding/feature-brief.md` AC-7..AC-11) to one concrete
test case and record its baseline outcome before development.

The oracle tests are the five files declared in the two feature briefs' `source-paths`
(tracked in git at commit `92c17c396`):

| File | Criteria |
|---|---|
| `services/agent-orchestrator/tests/test/test_export_formats.py` | AC-1, AC-4, AC-6 |
| `services/agent-orchestrator/tests/test/test_export_document.py` | AC-2, AC-3 |
| `services/agent-orchestrator/tests/test/test_export_route.py` | AC-5 |
| `services/agent-orchestrator/tests/test/test_video_report_embedding.py` | AC-7, AC-8, AC-9, AC-10, AC-11 |
| `services/agent-orchestrator/tests/test/m033_oracle_support.py` | shared fixture/extraction harness (not a test case) |

No existing product or test file was modified. Frozen files checked but left untouched:
`services/agent-orchestrator/app/evidence/report.py`,
`services/agent-orchestrator/app/evidence/campaign_report.py`,
`services/agent-orchestrator/app/evidence/store.py`,
`services/agent-orchestrator/app/evidence/video.py`,
`services/agent-orchestrator/app/api/server.py`,
`services/agent-orchestrator/app/api/runs_router.py`,
`services/agent-orchestrator/app/repository/repository.py`,
`services/agent-orchestrator/tests/test/test_f047_evidence_v2.py`,
`services/agent-orchestrator/tests/test/test_campaign_report.py`,
`services/agent-orchestrator/tests/test/test_report_diagram.py`,
`services/agent-orchestrator/tests/test/test_f118_video_evidence.py`.

## 2. AC → oracle mapping

| AC | Test | What the oracle asserts (falsifiable observation) |
|---|---|---|
| AC-1 | `test_export_formats.py::test_f110_ac1_four_formats_valid_documents_mime_and_filename` | Each of `md/docx/xlsx/pdf` returns 200 with non-empty valid body, Content-Type prefix from design, `Content-Disposition: attachment;` with `filename="…<ext>"` (no path separators/`..`) and `filename*=UTF-8''`; DOCX/XLSX are well-formed OOXML ZIPs with required parts; PDF starts with `%PDF-`; project id, `TC-01` present. |
| AC-2 | `test_export_document.py::test_f110_ac2_iso29119_case_spec_content_order_unicode` | Every format carries CASE-01 id/code/title/objective/test_type/priority, preconditions, ordered steps (action then expected), postconditions, Vietnamese/emoji text; story→scenario→case order (ST-01/SC-01 before TC-01 < TC-02 < TC-03); story/scenario titles present. |
| AC-3 | `test_export_document.py::test_f110_ac3_execution_results_latest_run_evidence_and_status_counts` | Latest run by `created_at DESC, rowid DESC` (run-new wins, run-old absent; same-timestamp tie → run-tie-late); run id/date shown; PENDING case says `no run`; missing/unverified evidence says `no evidence` (≥2) and verified names appear; tampered/`../escape.png`/zero-byte/SECRET-LOG-BODY absent; status counts PASS/FAIL/NOT_RUN 1 each and total 3; timestamp tie-break fixture; no absolute path leak. |
| AC-4 | `test_export_formats.py::test_f110_ac4_cross_format_consistency_and_repeatability` | Same case sequence across all four formats; two consecutive exports byte-identical after normalizing ISO timestamps; DOCX/XLSX entries use fixed 1980-01-01 timestamps; DB dump unchanged (read-only export). |
| AC-5 | `test_export_route.py::test_f110_ac5_export_route_auth_not_found_bad_format_empty_project_read_only` | Missing/wrong Bearer → 401 `unauthorized` + `WWW-Authenticate: Bearer`; unknown project → 404 `not_found` with `project_id` (guard order token→project→format: ghost+bad format is 404); bad format (`exe/html/MD/docx2`) → 422 `invalid_format`, `field=format`, `allowed` = md/docx/pdf/xlsx; empty project → 200 valid document with total 0; no DB write across all calls. |
| AC-6 | `test_export_formats.py::test_f110_ac6_hostile_text_escaped_xml_wellformed_no_secret_leak` | Hostile text (`& < > </w:t> <script> ]]>` quotes, pipe, newline, emoji, `\x01`) round-trips as text; markdown contains no raw `<script>`; PDF bytes contain none of `/JavaScript`, `/JS`, `/OpenAction`, `/EmbeddedFile`; DOCX/XLSX parse as XML with no `script` element and escaped text; env sentinel and absolute tmp path never appear in any format. |
| AC-7 | `test_video_report_embedding.py::test_f111_ac7_video_controls_source_mime_and_csp_media_scope` | For `.webm`/`.mp4`/`.mkv`: `<h2 id="video">Video</h2>`, `<video controls preload="none">`, `<source src="clip.<ext>" type="video/webm|video/mp4">` (mkv omits `type`), CSP keeps `default-src 'none'` + `img-src data:` and has `media-src` exactly `'self' file:` (no broader tokens), no `script-src`, no `http://`/`https://`. |
| AC-8 | `test_video_report_embedding.py::test_f111_ac8_offline_video_scaffold_download_link_no_script_remote` | `<video controls preload="none">` + `<a href="clip.<ext>" download>` labelled "Download video"; video file exists in bundle; no `<script>`, inline `on*=` handler, `<iframe>`, remote or protocol-relative URL; every `src`/`href` resolves to a file inside the case dir. Static part only; offline playback in Chrome/Edge/Firefox is a manual QA-wave-2 check (see §6). |
| AC-9 | `test_video_report_embedding.py::test_f111_ac9_no_valid_video_keeps_report_intact_and_never_raises` | No video entry (covers flag-off / non-browser / not-yet-recorded, BR-7), deleted video, tampered video, zero-byte video, corrupt manifest: report renders without `<video>`, without Video heading/link, stale names absent, Screenshot/Trace/Log/`data:image/` intact; status line unchanged (incomplete+`missing: video` for absent, complete for zero-byte accepted entry). |
| AC-10 | `test_video_report_embedding.py::test_f111_ac10_campaign_report_video_links_only_for_valid_videos` | Campaign evidence cell adds exactly one `…report.html#video` link and one `…clip.webm` link only for the valid C1 case; both relative, existing, inside C1's case bundle; C2 (none), C3 (tampered), C4 (corrupt manifest) get no video link and C4 still renders; no script/remote; campaign CSP has media-src `'self' file:`. |
| AC-11 | `test_video_report_embedding.py::test_f111_ac11_hostile_manifest_names_never_reach_src_href` | With valid `good.mp4` plus manifest entries `../escape.mp4`, `..\escape.mp4`, `C:\abs\evil.mp4`, `/etc/passwd`, `nested/clip.mp4`, `bad"name<.mp4` and a symlink `link.mp4`→outside: no hostile token/raw name reaches any `src`/`href` in report or campaign HTML, no outside bytes leak, every target stays inside the case bundle; valid control emits `<source src="good.mp4" type="video/mp4">`, `<h2 id="video">` and a campaign link to `good.mp4`; `verify_bundle_dir` reports only `{"good.mp4"}` as video. |

## 3. Design contract pinned by the oracle (current `design/00-design-plan.md`)

- HTTP: `GET /projects/{project_id}/exports/{format}`, allow-list `md|docx|xlsx|pdf`;
  200 with design Content-Type and
  `Content-Disposition: attachment; filename="<project-slug>-test-document.<ext>"; filename*=UTF-8''<pct-encoded>`;
  unknown format 422 `{"code":"invalid_format","field":"format","allowed":[...]}`;
  unknown project 404 `{"code":"not_found","project_id":...}`; 401 at mount via
  `_require_settings_token`. Guard order per acceptance mapping: token → project 404 → format 422.
- Retention/portability expectations are asserted structurally: stdlib-clean OOXML ZIPs with
  fixed 1980-01-01 timestamps, PDF 1.4 `%PDF-` with extractable `/ToUnicode` CMap text
  (the oracle's `pdf_text` helper), markdown UTF-8 with GFM pipe-table escape check.
- Report video contract: CSP `media-src 'self' file:` (existing directives preserved),
  `<h2 id="video">Video</h2>`, `<video controls preload="none">`, MIME map
  `.webm→video/webm`, `.mp4→video/mp4`, other suffix omits `type`, download anchor, and
  absent/invalid video leaves report unchanged.
- Campaign contract: evidence cell appends the two video links only on a valid, safe-named
  verified video entry; exceptions leave the cell unchanged.

## 4. Execution receipts (this seat)

Working directory for all Python runs: `services/agent-orchestrator`.

### Close-out round (HEAD `8bbd5d750`)

| Run | Command | Result |
|---|---|---|
| Oracle baseline | `pytest tests/test/test_export_document.py tests/test/test_export_formats.py tests/test/test_export_route.py tests/test/test_video_report_embedding.py -q` | **11 failed / 11 total, exit 1 — expected RED** (`run_call_00_cGJMW7m6EDuvlvdFWpmT7556`) |
| Frozen regression baseline | `pytest tests/test/test_f047_evidence_v2.py tests/test/test_campaign_report.py tests/test/test_report_diagram.py tests/test/test_f118_video_evidence.py -q` | **37 passed / 37 total, exit 0** (`run_call_01_kcEUbta0Ox9CUzZ7w1hd8972`) |

### Earlier receipts (same oracle bytes)

- HEAD `2a3bcac9b`: oracle `run_call_01_mxEyKCpVyzt2CCc3Spcf6778` (11 failed / 11 total);
  frozen regression `run_call_02_7hB61DexpJteo9q55hwX3160` (37 passed).
- HEAD `4df85983b` / `4c69e11cc`: oracle `run_call_01_934m9hMncX4ATxSrAOrB6096` /
  `run_call_00_zc96qbwyZlYvnYZghK4i3019` (11 failed / 11 total); frozen regression
  `run_call_02_bgEWyRJsdohOKzmvyoBj9238` / `run_call_01_mWreoqQMNJ1tcnFBr2td3040` (37 passed).
- HEAD `9a6c81ff6`: oracle `run_call_01_OjFuyGDG9r11m424Rlnk0297` (11 failed / 11 total),
  regression `run_call_02_fEHjYiQfKqmhUYVqpUbj7793` (37 passed);
  `python -m ruff check app tests` → No violations found, exit 0.
- HEAD `71eff5b90`: oracle `run_call_00_CCEh44keROwCow7hrTEm7362`; regression
  `run_call_01_Nb8yXg6GBg9d2NKOmLjZ0802`. HEAD `674c00542`: oracle
  `run_call_00_uxuGZcaln52HPg1cV9Ed3337`; regression `run_call_01_MRONP2Lk8gsRFVQbdcRt1120`.

The 11 failures are identical pre-development gaps on every run. The first oracle run
(`run_call_00_w6IV2mGWlPxIPtgvHAn77068`) exposed an oracle defect (`collect_attrs` collected
every HTML attribute so `<html lang="en">` looked like a link target); fixed in
`m033_oracle_support.py` to collect only `href`/`src`, and all receipts above are the valid
baseline where each failure is the expected product gap:

| AC | Failure on current revision | Product anchor |
|---|---|---|
| AC-1, AC-2, AC-3, AC-4, AC-6 | `GET /projects/P1/exports/md` → 404 (route + `app/export` not built yet) | new package/route missing |
| AC-5 | missing-token probe → 404 instead of 401 (route not mounted) | `app/api/server.py` router mounts |
| AC-7 | `<h2>Video</h2>` has no `id="video"`; CSP lacks `media-src`; hardcoded `type="video/webm"` | `app/evidence/report.py:18,228-235` |
| AC-8 | no download anchor for the video file | `app/evidence/report.py:228-235` |
| AC-9 | zero-byte `empty.webm` (accepted by `verify_bundle_dir`) still renders `<video>` | `app/evidence/report.py:228`; `app/evidence/video.py:94` |
| AC-10 | campaign evidence cell has no `report.html#video` / video-file links | `app/evidence/campaign_report.py:150-200` |
| AC-11 | hostile-name and symlink guards hold, but valid `good.mp4` lacks `type="video/mp4"` | `app/evidence/report.py:233` |

These are pre-development product gaps, not broken tests: every test collects and fails on
an assertion (no import/collection error).

## 5. Non-functional (NFR) coverage

| NFR / design QA | Oracle coverage |
|---|---|
| NFR-1 / QA-1 (1,000 cases ≤10 s per format) | **Not in the AC-1..AC-11 acceptance oracle**; design assigns QA-1 to `test_m033_export_docs.py` (dev/design test). Gap noted for wave 2; no timing threshold asserted here to avoid flaky CI. |
| NFR-2 / QA-2 (401 before SQL, no env/absolute-path leak) | AC-5 401 gate (missing + wrong token); AC-6 env sentinel and tmp path leak checks across all formats. "Before any SQL" is not directly observable from HTTP status alone; the route guard-order behaviour is covered by AC-5, SQL-before-auth is a design/implementation property to check in wave 2. |
| NFR-3 / QA-3 (stdlib only, schema untouched) | AC-1/AC-4 structural checks + AC-4 zero DB writes; `check_layers.py` and dependency diff run in the project gate. Rework 2 closes the NFR-3 marker via OD-1/design D-1..D-3 (stdlib-only). |
| NFR-4 / QA-4 (repeatability, cross-format agreement) | AC-4 fully covers double-export equality (timestamp normalized), fixed ZIP timestamps, format case-order agreement. |
| NFR-5 / QA-5 (render/evidence errors never crash; input errors typed) | Rework 2 NFR-5 pins input errors 401/404/422 typed (AC-5) with no separate 500 code, and requires render/evidence failures not to crash the route or report (AC-9/AC-10/AC-11). Oracle covers 401/404/422 in AC-5 and zero-byte/tampered/corrupt/symlink/absent fixtures in AC-9/AC-10/AC-11 with no exception escaping. |

## 6. Deferred / manual checks (named, not silently skipped)

1. **AC-8 manual offline playback** in Chrome, Edge, Firefox (design oracle text: "manual
   Chrome/Edge/Firefox offline check by QA wave"). Cannot be executed pre-development
   because no video embed exists yet; deferred to QA wave 2 (UAT evidence capture) once
   development lands.
2. **Office/PDF reader open** (Word/Excel/Acrobat) is not available as a machine oracle in
   this run; structural validity is machine-checked (ZIP members, XML well-formedness,
   `%PDF-`, CMap text extraction). Real-reader spot check belongs to QA wave 2 / UAT.
3. **NFR-5 render-error path**: per rework 2 NFR-5 the design pins 401/404/422 typed input
   errors and "no crash" for renderer/evidence failures, with no separate 500 wire code.
   The oracle therefore asserts 401/404/422 and non-raising evidence fixtures rather than
   monkeypatching a private renderer seam; wave 2 should spot-check a forced renderer
   failure against the built implementation for "no unhandled exception".

## 7. Rework review (BA round 1 + round 2) — earlier findings

- **Earlier blocker `COMMIT_PERMISSION_DENIED` — resolved**: the five oracle test files are
  tracked/committed at `92c17c396` and the QA docs at `2103ddee6`; the updated report was
  swept into main at `904ce9505`. `git status` for the oracle paths is clean.
- **Rework 2 reviewed and verified**: `ba/00-lean-spec.md` carries `rework: 2` + `rework-note`;
  NFR-5 now reads "Lỗi render … không làm crash route/báo cáo (AC-9/AC-10/AC-11); lỗi đầu vào
  trả mã typed 401/404/422 (AC-5), không đặt mã 500 riêng" with target "0 unhandled exception
  trên biên AC-5/AC-9/AC-10/AC-11; 401/404/422 typed". AC-1..AC-11, BR-1..BR-8 and both
  feature briefs are unchanged; both NFR-3/NFR-5 markers are closed by OD-1/OD-2. This
  matches §2/§5 of this report; no AC or oracle change required.
- **Earlier observation resolved**: the shared-worktree sweep at HEAD `71eff5b90` had
  reverted `ba/00-lean-spec.md` to pre-rework bytes; BA round 2 re-landed the reworked
  content. No outstanding BA finding remains from this seat.
- **Close-out round note**: this attempt re-verified the committed report/map against HEAD
  `8bbd5d750`, confirmed M-033 docs and oracle files clean in git, re-ran both pytest
  commands (§4 receipts `run_call_00_cGJMW7m6EDuvlvdFWpmT7556`,
  `run_call_01_kcEUbta0Ox9CUzZ7w1hd8972`), and refreshed the revision/receipt fields here
  without touching the five oracle files or `acceptance-map.json`.

## 8. Risks and notes for the next seats

- **Test-file names**: the feature briefs' `source-paths` pin the QA oracle files used above
  (`test_export_document.py`, `test_export_formats.py`, `test_export_route.py`,
  `m033_oracle_support.py`, `test_video_report_embedding.py`). The design plan's work orders
  mention developer test files `test_m033_export_docs.py` and `test_m033_video_embed.py`.
  Development should keep its own tests in those design-named files and must not overwrite
  the QA oracle files; QA wave 2 re-runs the oracle files above.
- **Slug spelling not pinned**: AC-1 checks the filename extension and safe single-segment
  shape plus `filename*=UTF-8''`, not the exact `<project-slug>` spelling (the design does
  not define slug derivation). If the build lead pins a slug rule, wave 2 can tighten it.
- **`PDF` extractor coupling**: `m033_oracle_support.pdf_text` assumes the design's
  uncompressed `/ToUnicode` + `<CID> Tj` layout, with a zlib fallback; if the developer
  compresses streams differently, the helper may need adjustment in wave 2 (not a product
  failure by itself).
- **AC-1 Content-Disposition**: asserts `attachment;`, `filename="…<ext>"` and
  `filename*=UTF-8''` per the current design plan; the old revision's exact
  `test-document-P1<ext>` name is obsolete and was not carried over.

## 9. Verdict

**Pass (wave 1 complete)** — oracle authored and committed for all 11 criteria across
F-110 and F-111, close-out baseline re-executed on HEAD `8bbd5d750` (11/11 expected RED,
frozen 37/37 green), acceptance map in sync, rework 2 verified, and the remaining
manual/wave-2 items are named above.
