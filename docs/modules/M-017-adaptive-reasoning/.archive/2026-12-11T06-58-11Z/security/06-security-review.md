---
feature-id: M-017
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# M-017 Adaptive Reasoning — security review (realised diff, re-sign)

## Scope
Surface: `POST /reasoning/preview` (incl. the new `scope`/`scope_id` query), `PUT/DELETE /settings/reasoning.override` through the new store, `run_step`'s effort/ceiling/charge/trail, the adapter payload. Method: OWASP ASVS 5.0 **Level 2** (Validation & Business Logic, API & Web Service, Authorization, Data Protection, Logging & Error Handling, Configuration) + OWASP GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/); Top 10:2025 as coverage check. No verified copy of either held — named gap, not a clean result.
Candidate **1fcf35bda**. **Not executed** — this seat holds no shell, so every grading is source-traced (confidence medium) and each closure oracle is the owner's to run. Delta since cff7cf7f6: `runtime.py:326-333` scales the binding base onto the wire, the trail and the charge; the preview validates `reason` and masks `text`.
Out of scope: M-020/F-072 reader, provider-side effort semantics (ADR-017), M-015 store contract, M-004 masker patterns, the UI line (props only; grep `dangerouslySetInnerHTML|innerHTML` → 0). Supply chain: no dependency change in this diff; no advisory feed held — gap; git history not scanned for secrets (no shell).

## TB / TM status
| Control | Boundary | Status | Evidence |
|---|---|---|---|
| TB-1 | local client → gate → body → JSON → response | reviewed | mount `server.py:325`; gate `:171-190` (constant-time, fails closed on empty `expected`); `auth_required` `:288` |
| TM-1 | anonymous read, CPU burn, arbitrary-scope read | **closed** | one `/reasoning` mount (grep: `server.py:46,325`); 401 oracle `test_reasoning_runtime.py:359-360`; no CORS (grep `CORSMiddleware\|add_middleware` → 0); cap `text` 1..100 000 `reasoning_router.py:41`; writes nothing `:362-390`. The new `scope`/`scope_id` (`:52-53,66-72`) reads one enum value, token-gated — Dismissed |
| TB-2 / TM-2 | new store → `SettingsStore.put` → one `write_tx`; does it fork the audited path? | **closed** | `reasoning_settings.py:178-182` validates then `super().put(...)`; row `updated_by=actor`, audit INSERT, CAS all inside `store.py:154-215`; oracle 422 + (0,0)/(1,1) `test_reasoning_policy.py:144-163`. The `updated_by` *value* is asserted by no test (grep → 0): unproven sub-claim, not an open path |
| TB-3 | `run_step` → `call_kwargs` → adapter payload | reviewed | `runtime.py:319-322,326-332,373-379`; `adapter.py:169-170` sends only a non-`None` value |
| TM-3 | declared set / ceiling escape onto the wire | **closed** | `effort = remap_effort(level, declared)`, `effort_sent = None if kill or not declared else effort` `:319-322` ⇒ ∅ or ⊆ LEVELS; `max_tokens` is an int ceiling (`:326-332`), an explicit value is forwarded unchanged (`:329-330`); `ceiling_for` clamps to `ABSOLUTE_CEILING_MULTIPLIER` `complexity.py:239-240` |
| TB-4 | client attribute → declared set | reviewed | `adapter.py:115` (`supports_reasoning_effort=True`); `_DECLARED_ATTRIBUTES` `complexity.py:69-74` |
| TM-4 | rejected body echoed in the 422 | **OPEN — Low** | no `RequestValidationError` handler in `app/` (grep → 0); see Findings |
| TB-5 | `reasoning_decisions` → `ReasoningTrace` → F-072 | reviewed | append `runtime.py:360-372` |
| TM-5 | prompt text / secret in the trail | **closed** | `ReasoningTrace` append `:360-372`: 9 structural fields, `token_ceiling` an int, `parse_reason(reason).value` a closed set, no `system`/`user`/`text`; nothing persists in this diff. Residual: the F-072 reader must render the same |
| TB-6 | `QA_REASONING_DISABLED` → per-attempt suppression; remotely reachable? | **closed** | `KILL_SWITCH_ENV` `runtime.py:117`, `kill_switch_enabled` `:120-123` (env read per step), suppression `:320-322`; no route/tool writes `os.environ` (grep → reads only) ⇒ unreachable over HTTP |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-4 | TB-1 | Rejected preview bodies are echoed. No `RequestValidationError` handler exists in `app/`, so FastAPI's default 422 renders pydantic errors whose `input` is the raw request value: an oversize or non-string `text`, and now a non-string `reason`, come back verbatim — the mask at `reasoning_router.py:79` runs inside the endpoint, after validation (CWE-209, CWE-201) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** | `reasoning_router.py:41` (`min_length=1, max_length=100_000`) and `:45` (`reason: str\|None`) → framework 422 → `detail[].input`. Preconditions: bearer token — the dependency runs before body validation, so an unauthenticated caller gets 401 even with a bad body (`test_reasoning_runtime.py:359-360`); loopback; no UI caller in M-017. Design rated Medium-if-ungated; **Low** on this proven gated path (recorded downgrade). The domain path is clean: a string reason outside the set is refused without echo (`:57-64`, oracle `test_reasoning_runtime.py:417-421`). | register a `RequestValidationError` handler emitting `{type, loc:["body","<field>"], msg}` and dropping `input`/`ctx`; keep the hand-validated `unknown_reason` refusal | backend wave-1 |
| N-1 | TB-2 | `create_app` installs the audited subclass for every caller: no `settings_store_cls` parameter exists (`server.py:217-224`) and `app.state.settings = ReasoningSettingsStore(...)` is unconditional (`:294-296`), so the design's "default stays `SettingsStore`" invariant is absent (CWE-1177-adjacent, configuration) | `AV:L/AC:H:AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low** | Delegation is proven (`reasoning_settings.py:182`), so no audit/CAS loss today; the exposure is that one subclass regression would apply to every in-process seam (M-015/M-016/M-018 tests) instead of being confined to `run()`. | add `settings_store_cls: type[SettingsStore] = SettingsStore`; pass the subclass only from `run()` | backend wave-1 |
| N-2 | TB-2 | `read_override` swallows every exception (`reasoning_settings.py:128`, bare `except Exception`), wider than the designed `UnknownSettingKey`/`ScopeError`: a locked or erroring store silently drops an operator-pinned level to `auto_complexity` (CWE-703, fail-open on a configuration control) | `AV:L/AC:H:AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low** | `:126-129` per layer, and `active_scope_ids:161`. Path: pinned `high` + any store error ⇒ `None` ⇒ automatic level. No privilege crosses; cost/behaviour integrity only. `parse_reason` is **not** in this class — it catches `ValueError` only (`:62-65`) and is closed. | narrow to `(UnknownSettingKey, ScopeError)` and log the swallowed error | backend wave-1 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| New `scope`/`scope_id` query reads another scope's pin (IDOR-like) | Reads one enum value for a supplied project/workspace id, behind the same bearer token, with no write and no project data; SQL is parameterised; the same operator owns the DB. Returned to the caller's own plane only. No test covers this path — a QA coverage gap, not a security one. | `reasoning_router.py:52-53,66-77`; `reasoning_settings.py:119-144` |
| `{"ultra"}` / bare string / explicit-numeral escape onto the wire | Coercion holds (`normalize_efforts`, `complexity.py:170-183`): a declared set that is unusable and also carries `supports_reasoning_effort=True` falls through to all four and gets a **LEVELS** value the provider rejects ⇒ `LLMHTTPError` ⇒ step FAILED (fail-closed); an explicit `max_tokens` is forwarded unchanged, never scaled. | `complexity.py:198-202`; `runtime.py:326-332` |
| Denial-of-wallet: the gate under-charges the scaled ceiling | **Closed by this delta**: `charge = attempt_charge(..., wire_max_tokens)` (`runtime.py:333`) charges the ceiling now on the wire and in the trail (`:369`). Residual only where a binding declares no `max_tokens` (`factory.py:143-145` → `base=None` → `wire=None`, `charge = estimate+0`): pre-existing, config-only, unreachable from HTTP — owner backend wave-1, Low. | `runtime.py:326-333,369`; `complexity.py:234` fallback is unreachable behind `if base` |
| Unauthenticated body buffering | FastAPI reads and parses the body before the gate, so a 401 does not prevent buffering; the `text` cap applies after parse. Pre-existing platform property, loopback, single local user (Q-04); not introduced here. | `server.py:171-190`; `pyproject.toml:11` |
| Secret literals introduced | Grep of `app/` for token-shaped literals (`sk-[A-Za-z0-9]\|Bearer [A-Za-z0-9]\|api_key=`) matches identifiers only; the preview masks before scoring (`reasoning_router.py:79`) so no prompt text leaves on the 200 path. | grep result; `adapter.py:143` |

## Must-fix items (open) — no Critical or High is open, so **nothing blocks release**; these three Lows carry owners and oracles
| ID | Owner | Closure oracle |
|---|---|---|
| TM-4 | backend wave-1 | a 100 001-char `text` containing `sk-test-…`, a non-string `text`, and a non-string `reason` ⇒ 422 whose body holds no substring of the input and no secret pattern, and no such value in the log line |
| N-1 | backend wave-1 | `create_app()` with no argument yields `type(app.state.settings) is SettingsStore`; the subclass appears only via `run()` |
| N-2 | backend wave-1 | a store raising `sqlite3.OperationalError` from `resolve` makes `read_override` propagate or log instead of returning `None`; a pinned `high` is never silently replaced by `auto_complexity` |
