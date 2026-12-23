---
feature-id: M-033
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- Fresh this session: typed `lint` → `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!" on validation revision `2886c7885` (M-033 app/tests bytes identical to reviewed `641285785`/`8ca7ac875`; `git diff 641285785..HEAD` on all delivered M-033 paths is empty).
- Fresh re-review probe `probe_m033_rereview.py` (session scratch, cwd `services/agent-orchestrator`) → exit 0, `PROBE_OK`; B1/B2/B3 measurements below.
- QA wave-2 re-queued by rollback 2 (report archived; current receipt due at release gate). Earlier QA wave-2 receipts on identical code/tests: oracle 11/11, frozen regression 37/37; `docs/intel/_gates.json:154-157` still declares `white_box_scopes["M-033"]`.
- pytest not permitted in this seat (dispatch denies `*pytest*`, no `test_runner` grant); reviewer modified no code/test file (`git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` empty).

## Scope inspected
Current bytes of `app/export/{__init__,document,markdown,ooxml,pdf}.py`, `app/api/exports_router.py`, `app/api/server.py`, `app/repository/repository.py`, `app/evidence/{report,campaign_report}.py`, and the five oracle test files; rework-2 diff `17b0eabd7` hunks; `git diff 641285785..2886c7885` touches no M-033 source or test path. No sampling.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| Prior B1 (AC-6) — resolved | — | `app/export/markdown.py:76-90,126` | — | probe: hostile title yields exactly one heading `##### Test Case TC-2 — &lt;b>bold&lt;/b> &lt;img src=x onerror=alert(1)> # injected`, no raw `<b>`/`<img>` and no new heading line; `case.status` newline collapsed to `- Status: PASS # statusbreak` | none | — |
| Prior B2 (AC-2) — resolved | — | `app/export/pdf.py:17-22,29-45,101-108,154-174` | — | probe 80 hostile/Unicode cases: 2176 body lines, max length 58, max right x 572 < 595, 37 pages, min baseline y 72 > 0, 81 xref objects each resolving to `N 0 obj` | none | — |
| Prior B3 (AC-5) — resolved | — | `app/api/exports_router.py:28-37` | — | probe: `dự-án`→`d-n`, `项目`→`project`, `a---b`→`a-b`, `abc`→`abc`, `---`→`project`; all ASCII/latin-1 encodable for response headers | none | — |
| New defects in rework hunks — none | — | — | — | `git diff 641285785..HEAD` and `8ca7ac875..641285785` on M-033 app/tests empty; prior S1–S4 fixes still present (`ooxml.py:91,220`, `pdf.py:48,170-173`, `document.py:222-253,330`, `report.py:92-100`) | none | — |
| N1 cosmetic duplicate timestamp on PDF page 1 | low × certain | `app/export/pdf.py:48,170-173` | "Generated at: <ts>" appears twice on page 1 (Helvetica header at y=800 and body CID line at y=780); not a contract violation, visual noise only | probe: 1 literal header + 1 body `Generated at:` line | Optional: drop body duplicate or header | backend-developer |

## Verdict
Pass — prior blockers B1, B2, B3 remain fixed on the current bytes (`2886c7885`; M-033 code/tests identical to reviewed `641285785`/`8ca7ac875`); no new defect found in the rework hunks; only cosmetic N1 remains optional.

## Untested edges
No pytest execution in this seat (relying on QA wave-2 receipts on content-identical code); AC-8 real-browser offline playback and Word/Excel/Acrobat open checks remain manual UAT per QA wave-2; PDF embedded-font glyph substitution stays accepted risk R1 (product owner).
