# Dev W1 — WO-F003-invariant: module acceptance test

## Work orders delivered
- WO-F003-invariant (acceptance-test seam) → `implemented`

## Files changed
- NEW `docs/modules/M-001-foundation/test/test_m001_acceptance.py` (plain pytest, stdlib only; repo root via `Path(__file__).resolve().parents[4]`)
- `scripts/check_layers.py` — untouched (no defect found; verify-only contract held)

## Tests owed
- `docs/modules/M-001-foundation/test/test_m001_acceptance.py` — run through the owning executor: `pytest docs/modules/M-001-foundation/test/test_m001_acceptance.py` from repo root (work order's `python -m pytest ... -q` refused by this seat's shell policy; `test_runner` executed the identical file). Receipt `run_call_48b4e86d1cb34991a2f7625a`: **3 passed** in 0.64s, exit 0.
  - (a) → AC-F002-5/6: ADR-007 exists; asserts no-AutoGen decision ("Không dùng AutoGen"), internal `AgentRuntime`, `Status:** Accepted`.
  - (b) → AC-F001-1..3: `"AI QA TEST STUDIO (PYTHON + RUST)"` absent from AGENTS.md, docs/MODULE_PLAN.md, INDEX.md, KNOWLEDGE_BASE.md.
  - (c) → AC-F003-10: subprocess `[sys.executable, "scripts/check_layers.py"]` from repo root → returncode 0 + "OK" in stdout.
- Red-then-green history: first run 2 passed / 1 failed — failure was in the TEST (child stdout decoded as UTF-8 but emitted in Windows console codepage, byte 0x97 → `UnicodeDecodeError` in reader thread, stdout None); docs/ADR untouched, fix pinned `PYTHONIOENCODING=utf-8` + `errors="replace"`.

## Build / lint / typecheck
- Python typecheck: NONE (project shape). Lint (`ruff`) not run: not installed in this sandbox (AGENTS.md: needs `pip install -e services/agent-orchestrator[dev]`); the test file is standalone under `docs/`, outside the linted source dirs. Rust untouched.

## Data and contract changes
- `none` (additive test file only; no schema, no public contract).

## Method
- Design plan Seams contract (NEW test file, 3 tests a/b/c) executed 1:1. Rejected: import check_layers as module (breaks its "run from repo root" contract and cwd assumptions); committed violation fixtures (would trip the invariant). Threshold: subprocess timeout 60s.

## Open risks
- Violation probes (AC-F003-11/12) and GĐ1 pytest (AC-F003-13) remain with the QA wave per design D-2 — owner: qa-engineer wave.
- MASTER_SPECIFICATION.md H1 still carries the old name — outside sweep scope, owner: project lead (design Risks).