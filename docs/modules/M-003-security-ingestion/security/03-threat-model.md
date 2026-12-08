---
feature-id: M-003-security-ingestion
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Threat Model — M-003 Security & Document Ingestion

## Scope
Surface: in-process pure functions (masker, router, chunker, parsers) plus the one network egress they feed, `app/llm/adapter.py:112`. Method: model/agent surface → OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); ASVS 5.0 L2 web/API chapters are not reached — GĐ1 exposes no route (`app/main.py:1` "no FastAPI in GĐ1"; grep `@app.`/`APIRouter` = 0 hits), single local user (§13 Q-04). Boundaries traced: B1 prompt/retry-suffix→provider; B2 error text→exception/log; B3 caller `source_type`→parser dispatch→chunker/storage; B4 `route()` phase gate; B5 dependency/import provenance.
B1 evidence: `runtime.py:119-120` masks both sides before any attempt, `:129` rebuilds user text as `mask(masked_user + _retry_suffix(errors))` (mask after concatenation), `:138-139` the adapter receives only `masked_system`/`prompt_user`. Sole egress `adapter.py:112` has one app caller, `runtime.py:138` (grep `.complete(` and `urlopen` = 1 hit each in `app/`); `adapter.py:114-118` drops the request on error so the Authorization header is never echoed.
Out of scope: at-rest/DB encryption, evidence-store retention and log retention (F-008 Out of Scope → §6.3, later phases); the runtime wiring itself (M-004 F-012, read-only here); M-002 DDL enforcement (M-002 F-006).
Frozen vocabulary, checked against code and not re-derived (design D4): `password, passwd, pwd, secret → PASSWORD`; `token, api_key, access_token → API_KEY`; exact `str(key).strip().lower()` at `secret_masker.py:69-77,100-102`, matching the three textual KV rules at `:47-51` so the text and JSON paths agree (§7.1:406). Five placeholders closed at `:23-29`; no sixth (AC-4).
D-10 / ADR-007: `autogen` and `knowledges/` appear nowhere as imports in `services/agent-orchestrator/app` (grep: 4 doc-comment-only hits); `docs/adr/ADR-007-no-autogen.md` Accepted; the runtime is the internal step engine (`runtime.py:3-4`) — satisfied.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| F-1 | B2 | `StepFailed` carries raw error text (`runtime.py:55` `errors[-1][:500]`, `:160` `tuple(errors)`); §7.1/BR-1 also covers error logs (CWE-532) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N / **Low** | model response → Pydantic `str(exc)` `:153` → `errors` → exception message → caller log; precondition: the model emits a secret-shaped string (the user's own secret cannot be there — the prompt entered already masked); no compensating control on this path (`playwright_binding.py:408` masks only the runner log) | build the message from `mask(err)`, or store a pre-masked error tuple | M-004 F-012 |
| F-2 | B1 | `_retry_suffix` truncates to 500 chars at `runtime.py:75` *before* `:129` masks; a cut inside `sk-…`/`ghp_…` can leave fewer than the 8/16 chars `_API_KEY_RE` requires (`secret_masker.py:37-39`), so the fragment ships (CWE-200) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N / **Low** | error text → `_retry_suffix` slice → `mask(...)` → `complete`; same precondition as F-1 | mask each `err` before slicing (and before `:55`), so a truncation can only cut a placeholder | M-004 F-012 |
| F-3 | B3 | `parse_source` (new, AC-22) does not specify non-`str` `source_type`; a natural `source_type.strip().lower()` raises `AttributeError`, not the typed refusal, so a caller catching only `UnsupportedSourceError` crashes instead of refusing (CWE-248) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N / **Low** | caller → `parse_source(None|bytes, text)` → unhandled AttributeError; no compensating control | `isinstance(source_type, str)` guard raising `UnsupportedSourceError(source_type)` | engineering-backend-developer-wave-1 (WO-f011) |
| F-4 | B3 | `UnsupportedSourceError` "names the refused value" by design (D1), reflecting unbounded caller text into a message the ingestion step may log or display (CWE-117) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N / **Low** | `source_type` → message → log/UI; reachable only once a UI passes a file extension | echo `repr()` bounded to 64 chars alongside the GĐ1 set and the phase | WO-f011 |
| F-5 | B1 | No obligation anywhere binds M-004 to `mask_value` for structured payloads, and it has **zero** app call sites today (grep `mask_value(` = self-recursion `:104,107,109` only); a JSON body masked with `mask` on its serialized string misses `"password": "123456"` because the KV rules need `=` (`:47-51`) (CWE-200) | AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N / **Low** (downgraded from Medium: unreachable — today's only outbound strings are `system`/`user`, both `mask`ed at `:119-120`) | latent: no structured payload reaches `complete` yet; becomes a leak the day M-004 sends one | state in M-004 F-012 that every dict/list payload passes `mask_value`; add a serialized-JSON case to AC-6 | M-004 F-012 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Caller passes an unmasked prompt (`test_architect.py:76-83,100-108`) | Enforcing at the single chokepoint is stronger than per-caller discipline; the caller's string never reaches the adapter | `run_step` masks at entry `runtime.py:119-120`; `complete` has one app caller (`:138`) |
| Lean spec `ba/00-lean-spec.md:51` — "no raw secret reaches any persisted or logged string" | Not enforceable and not required: F-008 Out of Scope puts at-rest masking out of GĐ1; the sentence overstates the control (key_findings, analyst) | F-008 brief Out of Scope; `parse_markdown` returns content unmodified (`parsers/__init__.py:9-14`) |
| Secret-named dict **keys** pass through `mask_value` (`:95-105`) | AC-6/F-008-BR-2 mandate keys unchanged for Pydantic shape validity; keys are schema field names, not user data | F-008 AC-6 text; `_KEY_PLACEHOLDER` keys the *value*, `:100-102` |
| `IntentMode` used without `route()` bypasses the phase gate | `route` is a phase guard, not an authorization control: no pipeline or asset exists behind GĐ2/GĐ3 (Q-01); unknown values fail closed | `intent_router.py:44` enum `ValueError`; `_ENABLED_IN_GD1` `:21-23` |
| Unsupported format reached via direct `parse_text` | Passthrough returns the caller's own bytes — no cross-principal boundary (single local user); the residual is garbage batches, an integrity item owned by M-004 | AC-22 names the dispatch as the refusal point (D1); `parsers/__init__.py:9-14` |

## Must-fix items
| ID | Control the design must carry | Client-observable change | Owner / closure oracle |
|---|---|---|---|
| C1 | `mask` before every LLM call, both sides and the retry suffix | none — masked text is what the adapter always received | M-004 F-012: `test_test_architect.py` asserts the recorded `client.calls` carry no raw fragment; sites `runtime.py:119-120,129,138-139` |
| C2 | Closed five-token vocabulary + D4 seven keys, text and JSON paths agreeing | none | `test_secret_masker.py::test_mask_value_recurses_and_preserves_structure` + a `{"password": "123456"}` serialized case (F-5) |
| C3 | Typed refusal before dispatch, fail-closed on any non-GĐ1 value | `parse_source('docx'|'pdf'|'xlsx'|'csv'|'openapi'|'code'|'image'|unknown, t)` raises `UnsupportedSourceError(.source_type)`; `chat`/`markdown` unchanged (AC-22) | WO-f011; QA wave-1 row 11 `test_parse_source_refuses_unsupported_formats`, plus the F-3 `None` case |
| C4 | GĐ1 two-mode gate, no call-site override | `route('sync_and_automate'|'execute_and_heal')` raises `ModeNotEnabledError` naming the phase | `tests/test_ingestion.py:38-43` + an `_ENABLED_IN_GD1` cardinality-2 assertion |

## §7.2 risk matrix — M-003's share
| §7.2 risk | M-003 contribution | Owner of the rest |
|---|---|---|
| Process mồ côi / treo | none — no subprocess or thread in M-003 files | M-005 supervisor (`Child`/timeout/kill) |
| Vỡ JSON khi sinh hàng loạt | `plan_batches` ceiling ≤25 and sum = n (`chunker.py:57-70`); masked retry suffix (`runtime.py:129`) | Pydantic + 2 retries (`runtime.py:35,123,149-153`), M-004 loop |
| Khóa database song song | none — M-003 writes nothing (design plan `:31`) | M-002 WAL / `busy_timeout=5000` / repository |
| Self-Healing sửa sai selector | `route()` refuses the GĐ2/GĐ3 modes in GĐ1 (`intent_router.py:45`) | M-006, GĐ2 — thresholds 0.65/0.85, approval on sensitive tasks |
Confidence: medium — source and configuration read end to end, nothing executed; every control is evidenced by a code path, no runtime probe was run.
