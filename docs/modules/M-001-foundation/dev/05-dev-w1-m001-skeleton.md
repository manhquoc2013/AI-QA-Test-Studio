# Dev W1 — M-001 WO-F004-skeleton (AGENTS.md, minimal edit)

## Work orders delivered
WO-F004-skeleton → `implemented` (AC-F004-14..17, AC-F002-7, AC-F001-2). Sibling reports `05-dev-w1-foundation.md` / `05-dev-w1-m001-foundation.md` untouched.

## Files changed
`AGENTS.md` only — `git diff --stat` = 1 file, **3 insertions(+), 2 deletions(-)**, two hunks:
1. KB-014 map gained `crates/qa-supervisor/       Rust crate std-only (zero deps): supervisor vòng đời tiến trình con` (**AC-F004-17**, designer default keep + map; wording from `crates/qa-supervisor/Cargo.toml` `description` + its frozen std-only comment).
2. Old lines 36-37 (`ADR-007-no-autogen.md` **chưa tồn tại** … `planned`) → `… tồn tại, **Status: Accepted** — quyết định được ghi lại ở đó; nguồn quyết định gốc vẫn là Q-02.` (**AC-F002-7**), matching `docs/adr/ADR-007-no-autogen.md:3` `**Status:** Accepted`.
- **AC-F001-2 confirmed, not changed**: `AGENTS.md:6` already ``> Nguồn uy quyền: `docs/MASTER_SPECIFICATION.md` (đã đổi tên theo quyết định Q-08)``; all 3 spec refs (6/36/61) canonical; grep old long title in AGENTS.md → 0 hits.

## AC evidence
- **-14/-17:** map lists 8 entries = the 7 mandated trees + `crates/qa-supervisor/`; `dir /B crates` → `qa-core-py, qa-runner-mcp, qa-supervisor, qa-workspace-mcp` — map ↔ disk agree.
- **-15:** `Cargo.toml` members = 4, all under `crates/`; Python only in `services/`, UI only in `apps/`; qa-supervisor sits in its own layer.
- **-16:** grep `knowledges` in `Cargo.toml`, `services/agent-orchestrator/pyproject.toml`, `apps/desktop-ui/package.json` → each **No matching lines** (0 hits); `python scripts/check_layers.py` → `OK — 32 file(s) scanned, imports clean`, **exit 0**. No `knowledges/` copy, no AutoGen.
- **Phase-1 green:** `test_runner` pytest on both exact files → `run_call_f72641c3de614c319ab92f9e`, **10 passed / 10, exit 0** (includes the 3-test M-001 acceptance seam, whose test (b) re-checks AGENTS.md against the Q-08 old name post-edit).
- Untouched: `docs/intel/**`, `docs/MASTER_SPECIFICATION.md`, `knowledges/**`, `scripts/check_layers.py`.

## Build / lint / typecheck
No code changed → no cargo/npm gate owed. `ruff` still unavailable in this sandbox (AGENTS.md:26).

## Data and contract changes
`none` — documentation only; rollback = revert the two AGENTS.md hunks.

## Method
Design plan `00-design-plan.md:40` + mapping lines 52-53, 1:1. Rejected: deleting `crates/qa-supervisor` (committed Cargo member owned by M-007/F-024, outside my grant); deleting the ADR sentence outright (reword keeps the Q-02 trail); rewriting the commands table (forbidden by the no-restructuring constraint).

## Open risks (owner)
- **Adjacent defect, deliberately unfixed (outside my ACs + the constraint):** `AGENTS.md:26` names `services/agent-orchestrator/tests/test_storage.py` and `tests/acceptance/`; on disk they are `…/tests/test/test_storage.py` and `…/tests/test/acceptance/` — a bare `pytest` on the documented path fails "target missing". Owner: `software-project-manager` to route a doc fix.
- `docs/MASTER_SPECIFICATION.md` H1 + `:4/:32/:470` AutoGen mentions contradict Q-02 at `:569` — outside dev's write boundary; owner project lead (already recorded by WO-F002).
- `AGENTS.md:52` `docs/SDLC_WORKSPACE.md` note and `:45` `~/.ai-qa-test-studio/evidence/` do not resolve on this machine — pre-existing, out of scope; owner project lead.