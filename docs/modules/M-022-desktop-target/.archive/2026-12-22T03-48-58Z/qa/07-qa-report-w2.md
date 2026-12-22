---
verdict: Pass
stage: engineering-qa-engineer-wave-2
status: complete
wave: 2
module: M-022
inputs: [docs/intel/_intake/TRI-1797910185029-78ae.json]
---

# M-022 Desktop App Target — QA Wave 2 Report

Revision verified: `1da95b660b65388a506c4fac1d0d3411bb3af38f`.

## Verification battery

| # | Command (cwd `services/agent-orchestrator` unless noted) | Result |
|---|---|---|
| 1 | `python -m pytest tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q` | **18 passed** (exit 0) |
| 2 | `python -m pytest tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py -q` | **15 passed** (exit 0) |
| 3 | `python -m ruff check app tests` | **All checks passed!** (exit 0) |
| 4 | `python scripts/check_layers.py` (repo root) | **OK — 203 file(s) scanned, imports clean** (exit 0) |

`qa/acceptance-map.json`: 12/12 criteria `pass` at the same revision.

## AC result table

| AC | Feature | Test file | Result |
|---|---|---|---|
| AC-1 | F-078 | `test_target_desktop.py` | pass |
| AC-2 | F-078 | `test_target_desktop.py` | pass |
| AC-3 | F-078 | `test_target_desktop.py` | pass |
| AC-4 | F-078 | `test_target_desktop.py` | pass |
| AC-5 | F-078 | `test_target_desktop.py` | pass |
| AC-6 | F-078 | `test_target_desktop.py` | pass |
| AC-7 | F-078 | `test_target_desktop.py` | pass |
| AC-8 | F-079 | `test_target_desktop_evidence.py` | pass |
| AC-9 | F-079 | `test_target_desktop_evidence.py` | pass |
| AC-10 | F-079 | `test_target_desktop_evidence.py` | pass |
| AC-11 | F-079 | `test_target_desktop_evidence.py` | pass |
| AC-12 | F-079 | `test_target_desktop_evidence.py` | pass |

## Independent probes

| Probe | Observation |
|---|---|
| Missing binary on `act` | `TOOL_UNAVAILABLE` (503), **0 spawn** |
| Non-existent path returned by `tool_probe` on `snapshot` | `TOOL_UNAVAILABLE` (503), **0 spawn** |
| `TargetCore.act` after `targets.enabled` revoked | `TARGET_DISABLED` (403) with **0 spawn** |
| `STALE_REF` / other-project boundary ordering | Boundary checks run before opt-in/spawn; other-project snapshot/ref → `STALE_REF` 409, 0 spawn |
| Secret masking | API key → `[REDACTED_` + `API_KEY]`, password → `[REDACTED_` + `PASSWORD]` in envelope/evidence/error paths |
| App log hygiene (AC-11) | Logs contain metadata only (`snapshot_id`, node count, `truncated`/`complete`, error code); no raw `nodes`/`ui_tree` |

## Non-blocking observations

- **AC-8 spec drift:** the literal criterion states `SCHEMA_VERSION == 7` / no `_LADDER`
  entry `>= 8`, but the repo is already at schema v9. The operative invariant
  "F-079 adds no migration" holds: schema stays 9, no new ladder step. Recommend a brief
  wording amendment (owned by business-analyst).
- **`TargetCore.act` gate tightening:** the opt-in gate also covers `android`/`ios`.
  Mobile regression `test_target_adapter_core.py` + `test_target_mobile_evidence.py`
  remains green (15 passed).
- **Live `agent-desktop` binary unavailable** in this environment; adapter behavior is
  exercised through fixture envelopes, injected `tool_probe`, and stubbed
  `_run_allowlisted` only.

## Verdict

**Pass** — 18/18 desktop target and evidence oracles pass, mobile/core regression
suite (15) stays green, ruff and `check_layers` clean; all AC-1..AC-12 verified at
`1da95b660b65388a506c4fac1d0d3411bb3af38f`.
