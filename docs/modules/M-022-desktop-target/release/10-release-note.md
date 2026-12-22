# Release note — M-022

Release revision: 1da95b660b65388a506c4fac1d0d3411bb3af38f

## Known defects

None blocking.

Non-blocking:
- AC-8 schema literal drift: the F-079 brief literal (`SCHEMA_VERSION == 7`,
  no `_LADDER >= 8`) predates repo schema v9; operative invariant "F-079 adds no
  migration" holds (schema stays 9, no new ladder step).
- Live `agent-desktop` binary not exercised in this environment; adapter behavior
  verified via fixture envelopes, injected `tool_probe`, and stubbed
  `_run_allowlisted`.

## Stage verdicts

| Stage | Verdict |
|---|---|
| engineering-business-analyst | Pass |
| engineering-solution-designer | Pass |
| engineering-qa-engineer-wave-1 | Pass |
| engineering-backend-developer-wave-1 | Pass |
| engineering-qa-engineer-wave-2 | Pass |
| engineering-code-reviewer | Pass |

## Gate receipts

- `python -m pytest tests/test/test_target_desktop.py tests/test/test_target_desktop_evidence.py -q`
  (cwd `services/agent-orchestrator`) → **18 passed**.
- `python -m pytest tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py -q`
  (cwd `services/agent-orchestrator`) → **15 passed**.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) →
  **All checks passed!**
- `python scripts/check_layers.py` (repo root) → **OK — 203 file(s) scanned, imports clean**.

## Recommendations

- Amend the F-079 AC-8 literal (`SCHEMA_VERSION == 7` → current v9 wording; keep
  "no migration added") to remove spec drift.
- Exercise the adapter against a real `agent-desktop` binary on a supported desktop OS
  when available; note Windows non-PE `tool_probe` placeholder mapping.
