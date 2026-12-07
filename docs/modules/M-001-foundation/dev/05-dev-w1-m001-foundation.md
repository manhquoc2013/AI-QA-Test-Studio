# Dev wave 1 — M-001 foundation (canonical aggregate)

**Work orders delivered** — WO-F001-ref-sweep (F-001; AC-1/2/3 + doc side of AC-7) → `implemented`. WO-F002 (ADR-007+INDEX), WO-F003 (check_layers probe), WO-F004 (AGENTS.md) are **not mine**: each reports in its own slugged file (`05-dev-w1-m001-adr-007.md`, `-invariant.md`, `-skeleton.md`); this file is the wave-1 placeholder and AC-1/AC-7/AC-16 convergence stays with `engineering-code-reviewer`.

**Files changed**
- `docs/MODULE_PLAN.md` §6: ADR-007 row `Chưa tạo` → `Đang được tạo trong M-001/F-002 (wave-1, WO-F002) — có mặt trên đĩa trước khi M-001 đóng stage`; check_layers row → `Đã có — scripts/check_layers.py (M-001/F-003; verify-only, python scripts/check_layers.py)`.
- `KNOWLEDGE_BASE.md`: **no edit needed** — `:11` already canonical, `:13` keeps the v1.0 name with its "đã bị v2.0 thay thế" label; `:144/:171/:181/:203/:212` are version comparisons, not doc-name references.

**Grep evidence (executed)** — old Q-08 patterns (`AI QA TEST STUDIO (PYTHON + RUST)`, `KIẾN TRÚC & ĐẶC TẢ CHI TIẾT`, `(MASTER SPECIFICATION).md`, v1.0 long filename) over `{MODULE_PLAN,KNOWLEDGE_BASE}.md` → **No matching lines**; coverage proven by control pattern `MASTER_SPECIFICATION` on the same include → 6 hits in exactly 2 files. `MODULE_PLAN.md:5` and `KNOWLEDGE_BASE.md:11-13` read → canonical. `git status --porcelain`: only `docs/MODULE_PLAN.md` modified; spec and `docs/intel/**` untouched. Gotcha: `findstr` here returns 0 hits for strings that exist (UTF-8 Vietnamese) — all evidence above is from the grep tool.

**Tests owed (test seat)** — none for a docs-only delta (no runner for Markdown consistency); QA wave 1 runs the typed gate `python scripts/check_layers.py` (expect exit 0) and confirms no stray probe file (design-plan risk line).

**Build/lint/typecheck** — `cargo build` / `cargo check` / `cargo clippy` **skipped**: no `.rs` file in this delta.

**Data and contract changes** — none (no persisted data, no public contract) → no expand/migrate/contract step; rollback = revert `docs/MODULE_PLAN.md`.

**Method** — design plan `design/00-design-plan.md` row WO-F001-ref-sweep (Seams: MODULE_PLAN :5, KNOWLEDGE_BASE :11/:13); file-disjoint partition kept, no new option.

**Open gaps** (1) `docs/MASTER_SPECIFICATION.md` is outside my write boundary and keeps the old-name H1 `:1` plus AutoGen mentions `:4`, `:32`, `:470`, contradicting `:569` Q-02 / D-02 — needs an analyst/PM ruling. (2) `MODULE_PLAN.md:104` still `Chưa tạo` for the deleted `docs/SDLC_WORKSPACE.md` (accurate, not a named row). (3) `MODULE_PLAN.md:101` still calls the 25 feature-briefs "placeholder [CẦN BỔ SUNG]" though BA filled them → owner `software-project-manager`. (4) `docs/adr/` does not exist yet, so the `:105` ADR-007 reference resolves only after WO-F002 (AC-7).

assumption: the brief names `docs/KNOWLEDGE_BASE.md`; the file is at repo root `KNOWLEDGE_BASE.md` (design anchors :11/:13 match it) — swept the root file. Who can overturn: project lead.