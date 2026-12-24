# P9 UAT partition A — landing status

- Landed: 2026-12-24, via `test` op:"write" in small payloads (2 coverage batches + 19 single-case writes).
- Suite revision after landing and verification read: **58** (127 test cases in suite; coverage `117/117 items have a case (open: 0, of which Critical/Major: 0)`; 8 orphan `ci:` labels pre-existed from other partitions).
- Existing cases preserved on every write (provenance lists 126 pre-existing cases preserved; `deleted 0`). No M002-/M020-/other P9 case was modified.
- Note: the design file `p9-uat-partition-a.md` holds summaries only (no verbatim AC strings), so expected results were reconstructed from the cited feature briefs' AC "Then" clauses (verbatim), acceptance maps and QA reports, matching the design's tc_id / item_id / priority / technique / thresholds. Case titles and "Machine check" details follow the design report.
- Deviation: coverage item `F-108.state.1` keeps the designed id but carries `dimension: "state"` (design prose labelled it "negative/error-guessing") so the item_id `<feature>.<dimension>.<n>` stays consistent.

## Items -> cases

| item_id | tier | tc_id | priority |
|---|---|---|---|
| F-108.journey.1 | Critical | P9-F108-UAT-J1 | Critical |
| F-108.state.1 | Major | P9-F108-UAT-U1 | Major |
| F-108.negative.1 | Major | P9-F108-UAT-B1 | Major |
| F-108.permission.1 | Major | P9-F108-UAT-P1 | Major |
| F-108.integration.1 | Major | P9-F108-UAT-I1 | Major |
| F-109.journey.1 | Critical | P9-F109-UAT-J1 | Critical |
| F-109.negative.1 | Major | P9-F109-UAT-U1 | Major |
| F-109.rule.1 | Major | P9-F109-UAT-B1 | Major |
| F-106.journey.1 | Critical | P9-F106-UAT-J1 | Critical |
| F-106.negative.1 | Major | P9-F106-UAT-U1 | Major |
| F-106.state.1 | Major | P9-F106-UAT-B1 | Major |
| F-106.integration.1 | Major | P9-F106-UAT-I1 | Major |
| F-121.journey.1 | Critical | P9-F121-UAT-J1 | Critical |
| F-121.gui.1 | Major | P9-F121-UAT-J2 | Major |
| F-121.journey.2 | Major | P9-F121-UAT-J3 | Major |
| F-121.negative.1 | Major | P9-F121-UAT-U1 | Major |
| F-121.negative.2 | Major | P9-F121-UAT-U2 | Major |
| F-121.permission.1 | Major | P9-F121-UAT-U2 | Major |
| F-121.state.1 | Major | P9-F121-UAT-B1 | Major |
| F-121.nfr.1 | Major | P9-F121-UAT-A1 | Major |

All 19 cases: `test_type: "uat"`, `oracle_confidence: "spec"`, `source.kind: "document"`, labels `["ci:<item_id>", "p9", "uat"]`. Nothing left unlanded.
