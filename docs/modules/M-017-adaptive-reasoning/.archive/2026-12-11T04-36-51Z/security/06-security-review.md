---
feature-id: M-017
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# M-017 Adaptive Reasoning — security review (realised diff)

## Scope
Surface: `POST /reasoning/preview` (new), `PUT/DELETE /settings/reasoning.override` through the new store, `run_step`'s effort/ceiling/trail, the adapter payload. Method: OWASP ASVS 5.0 **Level 2** — Validation & Business Logic, API & Web Service, Authorization, Data Protection, Logging & Error Handling, Configuration; model surface OWASP GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/), categories named; OWASP Top 10:2025 as coverage check. No verified copy of either edition is held — a named gap, not a clean result.
Candidate: the tree at validation revision cff7cf7f6 (that commit is docs-only; code read from disk). **Not executed** — this seat holds no shell, so gradings are source-traced, confidence medium; each closure oracle is for the owner to run.
Out of scope: M-020/F-072 reader (not written), provider-side effort semantics (ADR-017), M-015 store contract, M-004 masker patterns, UI line (props only; `ReasoningStatus.tsx` interpolates JSX, grep `dangerouslySetInnerHTML|innerHTML` → 0). Supply chain: no dependency change in this diff; no advisory feed held — gap.

## TB / TM status
| Control | Boundary | Status | Evidence |
|---|---|---|---|
| TB-1 | local client → `/reasoning/*` → gate → body → JSON | reviewed | mount `server.py:325`; gate `:171-190` (constant-time, fails closed on empty `expected`), `auth_required` `:288` |
| TM-1 | anonymous read / CPU burn on preview | **closed** | exactly one `/reasoning` mount (grep: import `server.py:46`, mount `:325`); 401 oracle `test_reasoning_runtime.py:304-305`; no CORS (`CORSMiddleware|add_middleware` → 0); body cap `reasoning_router.py:35`; preview writes nothing (`test_reasoning_runtime.py:307-322`) |
| TB-2 / TM-2 | new store → `SettingsStore.put` → one `write_tx`; does the subclass fork the audited path? | **closed** | `put` validates then `super().put(...)` only (`reasoning_settings.py:166`); row `updated_by=actor` `store.py:188-196`, audit INSERT `:197-210`, CAS `:184-185`; oracle 422 + (0,0)/(1,1) `test_reasoning_policy.py:144-163`. Sub-claim `updated_by='local:operator'` is asserted by no test (grep → 0): unproven oracle, not an open path |
| TB-3 | `run_step` → `call_kwargs["reasoning_effort"]` → adapter | reviewed | `runtime.py:344-367`; `adapter.py:169-170` sends only a non-`None` value |
| TM-3 | declared-set members reach the wire verbatim | **closed** | `normalize_efforts` `complexity.py:170-183` (str→1 member, bool/non-iterable→∅, ∩LEVELS), `remap_effort:206-218` ⊆ declared, `effort_sent = None if kill or not declared else effort` `runtime.py:347` ⇒ wire is ∅ or ⊆ LEVELS |
| TB-4 | client attribute → declared set | reviewed | `adapter.py:115` (`supports_reasoning_effort=True`), `_DECLARED_ATTRIBUTES` `complexity.py:69-74` |
| TM-4 | 422 echo of the prompt | **OPEN — Low** | see Findings; no handler in `app/` |
| TB-5 | `reasoning_decisions` → `ReasoningTrace` → F-072 | reviewed | append `runtime.py:348-360` |
| TM-5 | trail carries prompt text/secrets | **closed** | `ReasoningTrace` `runtime.py:125-141`: 9 structural fields + `policy_version`; no `system`/`user`/`text`; nothing persists in this diff. Residual: the F-072 reader must render the same |
| TB-6 | env `QA_REASONING_DISABLED` → per-attempt suppression; remotely reachable? | **closed** | `kill_switch_enabled` `runtime.py:116-122`; suppression `:345-347`; env-only: `os.environ.get` `runtime.py:121`, per attempt; no route/tool writes `os.environ` (grep `os.environ\[` in `app/` → reads only); unreachable over HTTP |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-4 | TB-1 | Rejected preview bodies are echoed. No `RequestValidationError` handler exists anywhere in `app/` (grep `exception_handler\|RequestValidationError` → 0 matches), so FastAPI's default 422 renders the pydantic errors, whose `input` is the raw request value — a 100 001-char `text` (or a non-string `text`) returns itself, secrets included (CWE-209, CWE-201) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** | `reasoning_router.py:33-36` (`extra="forbid"`, `max_length=100_000`) → framework 422 → `detail[].input`. The route never masks and never sees the body on this path (`:40-50` uses only `len(body.text)`). Preconditions: bearer token — the dependency runs before body validation, so an unauthenticated caller gets 401 even with a bad body (`test_reasoning_runtime.py:305`); loopback bind; no UI caller in M-017, so no toast exists yet. Design rated Medium if ungated; downgraded to **Low** on this proven gated path (recorded downgrade). | register a `RequestValidationError` handler emitting `{type, loc:["body","<field>"], msg}` and dropping `input`/`ctx` — or validate by hand with the designed `unknown_field`/`invalid_type` codes | backend wave-1 |
| N-1 | TB-2 | `create_app` installs the audited subclass for **every** caller: no `settings_store_cls` parameter exists (`server.py:217-224`) and `app.state.settings = ReasoningSettingsStore(...)` is unconditional (`:294-296`), so the design's "default stays `SettingsStore`" invariant is absent (CWE-1177-adjacent, configuration) | `AV:L/AC:H:AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low** | Delegation is proven (`reasoning_settings.py:166` → `store.py:154-215`), so no audit/CAS loss today; exposure is that one subclass regression would apply to every in-process seam (M-015/M-016/M-018 tests), instead of being confined to `run()`. | add `settings_store_cls: type[SettingsStore] = SettingsStore`; pass the subclass only from `run()` | backend wave-1 |
| N-2 | TB-2 | `read_override` swallows **every** exception (`reasoning_settings.py:112`, bare `except Exception`), not just `UnknownSettingKey`/`ScopeError`: a locked or erroring store silently drops an operator-pinned level to `auto_complexity` (CWE-703, fail-open on a configuration control) | `AV:L/AC:H:AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low** | `reasoning_settings.py:109-113` per layer; same pattern in `active_scope_ids:145`. Path: pinned `high` + any store error ⇒ `None` ⇒ automatic level. No privilege crosses; cost/behaviour integrity only. | narrow to `(UnknownSettingKey, ScopeError)` and log the swallowed error | backend wave-1 |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Silent scope fallback (design `note:` line 46) | Its HTTP surface does not exist: `preview` accepts no `scope`/`scope_id` and reads the ambient project, so a caller cannot probe an arbitrary scope — tighter than designed. The in-process fallback remains, folded into N-2. | `reasoning_router.py:39-49`, `:44` |
| `{"ultra"}` / bare string reaching the wire | Coerced to ∅ by `normalize_efforts`; a declared-but-unusable set that also carries `supports_reasoning_effort=True` falls through to all four and receives a **LEVELS** value the provider rejects ⇒ `LLMHTTPError` ⇒ step FAILED (fail-closed). | `complexity.py:170-183,198-202`; `runtime.py:344-347` |
| Denial-of-wallet "charge is on the larger scaled ceiling" | Rationale no longer holds: charge uses `max_tokens` (`runtime.py:292`), `call_kwargs["max_tokens"] = max_tokens` (`:364`), and `ceiling_for` (`:357`) is trail-only — a no-`max_tokens` step sends no scaled cap and is charged estimate+0. Unchanged from M-004 and unreachable from HTTP, so no finding on this diff; it is an F-063-AC-3 gap (key_findings). | `runtime.py:292,357,364`; TM dismissed row 29 needs correcting |
| Unauthenticated body buffering | FastAPI reads and parses the body before the gate, so a 401 does not prevent buffering; the `text` cap applies after parse. Pre-existing platform property, loopback, single local user (Q-04). Not introduced here. | `pyproject.toml:11`; `server.py:171-190` |
| Secret literals introduced | Grep of `app/` for token-shaped literals (`sk-[A-Za-z0-9]\|Bearer [A-Za-z0-9]\|api_key=`) matches identifiers only. Git history not scanned (no shell): state it as unchecked. | `adapter.py:143`; grep result |

## Must-fix items (open)
| ID | Owner | Closure oracle |
|---|---|---|
| TM-4 | backend wave-1 | a 100 001-char `text` containing `sk-test-…`, and a body with an extra key ⇒ 422 whose body holds no substring of the input and no secret pattern; the same for the logged line. |
| N-1 | backend wave-1 | `create_app()` with no argument yields `type(app.state.settings) is SettingsStore`; the subclass appears only via `run()`. |
| N-2 | backend wave-1 | a store raising `sqlite3.OperationalError` from `resolve` leaves `read_override` propagating (or logs) instead of returning `None`; a pinned `high` is never silently replaced by `auto_complexity`. |
