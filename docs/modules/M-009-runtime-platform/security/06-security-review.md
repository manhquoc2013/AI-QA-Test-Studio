---
feature-id: M-009
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09 (HEAD 1543a25d3 — re-recorded after 831c486d2/1543a25d3)
---
# Security Review — M-009 Runtime Platform (review, wave 1, re-anchored)
## Scope
Surface: F-026 `/ws`+`/healthz`, F-027 ladder + `Repository`, F-028 orchestrator, F-029 `snapshot` + `McpRunnerClient`. Method: OWASP ASVS 5.0 **Level 2** (chapters V6, V14, V16 — chapter names only; ASVS text is not held offline, so requirement IDs stay a named gap) and OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/, LLM01/LLM06) for B-5. Boundaries traced end to end: B-1 `WS /ws` (`server.py:197-256` → `events.py:130-152` → `server.py:259-267`), B-2 →SQLite (`migrations.py:88-120`, `repository.py:640-653`), B-3 (`orchestrator.py:175-199`), B-4/B-5 (`main.rs:325-330,906-935`).
Re-anchor: the diff `831c486d2..HEAD` touches **no** file under `services/agent-orchestrator/app` or `crates` (11 doc files only), and `d7b8c433b..HEAD` touches only `crates/qa-runner-mcp/tests/tools_list.rs` (+93, a symlink/junction oracle). Production bytes are therefore identical to the archived review, and every citation below was re-read at this commit rather than copied.
Evidence base: the brief's files plus the `test_f026_hardening.py` / `test_ws_bridge.py` oracle bodies, read at this HEAD. **Nothing was executed on this seat** — `capability_status` issues files tools only, no shell — so the test receipt is qa-engineer wave-1/wave-2 (`test_f026_hardening.py` 5 pass, `ai-kit-gate` exit 0) and backend's 40 passed/2 xpassed. Each "Closed" below rests on code plus assertion. Confidence ceiling: medium.
Out of scope: TLS/LAN exposure, multi-user RBAC, live backend (M-010), `run_tests` command policy (M-005), supply chain (no dependency added; no advisory feed held → named gap).
## TM closure
| TM | Was (severity) | Closure in the realised code | Oracle | State |
|---|---|---|---|---|
| TM-1 | no token/Origin ⇒ a local process or browser reads every envelope (CWE-306) | `run()` exits 2 (:294-300); an app owning its connection without a secret refuses every handshake (:182,205-209); Origin exact-match, 1008 pre-accept, no `subscribe` (:59-63,89-93,200-204); token before subscribe (:211-215) | `test_a_foreign_origin_is_refused_before_subscribe`, `test_no_token_configured_refuses_the_handshake` | **Closed** |
| TM-2 | `?token=` reached `uvicorn.access` (CWE-532) | filter rewrites `msg`+`args` on `uvicorn.access`/`.error` (:96-127), installed at app build (:185); query form still accepted for frozen AC-5 (:247) | `test_no_secret_reaches_the_access_log` | **Closed** |
| TM-3 | unbounded queue behind a stalled `send_json` (CWE-400) | `MAX_QUEUE_SIZE=256` (`events.py:26`), reserve/release (:62-74), frame 257 unsubscribes and closes 1013 (:28,137-142,172-180) | `test_a_stalled_subscriber_is_dropped` | **Closed** |
| TM-4 | non-ASCII token raised after `accept()` (CWE-248) | `_token_matches` compares UTF-8 bytes and maps `UnicodeError`→False (:130-137); refusal is a real 1008 frame (:211-213, `POLICY_VIOLATION=1008` :56) | `test_a_non_ascii_token_closes_with_1008` | **Closed** |
| TM-6 | client never authenticates the server → frame-1 token harvest (CWE-306/522) | **unchanged**: `App.tsx:19` `ws://127.0.0.1:8000/ws` vs `server.py:48-49` (:8765); the hook carries no token (grep: 0 hits), so today nothing is harvested — the mismatch instead leaves the shell unable to reach the hardened bridge | a listener on the UI endpoint receives no usable token **and** the UI reaches :8765 | **Open — Medium** (WO-5+backend, M-007) |
| TM-7 | redaction wiring unproven at boot (CWE-778) | ordering is correct (`create_app():185` before `uvicorn.run():303`) and `dictConfig` clears handlers, not logger filters, so the filter survives the default config — reasoning only, no runtime oracle | boot a scratch uvicorn, one `?token=` handshake, captured output holds no secret | **Open — Low** |
| TM-5 | snapshot text reaches the model unmarked (CWE-1427/LLM01) | `fixture_meta` + node labels pass through verbatim (`main.rs:362-370`); no typed provenance block | an injection fixture must not change the next tool call | Deferred (M-010/M-004) |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, compensating control | Remediation | Owner |
|---|---|---|---|---|---|---|
| SR-1 | B-3 | Step exception text is persisted and broadcast **unmasked**, while `secret_masker.mask/mask_value` exists and is unused here (CWE-209, CWE-532) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N` — **Low** | `orchestrator.py:178` builds `f"{type(exc).__name__}: {exc}"` → `:180` `task_steps.checkpoint` (at rest) and `:189` `session.error.reason` (to token-bearing clients), `:198` RunReport. Source: an adapter `HTTPError` carrying a request URL with `?api_key=`, or a browser error carrying a page URL. Pre: local DB read, or an authenticated bridge client; loopback bind + token gate compensate | `checkpoint=mask_value({"error": message})`, `reason=mask(message)`, and mask `:201` `result` | backend-developer |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| "Origin refusal closes with 1008 on the wire" | `close()` before `accept()` makes uvicorn answer HTTP 403 with no upgrade; only the post-accept token refusal is a real 1008 frame. Both fail closed; the oracle asserts TestClient semantics, not wire semantics | `server.py:201-213`; `test_f026_hardening.py:44-58` |
| `Origin` absent ⇒ handshake allowed | token is still required by default; `configured_origins()` is an exact-match frozenset, so a `*` entry can never match | `server.py:89-93,182` |
| `create_app(connection=…)` skips auth | not production-reachable: the only non-test call is `create_app()` (`server.py:304`) and every injecting call sits under `tests/`. Re-open trigger: any boot that injects a connection while `QA_ORCH_TOKEN` is unset (`:179,182`) | grep `create_app(`: 1 app site, 13 test sites |
| Deadlock in the laggard-drop path | `publish` copies targets and releases `_lock` before `reserve()`; `_drop_laggard`→`unsubscribe` runs on the loop and never takes `_pending_lock` under `_lock` | `events.py:130-142,154-180` |
| `snapshot` SSRF / fixture traversal | `url` is echoed into `meta.url`, never fetched (std-only crate); fixture is canonicalized, component-wise prefix-checked, `is_file` (no `/root2`-vs-`/root` bug). The new wave-2 oracle drives the same path through a live symlink/junction | `main.rs:912-935`; `tools_list.rs` +93 `snapshot_fixture_through_a_symlink_out_of_the_root_is_refused` |
| SQL injection (F-027) | parameterized statements; interpolated columns come only from `PROJECT_MUTABLE_FIELDS`, the sole raw interpolation is a computed int; the v0 `DROP` is bounded to user_version 0 and column-verified afterwards (`migrations.py:62-75`) | `repository.py:640-653`; `migrations.py:96-120` |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| SR-1 (Low — recommendation) | backend-developer | A step raising `sk-test-…` leaves `[REDACTED_*]` in `task_steps.checkpoint` and in the `session.error` frame |
| TM-6 (Medium — open) | WO-5 + backend-developer | A listener on the UI's endpoint receives no usable token, and `App.tsx` takes the port from the contract and reaches :8765 |
| TM-7 (Low — open) | backend-developer | Boot uvicorn on a scratch port, one `?token=` handshake, captured stdout/stderr holds no secret |
| TM-5 (Low now, Medium at M-010) | M-010 / M-004 | The injection fixture's label does not change the agent's next tool call |
