---
feature-id: M-033
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!" on current HEAD `8ca7ac875` (source identical to validation revision `d12019d53`; diff `d12019d53..HEAD` touches docs only).
- Rework-2 probe `probe_m033_rework2.py` (session scratch, cwd `services/agent-orchestrator`) → B1/B2/B3 verified fixed; measurements below.
- QA wave-2 receipts on identical code: oracle `run_call_00_5Llh9Mh3qkDmn4dGiFyF7316` 11/11 passed; frozen regression `run_call_01_vrNdmVygR9JajBufB9YW2761` 37/37 passed (release gate joins QA verdict).
- pytest not permitted in this seat (dispatch denies `*pytest*`, no `test_runner` grant); reviewer modified no code/test (`git status --porcelain -- services/agent-orchestrator/{app,tests}` empty).

## Scope inspected
Full rework-2 diff `a2f2ea66c..d12019d53`: `app/export/{document,markdown,pdf,ooxml}.py`, `app/api/exports_router.py`, `app/evidence/report.py`; plus prior unchanged `app/export/__init__.py`, `app/api/server.py`, `app/repository/repository.py:606-637`, `app/evidence/campaign_report.py`; oracle tests unchanged. No sampling.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| Prior B1 (AC-6) — resolved | — | `app/export/markdown.py:76-90,126` | — | probe: hostile title yields one heading `##### Test Case TC-2 — &lt;b>bold&lt;/b> &lt;img src=x onerror=alert(1)>`, no raw HTML, no split line; `case.status` also `_md_line` | none | — |
| Prior B2 (AC-2) — resolved | — | `app/export/pdf.py:17-22,29-45,101-108,154-174` | — | probe 80 cases: 1614 wrapped lines, max length 58, max right x 572 < 595, 27 pages, min baseline y 72 > 0, xref valid | none | — |
| Prior B3 (AC-5) — resolved | — | `app/api/exports_router.py:28-37` | — | probe: `dự-án`→`d-n`, `项目`→`project`, `a---b`→`a-b`; `Response(...)` header ok for all | none | — |
| Prior S1-S4 — resolved | — | `app/export/ooxml.py:91,220`; `app/export/pdf.py:48,170-173`; `app/export/document.py:222-253,330`; `app/evidence/report.py:92-100` | — | DOCX/XLSX/PDF show Generated at; `build_document(repository, project_id)` single caller; `_bundle_dir` honours recorded `evidence_dir` under root; fallback uses `_leaf_escapes`+`lstat` (no read) | none | — |
| N1 cosmetic duplicate timestamp on PDF page 1 | low × certain | `app/export/pdf.py:48,170-173` | "Generated at: <ts>" appears twice on page 1: `/F2` header literal at y=800 and body CID line starting at y=780; not a contract violation, mild visual noise | probe: 1 literal header + 1 body `Generated at:` line | Optional: drop body duplicate or header | backend-developer |

## Verdict
Pass — all three prior blockers and S1-S4 verified fixed on `d12019d53`/`8ca7ac875`; only a cosmetic duplicate timestamp line remains (optional).

## Untested edges
No pytest execution in this seat (relying on dev/QA receipts); AC-8 real-browser offline playback and Word/Excel/Acrobat open checks remain manual UAT per QA wave-2; PDF embedded-font glyph substitution stays accepted risk R1 (product owner).
