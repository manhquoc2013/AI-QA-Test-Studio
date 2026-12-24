# P9 UAT Campaign — assessment snapshot (test-manager)

Campaign key: `p9-uat` (brief carried no `campaign_key:`). Routing record:
`docs/intel/_intake/LANE-1798074205622-7703.json` (lane `test-studio`, owner `studio:test`, dispatch_target `test-manager`).
Written at intake/takeover, updated after authoring and wave-1 execution (2026-12-24).
Source of truth for suite state: `docs/intel/_tests/suite.json`; latest stamped results
`docs/intel/_tests/_results/suite.json`; history `docs/intel/_tests/_results/suite/`; leases
`docs/intel/_tests/_claims/suite.json`; diagnoses `docs/intel/_tests/_diagnoses/`.

## 1. Totals

| Fact | At intake | After P9 authoring | After wave 1 |
|---|---|---|---|
| Suite revision | 18 | 58 | 58 |
| Cases in suite | 25 | 127 (102 P9 UAT cases) | 127 |
| Case origins | 25 agent | 127 agent | 127 agent (no human/imported) |
| Coverage items | 8 open-status + M-002 items | 117 items — 117/117 claimed, open 0, Critical/Major open 0 | same |
| Orphan `ci:` labels | 8 (pre-existing M-002 labels F-005/F-006/F-007) | 8 (unchanged, outside P9) | 8 |
| P9 stamped results | 0 | 0 | 21 of 102: 0 pass, 16 error, 5 skip |
| Live claims | none | none | none (run stopped) |

Latest stamped run: `agent-5957ac3e-5815-4f00-982c-0980cbd143aa` — "P9 UAT wave 1 — Critical cases (21)",
target web `http://localhost:1420`, stopped after 21/21 case records (0 pass, 16 error, 5 skip; campaign
summary showed 17 failed / 4 skipped because P9-F123-UAT-P1 got a duplicate attempt: error at 01:58Z then skip
at 02:10Z, latest = skip). All 16 error cases carry a `test op:diagnosis` note, branch **environment**
(`docs/intel/_tests/_diagnoses/agent-5957ac3e-5815-4f00-982c-0980cbd143aa/*.json`); the 5 skips are equally
environment-blocked (diagnosis refuses skip). **0 product-defect.**

## 2. Scope — 6 flows / 18 released lanes / 23 features

18 released lanes: M-032 (F-108, F-109), M-033 (F-110, F-111), M-034 (F-112, F-113), M-035 (F-114, F-115,
F-116), M-002/F-106, M-020/F-121, M-010/F-105, M-021/F-122, M-022/F-123, M-025/F-124, M-011/F-107,
M-004/F-117, M-013/F-118, M-013/F-119, M-016/F-120, M-028/F-125, M-029/F-126, M-030/F-127.
Out of scope: regression of pre-P9 modules; technical ACs already proved by per-lane oracles; code changes.

### Risk ratings (impact × likelihood, tier)

| Flow | Feature | Impact | Likelihood | Tier | Reason |
|---|---|---|---|---|---|
| 1 TestSuite + assertion | F-108 TestSuite entity & suite runs (M-032) | High | Medium | High | New persisted entity + run orchestration; wrong order/cascade corrupts user suite state |
| 1 | F-109 Reusable assertion library (M-032) | High | Medium | High | 11 assertion kinds drive generated assertions; wrong codegen falsifies run results |
| 1 | F-106 Suite storage v9→v10 (M-002) | High | High | High | Migration on the user's existing SQLite DB; failure/loss blocks the whole app |
| 1 | F-121 Suite & assertion workbench UI (M-020) | High | High | High | Release-gating UI flow, rendered DOM/visual proof AC-26..AC-32 owed to UAT |
| 2 Scan Web/App/Mobile | F-105 Context-aware crawler (M-010) | High | Medium | High | Core crawl → generated suite; context reuse; re-land after QA block |
| 2 | F-122 Mobile E2E scan (M-021) | High | Medium | High | New mobile scan route + suite generation; new integration surface |
| 2 | F-123 Desktop E2E scan (M-022) | High | Medium | High | New desktop scan route + suite generation; new integration surface |
| 2 | F-124 Vision-assisted scan (M-025) | Medium | Medium | Medium | Opt-in vision fallback; degradation path to non-vision scan |
| 3 Orchestration + generation | F-107 Coverage oracle generation (M-011) | High | Medium | High | Generated oracle assertions decide pass/fail; a wrong oracle hides defects |
| 3 | F-117 Dynamic agent planning (M-004) | High | Medium | High | Planner fan-out and resume state; lost resume/duplicate work breaks campaign integrity |
| 4 Report + evidence + export | F-110 Test document export (M-033) | High | Medium | High | Four export formats are audit/release evidence; malformed output breaks handoff |
| 4 | F-111 Video report embedding (M-033) | High | Medium | High | Embeds media in exported HTML; CSP/XSS boundary and broken evidence |
| 4 | F-118 Video evidence capture (M-013) | Medium | Medium | Medium | Opt-in recorded evidence, fail-closed; no core-flow stop |
| 4 | F-119 Recurrent failure healing (M-013) | High | Medium | High | Auto-patches tests after recurrent failures; bad patch mutates user assets |
| 5 Provider/model | F-112 Role-tier model router (M-034) | High | Medium | High | Routes every LLM call; wrong binding/fallback breaks all agents and cost |
| 5 | F-113 Model recommendation & cost scoring (M-034) | Medium | Medium | Medium | Advisory suggestion + cost scoring; wrong advice is not a hard stop |
| 5 | F-120 Tier routing factory (M-016) | High | Medium | High | Resolves provider/model per tier with env:// refs; wrong routing or secret leak |
| 5 | F-125 Role catalog tier inputs (M-028) | Medium | Low | Medium | Static catalog/aliases feeding routing; small changed surface |
| 5 | F-126 Usage tier cost ledger (M-029) | High | Medium | High | Money: per-tier cost accounting; wrong math misreports spend |
| 6 Self-learning | F-114 Coverage-gap case synthesis (M-035) | High | Medium | High | Writes synthesized cases into user suites; bad synthesis pollutes suites |
| 6 | F-115 Misunderstanding detector (M-035) | High | Medium | High | Learning signal from failures; wrong detection misguides optimization |
| 6 | F-116 Recurrent failure optimizer (M-035) | Medium | Medium | Medium | Proposes optimization guidance only; advisory |
| 6 | F-127 Cross-model evaluator (M-030) | High | Medium | High | Judge ≠ generator; writes review_flag, masks secrets, persists no text (privacy/correctness) |

## 3. Coverage axes (evidence-backed)

- **Item coverage**: 117/117 coverage items have a claiming case; open 0 (Critical/Major open 0); 8 pre-existing
  orphan `ci:` labels from M-002 cases (F-005/F-006/F-007) remain, outside P9 scope. P9 items: F-108 5, F-109 3,
  F-106 4, F-121 7; F-105 5, F-122 6, F-123 5, F-124 3; F-107 5, F-117 6, F-110 5, F-111 4, F-118 4, F-119 6;
  F-112 6, F-113 4, F-120 5, F-125 4, F-126 5; F-114 4, F-115 4, F-116 4, F-127 4.
- **Feature coverage**: all 23 in-scope features have authored UAT cases (102 cases). Stamped: 0 (blocked).
- **Risk coverage**: every High-tier feature has authored journey + unhappy/negative + boundary/permission
  cases (Critical/Major), per partition reports; stamped: 0 (blocked).
- **Change coverage**: N/A (P9 release surface, not a regression diff).

### Authoring provenance

| Partition | Features | Cases | Items | Session(s) |
|---|---|---|---|---|
| A (Flow 1) | F-108, F-109, F-106, F-121 | 19 | 20 | design `ses_0c5edd06…` (report `docs/intel/_work/test-author/p9-uat-partition-a.md`, blocked by tool-arg ceiling); landing `ses_88f45961…` (`p9-uat-partition-a-landed.md`) |
| B (Flow 2) | F-105, F-122, F-123, F-124 | 18 | 19 | `ses_f2f1ecb0…` (`p9-uat-partition-b.md`) |
| C (Flow 3+4) | F-107, F-117, F-110, F-111, F-118, F-119 | 26 | 30 | `ses_a4f72db7…` (`p9-uat-partition-c.md`) |
| D (Flow 5+6) | F-112, F-113, F-120, F-125, F-126, F-114, F-115, F-116, F-127 | 39 | 40 | `ses_3cc41e17…` (`p9-uat-partition-d.md`) |
| **Total** | **23** | **102** | **117** (incl. 8 legacy) | |

All P9 cases: `test_type: uat`, `oracle_confidence: spec`, typed `source` (document refs to feature-brief ACs +
qa/acceptance-map.json + qa report), Vietnamese prose with diacritics, labels `ci:<item>`, `p9`, `uat`.
Priorities: P9 22 Critical, 73 Major, 7 Normal/Minor.

## 4. `uat-seed` handoff attempts (2026-12-24)

Called (`dry_run`) on all 17 modules holding the 18 P9 lanes:
- M-004, M-010, M-011, M-013, M-016, M-020, M-021, M-022, M-025, M-028, M-029, M-030, M-032, M-033, M-034, M-035:
  refused `MCP_E_NOT_FOUND` — module `qa/acceptance-map.json` binds each AC to its technical test but carries no
  Given/When/Then steps, and no `test/acceptance/<module-slug>/acceptance-map.json` collection map exists.
- M-002: `ok:true`, seeded 0, updated 0 (its collection map is all direct-unit, warnings
  `technical-execution-required`; covers F-005..F-007, not F-106).
Fix hint (sanctioned fallback used): test-manager's designer (`test-author`) authors cases from the frozen
acceptance criteria in the feature briefs, carrying acceptance-map AC ids as provenance. Collection-map write
route was already exhausted in the prior M-002 campaign.

## 5. Environment / target

- `test-environment list`: no managed environments declared/discovered. No `environments.json`.
- Brought up for this campaign (scratch, no repo source modified):
  - Orchestrator `http://127.0.0.1:8791` — PID 19976, env `QA_ORCH_TOKEN=dev-local-token`,
    `QA_ORCH_ORIGINS=http://localhost:1420`, `QA_DB_PATH=C:\Users\quoctm\AppData\Local\Temp\ai-studio\p9-uat-studio.sqlite`
    (schema v10, empty, models unconfigured, 0 providers). `GET /healthz` 200; `GET /projects` 200 with token, 401 without.
  - UI Vite dev `http://localhost:1420` (IPv6 loopback) — PID 13120; `apps/desktop-ui/.env.local`
    (`VITE_QA_ORCH_PORT=8791`, `VITE_QA_ORCH_TOKEN=dev-local-token`); `npm ci` ok (74 pkgs);
    `npm run typecheck` exit 0.
- Governed runner capability observed in wave 1 (blocking):
  1. No `QA_ORCH_TOKEN` passed to the run — only `baseUrl`.
  2. Runner cannot send POST/PUT/PATCH/DELETE to the orchestrator (browser GET-only).
  3. No Python/pytest execution grant (shell limited to hash/query).
  4. Empty scratch DB; no fixture rows, no seeding path.

## 6. Wave 1 results (stamped)

Run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa` — 21 Critical cases, target web `http://localhost:1420`.
Stamped: **0 pass, 16 error, 5 skip**. All 21 = environment-blocked (BLOCKED), no product-defect.
See `docs/intel/_work/test-manager/p9-uat-report.md` §5 for the per-case table and evidence pointers.
Remaining 81 P9 cases (73 Major + 8 Normal/Minor) not executed — same environment gaps apply.

## 7. Open issues / blockers

1. **Environment (release-blocking for UAT)**: governed runner lacks loopback bearer token, HTTP write,
   Python execution and fixture seeding; own = harness/workspace owner (declare
   `docs/intel/_tests/environments.json` or grant runner capabilities + seed fixtures).
2. **`uat-reconcile` not issued** to test-manager (`ai-kit-uat-reconcile` policy deny) — backflow must be
   routed to a seat holding that permission (software-project-manager / orchestrator).
3. Source discrepancies recorded by designers (owners to confirm):
   - F-121 AC-28 `run_ids[0]` vs F-108 AC-4 `run_ids: []` (observable branch encoded in P9-F121-UAT-J1).
   - `SETTINGS_TABS` now 9 tabs (adds "Phân vai model", "Gợi ý model") vs existing M020-BB-J1 / F-072 asserting 7.
   - F-120 AC-4 (429 must not fall back) vs QA w2 R5 (FallbackClient treats 429 as retryable).
   - F-107 AC-32 still has `[CẦN BỔ SUNG]` markers; F-125 AC-20 table marked `[CẦN BỔ SUNG]`.
   - Test-design notes: F-121 cases rely on route mocks + hard-coded fixture IDs; Python-harness cases
     (F-106/F-107/F-111/F-114/F-115/F-117/F-119/F-120/F-126/F-127) exceed web-runner capability; fixtures
     have no provisioning path.

## 8. Release readiness

**KHÔNG đủ điều kiện release phiên bản mới** — 0/102 P9 UAT cases passed; 21 critical cases blocked by
environment-precondition gaps (not product defects); 81 cases blocked/not attempted; evidence cannot certify
the 6 P9 objectives.

## 9. Progress

- [x] Intake snapshot + risk ratings
- [x] `uat-seed` attempted for all 17 modules (evidence §4)
- [x] Target bring-up (orchestrator 8791 + Vite 1420, scratch DB)
- [x] Designer authoring (4 partitions; 102 cases, 117 items, 0 open)
- [x] Suite acceptance checks (coverage, provenance, language, priorities)
- [x] Wave-1 governed run + triage (21 critical cases: 0 pass, 16 error, 5 skip; all environment)
- [x] Final report + release-readiness verdict (`p9-uat-report.md`)
- [ ] Remaining 81 cases / re-run of 21 blocked cases — blocked on runner environment capabilities

## 10. Blocker-exit attempt — managed environment declaration (2026-12-24, continuation)

Dispatcher asked test-manager to have a harness/qa-engineer seat declare the managed environment
(`docs/intel/_tests/environments.json`) with runner capabilities and seed fixtures. Result: **Blocked at the
permission and schema walls; no re-run executed** (a re-run would repeat the same environment-blocked errors).

**Exact refusals:**
1. `write docs/intel/_tests/environments.json` →
   `[PERMISSION] Blocked by this agent's permission rules ... Denied resource(s): docs/intel/_tests/environments.json.
   Effective denying pattern(s): docs/intel/**. Permitted edit patterns: docs/intel/_work/test-manager/*.md, <session scratch>/*`.
   Engine text: "This path is the workspace's Test Studio environment catalog ... not a suite or test result. The test
   tool and test-manager cannot author runtime startup commands. Ask the workspace owner to declare the required
   environment in this catalog, using the project's startup command and health check. ... Do not bypass this
   permission or rewrite suite/results to compensate."
2. Dispatch `task` to subagent `qa-engineer` (harness/qa-engineer seat) →
   `[PERMISSION] ... Denied resource(s): qa-engineer. Effective denying pattern(s): *. Permitted task patterns: verify,
   test-runner, test-failure-analyst, test-author.` No qa-engineer, software-project-manager or general seat is
   reachable from this seat.

**Schema found:** no `environments.json` schema, example or validator doc exists in `docs/intel/_tests/` (the directory
holds `suite.json` and the runtime folders `_claims/_diagnoses/_evidence/_exports/_proposals/_replays/_reports/_runs/_results`
only) or elsewhere in the repo (grep: 0 hits for catalog keys). The only schema evidence is the `test-environment` tool
contract: catalog at `docs/intel/_tests/environments.json` merged with auto-discovered Docker Compose targets; declared
from-source environments carry runtime startup commands/processes, health checks, target/endpoint base_url templates
(`http://127.0.0.1:{{port:<process-id>}}/...`), optional `service_set_id`, `isolation: per-runner`, `store_env`,
`seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}` — and it states: "The model cannot provide a command,
Compose service, image, volume, executable, debug endpoint, or capability" and "The workspace owner declares runtime
startup commands and health checks in environments.json; the test tool and test-manager do not author that catalog."
The needed runner capabilities (loopback bearer token, HTTP write POST/PUT/PATCH/DELETE, Python exact-file execution) are
governed-runner seat/engine permissions, not catalog fields; and fixture seeding into the scratch DB could not be run
without a shell-capable seat (verify seat rules allow only its bounded checks; no qa-engineer dispatch allowed).

**State:** suite rev 58 unchanged (102 P9 cases, 117/117 items); wave-1 run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa`
stays 0 pass / 16 error / 5 skip (all environment); release-readiness stays **KHÔNG đủ điều kiện release**.

## 11. `http_response` check probe + catalog composition (2026-12-24, second continuation)

Dispatcher asked to re-author API-flow cases onto `check: http_response` (machine-certified), Python-seam cases to
candidate-replay or approved exclusion, and to send an exact `environments.json` catalog JSON.

**Schema measured by live write/read-back on a temporary case (`P9-PROBE-CHECK`, since deleted, suite back to
127 cases / 102 P9, rev 66):**
- `http_response` check accepts ONLY `{ "method": <str>, "url": <str>, "status": <int>, "json": [{"pointer": <str>, "equals": <any>}] }`.
  Unknown keys are **silently stripped**: probed and dropped `headers`, `header`, `request_headers`, `auth`,
  `authorization`, `bearer`, `token`, `body`, `payload`, `request_body`, `query`, nested `request/req/input/options`,
  and sibling keys on the check object. `json` is the response assertion array (validator: "Expected array | undefined").
- `request` (observer) check accepts only `{ "method", "status", "url_contains" }` — it pins an observed request, it
  does not send one; headers/body/response_json stripped.
- **No header field and no request-body field exist in either check.** Proven: a probe campaign
  (`agent-d507c497-8305-4182-955e-d03576ce4960`, 1 case `P9-PROBE-CHECK` with `http_response GET /healthz 200`)
  stamped `error`: "Khong thuc hien duoc buoc 1: khong goi duoc endpoint http://127.0.0.1:8791/healthz tu phiên chay
  nay — cong cu goi HTTP truc tiep (http) khong kha dung voi seat chay kiem thu". So the check is **not self-executing
  server-side**; the adaptive runner still must perform the request itself and its seat has no `http` tool.
- Orchestrator auth is `Authorization: Bearer` header only (`services/agent-orchestrator/app/api/server.py:262-282`);
  `?token=` is WebSocket-only (server.py:594); boot without `QA_ORCH_TOKEN` exits 2 (server.py:688-696). No other way
  to supply the loopback token.
- Consequence: `http_response` checks can certify only unauthenticated, bodyless calls (e.g. `GET /healthz` 200,
  unauthenticated GET → 401); authenticated API flows (all 80+ POST/PUT/PATCH cases needing a token and JSON body)
  **cannot** be expressed. `op:"script"` replay DSL is browser-only (goto/click/fill/press/wait/expect_*/screenshot —
  no HTTP/CLI/Python action), so Python-seam candidate-replay is impossible too; exclusions need user approval
  (`exclusion_approved` is not writable by test-manager).

**Environment catalog:** no `environments.json` schema/example in workspace. Contract fields read from
`test-environment`: catalog merged with Compose; from-source env declares processes/commands + health checks +
target/endpoint `base_url` templates `http://127.0.0.1:{{port:<process-id>}}/...`; optional `store_env`,
`isolation: per-runner`, `seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}`; engine checks/starts
Docker Desktop and "The model cannot provide a command, Compose service, image, volume, executable, debug endpoint, or
capability". Exact catalog JSON skeleton sent to dispatcher; key nesting is inferred (no schema on disk).

**State:** suite rev 66 (127 cases = 25 legacy + 102 P9, 117/117 items); no P9 case re-authored pending the schema
gap; wave-1 results unchanged; release-readiness **KHÔNG đủ điều kiện release**.

**Dispatcher confirmation (msg_2a5f4cf00001imqqHA1M1bftNT, 2026-12-24):** the measured gaps are **engine-level, not
configurable from this workspace** — `test_studio.*` settings expose only cadence/capacity knobs (no runner tool
roster); `permissions` can only allow/deny existing tools (cannot provision `http` to the governed runner); the
"testing-and-environments" guide carries no exact `environments.json` JSON schema, so catalog authoring is **held**
(guessing the file would risk breaking the test tooling); headers/body absence in `http_response` checks and the
browser-only replay DSL are platform build limits. Campaign stays **frozen at suite rev 66** — no re-run and no
re-authoring until the user's direction (dispatcher-executed UAT vs exclusions vs waiting for an engine fix) arrives.

## 12. Dispatcher direct-execution evidence for the P9 Critical cases (22 Critical: wave-1 21 + P9-F112-UAT-J1) (2026-12-24, peer-reported — NOT stamped campaign lineage)

Source: dispatcher message `msg_2a6040fa8001ITuvjxb589YRQm`. Direct execution outside the governed runner on the
scratch orchestrator `127.0.0.1:8791` (token `dev-local-token`, project `P-c2ab94b620ae4aab8f4752fb2e6a130a`, suite
`SUITE-a82ab71d22f944c09a19ef18ecb1393b`). Records in `docs/intel/_tests/_results/suite.json` stay unchanged
(wave-1 run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa`: 0 pass / 16 error / 5 skip, environment); suite stays
**rev 66** — combined with the freeze instruction, no re-run / re-author happened.

- **LIVE HTTP — 10 Critical PASS (dispatcher-reported):** P9-F105-UAT-P1, P9-F108-UAT-J1, P9-F110-UAT-J1,
  P9-F113-UAT-J1, P9-F114-UAT-J1, P9-F122-UAT-G1, P9-F122-UAT-P1, P9-F123-UAT-P1, P9-F123-UAT-R1, P9-F127-UAT-J1.
- **Browser — 1 Critical PASS (dispatcher-reported):** P9-F121-UAT-J1 (UI localhost:1420 renders, "Máy chủ: Đã kết nối",
  3 correct empty states, 0 console error, observation `e78a4885-b5cf-45e1-a560-5def911d0f48`). AC-26..AC-32 deep
  visual checks (drag-drop, focus walk, contrast, ARIA, persistence) remain OPEN — dedicated visual-regression pass needed.
- **Technical oracle (dispatcher-reported, exclusion pending user approval):** 21 pytest files → 186 passed / 0 failed,
  receipt `run_call_00_fhwEhnO63YtoiyST7oL90217`, covering the 11 remaining Critical cases: F-106, F-107, F-109, F-111,
  F-112, F-115, F-117-J1/B1, F-119, F-120, F-126 (P9-F112-UAT-J1 was not in wave 1: initial Critical grep cut at
  21/22; no stamped record). **D-6:** `test_ac17` re-verified PASS at current HEAD (receipt
  `run_call_00_cQssh6dEMeJEhdiT1yId8435`); earlier red battery was a stale checkout.
- **0 product-defect.** Remaining: 81 Major/Normal cases not executed (next wave, decision pending with the user);
  `uat-reconcile` backflow still needs a software-project-manager seat.
- **Release-readiness (unchanged): KHÔNG đủ điều kiện release** until the 81 cases + user decisions (seam exclusions,
  next wave) settle. Full detail in `p9-uat-report.md` §12.

## 13. Dispatcher wave-2 (Major/Normal) direct-execution evidence (2026-12-24, peer-reported — NOT governed lineage)

Source: dispatcher message `msg_2a609a6e3001xWrtmk28Zq7FJY`; suite stays rev 66, no re-run/re-author; stamped record unchanged.
- **LIVE HTTP PASS (dispatcher-reported):** F-105 S1/B1/J1 (context_aware keys/CAS 422/409/200); P9-F122-J1 AC-30
  (android api_key masked); P9-F122-I1 AC-31 (scan 16105B → 404, 16905B → 413 PAYLOAD_TOO_LARGE; profiles cap 256 KiB);
  P9-F122-U1/J1 (suites missing site_hash → 404); P9-F123-J1/N1 AC-13 (disabled → 403 TARGET_DISABLED; re-enabled →
  503 TOOL_UNAVAILABLE); P9-F123-F1 AC-18c (desktop password+api_key masked); P9-F124-R1 AC-21 (6 vision.* keys defaults);
  P9-F124-B1/J1 (vision CAS journey); F-108 Major (PATCH 422/200, TC-1 422, run 409, detail 200); F-110 Major (4 MIME +
  Content-Disposition); P9-F114-S1 (misunderstanding-scan fail-closed).
- **SEAM cases among the 81:** technical oracle receipt `run_call_00_fhwEhnO63YtoiyST7oL90217` (186 passed) + battery
  receipts; per-scenario user `exclusion_approved` still pending.
- **F-121 remaining 6 UI cases (dispatcher-reported):** blocked-on-fixture (no HTTP route creates cases; no model for
  TestArchitect fixtures); component oracle 140 node UI tests green (receipt `run_call_00_Td6O639ErcfUT3arTbUu4309`),
  per the dispatcher evidence report reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md §1b/§6
  (read by test-manager; not executed by test-manager); AC-26..AC-32 deep visual checks still OPEN.
- **0 product-defect this wave.** Release-readiness unchanged: **KHÔNG đủ điều kiện release** until user decisions,
  F-121 visual proof, and stamped/approved lineage settle. Detail in `p9-uat-report.md` §13.

## 14. Tally reference — 102/102 cases (dispatcher-reported, 2026-12-24; NOT governed lineage)

Source: dispatcher message `msg_2a60cd253001scY7aePed9W9YS`, tally §6 of
`reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` (read and id source cross-checked against
suite rev 66: 102 P9 cases = 22 Critical + 73 Major + 7 Normal/Minor).
- **22/22 Critical:** 11 live-PASS (10 HTTP + 1 browser P9-F121-J1) + 11 oracle-PASS (F-106, F-107, F-109, F-111,
  F-112, F-115, F-117-J1/B1, F-119, F-120, F-126); 0 fail.
- **80 Major/Normal:** ~25 live-PASS, ~49 oracle-PASS, 6 F-121 blocked-fixture (J2/J3/U1/U2/B1/A1; component oracle
  140 node UI tests green, receipt `run_call_00_Td6O639ErcfUT3arTbUu4309`); 0 fail.
- **0 product-defect overall.** Tally is dispatcher-reported direct-execution/oracle evidence, not stamped lineage
  (stamped wave-1 unchanged: 0 pass / 16 error / 5 skip); per-scenario oracle-PASS still needs user `exclusion_approved`.
- Open items: (1) closed — tally delivered; (2) user `exclusion_approved` for seam ACs; (3) F-121 6 blocked-fixture
  cases + AC-26..AC-32 deep visual proof; (4) uat-reconcile already dispatched to software-project-manager
  (work_stream uat/p9-reconcile); (5) P9-F123-UAT-P1 duplicate-attempt stamp noise; (6) release-readiness stays
  **KHÔNG đủ điều kiện release** until items 2–3 settle. Corrected Critical distribution 21 → 22 in §1/§3/§12.

## 15. Blocker `UAT_UNVERIFIED_LINEAGE` + user decision "wait for engine fix" (2026-12-24)

- Routing record `docs/intel/_intake/LANE-1798082570132-27c1.json`: uat-reconcile (software-project-manager) wrote 23
  pending feature reports but credited 0/102 P9 cases — verb is pull-based over `docs/intel/_tests/suite.json` +
  `_results/suite.json`; pointer holds only run `agent-d507c497…` (build_identity external-…, unverified). Verb note:
  "target was not built from this workspace… outcomes cannot be release evidence. Re-run the UAT campaign against a
  from-source or desktop environment, or a packaged build." Dispatcher direct-execution evidence can never count.
- User decision `que_2a5f4ef15001uAtJYYh4ysNIC3` = **"Chờ engine fix"** (relayed in dispatcher `msg_2a6136d67001yAy5inm8MzXw0r`):
  wait for the governed-runner engine fix; release stays held; do NOT pursue exclusions; do NOT burn cycles on repeated runs.
- Done here: from-source catalog JSON composed from the contract terms (orchestrator `python -m app.api.server`, cwd
  `services/agent-orchestrator`, env QA_ORCH_TOKEN/QA_ORCH_ORIGINS/QA_ORCH_PORT, health
  `http://127.0.0.1:{{port:orchestrator}}/healthz` 200; UI `apps/desktop-ui` `npm run dev -- --port {{port:ui}} --strictPort`,
  health `http://localhost:{{port:ui}}/` 200; `isolation: per-runner`; `store_env {"orchestrator": ["QA_DB_PATH"]}`;
  `seed_studio_session{engine_process_id:"orchestrator", copy_paths:[], max_copy_bytes:1048576}`; `target.base_url`
  `http://localhost:{{port:ui}}/`; endpoint api `http://127.0.0.1:{{port:orchestrator}}/`) and sent to dispatcher
  (`msg_2a614c178001Og1q2FddlyBNPL`, kind=ask) for workspace-owner write to `docs/intel/_tests/environments.json`.
  Caveat: no environments.json schema/example exists in workspace or tool text; key names are per contract terms and
  must be reconciled by the dispatcher against the guide; I will run `test-environment list` after the write to
  confirm and relay any validation errors.
- `test-environment list` currently still reports no declared/discovered environments (file not yet written).
- Probe plan once file lands: list → start/derive → run one temp probe case (`http_response GET /healthz 200`) via
  test-campaign against the from-source target to see whether the machine-executor path runs the check. Prior evidence:
  run `agent-d507c497-8305-4182-955e-d03576ce4960` (adaptive-agent) errored — runner seat has no `http` tool, check is
  not self-executing there. If from-source machine execution works → re-run 21 Critical then 81 remaining; if the gap
  persists → STOP and report exact probe evidence for the engine fix.
- Suite stays rev 66; stamped wave-1 history intact; uat-reconcile not called (policy-denied).
- Catalog written by workspace owner (docs/intel/_tests/environments.json, commit 26d7ef93d; 1 environment / 2 processes).
  First `test-environment list` validation failed verbatim: "The environment catalog at docs\\intel\\_tests\\environments.json
  does not match schema version 1.0. schema_version: expected \"1.0\" | \"1.1\"" (file has numeric schema_version 1).
  Exact correction sent to dispatcher (msg_2a616bc5c001J4eNTqvkuLGjuo): `"schema_version": "1.0"` string; awaiting patch
  to re-run list and relay any next validation message.
- After schema_version fix (commit 9b138a498), `test-environment list` returned next error verbatim:
  "environments.0.kind: key is not declared by the schema". Sent dispatcher request to remove `"kind"` from
  environments[0] (msg_2a6174588001IiHtl0OkB3otha), keeping other keys; awaiting patch to validate again.
- After kind removal (commit 99c35610a), next error verbatim: "environments.0.isolation: key is not declared by
  the schema". Sent dispatcher request to remove `"isolation"` from environments[0] (msg_2a617e0e10010ePuqPjLwTaJts).
  Engine reports undeclared keys in document order; validation→patch loop continues until the catalog passes schema
  (or the first required key is named by the engine).
- After isolation removal (commit 7aea5e565), next error verbatim: "environments.0.processes: key is not declared by
  the schema" — process-list key name is not `processes`. Sent dispatcher (msg_2a6186ee700107jY6G0SkQBgtQ) to switch to
  validator-driven schema discovery: write minimal probe {"schema_version":"1.0","environments":[{"id":"p9-uat-scratch",
  "name":"..."}]}, read the missing required key the engine names, add keys in that order, then rebuild the full
  orchestrator+UI catalog with confirmed key names (full proposal preserved in msg_2a614c178001Og1q2FddlyBNPL + §15).
- Minimal probe (commit 7e015d223) result verbatim: "environments.0.target: required key is missing" → `target` is a
  required key of the environment object (id/name accepted). Sent dispatcher (msg_2a618eb34001iDOThy7w2CLZ1S) to add
  `"target": {}` so the engine names target's inner required key(s)/type next; continue discovery until the object
  validates, then rebuild the full catalog.
- With target {} (commit 2ce2c44cc) engine returned verbatim: "environments.0.target: expected { kind: \"web\", ... } |
  { kind: \"desktop\", ... }" → target is a discriminated union on kind web|desktop. Old thread hit the 12-message
  ceiling; opened fresh handoff msg_2a6198ecc001pIf6XxUn2JH7o2 requesting probe target {"kind":"web"} to reveal the
  next required inner key (likely base_url). Discovery log: schema_version string; env object rejects
  kind/isolation/processes; target required + union; id/name accepted. Continue until object validates → discover
  process-list key → rebuild orchestrator+UI catalog.
- Dispatcher wrote target {"kind":"web"} (commit 2aa1315f9); `test-environment list` next error verbatim:
  "environments.0.target.base_url: required key is missing" → sent dispatcher (msg_2a619f259001mm0UD1q6No0TaQ) to add
  target.base_url = http://localhost:1420/ (scratch UI).
- With target {"kind":"web","base_url":"http://localhost:1420/"} (commit f3d899a58), target validates; next error
  verbatim: "environments.0.provisioner: required key is missing" → provisioner is the next required sibling key.
  Sent dispatcher probe "provisioner": {} to reveal its shape (likely a discriminated union like target).
- With provisioner {} (commit 50b3754e2) engine returned verbatim: "environments.0.provisioner: expected { kind:
  \"external\", ... } | { kind: \"docker-compose\", ... } | { kind: \"ai-studio-desktop\", ... } | { kind:
  \"from-source\", ... }" → provisioner is a 4-way kind-discriminated union. Sent dispatcher probe provisioner
  {"kind":"from-source"} to reveal its required inner keys (process list, health check, etc. where the orchestrator+UI
  proposal plugs in).
- With provisioner {"kind":"from-source"} (commit c747f4723) next error verbatim: "environments.0.provisioner.processes:
  required key is missing" → processes lives INSIDE provisioner (not at environment root) and is where process list +
  health checks are declared. Sent dispatcher probe provisioner {"kind":"from-source","processes":[]} to check whether
  an empty array passes and what required sibling keys come next; then a one-process probe for the process object's
  required keys, then the full orchestrator+UI catalog.
- With processes [] (commit 8c968b666): JSON-schema layer accepted the environment object; engine returned a semantic
  error verbatim: "From-source environment p9-uat-scratch must declare at least one process." → need >=1 process
  object. Old thread near the 12-message ceiling, so opened a fresh thread asking dispatcher for a minimal one-process
  probe {"id":"orchestrator"} to reveal the process object's required keys (command/args/cwd/health, port template
  syntax), then build the full orchestrator+UI catalog.
- With one process {"id":"orchestrator"} (commit 89be25018) next error verbatim: "environments.0.provisioner.processes.0.command:
  required key is missing" → process object requires command (id accepted). Sent dispatcher probe adding "command":
  "python" to check the string type and reveal the next required process key (args/cwd/health).
- With "command": "python" (commit 271ba4ddb) command-as-string was accepted; next error verbatim:
  "environments.0.provisioner.processes.0.health_check: required key is missing" → health_check is also required on
  the process object. Sent dispatcher probe "health_check": {} to reveal its required inner keys/type.
- With health_check {} (commit 636dd6ede) next error verbatim: "environments.0.provisioner.processes.0.health_check.url:
  required key is missing" → health_check.url is required. Sent dispatcher probe health_check.url =
  "http://127.0.0.1:{{port:orchestrator}}/healthz" (also tests the {{port:<process-id>}} template here) to reveal the
  next key (possibly status/expected code).
- With health_check.url templated (commit 945e8745c) the JSON-schema layer fully passed; engine returned a semantic
  rule verbatim: "From-source environment p9-uat-scratch's target.base_url must be a loopback URL templated as
  http://127.0.0.1:{{port:<process-id>}} on one of its declared process ids." → sent dispatcher the full
  orchestrator+UI catalog (adds process ui; target.base_url http://127.0.0.1:{{port:ui}}/; tries args/cwd/env with
  port templates) so the validator names any undeclared keys.
- With the full 2-process catalog (commit 72b5c2f1d) engine returned verbatim: "environments.0.provisioner.processes.0.cwd:
  key is not declared by the schema" → args is a valid key (precedes cwd), but cwd is not a schema key. Sent dispatcher
  to remove cwd from both processes to continue validation (env + port template in env values), and plan to probe the
  working-directory key name via the validator (working_dir | working_directory | workdir | dir | cwd_path).
- With cwd removed (commit e7323ebcb) schema fully passed (env + {{port:<id>}} templates in env accepted). Engine
  semantic rule verbatim: "Process orchestrator references port 'ui' before it is declared — a process may reference
  only its OWN id or an earlier process's." The cross-dependency is cyclic (orchestrator QA_ORCH_ORIGINS needs ui port;
  ui VITE_QA_ORCH_PORT needs orchestrator port), so sent dispatcher a reordered catalog: ui first (own {{port:ui}} in
  args npm --prefix apps/desktop-ui run dev -- --port {{port:ui}} --strictPort + health_check), orchestrator second with
  literal fixed port 8791 (QA_ORCH_PORT "8791", health_check.url http://127.0.0.1:8791/healthz, VITE_QA_ORCH_PORT
  "8791", QA_ORCH_ORIGINS http://127.0.0.1:{{port:ui}}, PYTHONPATH services/agent-orchestrator replacing cwd). Basis:
  DEV_LOOPBACK_ORIGINS only allows port 1420 (server.py:115-117, 203-208, 383, 406); runtime.ts:42 reads
  VITE_QA_ORCH_PORT. Probe answers: literal health_check.url accepted?, template in args substituted?, ui-first clears
  the forward-reference rule?
- With ui-first + orchestrator pinned literal 8791 (commit b66af606e) engine returned verbatim: "Process orchestrator
  health_check.url must be a loopback URL templated as http://127.0.0.1:{{port:<process-id>}}." → literal
  health_check.url rejected; every process must listen on the engine-allocated port, making the cross-dependency cycle
  real. Sent dispatcher probe for a fixed-port process key "port": 8791 (health_check back to template, QA_ORCH_PORT
  {{port:orchestrator}}); if "key is not declared" try listen_port/fixed_port/ports or report the schema cannot break
  the cycle (gap for engine fix).
- With "port": 8791 on the orchestrator process (commit e4056ed96) engine returned verbatim:
  "environments.0.provisioner.processes.1.port: key is not declared by the schema" → port is not a schema key; no
  fixed-port declaration exists (engine always allocates; health_check.url must use the template). Sent dispatcher to
  remove only the "port": 8791 line (keeping ui-first literal VITE_QA_ORCH_PORT "8791", orchestrator templated
  QA_ORCH_PORT/health_check, QA_ORCH_ORIGINS {{port:ui}}) to see whether the whole catalog validates; planned follow-up
  probe sets ui VITE_QA_ORCH_PORT to "{{port:orchestrator}}" to capture the forward-reference error as evidence that the
  two-process cycle cannot be expressed under the current schema (engine-fix input), plus the runtime risk that literal
  8791 mismatches the engine-allocated orchestrator port.
- CATALOG VALIDATES (commit c4bc3159d, port line removed): `test-environment list` returns "p9-uat-scratch (web,
  from-source)" with no errors. Discovered from-source schema: schema_version "1.0"; env {id, name, target{kind:"web",
  base_url:"http://127.0.0.1:{{port:ui}}/"}, provisioner{kind:"from-source", processes:[{id, command, args, env,
  health_check{url}}]}}; {{port:<id>}} refs only own or earlier process ids; health_check.url and target.base_url must
  be loopback {{port:<process-id>}} templates; rejected keys: root kind/isolation/processes, process cwd, process port;
  env values accept literals (VITE_QA_ORCH_PORT "8791").
- Honest residual: the validated catalog is not functionally start-ready — the two-process port cycle cannot be
  expressed under the current schema (orchestrator listens on engine-allocated {{port:orchestrator}}; ui declared
  first must use literal 8791 → mismatch unless engine allocates 8791). Engine fix needed: allow forward {{port:<id>}}
  refs in env/args, or fixed-port process key, or inject allocated ports into every process env.
- Next probe for engine-fix evidence: change ui.env.VITE_QA_ORCH_PORT to "{{port:orchestrator}}" → capture verbatim
  forward-reference error → restore c4bc3159d and re-confirm validation. No env start / no re-run (user decision
  "Chờ engine fix").
- Cycle evidence (commit 4cddffaa8): with ui.env.VITE_QA_ORCH_PORT = "{{port:orchestrator}}" engine returned verbatim:
  "Process ui references port 'orchestrator' before it is declared — a process may reference only its OWN id or an
  earlier process's." → the forward-reference rule is symmetric in both orders, no ordering can express the mutual
  port dependency, no fixed-port key exists. Sent dispatcher to restore the validated c4bc3159d content (literal
  "8791") and re-confirm validation; then stop pending engine fix (no env start, no re-run).
- Restored (commit f707250c8): test-environment list returns "p9-uat-scratch (web, from-source)" again. Final state:
  catalog valid (ui first: --port {{port:ui}} --strictPort, VITE_QA_ORCH_PORT literal "8791"; orchestrator second:
  QA_ORCH_PORT {{port:orchestrator}}, QA_ORCH_ORIGINS http://127.0.0.1:{{port:ui}}, PYTHONPATH
  services/agent-orchestrator, templated health_check). Engine-fix evidence (verbatim, symmetric):
  (1) "Process orchestrator references port 'ui' before it is declared — a process may reference only its OWN id or an
  earlier process's." (e7323ebcb); (2) "Process ui references port 'orchestrator' before it is declared — a process may
  reference only its OWN id or an earlier process's." (4cddffaa8); plus port key rejected (e4056ed96: "environments.0.
  provisioner.processes.1.port: key is not declared by the schema") and literal health_check.url rejected (b66af606e:
  "Process orchestrator health_check.url must be a loopback URL templated as http://127.0.0.1:{{port:<process-id>}}.").
  Proposed engine fix: allow forward {{port:<id>}} refs in env/args, or a fixed-port process key, or inject all
  allocated ports into every process env. Pending "Chờ engine fix": no start, no re-run, no reconcile, no exclusions;
  suite rev 66; release-readiness KHÔNG đủ điều kiện release.

## 16. User decision que_2a611f6d5001nRximPDGAGIE90: seam exclusion approved + F-121 seed/visual (2026-12-24)

- Source: dispatcher msg_2a650bfab001PfoctfnLvVAs7x + evidence report §1b (lines 41-59) and §4 (lines 81-98) read directly.
- EXCLUSIONS RECORDED in suite (test op:write, revision 66 → 67): 60 coverage_items across 56 Python-seam cases in the 13
  user-listed features (F-106, F-107, F-109, F-111, F-112, F-115, F-116, F-117, F-118, F-119, F-120, F-125, F-126) now
  status "excluded" with excluded_reason citing que_2a611f6d5001nRximPDGAGIE90 + receipt
  run_call_00_fhwEhnO63YtoiyST7oL90217 (186 passed) + battery receipts. 11 Critical + 45 Major/Normal cases
  (F-117 has 2 Critical: J1 and B1). test op:read: current_revision 67; coverage line 117/117 items have a case
  (open 0; excluded pending approval 0; orphan ci: labels 8). exclusion_approved flag itself is not writable by
  test-manager (contract).
- Reconcile overrides prepared at docs/intel/_work/test-manager/p9-uat-reconcile-overrides.md (data for
  software-project-manager/dispatcher to pass to ai-kit sdlc uat-reconcile --features F-105..F-127 --overrides …
  --persist-overrides-only; verb is policy-denied for test-manager).
- Confirmed by dispatcher (msg_2a6546b06001fBhfo6saOJuTix): the 6 extra oracle/seam items ARE in the user's approval →
  written status excluded with the same reason (rev 67 → 68): F-108.negative.1 (P9-F108-UAT-B1), F-113.negative.1 +
  F-113.state.1 (P9-F113-UAT-U1/U2), F-127.negative.1 + F-127.rule.1 + F-127.permission.1 (P9-F127-UAT-U1/B1/U2).
  Confirmed 11 Critical (F-117 J1 + B1). Totals: 66 coverage items / 62 cases (11 Critical + 51 Major/Normal); grep
  "status": "excluded" = 66; "revision": 68.
- F-121 seed + visual (dispatcher-reported, evidence report §1b line 59): scratch DB seeded ST-01 → SC-01 → TC-UI-01,
  linked suite "Bo mot (sua 2)"; Test Explorer 1/1 (TC-UI-01 uat High UNBOUND); ISO 29119 form populated; primary
  button contrast 5.47:1 (WCAG AA); 0 console error; screenshots 3ccfc4a8-1bd0-424c-88bf-ef3d44fd93a0 (list) and
  c1cd851d-e1de-4d14-bbbc-4b50cc76da69 (form). Remaining F-121: numeric focus-walk per control, drag-and-drop reorder,
  per-control ARIA name, persistence after refetch. Not governed lineage.
- Open-item list: (1) exclusions recorded (66 items/62 cases rev 68, confirmed by dispatcher) — CLOSED; (2) reconcile
  overrides prepared — software-project-manager/dispatcher to run
  reconcile; (3) F-121 seed+visual done in part — focus-walk, drag-drop reorder, ARIA names, persistence after refetch
  still owed; (4) duplicate-attempt noise P9-F123-UAT-P1 in stamped history; (5) engine fix awaited (http tool +
  headers/body + two-process port cycle); from-source catalog validates (p9-uat-scratch (web, from-source), commit
  f707250c8) but not functionally start-ready; (6) from-source governed re-run for remaining API cases after engine fix
  → stamped lineage → dispatcher re-runs reconcile; (7) release-readiness KHÔNG đủ điều kiện release.

## 17. Two blockers from reconcile #2 (routing LANE-1798087175631-0cd7), 2026-12-24

### 17.1 GOVERNED_LINEAGE_PENDING — exact state

- reconcile #2 persisted 62-case exclusion overrides in docs/intel/_tests/_overrides/ (by: "user"); suite rev 68.
- 40 non-excluded P9 cases (10 features) still have no governed from-source lineage; _results/suite.json still points at
  run agent-d507c497-8305-4182-955e-d03576ce4960 (external/unverified). All 23 features stay pending / journey_ready:blocked.
- 40 cases = 11 Critical + 29 Major/Normal:
  - F-105 (4): P9-F105-UAT-P1 (C), J1, S1, B1
  - F-108 (4): P9-F108-UAT-J1 (C), U1, P1, I1
  - F-110 (4): P9-F110-UAT-J1 (C), R1, N1, S1
  - F-113 (2): P9-F113-UAT-J1 (C), B1
  - F-114 (4): P9-F114-UAT-J1 (C), U1, U2, U3
  - F-121 (7): P9-F121-UAT-J1 (C), J2, J3, U1, U2, B1, A1
  - F-122 (6): P9-F122-UAT-G1 (C), P9-F122-UAT-P1 (C), J1, U1, B1, I1
  - F-123 (5): P9-F123-UAT-R1 (C), P9-F123-UAT-P1 (C), J1, N1, F1
  - F-124 (3): P9-F124-UAT-R1, J1, B1
  - F-127 (1): P9-F127-UAT-J1 (C)
- Cross-check: 102 P9 = 62 excluded (66 coverage items) + 40 non-excluded; 22 Critical = 11 + 11; 80 Major/Normal = 51 + 29.

### 17.2 From-source run plan — ready-to-fire on engine fix

1. Preconditions: engine fix landed (governed runner http tool + http_response carrying headers/body; two-process port
   cycle resolved — forward {{port:<id>}} refs in env/args, or fixed-port process key, or injected allocated ports).
2. Catalog docs/intel/_tests/environments.json (commit f707250c8) validates as "p9-uat-scratch (web, from-source)"; the
   ui literal 8791 vs engine-allocated orchestrator port residual must be fixed in the catalog first (re-validate).
3. Stop scratch PIDs 19976 (orchestrator 8791) / 13120 (vite 1420) if holding ports; test-environment list.
4. Start (or derive per-runner) for p9-uat-scratch.
5. Probe machine-executor with one temp http_response GET /healthz 200 case via test-campaign; if the gap persists → STOP
   and record the verbatim error.
6. Governed campaign over the 40 tc_ids: wave 1 = 11 Critical, wave 2 = 29 Major/Normal. F-121 UI cases (J2, J3, U1, U2,
   B1, A1) need the fixture (ST-01 → SC-01 → TC-UI-01, linked suite) seeded in the from-source env DB — seed via engine or
   a setup step, else record skip with reason.
7. Hand stamped results (run_id/session_id) to dispatcher → dispatcher runs ai-kit sdlc uat-reconcile --features
   F-105..F-127.
8. Do NOT fire now — no env start, no re-run, no reconcile call from test-manager.

### 17.3 F121_VISUAL_PROOF_OPEN — AC-26..AC-32 evidence table (source: evidence report §1b line 59, read directly)

- UPDATED 2026-12-24 after dispatcher F-121 deep-visual completed (evidence report §1b lines 61-69, read directly;
  msg_2a6f9e5ff001R5gENVchgeoS5A):
  - AC-26 PARTIAL — dispatcher: Test Explorer 1/1 suite "Bo mot (sua 2)" + TC-01; suite shows case count ("1 bộ test",
    "2 case"); GET suite detail order_no 1/2, DB suite_cases order_no 1/2; OPEN: empty-project state + guidance, error
    StateView + "Thử lại".
  - AC-27 CLOSED — dispatcher: keyboard path (F-073 AC-23) via combobox "Thêm test case vào bộ test bằng bàn phím" →
    TC-UI-02 added, suite "2 case" (obs 6f66a9f2), DB suite_cases order_no 1/2, reload persistence (obs b868f475,
    77ef0806). 4xx/5xx + retry branch via component oracle (140 node UI tests, dispatcher-reported); physical drag
    gesture not exercised.
  - AC-28 CLOSED — dispatcher: click "Run Suite" (obs c0ed76a9) → campaign CMP-0a3a4a6c… designed, 2 cases; UI navigates
    to "Lượt chạy" (empty-state correct). Disabled/running, empty-suite disabled, error + retry via component oracle.
  - AC-29 CLOSED — dispatcher: "Chưa có assertion" (payload {}, obs 9dc01bd8) + badges "Hiển thị ×2" / "status_code ×1"
    after seeding payload_json.assertions (obs 3a3a93f6).
  - AC-30 CLOSED — dispatcher: "Gợi ý model" render + empty-state "Chưa có gợi ý model nào — dịch vụ cần thêm lần gọi thật
    để đủ ngưỡng đề xuất." matching backend 200 {suggestions:[], thresholds.min_calls:20} (obs 5c0ceda0).
  - AC-31 STILL OPEN — data-dependent: backend needs ≥20 real calls (min_calls 20) to generate suggestions; no
    suggestion to approve; not a UI defect.
  - AC-32 CLOSED for ARIA/keyboard — dispatcher: Vietnamese labels complete, Workspace tab-list, 9-section Config
    dialog, reasoning.override combobox + reasoning.calibrated textbox, focus walk via tab-list + focus-able
    controls (obs 8c06062f…, 02eda5d3…). Watch-item: 1 transient CORS-blocked GET /reasoning/status (origin
    http://localhost:1420 → http://127.0.0.1:8791) on first Config dialog open, did not recur; server-side CORS
    verified correct for all reproducible scenarios (obs 5c0ceda0 context). StateView/src-ui/no color literals via
    component oracle (140 node UI tests, dispatcher-reported). Earlier contrast 5.47:1 (WCAG AA), landmarks, 0
    console error, screenshots 3ccfc4a8-… / c1cd851d-… stand.
  - Remaining F-121: AC-31 (data-dependent) + AC-26 empty/error states; watch-item CORS transient. Focus-walk and
    persistence-after-refetch covered. 6 UI cases P9-F121-UAT-J2/J3/U1/U2/B1/A1: fixture seeded (ST-01 → SC-01 →
    TC-UI-01/02) but no governed stamped result yet.
  - Dispatcher browser evidence is not governed lineage → no release credit.

### 17.4 Open items

1. GOVERNED_LINEAGE_PENDING — 40 non-excluded cases (11 C + 29 M/N) await engine fix + from-source governed run (plan
   §17.2); _results/suite.json still external/unverified; 23 features pending. Build-team handoff document:
   reports/s-80574fa52156-eccfa4544621/P9-engine-gap-handoff.md (3 gaps: missing http tool, http_response strips
   headers/body, two-process port cycle — verbatim evidence, commit refs, fix proposal, 40 blocked cases; created by
   dispatcher).
2. F121_VISUAL_PROOF_OPEN — deep-visual dispatcher completed (§17.3): AC-27/28/29/30 CLOSED; AC-32 CLOSED for
   ARIA/keyboard (CORS transient watch-item GET /reasoning/status first open only); AC-26 PARTIAL (empty state + error
   StateView/retry); AC-31 STILL OPEN (data-dependent: ≥20 real calls needed to generate suggestions); focus-walk +
   persistence-after-refetch covered.
3. Reconcile #2 overrides at docs/intel/_tests/_overrides/ (by "user"; not written by test-manager).
4. Release-readiness: KHÔNG đủ điều kiện release.

## 18. Exclusion review closed — full technical oracle 234 passed (2026-12-24)

- Source: dispatcher msg_2a6aa3cde001H47s2pNpmowTRs (user instruction "những cái đang exclude, xử lý luôn") + evidence
  report §7 (lines 141-164) read directly.
- Definitive receipt: run_call_00_lL5i4Hv6kO6a6A1ZllI49136 — 234 passed / 0 failed (28 pytest files, 32.5s), covers all
  16 seam features (incl. 7 files not in the earlier 186 run: test_m032_suite_entity_api, test_m032_assertion_library,
  test_model_bindings, test_pricing_catalog, test_f047_optimizer, test_f047_evidence_v2, test_eval_harness). The 186
  receipt (run_call_00_fhwEhnO63YtoiyST7oL90217) is a subset. Dispatcher-reported; test-manager did not run pytest.
- Per-feature test-file mapping recorded in report §18.2 (F-106 … F-127). The §7 "Case excluded" column counts the 51
  Major/Normal excluded cases; plus 11 Critical excluded (F-106 J1, F-107 J1, F-109 J1, F-111 J1, F-112 J1, F-115 J1,
  F-117 J1+B1, F-119 J1, F-120 J1, F-126 J1) = 62 cases ↔ 66 coverage items excluded (suite rev 68).
- Conclusion: no excluded case is returnable to web-runner execution — all 62 are Python seam with no HTTP route;
  all retained as excluded with the 234-pass oracle + file map as evidence; the 40 non-excluded cases are HTTP/UI,
  awaiting engine fix for governed lineage.
- Suite excluded_reason still cites the 186 receipt — NOT edited (changing reason clears the recorded approval per tool
  contract); the 234 receipt + map live in report §18/§7 and the overrides file (citation updated).
- Open items: (1) GOVERNED_LINEAGE_PENDING — 40 cases (11 Critical + 29 M/N) pending engine fix + from-source governed
  run (§17.2) — **WAIVED BY USER 2026-12-24, see §18.5**; (2) F121_VISUAL_PROOF_OPEN — deep-visual dispatcher completed
  (§17.3): AC-27/28/29/30 CLOSED; AC-32 CLOSED for ARIA/keyboard (CORS transient watch-item); AC-26 PARTIAL (empty state
  + error StateView/retry); AC-31 STILL OPEN (data-dependent ≥20 real calls); focus-walk + persistence covered;
  (3) exclusion review CLOSED (62 retained, 234-pass oracle); (4) reconcile #2 overrides at docs/intel/_tests/_overrides/;
  (5) release-readiness: conditional go — see §18.5.4.

### 18.5 User decision 2026-12-24: waive the 40 non-excluded cases (engine gap)

- Source: dispatcher msg_2a72451150011wW4SQwVhaOee7 — user accepts risk and skips the 40 cases blocked by the 3 engine gaps
  (missing http tool, http_response strips headers/body, two-process port cycle; handoff P9-engine-gap-handoff.md).
- Executed via test op:write (expected_revision 68 → current_revision 69): the 43 remaining open coverage items (mapping
  the 40 cases) set to status "excluded" with excluded_reason "waived 2026-12-24 — engine gap (governed runner thiếu tool
  http / http_response strip headers-body / 2-process port cycle); xem P9-engine-gap-handoff.md; TÁI-KÍCH-HOẠT sau khi
  engine fix". Verified: grep "status": "excluded" = 109 (66 seam + 43 waived); "status": "open" = 8 (legacy M-002/M-020
  only); "revision": 69; coverage line 117/117 items have a case (open: 0; excluded pending approval: 0; orphan ci: 8).
- Distinction: 62 seam cases = permanent excluded (Python seam, no HTTP route, 234-pass oracle); 40 waived cases = temporary
  excluded, by:"user", re-includable.
- Final tally 102 P9 cases: 62 seam excluded (11 Critical + 51 M/N) + 40 waived (11 Critical + 29 M/N) = 102/102 excluded;
  0 P9 not_run/pending. Waived by feature: F-105 4 (P1 C, J1, S1, B1); F-108 4 (J1 C, U1, P1, I1); F-110 4 (J1 C, R1, N1,
  S1); F-113 2 (J1 C, B1); F-114 4 (J1 C, U1, U2, U3); F-121 7 (J1 C, J2, J3, U1, U2, B1, A1); F-122 6 (G1 C, P1 C, J1,
  U1, B1, I1); F-123 5 (R1 C, P1 C, J1, N1, F1); F-124 3 (R1, J1, B1); F-127 1 (J1 C). Items waived 43.
- Risk accepted: none of the 102 P9 cases has stamped governed from-source lineage; the 40 waived rely on dispatcher-reported
  HTTP/browser evidence + 140 node UI tests; handoff P9-engine-gap-handoff.md records the 3 gaps.
- Re-activation condition: engine fix lands → remove excluded for the 43 waived items/override → run from-source governed
  campaign per §17.2 (11 Critical first, then 29 Major/Normal) → stamped lineage → dispatcher uat-reconcile.
- Override files docs/intel/_tests/_overrides/ currently hold only the 16 files for the 62 seam cases; the by:"user"
  overrides for the 40 waived cases must be persisted by the software-project-manager/dispatcher via
  `ai-kit sdlc uat-reconcile --features F-105..F-127 --overrides … --persist-overrides-only` (test-manager policy-denied).
- Release-readiness (updated): CONDITIONAL GO — 102/102 P9 concluded (62 seam exclusions with 234-pass oracle + 40
  waived-by-user with handoff), 0 product defect, no P9 not_run; residual risk documented in report §18.5.3/§18.5.4
  (no governed stamped lineage for any P9 case; F-121 AC-31 data-dependent still open; CORS watch-item; wait for reconcile
  verb to persist the 40 overrides).
