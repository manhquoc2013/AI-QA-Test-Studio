---
feature-id: M-011 (F-036..F-040)
stage: code-reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-09
---

**Gates cited.** QA w2 `48/48` + M-006 `56/56` + `check_layers` exit 0 run at `1c34d7fe4` (`run_call_00_4g34LBNvuukzaVRjgnQG5389`, `run_call_01_fxVXFctp9rnqsOZgLmG65725`) — **not re-run at `6420cb63f`** (pytest is outside this seat's grant); security review `06-security-review.md` (S1/S2/S4 closed, S3/S6 listed). Oracle files: `git diff 1c34d7fe4..HEAD -- services/agent-orchestrator/tests` is empty — the developer did not touch them.
**Checks I ran** @6420cb63f (real SQLite + `generate_all` on `generator_fixtures`): `B1_SAME_SET binding_status='BOUND' script_path='tests/test_x.py'`; changed `site_hash` → `B1_CHANGED_SET ok` (no IntegrityError); `B2_CLEAN=[]`, orphan step → `orphan_step`×5, empty Then → `empty_then`×5, `_DATA_SLUG=^[a-z0-9_.\-]+$`; determinism 3 flows → 27 files, bytes identical, mtimes unchanged, second run `written=[]`, scripts skip-free; pageclass probe (below).
**Scope inspected.** `git diff 1c34d7fe4..HEAD`: `app/generator/{__init__,case,coverage,scenario}.py`, `app/schemas/test_artifact.py` read in full; `pom_codegen.py` unchanged (empty diff); docs files skipped.

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B3 residual: page class name does not match the emitted module | high × high | `__init__.py:50-56,131-141` | `page_class_for(module)` CamelCases the safe_segment slug; `generate_page_object` derives the class from `_class_identifier(f"{flow_id} page")` — they disagree for any flow name with a space, a diacritic or a leading digit, so every generated test raises ImportError at collection while bind reports bound. Only the fixture's `flow_00_checkout` matches, so the oracle cannot see it. | probe: `Đăng nhập` → imported `AngNhap9a402bdfPage` vs declared `NgNhPPage`; `Thanh toán` → `ThanhToanD4b946ccPage` vs `ThanhToNPage`; `login page` → `LoginPage99819993Page` vs `LoginPagePage`; `123 checkout` → `123Checkout…` vs `Page123CheckoutPage`; all `match=False` | derive the imported class from the same call the emitter uses (or pass the identical page name to both), and add an oracle flow with a space/diacritic name | backend-developer |
| B1 fixed | — | `case.py:198,231,296-329`; `test_artifact.py:96` | — | repro above: bound status + script_path preserved; new story id per site_hash → changed set inserts cleanly | none | — |
| B2 fixed | — | `scenario.py:30,178-190,317-360` | — | repro above; `LINT_CODES` = the closed set, `no_assertion` gone | none | — |
| R1 bind_report vocabulary still disagrees across design D2 / F-040 brief / code | medium × possible | `api_test.py:250-285` | no consumer can switch on `schema`/`threshold`/reason codes | design:29 vs code | designer freezes one shape | engineering-solution-designer |
| R2 `coverage.json` `duplicate_targets_dropped` is always 0 | medium × possible | `coverage.py` render | D4 says `n`; the file hides drops | code vs design:24 | design ruling / drop the field | engineering-solution-designer |
| R3 dead `REASONS` tuple and unused `site_signature` | low | `coverage.py:114-130`; `canonical.py` | misleading constant / unused seam | grep: no caller | delete or wire | backend-developer |
| R4 AC-23 evidence is a stub run; no suite receipt at HEAD | medium × possible | `test_generator_script.py:264-409` | stub playwright + stub page app; the fix's page path is untested end to end | file read; no `6420cb63f` receipt | QA re-runs the 48 nodes on this revision; wave-2 keeps a real-playwright run when the dep exists | qa-engineer |

**Verdict: Changes-requested** — B1 and B2 are fixed on code + repro evidence; B3 remains open for any realistic (space/diacritic) flow name, so the emitted scripts still cannot be collected. Determinism, POM byte-freeze, the one-UNBOUND-skip contract and the untouched oracle all hold.
**Untested edges.** 48-node suite not executed at `6420cb63f` (grant); `pom_codegen.py:116-220` read via diff only (empty diff); `flow_locators` follows model element order (stable per stored SiteModel, not order-independent); no real Playwright run anywhere.
