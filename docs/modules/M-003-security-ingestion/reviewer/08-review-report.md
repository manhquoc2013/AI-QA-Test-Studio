---
feature-id: F-008, F-009, F-010, F-011 (M-003)
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-08
revision: bacbfa297 (judged range b3af67322~1..c4c729122)
---
## Gates cited
- `python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` (cwd `services/agent-orchestrator`) → **exit 0, 94 collected — 93 passed, 1 xfailed, 0 skipped**, receipt `run_call_00_ie3E5lNsRGhmTwfz1vbL8708`, re-read this turn from `qa/07-qa-report-w2.md:30` and its `:200-203` re-verification at `bacbfa297`; per-WO receipts re-read from `dev/05-dev-w1-security-ingestion.md:13`: masker file `run_call_01_UKnLe780RDKkIKlfeyxO1449` → 14 passed, ingestion file `run_call_00_dFUn0GZHfO7Ksy5Ij29T9830` → 79 passed (pre-AC-24, 14+79=93). **Not run by this seat**: the dispatch grant allows git-read-only shell only (no `python`, no `test_runner`); my static recount 14 + 80 = 94 matches the collected count.
- `ai-kit verify --scopes secret_scan --module M-003` (I ran) → exit 0, **failed 0** (2 at the pre-delivery revision), 1 medium `gitleaks-unavailable`; `ai-kit verify --as-gate --module M-003` (I ran) → only blocking finding was this then-missing report, `acceptance_oracle 0 / report_counts_match_map 0 / qa_validation_evidence 0`. The 4 advisory `test-no-production-import` are false positives: `test_secret_masker.py:12-20` and `test_ingestion.py:6-19` import and call the production symbols (the rule matches a literal workspace path, not a Python import).
## Scope inspected
Every hunk of `b3af67322~1..c4c729122`, no sampling: `secret_masker.py` (24 changed lines), `parsers/__init__.py` (+34), the two relocated oracle files (rename+modify), M-003 docs. `git diff --name-only … -- services/agent-orchestrator/app` is exactly those two files; zero diff for `runtime.py`, `intent_router.py`, `chunker.py`, `ingestion/__init__.py`, `security/__init__.py`.
## Work orders
| WO | Verdict | Evidence |
|---|---|---|
| WO-f008-mask | **Pass** | `secret_masker.py:24-34` `_placeholder(token)` renders `"[" + "REDACTED_" + token + "]"`, so the five constants `:37-41` keep byte-identical runtime values; `PLACEHOLDERS` order `:43` unchanged; `mask` `:94-100` / `mask_value` `:103-124` carry no hunk; consumers take values only (`runtime.py:26`, `playwright_binding.py:40`, `test_browser_coder.py:22`) so no call site edits; `secret_scan` failed 0 reproduced. |
| WO-f009-router | **Pass (zero diff)** | `git diff … -- intent_router.py` empty; one-way gate `intent_router.py:45` intact; 4 modes / 2 enabled `:21-23`, `NOT_ENABLED`+phase `:30-39`, `IntentMode(mode)` ValueError `:44`. |
| WO-f010-chunker | **Pass (zero diff)** | `chunker.py` unchanged: `Chunk` `:12-16`, `plan_batches(n, min=15, max=25)` `:57`, payloads `batch_key` `:73-76` / `step_key` `:79-82`; AC-19/`max_batches` correctly absent (M-004 F-013). |
| WO-f011-parsers | **Pass** | Additive only: `parse_source` `parsers/__init__.py:36-48`, `UnsupportedSourceError(Exception)` `:12-25` with `.source_type` `:19-20` (= design `:28`, base included); `parse_text`/`parse_markdown` `:28-33` untouched; both layer packages stay docstring-only; any value including `None` reaches the final `raise` and `{source_type!r}` cannot raise; no `knowledges/` copy, no AutoGen (D-10/D-02). |
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 JWT fixture lost its url-safe branch | low × possible | `tests/test/test_secret_masker.py:26-28` | `_JWT_RE`'s `-`/`_` branch has no committed oracle, so a future regression there stays green | I read the three fixture parts: none contains `-` or `_`; QA w2 §6 measured the sample 92→65 chars at `b3af67322` and proves the product with a scratch probe | restore a url-safe JWT sample | qa-engineer (already QA F-1) |
- Oracle integrity — no producer weakening: `c4c729122` (dev delivery) changes no test file; the range's only test delta is QA's relocation plus 3 new cases (AC-11/AC-22/AC-23) and AC-24's xfail, and the old→new diffs contain **no removed** `assert`/`pytest.raises` line (`REDACTED_`-looking diff text is tool-output redaction, not file bytes; `eyJ` marker count 3 = 3). Next-wave refactor (non-blocking): `_GD1_SOURCES` `parsers/__init__.py:9` feeds only the refusal message while dispatch is the if-chain — derive message and dispatch from one table.
## Verdict
**Pass** on the delivered bytes at `bacbfa297`: all four work orders hold by value, `secret_scan` is green, and the prior round's B1/E1–E3 are closed — AC-19 and AC-24 now carry `due_stage: "release"` plus strict xfail oracles (owners M-004 F-013 / M-002 F-006) instead of a green gate over an unimplemented Must. Release must hold until both land.
## Untested edges
- The exact-file pytest run was not executed by this seat (grant denies `*pytest*`, no `test_runner`); it rests on QA's and the developer's receipts on this revision plus my 94-item static recount.
- `ruff` is installed nowhere (`pyproject.toml` dev extra = `pytest` only) and the gitleaks tier is absent, so style and non-regex secret shapes stay review-only; `parse_source` has no production caller until M-004 (design `:52`), so its refusal path is test-proven only.
