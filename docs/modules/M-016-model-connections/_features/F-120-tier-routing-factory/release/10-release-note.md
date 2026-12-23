# Release note — F-120

Release revision: 1626faf24ea339523c4bef4b65507bb32ffd1cdd

## Known defects

| Stage | Code | Defect | Red check | Request | Reviewing task | Recorded by |
|---|---|---|---|---|---|---|
| engineering-qa-engineer-wave-2 | SEAT_MUTATION_SHARED_TREE | [seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`) ... charged to this seat (mode=shadow). The report qa/07-qa-report-w2.md holds Pass on the merits at revision 1626faf24ea339523c4bef4b65507bb32ffd1cdd with no product defect (battery 70/70, ledger 21/21, ruff exit 0, check_layers exit 0, 23/23 acceptance-map rows; F-120 app/tests tree byte-identical to 0b62bb130). Next action: the project manager defers this known seat-mutation defect and continues the M-016/F-120 lane to release. | seat-mutation shared-tree emission gate — Pass emission refused on this seat for docs/intel/_run-claim.json; no failing test or check on revision 1626faf24 | — | ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709 | ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b |

## Stage verdicts

| Stage | Verdict | Performed | Completed |
|---|---|---|---|
| engineering-business-analyst | Pass | dispatched | 2026-12-23T01:53:52Z |
| engineering-solution-designer | Pass | dispatched | 2026-12-23T02:31:12Z |
| engineering-qa-engineer-wave-1 | Pass | dispatched | 2026-12-23T02:48:55Z |
| engineering-backend-developer-wave-1 | Pass | dispatched | 2026-12-23T07:52:49Z |
| engineering-code-reviewer | Pass | dispatched | 2026-12-23T11:58:32Z |
| engineering-qa-engineer-wave-2 | Changes-requested (known defects) | dispatched | 2026-12-23T12:00:09Z |

## Gate receipts

- engineering-code-reviewer: code-reviewer session ses_33408e21792b6610e6968560e1a8bfb2a5db381e84cd1582bf217ad5b791b389 on 1626faf24ea339523c4bef4b65507bb32ffd1cdd
- engineering-qa-engineer-wave-2: qa-engineer session ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709 on 1626faf24ea339523c4bef4b65507bb32ffd1cdd
- white-box gate: ran, green — pytest services/agent-orchestrator/tests/test/test_llm_tier_routing.py services/agent-orchestrator/tests/test/test_llm_factory.py services/agent-orchestrator/tests/test/test_model_bindings.py

## Recommendations

None recorded.
