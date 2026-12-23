---
feature-id: F-107
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-23
---
## Gates cited
- `python -m ruff check app tests` (cwd services/agent-orchestrator, rev 3dc0a445a): exit 0, All checks passed.
- `python scripts/check_layers.py` (repo root, rev 3dc0a445a): exit 0, 232 files scanned, imports clean.
- `pytest tests/test/test_generator_oracle_quota.py -q`, 6-suite generator regression: NOT run by this seat (bash pytest refused by seat grant, `test_runner` not granted); QA wave-2 receipt on 3dc0a445a pending — due at release. QA wave-1 receipt is pre-dev red on 354856511.
## Scope inspected
`app/generator/{coverage.py,oracle_gen.py,scenario.py,__init__.py,case.py,api_test.py,canonical.py}`, `tests/test/test_generator_oracle_quota.py`, feature-brief AC-31..37, design D1-D5, dev wave-1 report, acceptance-map. Diff 6a097671c..3dc0a445a: case/api_test/canonical/scenario untouched; coverage.py additive (`coverage_matrix/1` intact). No sample.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 | high × possible | oracle_gen.py:112-123, :187 | happy scenario walks `list(probe.edges)` (all flow edges) and emits a `When`/`Then` for an edge whose trigger element is absent; default `generate_scenarios` raises `OrphanStepError` on the same model, so constrained chain fabricates a step bound to a non-existent element (AC-9 violated, AC-37) | `python repro_f107.py` (scratch): 2-edge model, Ghost absent → constrained happy has `When ...\|...#textbox:Ghost`; `generate_scenarios` raises OrphanStepError | iterate only trigger-resolvable edges for happy (and exception anchor), reusing the probe's resolvable set | dev |
| B2 | medium × likely | coverage.py:714-727, :875-877 | `_probe_for` has no `edge` branch, so a MISSING edge gets `no_case`; `export_gaps` adds quota gaps first and skips the matrix row on key match, overwriting matrix reason `element_missing` (also `dangling_scenario_ref`) with `no_case`; closed token never reaches `coverage_gaps.json` | `python repro_f107.py`: matrix row `MISSING element_missing` vs gap `edge ... \| no_case \| ('happy',)` | add edge evidence to `_probe_for` (resolves=false ⇒ `element_missing`) or let a specific matrix reason win over quota `no_case` on dedupe | dev |
| B3 | medium × likely | oracle_gen.py:433-439 | `_default_doc` catches bare `Exception` and returns None; `OrphanStepError` is swallowed and every default doc for that flow is dropped → all resolvable edge targets get zero cases, reported only as `no_case` | `python repro_f107.py`: default raised OrphanStepError; after `generate_constrained` case refs = `{'checkout': 3}`, 0 edge cases | catch only the typed orphan/rejected error and emit a gap reason, or let it propagate; no bare `except Exception` | dev |
| R1 | medium × possible | coverage.py:552-559; oracle_gen.py:133-160 | `probe_flow` marks negative/boundary available on an unsupported pattern / unknown input_type, but `_first_rule` derives no sample and emits no scenario → SHORTFALL reason `missing_group`, never `no_boundary_evidence`/`no_pattern_sample` | `python repro_f107b.py`: pattern `^[a-z]{2,4}$` → probe all 4 groups, only default+exception scenarios, gap `missing_group` | align probe availability with sample derivability or carry the probe token into `entry.reason` | dev |
| R2 | medium × possible | coverage.py:338-350 | `_INPUT_TYPES["email"][0]` is a literal mask-placeholder token (bracketed REDACTED_EMAIL text), not an email; an input_type=email happy case carries invalid data (type=email rejects) and no test covers input_type | read coverage.py:338-350; AC-33 test covers required/pattern/maxlength/options only | use a plain synthetic valid email-shaped literal that the masker does not rewrite; add an input_type test | dev |
| R3 | low × possible | coverage.py:759-772 | explicit `test_data["group"]` counts cases whose scenario_id dangles (matrix `MISSING dangling_scenario_ref`) as SATISFIED, gap `missing_groups=()`; intended by D2 union but untested | `python repro_f107b.py`: quota SATISFIED vs matrix MISSING; gap `dangling_scenario_ref ()` | pin report+gap pair with a test | dev |
| R4 | low × rare | coverage.py:766-772 | `observed` and matrix `by_ref` keyed by `item_id` only; cross-kind id collision shares counts and can drop an entry (AC-31) | coverage.py:766-772 | key by `(kind, item_id)` if target id namespaces are not globally unique | dev |

Verdict — Changes-requested: B1-B3 must land (edge filtering, edge gap reason, typed catch); R1-R4 are non-blocking.
## Untested edges
Orphan-edge / partially resolvable flow in `generate_constrained`; input_type field rules; dangling scenario ref with labelled cases; end-to-end acceptance on 3dc0a445a (QA wave-2 pending).
