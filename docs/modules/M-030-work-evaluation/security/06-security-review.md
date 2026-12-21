---
feature-id: M-030
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-21
---
# Security Review — M-030 Work Evaluation & Reasoning Policy

## Scope
- Surface: realised diff of `ec6de17a7` (state/evidence) and `326b50948` (20 code/test files: `app/api/{eval_router,scorecard_router,reasoning_router,server}.py`, `app/evaluation/*` + `fixtures/agent-baseline.json`, `app/campaigns/scorecard.py`, `app/evidence/campaign_report.py`, `app/cli/{__init__,eval_run,campaign_run}.py`, `app/agents/{complexity,reasoning_settings,reasoning_calibration,runtime}.py`, `app/settings/registry.py`, oracle tests); reviewed against `security/03-threat-model.md` (SEC-M030-01..05, -C1) and `design/00-design-plan.md`. I executed no code; QA receipts relied on: 17/17 oracle, 102/102 slice, ruff clean.
- Checklist: ASVS 5.0 **Level 2** (V2 auth, V4 validation, V6 crypto/tokens, V8 data protection, V13 business logic, V14 config, V15 files, V16 logging); OWASP Top 10:2025 coverage check (A01, A03, A05, A09, A10 — none newly opened); OWASP GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) LLM05 improper output handling on report/scorecard (LLM01/02/07 not reached: 0 LLM calls, offline).
- Boundaries traced: TB-1 loopback HTTP→token gate; TB-2 request→fixture filesystem; TB-3 fixture/DB→`eval_scorecards` labels; TB-4 DB→report HTML/JSON; TB-5 DB `eval_scorecards`→runtime thresholds; TB-6 preview body→router.
- Out of scope: pre-existing M-017 gate internals (only mount reuse checked), M-028 profile rules beyond effort bounds, git history (no shell), `docs/intel/**` (no canonical intel listed in brief; intel-drift n/a).

## Findings — closure verdicts
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, controls — evidence | Verdict | Owner |
|---|---|---|---|---|---|---|
| SEC-M030-01 | TB-1 | Ungated eval/scorecard routes (CWE-306) | AV:A/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N — Medium if ungated | `server.py:493-494` mounts `eval_router` and `scorecard_router` once each with `Depends(_require_settings_token)`; gate `server.py:233-253` (`WWW-Authenticate: Bearer`, fail-closed on unset token, constant-time compare, non-ASCII refused); `auth_required = token or owns_connection` `server.py:373`; `/reasoning/*` mount `server.py:424`; routes `eval_router.py:70,89`, `scorecard_router.py:32`; oracles `test_eval_harness.py:283-298`, `test_work_scorecard.py:207-213`, `test_reasoning_compat.py:194-196` (401 + zero rows) | **Closed** — no remediation | backend-dev |
| SEC-M030-02 | TB-3 | Secret literal in stored/echoed scorecard label (CWE-532/209) | AV:A/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N — Low | `harness.py:97-110` `_check_label` (strip, ≤64, `contains_secret_literal` → `EvalError("secret_literal")`) applied to all four labels at `harness.py:152-158` before `load_suite` `:155` and any insert; `eval_router.py:33-36` caps labels 64, `:66` masks error; `eval_run.py:105,114,116,122,124` masks every stdout/error line, exit 2 | **Closed** — source-proven (no wave-1 oracle) | backend-dev / QA wave 2 |
| SEC-M030-03 | TB-2 | Path escape through `suite` name (CWE-22/23) | AV:A/AC:H/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N — Low | `fixtures.py:79` `^[a-z0-9][a-z0-9_-]{0,63}$`; `:84-88` `resolve()` + `relative_to(base)` recheck; `:92-94` `is_file`; typed 404 `suite_not_found`; `eval_router.py:61,91` re-validates before bound query; `scorecard_router.py` touches no fixture file | **Closed** — source-proven | backend-dev |
| SEC-M030-04 | TB-5 | Calibrated thresholds from DB score row (CWE-20) | AV:A/AC:H/AT:N/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N — Low | `reasoning_calibration.py:65-71` `_valid_score` rejects bool/non-finite/<0/>1; `:74-88` `execute/fetchone` wrapped, narrow column; `:113-115` clamps t1∈[1,97], t2∈[t1+1,98], t3∈[t2+1,100] (strictly monotonic, never raises); `runtime.py:1054-1072` falls back to `(15,35,60)` when flag false/missing; `reasoning_settings.py:176-193` fail-open `False`; `complexity.py:276-299` consumes `band_thresholds` only through `level_for_score` | **Closed** — source-proven | backend-dev |
| SEC-M030-05 | TB-6 | Unbounded `/reasoning/preview` fields (CWE-20/770) | AV:A/AC:L/AT:N/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N — Low | `reasoning_router.py:27-32` ints `ge=0, le=…, strict=True` (bool → 422); `:37-41` `PreviewSignals` strings `max_length=64`; `:57` closed-set `parse_reason` (`reasoning_settings.py:69-76`); `:67-72` unknown role → `read_profile` `{}` (`profiles.py:379-382`) → no clamp, overrides unchanged; `LE` enters only `factor_caps` | **Closed** — source-proven | backend-dev |
| SEC-M030-C1 | TB-4 | Scorecard/summary content injected into HTML/JSON rendering (CWE-79) | AV:A/AC:L/AT:N/PR:L/UI:R/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N — Medium pre-escape, Low with CSP | `app/evidence/campaign_report.py:203-213` every key/cell via `_scorecard_text`→`_esc` (`app/evidence/campaign_report.py:44-45` `html.escape(..., quote=True)`); `:244` sibling blocks escaped; `:27,219` CSP `default-src 'none'` (`app/evidence/report.py:18`); `:295-301` summary JSON carries numeric scorecard verbatim; `harness.py:275-291` `details_json` whitelist `{suite,version,cases:[{case_id,agent,metrics,passed}]}`; `campaigns/scorecard.py` 11 numeric `summary_json` keys; `fixtures.py:27-28` messages carry case_id/metric name only; invalid setting type → 422 zero rows/audit (`registry.py:459-471`, oracle `test_reasoning_compat.py:313-326`) | **Closed** — scorecard-cell `<script>` assertion owed to QA wave 2 | backend-dev / QA wave 2 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `$` in `SUITE_NAME_RE` admits one trailing `\n` (Python `$` semantics) | Path stays `base/"<name>\n.json"`; `relative_to(base)` passes, `is_file()` false unless operator created such a file; bound query returns empty list. No escape, no injection. | `fixtures.py:79,84-94`, `eval_router.py:91-96` |
| `_usage_blocks` placeholder count built from run ids | Placeholders are literal `?` from count only, ids bound; only a campaign above SQLite variable limit could 500 — same-operator availability, no boundary crossed. Recommendation (code reviewer). | `campaigns/scorecard.py:170-199` |
| `_evidence_block` `Path.is_dir()` on DB-stored `evidence_dir` | Reveals one boolean existence to a token holder who is the local operator and DB owner. | `campaigns/scorecard.py:229` |
| `/reasoning/preview` `reason` still unbounded | Pre-existing M-017 field; `parse_reason` is an O(1) closed-set lookup; not new in M-030. | `reasoning_router.py:44`, `reasoning_settings.py:69-76` |
| `QA_EVAL_FIXTURES_DIR` reachable from HTTP through `load_suite` | Process env fixed at launch, never request data; request supplies only the regex-validated suite name. | `eval_router.py:63`, `fixtures.py:57-61` |

## Must-fix items — None: TB-1..TB-6 reviewed, no Critical/High open, all six controls present in code, no new endpoint, file read/write, SQL sink or outbound path beyond `03-threat-model.md`.

## Residual risks, acceptances and wave-2 test gaps
- **R1/R3 (accept)** — one loopback operator bearer token covers `/eval/*`, `/campaigns/{id}/scorecard`, `/reasoning/*` with no per-project split (`auth_required` false only in the injected in-process seam, `server.py:372-373`); `QA_DB_PATH`, fixture root and report paths rely on same-OS-user ownership (Q-04).
- **R2 (accept, product owner)** — designer constants: `CALIBRATION_SUITE="reasoning_policy"`, heal bands 0.8/0.5, retry→escalation map, calibration formula; no `reasoning_policy` scorecard ships, so `reasoning.calibrated=true` alone keeps `(15,35,60)`; with a valid score band edges stay inside `(8,18,30)..(23,53,90)` and effort remains profile/override clamped.
- **R4 (QA wave 2, non-blocking; controls source-proven)** — add negative oracles: secret_literal/over-length label → typed error + CLI exit 2 and zero rows (SEC-M030-02); `../`/mixed-case/dot suite → 404 `suite_not_found` (SEC-M030-03); NaN/out-of-range/TEXT/`1e309` score rows → default bands, 500 none (SEC-M030-04); preview bool/`10**6` → 422, unknown role → no clamp (SEC-M030-05); `<script>` inside a scorecard key/cell → `&lt;script&gt;` (SEC-M030-C1).

<verdict_envelope>
<verdict>Pass</verdict>
<confidence>medium</confidence>
<structured_summary>
<key_findings><item>SEC-M030-01..05 and -C1 all Closed in realised code with file:line evidence; no Critical/High open; TB-1..TB-6 reviewed; no new attack surface beyond 03-threat-model.md.</item><item>intel-drift: n/a (brief lists no canonical intel).</item><item>Residual acceptances R1–R3 for product owner (shared loopback token, designer calibration constants, Q-04 filesystem trust); R4 wave-2 negative oracles owed by QA (non-blocking, controls source-proven).</item></key_findings>
<artifacts_produced><item>docs/modules/M-030-work-evaluation/security/06-security-review.md</item></artifacts_produced>
</structured_summary>
<blockers></blockers>
</verdict_envelope>
