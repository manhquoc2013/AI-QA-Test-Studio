---
feature-id: M-023/F-080
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-19
---
## Gates cited
- QA w2 executed on 20ef33b74 (product bytes identical to 62d321342): oracle `pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` → 33 passed (`run_call_00_gKg6FaEgETIlyAgOKuFs6033`); 7-file regression → 76 passed (`run_call_00_qBFMEtD2MjGfBUpFpt1A9525`); dev rework receipts 29+76+4 negative controls (`run_call_00_ET_Ny8P2ghN0NlXpdCZzTTG0634`).
- Re-run by this seat on 62d321342 (`git diff 62d321342 -- product/tests` empty): `python -m ruff check app tests` → exit 0 "All checks passed!"; `python scripts/check_layers.py` → exit 0, 138 files, imports clean.
- Not re-run here: pytest (no `test_runner` in this seat; `python` is outside its bash grant); oracle green is QA w2's executed receipt on the same product bytes.
## Scope inspected
Full delta f2fc70d8d..62d321342: `context_compression.py` (342 lines; verify :254-283, restore :175-224, non-overlap compress :143-161), `runtime.py` :736-810 (trace cap :784-786), `server.py` :57,:119-120, QA additions in `test_context_compression.py` (:296-312, :611-766); every new test hand-traced. No migration/storage/CLI/events edit, F-081 brief still `status: proposed`, imports = re/typing/secret_masker/settings.registry only (D-10), no skip/xfail; `knowledges/` not diffed.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| R1 previous B1 (SR-2) closed | — | services/agent-orchestrator/app/agents/context_compression.py:267-276 | (resolved) mask-unstable compressed output was accepted and rewritten at adapter.py:284 after charge | verify rejects unless ordered `_REDACTED_TAG_RE` lists and `mask(out)==out` match on both sides; `test_f080_ac5_verify_rejects_mask_unstable_output` pins the `S+"postgres://"+S` → `[[CTX:B:0:37]]` case and asserts fallback with baseline charge; `verify` catches restore ValueError at :282-283 | none | — |
| R2 previous B2 (SR-4) closed | — | services/agent-orchestrator/app/agents/context_compression.py:148,188-221 | (resolved) huge/out-of-range/overlapping markers expanded without bound | pre-append `offset+length <= len(chars)`, 9-digit field cap, 4M output cap; compress caps match at `min(limit-index, index-source)`; `test_f080_ac5_restore_rejects_out_of_range_and_huge_expansion` pins `restore("a[[CTX:B:0:999999999]]")` and `("ab[[CTX:B:0:50]]")` raising ValueError | none | — |
| R3 read_mode falls through corrupt deeper row | Low × rare | services/agent-orchestrator/app/agents/context_compression.py:307-319 | a non-allowlisted stored value or resolve fault at a deeper layer continues to a shallower valid row instead of off (security L-1) | loop `continue` on Exception/non-allowlisted value; new test covers global bogus value and raising resolve only | optionally return DEFAULT_MODE when a resolving layer yields a bad value | backend-developer (future) |
| R4 generic `[REDACTED_*]` tags not islands | Info | services/agent-orchestrator/app/agents/context_compression.py:99 vs :267-274 | a repeated non-PLACEHOLDERS tag is back-referenced, then verify rejects the ordered tag list and the step falls back uncompressed (no leak, no charge mismatch; security L-2) | protected set = `*PLACEHOLDERS, _MARKER_ESCAPE`; ordered tag check catches it | optionally add `_REDACTED_TAG_RE` spans to `_protected_prefix` | backend-developer (future) |
| R5 restore escape branch lacks cap check | nit | services/agent-orchestrator/app/agents/context_compression.py:197-200 | `_MARKER_ESCAPE` append skips the 4M check; 1:1 length-neutral so no amplification, only a >4M-char escape-only input exceeds the cap | cap checks exist at :188-194 and :219-220 only | check cap in the escape branch if strict | backend-developer (nit) |
## Verdict
Pass — both previous blockers (SR-2 mask-stability, SR-4 restore bounds) are fixed and pinned by discriminating negative tests; SR-8 trace cap closed at runtime.py:784-786; AC-1..AC-7 remain green by QA w2 receipts and source read; no migration/forbidden touches; the earlier envelope's unanchorable-blocker gate finding is moot on this revision.
## Untested edges
pytest not executed by this seat; new tests and fallback traces are hand-traced against source, oracle green cited from QA w2 receipt on 20ef33b74 whose product bytes equal 62d321342; escape-only >4M-char input unexercised; `knowledges/` content not diffed (D-10 checked via imports/diff only).
## Ledger-restore re-certification (2026-12-21)
- Verdict: Pass at HEAD f2c390155 (f2c3901556772fdb4756b8e1a8a16d5714a1dbce); the 2026-12-19 conclusions above still hold.
- F-080 source `services/agent-orchestrator/app/agents/context_compression.py` and `runtime.py` are byte-identical to release revision 62d321342 (`git diff 62d321342 HEAD -- <both>` is empty); F-081 feature-brief remains `status: proposed`.
- Checks re-run on HEAD: `python -m ruff check --no-cache app tests` (cwd services/agent-orchestrator) → All checks passed, exit 0; `python scripts/check_layers.py` → OK, 169 files, imports clean, exit 0; report anchors re-read (`context_compression.py` :148, :188-221, :267-283, :307-320; `runtime.py` :751-786 trace cap).
- Artifacts relied on: this 2026-12-19 report, `design/00-design-plan.md`, `dev/05-dev-w1-context-memory.md`, QA w2 receipts cited under Gates cited; relative to 62d321342 only `server.py` (other-module routers/keys) and the AC-7 shipped-keys assertion in `test_context_compression.py` differ, neither changing the F-080 source verdict.
