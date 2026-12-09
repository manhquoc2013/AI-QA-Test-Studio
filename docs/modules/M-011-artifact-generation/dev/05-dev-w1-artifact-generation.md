# M-011 dev wave 1 — blocker fix (S1-PO injection, B3 page-class bind)

Revision: HEAD `6420cb63f` + working-tree change (2 files, +72/−17). Supersedes the wave-1 record for these two blockers; the eight WO-gen-* deliveries stand.

## Work orders delivered
WO-gen-script → `implemented` (this revision: B3 class derivation + S1-PO page-object escaping). WO-gen-case / -canonical / -coverage / -scenario / -api / -hook / -gate → `implemented`, unchanged, re-measured green.

## Files changed
- `app/browser/pom_codegen.py`: new `page_object_class()` (the one derivation `generate_page_object` calls), `string_literal()`/`_docstring_literal()` (benign value keeps historical `"..."` / `"""..."""` bytes; `"`, `\`, C0/C1, U+2028/2029 go through `repr`); locator role/name/selector, class docstring and `goto(url)` routed through them; `assert_no_injected_nodes(tree)` runs after `ast.parse` (S1-PO).
- `app/generator/__init__.py`: `page_name_for()` is the single page name; `page_module_for()` = `identifier(safe_segment(...)_page)` so written stem = imported stem; `page_class_for(flow_id)` = `page_object_class(page_name_for(flow_id))` — the emitter's own call (B3); the page loop passes that identical `page_name` to `generate_page_object`.

## Tests owed to the test seat (QA oracle; I did not edit it)
- `tests/test/test_generator_script.py` (AC-20/AC-22): crafted accessible name ⇒ page-object AST imports only `playwright`, no `os`/`__import__` Name, benign golden byte-identical.
- `tests/test/test_generator_module_gate.py` (AC-21/AC-29): add an oracle flow with a space/diacritic; assert every generated script's `from pages.X import Y` resolves to a `pages/X.py` declaring `Y`.

## Build, lint, typecheck
- `pytest` 8 × `tests/test/test_generator_*.py -q` → **48 passed, 48 total**, exit 0 (receipt `run_call_00_NSTcQ0pDXfTuVsCPdEIA6726`).
- `pytest tests/test_pom_codegen.py tests/test_browser_coder.py tests/test_test_architect.py -q` → **56 passed, 56 total**, exit 0 (receipt `run_call_00_5wYvd7N34FFnFu8Cw1bc2413`).
- `python scripts/check_layers.py` at repo root → `check_layers: OK — 54 file(s) scanned, imports clean`, exit 0.
- Probe `python <scratch>/probe_blockers.py` (cwd `services/agent-orchestrator`) → `RESULT: PASS`: benign output byte-identical to HEAD (6 fixtures); hostile name/role/selector/docstring stay inert string data, one import `playwright.sync_api`, 0 forbidden Names; 50/50 scripts import their page file's declared class; `Đăng nhập`→`NgNhPPage`, `Thanh toán`→`ThanhToNPage`, `login page`→`LoginPagePage`, `123 checkout`→`Page123CheckoutPage`; 10 QA-fixture flows unchanged.
- `python -m ruff` absent (dev extra not installed): Python lint unverified here — CI owns it. Pyright diagnostics clean after the last edit.

## Data and contract changes
`none` — benign emitted bytes unchanged, no schema or stored state.

## Method
Design D6 already required escaping + `assert_no_injected_nodes`, and AC-21 freezes `generate_page_object`'s benign bytes: so I escaped only unsafe values rather than dropping locators, and made the class name one shared derivation instead of a second CamelCase. Rejected: drop-with-reason (loses the locator), folding diacritics in `_class_identifier` (breaks the M-006 `test_generator_script.py:142` golden replace).

## Open risks
`pages` importability at pytest runtime is unchanged/unproven end-to-end (owner qa-engineer); `ruff` absent (owner CI).
