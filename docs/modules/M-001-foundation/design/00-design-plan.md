---
module: M-001
stage: engineering-solution-designer
input: ba/00-lean-spec.md (Pass/high), F-001..F-004 feature-briefs (status: specified)
---

# Design Plan — M-001 Foundation & Repository Skeleton

## Decision Record
Context: 4 features, zero runtime code — doc edits (AGENTS.md/MODULE_PLAN.md/INDEX.md/KNOWLEDGE_BASE.md), one NEW ADR, verify-only check_layers + 7-tree skeleton. Baseline on disk: rename b209f57d5, script, 7 trees + crates/qa-supervisor.

D-1 WO partition (one backend wave, no QA in queue): each contested doc has ONE owner — AGENTS.md→WO-F004, INDEX.md→WO-F002, MODULE_PLAN+KB→WO-F001 — so no two wave-1 WOs share a file; cross-WO ACs converge at the reviewer aggregate. Rejected: per-feature multi-file ownership (wave-1 sessions would collide); a second dev wave (queue fixed at wave-1). Reversal: pipeline adds another wave.

D-2 Violation probes (AC-11/12): transient `services/agent-orchestrator/app/_probe_*.py`, expect exit 1, delete in-session, git-clean gate. Rejected: committed fixtures (trip the invariant they test); new pytest harness (BA scoped new artifacts to ADR-007). Reversal: a QA wave lands later.

D-3 qa-supervisor: default keep + list in KB-014 map (AC-17 = map matches disk). Rejected: remove now (project-lead decision); leave map stale (fails AC-17). Reversal: project lead decides removal.

D-4 ADR-007 is authored by the dev wave (F-002 deliverable, AC-5..9); designer fixes only its content contract below. Method: ADR convention (Context/Decision/Consequences + Status; AC-9: workspace has no template → standard ADR practice). Other mechanisms — Method: none: F-003 verifies the existing AST scan (stdlib `ast`, script docstring), doc sweeps are mechanical grep+label, tree/manifest checks are inspection.

## Quality-Attribute Scenarios
NFR-1 Maintainability: injected `knowledges` import in app/ → exit 1 + file:line (AC-11; script docstring contract).
NFR-2 Consistency: 0 old-name references in the 4 docs; 100% ADR-007 references resolve (AC-1..3, AC-7; lean spec NFR-2).
NFR-3 Integrity: 0 product manifests (Cargo.toml / pyproject.toml / package.json) mention knowledges/ (AC-16; lean spec NFR-3).
NFR-4 Process: 2 consecutive clean runs exit 0; git status clean; GĐ1 pytest test_storage.py green (AC-13; lean spec NFR-4).

## Seams and Contracts
Verified anchors: scripts/check_layers.py docstring (exit 0 "OK — N file(s) scanned, imports clean" / exit 1 "FAIL — N violation(s)" + file:line); AGENTS.md:6, :36, KB-014 map :11-19; MODULE_PLAN.md:5, :77 (D-02 row), :105 (§6 row); INDEX.md:6, :20, :22, :202 (gap #7); KNOWLEDGE_BASE.md:11, :13; Cargo.toml:2-7 (4 members ⊆ crates/). Old long name to sweep: `AI QA Test Studio — Tài Liệu Thiết Kế & Triển Khai Chi Tiết (Python + Rust).markdown`.
NEW: `docs/adr/ADR-007-no-autogen.md` — content contract (AC-6/AC-9): bỏ AutoGen; `AgentRuntime` nội bộ; 4 vai Orchestrator/TestArchitect/BrowserCoder/RunnerHealer + `TaskStep` DAG sau interface `AgentRuntime`; giao tiếp qua SOP JSON Artifact; adapter OpenAI-compatible; status `Accepted`; nguồn Q-02 §13 + D-02 (AGENTS.md). NEW: `docs/modules/M-001-foundation/test/test_m001_acceptance.py` — module pytest acceptance test, 3 tests: (a) ADR-007 exists and states no-AutoGen/AgentRuntime/Accepted; (b) old Q-08 spec name absent from AGENTS.md/MODULE_PLAN.md/INDEX.md/KNOWLEDGE_BASE.md; (c) `python scripts/check_layers.py` subprocess exits 0. Run: `python -m pytest docs/modules/M-001-foundation/test/test_m001_acceptance.py -q`.
No API/schema/event/config NEW; backend-only queue → no frontend contracts. Security self-check: no process/service/network boundary added and no credentials anywhere — script parses AST without executing scanned code (local repo-owner tool).

## Compatibility and Rollback
Additive only: no persisted data, no public contract → no expand→migrate→contract needed. Rollback per WO = `git revert` of its files; F-002 adds: delete ADR file + revert INDEX.md; probes never committed.

## Work Orders
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-F001-ref-sweep | engineering-backend-developer-wave-1 | `docs/MODULE_PLAN.md`, `docs/KNOWLEDGE_BASE.md` | #seams-and-contracts, sweep anchors | AC-F001-1..3 (MODULE_PLAN, KB), AC-F002-7 (MODULE_PLAN §6) | grep old long name in both files → 0 hits; read MP:5 / KB:11 canonical | MP §6 ADR-007 row no longer "Chưa tạo"; v1.0 mentions label-carrying |
| WO-F002-adr-007 | engineering-backend-developer-wave-1 | `docs/adr/ADR-007-no-autogen.md` (NEW), `docs/INDEX.md` | ADR content contract | AC-F001-2..4 (INDEX), AC-F002-5, AC-F002-6, AC-F002-8, AC-F002-9 | read ADR (5 points, Accepted, sources); read INDEX:20, :202 | ADR exists with 5 points + Accepted; INDEX:20 = AgentRuntime nội bộ; gap #7 marked resolved by Q-08 |
| WO-F003-invariant | engineering-backend-developer-wave-1 | `scripts/check_layers.py` (verify-only; edit iff defect), `docs/modules/M-001-foundation/test/test_m001_acceptance.py` (NEW), transient `services/agent-orchestrator/app/_probe_*.py` | exit 0/1 contract | AC-F003-10..13 | `python scripts/check_layers.py` ×2 → exit 0; knowledges-probe → exit 1; cross-import-probe → exit 1; `git status` clean; GĐ1 pytest | 2× exit 0; both probes exit 1 with file:line; probes deleted; git clean; GĐ1 pytest green |
| WO-F004-skeleton | engineering-backend-developer-wave-1 | `AGENTS.md` | KB-014 map anchors | AC-F004-14..17, AC-F002-7 (AGENTS:36), AC-F001-2 (AGENTS:6) | 7 trees listed; Cargo members ⊆ crates/; manifest grep knowledges → 0; check_layers 0 | KB-014 map lists crates/qa-supervisor; AGENTS:36 "chưa tồn tại" note removed; verifies green |
| WO-M001-review | engineering-code-reviewer | `none` (report-only) | aggregate of WO-F001..F-004 | AC-F001-1, AC-F002-7, AC-F004-16 (module-wide final tree) | final-tree: sweep 4 docs → 0 old-name hits; both ADR refs resolve; check_layers exit 0 | all 17 AC oracles green on final tree; findings → dispatcher |

## Acceptance Mapping (AC → design element → oracle)
AC-F001-1..3 → WO-F001/F-002/F-004 doc edits → grep old name over 4 docs: 0 hits; labeled v1.0 mentions allowed ("đã bị v2.0 thay thế").
AC-F001-4 → INDEX.md gap #7 (:202) → text shows resolved by Q-08.
AC-F002-5, AC-F002-6, AC-F002-9 → WO-F002 ADR → file exists; 5 content points; Accepted + sources Q-02/D-02.
AC-F002-7 → AGENTS:36 note removal + MP §6 status → both refs resolve to the new file (reviewer aggregate).
AC-F002-8 → INDEX.md:20 → v2.0 described as internal AgentRuntime, no AutoGen.
AC-F003-10 → clean-tree run → exit 0 + "OK — N file(s) scanned".
AC-F003-11, AC-F003-12 → injected probes → exit 1 + violation file:line; revert → exit 0.
AC-F003-13 → 2 clean runs → both exit 0; git status clean; GĐ1 pytest passes.
AC-F004-14, AC-F004-15 → tree + Cargo.toml:2-7 → 7 trees; members ⊆ crates/; Python in services/, UI in apps/.
AC-F004-16 → manifest grep + check_layers → 0 knowledges hits; exit 0.
AC-F004-17 → AGENTS.md KB-014 map → lists crates/qa-supervisor.

## Risks and Open Decisions
Open: keep/remove crates/qa-supervisor — owner project lead (AC-17 default: keep + map).
Open: D-01/D-03/D-06/D-07/D-09/D-11 content absent — owner project lead (MODULE_PLAN §5; do not invent).
Open: H1 inside MASTER_SPECIFICATION.md still old name — owner project lead; outside sweep scope (ai-kit-owned).
Risk: AGENTS:36 / MP §6 "chưa tồn tại" claims removed while ADR lands in a sibling WO → reviewer aggregate gates before stage_done; forgotten probe file would trip check_layers → WO-F003 done-when pins git-clean.
