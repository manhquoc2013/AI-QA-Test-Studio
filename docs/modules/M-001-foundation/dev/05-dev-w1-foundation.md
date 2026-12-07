# Dev W1 — M-001 foundation (attempt 4): WO-F003-invariant + WO-F001 secret-shape rework

## Work orders delivered
- WO-F003-invariant → `implemented`. Seam `docs/modules/M-001-foundation/test/test_m001_acceptance.py` exists with exactly the 3 contracted tests; `scripts/check_layers.py` unchanged (verify-only held, no defect).
- Dispatch-note rework on `KNOWLEDGE_BASE.md:179` → `implemented` (see Files changed).

## Files changed
- `docs/modules/M-001-foundation/test/test_m001_acceptance.py` — 69 lines, unchanged this attempt (contract already satisfied; re-verified, not rewritten).
- `KNOWLEDGE_BASE.md` — 1 fragment on line 179: `` `postgres://user:pass@` `` → `` `postgres://` ``. Parenthetical now reads `(Server=...;Password=...;, postgres://, mongodb+srv://)`; still documents that SecretMasker detects connection strings. No `user:pass` literal, no new `[REDACTED_*]` token; rest of the line and the surrounding list verbatim.
- `scripts/check_layers.py`, `docs/adr/**`, `AGENTS.md`, `docs/MASTER_SPECIFICATION.md`, `docs/intel/**`, `knowledges/**` — untouched.

## Tests owed (QA/verify seat)
1. `pytest docs/modules/M-001-foundation/test/test_m001_acceptance.py` → `run_call_361fb7d1c4cd48ef9876d9cf`, **3 passed / 3 total**, exit 0 (re-run after the KB edit). Proves AC-F001-1..3 (old Q-08 name absent from the 4 docs), AC-F002-5/6 (ADR-007 no-AutoGen / `AgentRuntime` / `Status: Accepted`), AC-F003-10 (`check_layers.py` exit 0 + `OK`). Invariant guarded: the module's doc-renumber and ADR anchors cannot silently regress.
2. `pytest services/agent-orchestrator/tests/test/test_storage.py` → not re-run this attempt (no source file changed); receipt from the earlier wave run: `run_call_58b089356681441789ca2875`, 7 passed.

## Checks I ran
- `python scripts/check_layers.py` from repo root, twice (before and after the KB edit) → `check_layers: OK — 32 file(s) scanned, imports clean`, exit 0 both times.
- `grep 'user:pass|://[^/ ]*:[^/ ]*@' KNOWLEDGE_BASE.md` → **No matching lines** (credential-shape fragment gone).
- `grep 'AI QA TEST STUDIO \(PYTHON \+ RUST\)' --include *.md` → 3 hits, all outside the 4 swept docs (`docs/MASTER_SPECIFICATION.md:1`, and two dev-record prose lines). The 4 docs are clean.
- Python typecheck NONE (project shape); Rust untouched → `cargo check` not applicable. `ruff` not installed in this sandbox (AGENTS.md) and no Python source changed.
- Test form: `test_runner` with the exact file. The brief's literal `python -m pytest … -q` is refused by this seat's shell policy (`Unsupported test_runner command`).

## Data and contract changes
`none` — no schema, no public contract, no migration; rollback not required.

## Method
Design plan `00-design-plan.md:28` seam + WO row line 39, executed 1:1; repo-root paths via `Path(__file__).resolve().parents[4]`; `check_layers.py` run as a subprocess from the repo root (never imported), with `PYTHONIOENCODING=utf-8` pinned so the child's `OK` line is decodable on Windows console codepage. Rejected: in-place repo violation probes (cross-module write protection — prior attempt proved exit-1 in a mirrored scratch tree); committed violation fixtures (would trip the invariant itself).

## Open risks (owner)
- `docs/MASTER_SPECIFICATION.md:1` still carries the old Q-08 name — outside sweep scope, ai-kit-owned; owner project lead.
- The dev-wave record gate's `secret_scan` may still flag the `[REDACTED_*]` placeholder tokens on `KNOWLEDGE_BASE.md:179` (pre-existing, and the line's whole purpose is to name them); removing them would destroy the documented contract. Owner: orchestrator / secret-scan rule owner.