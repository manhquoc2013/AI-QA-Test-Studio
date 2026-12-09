---
feature-id: M-009
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09 (revision 3 — re-reviewed; design plan unchanged, pin 6720358c8b50)
---
# Threat Model — M-009 Runtime Platform (design, revision 3)
## Scope
Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the snapshot→agent seam (LLM01, LLM05); OWASP ASVS 5.0 Level 2 — V6 Authentication, V9 tokens, V14 Configuration, V16 Logging — cited by chapter name only; ASVS text is not held offline, so requirement IDs are deferred to review (named gap). Surface: F-026 `/healthz` + `/ws`, F-027 ladder + `Repository`, F-028 states, F-029 `snapshot` + client. Evidence: as-built 7d69abd83 + design revision 2 (DR-1..DR-7, WO-1..WO-5) + QA wave-1 acceptance map; design-stage estimate, confidence medium (nothing executed).
Trust boundaries (STRIDE), one traced path each:
- B-1 (S,T,I,D) desktop UI / any web origin / local process → `WS /ws`: handshake **Origin → accept → token → subscribe** (`server.py:107-145`, DR-7) → `publish` (`events.py:87-109`) → `send_json` (`server.py:148-153`).
- B-2 (T,I) bridge → SQLite: `SingleWriterQueue.submit` (`queue.py:19-63`) → `Repository` writes (column allowlist `repository.py:640-644`) → `migrate` ladder (`migrations.py:22-77`, DR-4 `BEGIN IMMEDIATE`).
- B-3 (I) orchestrator → envelope: `session.error.reason = f"{type(exc).__name__}: {exc}"` broadcast verbatim (`orchestrator.py:183-191`), now only to token-bearing subscribers.
- B-4 (T,I,E) stdio client/model → `qa-runner-mcp` `snapshot`: args → schema gate → fixture confined to `QA_SNAPSHOT_ROOT`; `url` is never fetched.
- B-5 (I,E) snapshot content → LLM prompt: `fixture_meta` + node labels pass through unchanged (ADR-003 keeps raw HTML out).
Out of scope: TLS/LAN, multi-user RBAC (F-026 brief, Q-04), live backend (M-010), SecretMasker (M-002/KB-006), macOS tree-kill (M-005 TM-4). M-007's deferred "Orchestrator WS bridge must enforce Origin + loopback auth" is answered by DR-7 / TM-1-TM-2.
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 + severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| TM-1 | B-1 | **Resolved in design rev 2.** Was: token unset ⇒ `_authorized` True (`server.py:132-133`) and no `Origin` check ⇒ any local process, and any browser not gating loopback WS, reads every envelope (CWE-306, CWE-1385). Now `run()` exits 2 without `QA_ORCH_TOKEN`; `create_app()` without token/env refuses every handshake unless a connection was injected (`run()` never injects, `server.py:172`); a present `Origin` must be in `ALLOWED_ORIGINS`, absent = non-browser loopback client; 1008 with no upgrade, `subscriber_count == 0` | Was AV:N/AC:L/AT:N/PR:N/UI:P/VC:H/VI:N/VA:N High; residual Low — the exemption is in-process only, and a holder of the sqlite handle is already inside the trust domain | Precondition left: an attacker holding a live token. Guard: per-launch 32-byte URL-safe token, env/memory only, rotation = relaunch | WO-1-bridge + WO-5 | backend-developer |
| TM-2 | B-1 | **Resolved in design rev 2.** Was: `?token=` in the request target recorded by `uvicorn.access` at info level (CWE-532/598). Now `TokenRedactionFilter` on `uvicorn.access`; shipped transport is the first frame, the query form kept only for frozen AC-5 | Was AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N Medium; residual Low | The filter is the only thing keeping the secret out of the log, and the oracle captures `uvicorn.access` alone — a logger added later bypasses it | Extend the oracle to a root-handler capture | backend-developer |
| TM-3 | B-1 | **Resolved in design rev 2 (DR-3).** Was: unbounded `asyncio.Queue` (`events.py:40`) → growth behind a stalled `send_json` (CWE-400/770). Now `maxsize=256`; `publish` unsubscribes the laggard and schedules close 1013 | Was Low; residual informational | Oracle: `test_a_stalled_subscriber_is_dropped` (frame 257 → 1013) | WO-1-bridge | backend-developer |
| TM-4 | B-1 | **Resolved in design rev 2 (DR-7).** Was: a non-ASCII token raised `TypeError` in `secrets.compare_digest` (`server.py:145`), escaping after `accept()` instead of 1008 (CWE-248/703). Now UTF-8 byte compare, any exception → 1008 | Was Low; residual informational | Fails closed either way; oracle `test_a_non_ascii_token_closes_with_1008` | WO-1-bridge | backend-developer |
| TM-6 | B-1 | **Open, unchanged from rev 2 — first-frame token harvest.** The client authenticates to the server, but the server never authenticates to the client, so anything listening on the UI's endpoint receives the token in frame 1 and can then reach the real bridge; DR-7's "a token an impostor cannot present" is inverted — the UI presents it (CWE-306, CWE-522) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:L/VA:N — Medium | UI/OS user → `ws://127.0.0.1:8000/ws` (`App.tsx:19`; BR-3 pins 8765) → impostor accepts → `{"token":…}` → impostor subscribes on `:8765`. Deterministic while the endpoint literals disagree, a bind race afterwards. Pre: a local (possibly other-OS-user) process; no token needed | Take the endpoint from the same contract (WO-5) **and** have the server prove knowledge of the token (HMAC over a client nonce), or have the shell bind and hand the port over before the UI connects | WO-5 frontend + WO-1 backend |
| TM-5 | B-5 | **Open, unchanged (R-3).** `fixture_meta` and node labels reach the model unmarked, so captured page text is indistinguishable from instructions (CWE-1427; LLM01) | AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N — Low now, Medium once the live backend lands | Fixture JSON → `snapshot` → `result.content` → `McpRunnerClient.snapshot` → prompt. Fixtures are operator-authored today; the 150-node cap bounds volume; `meta.source` is reserved | Typed provenance block; never interpolate node text into instructions; the injection fixture must not change the next tool call | M-010 + M-004 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `Origin` absent ⇒ handshake allowed | Not a bypass: the token is required by default, so an absent `Origin` only spares a non-browser local client a header it cannot help sending; a browser always sends one and is held to `ALLOWED_ORIGINS` | DR-7; `server.py:107-145` |
| `create_app(connection=…)` skips auth | In-process only: `run()` injects nothing (`server.py:172`) and a holder of the sqlite handle is inside the trust domain; every injecting call is a test fixture | `server.py:54,172`; `test_ws_bridge.py:41`, `test_f026_oracle_gaps.py:40` |
| SSRF through `snapshot`'s `url` | `url` is echoed into `meta.url`, never fetched; the crate is std-only, no HTTP client | `main.rs:22-34,444-480`; S5 |
| SQL injection (F-027) | Parameterized; columns from `PROJECT_MUTABLE_FIELDS`; migration SQL is constant text; a newer `user_version` is refused | `repository.py:640-644`; `migrations.py:59-62` |
| Fixture path traversal (F-029 AC-5) | Canonicalize + root containment, oracle present; the env var is operator-owned | `tools_list.rs::snapshot_fixture_outside_its_root_is_refused` |
| `/healthz` disclosure | Service name, `schema_version`, 7 public event names, `clients` — no project data, loopback only | `server.py:97-105` |
| New dependency / build provenance | The module adds no crate or package; no SBOM/SLSA claim and no advisory feed is held here → supply chain not checked (named gap, not a clean result) | `qa-runner-mcp` std-only; no manifest change in scope |
## Must-fix
| ID | Owner | Closure oracle |
|---|---|---|
| TM-1 | backend-developer (WO-1) | `test_a_foreign_origin_is_refused_before_subscribe`; `test_no_token_configured_refuses_the_handshake`; `run()` exit 2 without a token; existing AC-5 tests green |
| TM-2 | backend-developer (WO-1) | `test_no_secret_reaches_the_access_log`, extended to a root-handler capture |
| TM-3 / TM-4 | backend-developer (WO-1) | `test_a_stalled_subscriber_is_dropped` (1013 at frame 257); `test_a_non_ascii_token_closes_with_1008` |
| TM-6 | frontend-developer (WO-5) + backend-developer | A listener on the UI's endpoint receives no usable token (nonce mismatch closes) and `App.tsx` takes 8765/`QA_ORCH_PORT` from the contract |
| TM-5 | M-010 / M-004 | The injection fixture's label does not change the agent's next tool call; content arrives inside the typed provenance block |
## key_findings
- Earlier blockers closed: TM-1 and TM-2 each gained a named control, an oracle and a work order (WO-1, WO-5) in design revision 2 rather than a deferral; TM-3 and TM-4 are closed by DR-3/DR-7. All four are verify-at-review items on the same boundary B-1.
- risk: TM-6 (Medium, owner WO-5 + WO-1, oracle above) — the first-frame transport hands the shared secret to whatever listens on the UI's endpoint, and DR-7's "a token an impostor cannot present is what makes a squatted port detectable" is inverted. Until WO-5 ships, `App.tsx:19` (`:8000`) cannot reach BR-3's `:8765`, so the harvest is deterministic, not a race; it must not outlive the desktop release.
- M-009-F027-01 (migration atomicity; sqlite3 legacy control autocommits the DDL) is an integrity defect with no adversarial actor — a crash window only; it stays with WO-2 and QA's xfail oracles and carries no security rating. Should-fix: reject `*`/web wildcards in `QA_ORCH_ORIGINS` with a test.
- deferred: TM-5 (Low) to M-010/M-004 with the oracle above; no Critical or High finding is open. intel-drift: n/a — no canonical intel (actor-registry, permission-matrix, sitemap, integrations, data-model) is named in this brief.
- note: this candidate is the revision-2 plan unchanged (upstream pin `6720358c8b50`) — regression-checked again line by line, no new boundary, sink or control, so the verdict and every rating above stand as issued.
