---
feature-id: M-017
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11T00:00:00Z
---
# Security review — M-017 Adaptive Reasoning (review, revision `e5c19ab83c98`)

## Scope
Revision: **`e5c19ab83c98`** (`refs/heads/main` = HEAD, read from `.git/refs/heads/main`); the working tree is docs-only, so HEAD bytes are the reviewed bytes. Diff `cff7cf7f6` over `services/agent-orchestrator/app/{agents/complexity.py,agents/reasoning_settings.py,agents/runtime.py,llm/adapter.py,llm/factory.py,api/reasoning_router.py,api/server.py,storage/migrations.py}` (+ M-020's `GET /projects`), read at HEAD. Checklist: OWASP ASVS 5.0 **Level 2** (Validation & Business Logic, API & Web Service, Authorization, Data Protection, Security Logging & Error Handling, Configuration), cited by chapter name — I hold no verified copy; OWASP GenAI LLM Top 10 **2026** ([source](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/)); Top 10:2025 as coverage check. This seat executes nothing (no shell): every grading is read-traced, closure oracles stay with the owner. Out of scope: provider effort semantics (ADR-017), M-015's store/masker contracts, TLS/keyring (platform), supply chain (no dependency change in this diff; no advisory feed held — a gap, not a pass).

Boundaries: **TB-1** client→`/reasoning/*` (`server.py:327` mount →`:173-193` gate →`reasoning_router.py:53-130`); **TB-2** `ReasoningSettingsStore.put`→`SettingsStore.put`; **TB-3** `run_step`→`adapter.py:159-179`; **TB-4** client attribute→`declared_efforts`→wire; **TB-5** `ReasoningTrace`→trail; **TB-6** env→per-attempt suppression.

## Control status
| Control | Status | Evidence at `e5c19ab83c98` |
|---|---|---|
| TB-1 | closed, TM-4 Low open | one gated mount `server.py:327`; `_require_settings_token` `:173-193`; constant-time `:163-170`; fail-closed on unset token `:184-187`; `grep CORSMiddleware` → 0, so no cross-origin read |
| TB-2 | closed | `reasoning_settings.py:178-182` refuses, then `super().put`; `store.py:172-215` one `write_tx` (`:213`), CAS `:184-185`, row `:188-196`, audit `:197-210`, `updated_by`/actor `:195` |
| TB-3 | closed | `runtime.py:326-333` (explicit vs scaled base), `:373-381` call, `:369` trail; `adapter.py:167-170`; base from binding `factory.py:139-145` |
| TB-4 | closed | `complexity.py:170-183` — bare string `:174-176`, non-iterable/bool `:177-178`, intersect `LEVELS` `:183`; present-but-empty no fall-through `:195-200`; send gate `runtime.py:322` |
| TB-5 | closed | `ReasoningTrace` `runtime.py:126-142` — 10 structural fields, no `system`/`user`/`text`; append `:360-372` |
| TB-6 | closed | `runtime.py:117,120-123` env-only, read per step `:286`; no route/proxy writes the env (grep) |
| TM-1 | closed | as TB-1; 401 oracle `tests/test/test_reasoning_runtime.py:359-360`; both routes inherit the mount dependency (no per-route bypass) |
| TM-2 | closed | as TB-2; refusal pre-transaction `:179-181` → 422 `invalid_effort_value` via `settings_router.py:156-158,236-239` |
| TM-3 | closed | as TB-4; `effort_sent = None if kill or not declared` `runtime.py:322`, and the key is only added when non-None `:378-379` |
| TM-4 | **open — Low** | see findings table |
| TM-5 | closed | as TB-5; nothing in this diff reads the trace (grep `reasoning_decisions` → writer only); F-072's reader is M-020's |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-4 | TB-1 | No `RequestValidationError` handler exists in `app/` (grep → 0 matches), so FastAPI ≥0.115's default 422 body carries `input`: an over-long `text` (`reasoning_router.py:46`) or a non-string `reason` (`:50`) is returned verbatim, after the masker ran. (CWE-209, CWE-201) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low, open, non-blocking** | Path: tokened `POST /reasoning/preview` → pydantic reject → echo. Precondition: the caller already holds `QA_ORCH_TOKEN` (loopback operator, Q-04) and the echoed bytes are its own body; no CORS, no body logging, so the residual is a UI toast/capture. The hand-built 422 at `:62-69` already echoes nothing — the gap is the framework default only. | register a handler emitting `{code, field}` only; never echo `text`/`reason` | engineering-backend-developer-wave-1 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `/reasoning/preview?scope=&scope_id=` (new here) reads an arbitrary scope's override | Same capability the same token already has via `/settings/explain/{key}?scope=`; no escalation, and `resolve` binds its parameters | `reasoning_router.py:57-58,71-77`; `settings_router.py:193` |
| `GET /projects` unauthenticated read | Mounted as a route with the same gate dependency; 401 before the table is touched | `server.py:355`; `tests/test/api/test_projects_api.py:24-31` |
| Oversize request body parsed before `max_length` applies (memory cost) | Requires the bearer token; loopback-bound; the anonymous path is the 401 at the gate | `server.py:173-193,327` |
| Plaintext secret introduced by the diff | Token-shaped-literal sweep over `services/` and `apps/desktop-ui/src` → only split test fixtures (`"hunter2-" + "s3cret"`, `"secret-token"`); no real credential | grep `sk-…\|Bearer …\|api_key=`; no match in changed app files |
| `_close_quietly` widened to `except Exception`; `_ensure_projects` runs DDL in migration | No boundary: close is best-effort (`CancelledError` is `BaseException`, still propagates) and the DDL is the constant from `storage.db`, never request input | `server.py:450-461`; `migrations.py:349-395` |
| Kill switch as an unauthenticated remote switch | Env-only, per-attempt; only a same-user process can set it (Q-04), same plane as `QA_ORCH_TOKEN` | `runtime.py:117,120-123`; grep → no writer |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| TM-4 | engineering-backend-developer-wave-1 | a 100 001-char `text` holding `sk-test-…`, and `{"reason": 7}`, each ⇒ 422 whose body contains no substring of the input and no secret pattern |

**Release impact: no Critical or High is open; nothing blocks release.** TM-4 (Low) and notes N-1/N-2 are open with named owners and non-blocking rationale.
