---
feature-id: M-013
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
---
# M-013 — Execution & Healing · Threat model (design stage, rev 3 re-check)
**Method.** No M-013 code exists; threats are classified per trust boundary with STRIDE and one traced data path each, severity is a CVSS v4.0 vector justified from that path, and design evidence caps confidence at `medium`. Agent surface: OWASP GenAI LLM Top 10 **2026** (LLM01, LLM05, LLM06 — https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/). Web surface: ASVS 5.0 **L2** (loopback only; M-013 adds no route). **Deployment fact** setting every precondition: single-user desktop, `127.0.0.1`, no hosted multi-tenancy (`api/server.py:3-15,34`) — the attacker is *content*, not a remote client. **Rev 3 re-check:** `design/00-design-plan.md` bytes are unchanged from the rev 2 candidate I closed at sha `7cd1546c4e0a` (60 lines, same Decision record, seams and work orders), so F-1..F-6 closures and F-7..F-9 residuals stand unmodified; nothing new entered the design to review. **Out of scope:** the other six MCP tools, TLS/redirect/proxy of `checks` (BA non-goals), the UI patch-apply path (M-007), hosted deployment.
## Trust boundaries and traced paths
| ID | Boundary | STRIDE | Path traced |
|---|---|---|---|
| B1 | orchestrator → `qa-runner-mcp` child | T, I | `playwright_binding.py:109-141`; `main.rs:51-52`, `:78`, `:861` containment |
| B2 | runner → test process (`payload_json.command/args`) | E, I | `test_f045_runner_healer.py:70-81` payload; `main.rs:590-600` `Command::new`, no shell, `cwd` |
| B3 | orchestrator/runner env → test child | I | `playwright_binding.py:135-141`; `main.rs:592` spawn env |
| B4 | runner → target URL (`checks`) | E | `design:19` checks shape; `checks_http_response.rs:397-418` |
| B5 | target/page text → proposer → diff → M-007 apply | T, S | `design:24`, `repository.py:290-322` |
| B6 | evidence text → `report.html` → browser | S, X | `design:22` `render_report`; `test_f047_evidence_v2.py:87-103` |
| B7 | caller → campaign/patch repository and verdict | E, I | `design:16-18`; `repository.py:290-322`, `:408-447` |
| B8 | v3 migration over an existing DB | T | `migrations.py:173`; `design:7,29` |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Status after rev 2 (re-confirmed at rev 3), path and residual | Owner |
|---|---|---|---|---|---|
| F-1 | B3 | Operator secrets reached every spawned test process: `_env()` copied `os.environ`, the runner spawned without `env_clear` (CWE-526) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N` — Medium | **Closed** — `design:20-21`: `_env()` returns a fixed 9-name allowlist plus only the two `QA_*` it sets (never `os.environ`); the case child spawns with `.env_clear()` + `PATH`/`SystemRoot`/`TEMP`/`TMP` | WO-5/6 |
| F-2 | B6 | `report.html` interpolated target- and LLM-authored text without encoding, no CSP (CWE-79/CWE-116) | `AV:N/AC:L/AT:N/PR:N/UI:A/VC:H/VI:L/VA:N/SC:N/SI:N/SA:N` — Medium (High only if a webview exposed IPC — now moot) | **Closed** — `design:22`: `html.escape(quote=True)` on every value, tails in `<pre>`, no inline handler/script, meta CSP `default-src 'none'; img-src data:`; the control holds whatever renders the file (M-007's surface) | WO-7 |
| F-3 | B7 | Case set and patch rows were not tenant-checked; results could be duplicated (CWE-639/CWE-863) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:H/VA:N/SC:N/SI:L/SA:N` — Medium | **Closed** — `design:16,18`: `design()` resolves ids via `test_cases→test_scenarios→test_stories.project_id` (`KeyError`), `record_case_result` refuses a foreign case and a second result for one `(campaign, case)`, `insert_healing_patch` resolves the run's project | WO-2/3 |
| F-4 | B5 | The diff could carry arbitrary new code into a `PENDING_APPROVAL` patch (CWE-94; LLM05/06) | `AV:L/AC:L/AT:N/PR:L/UI:A/VC:N/VI:H/VA:N/SC:N/SI:N/SA:N` — Medium | **Closed** — `design:24`: added `import`/`from` or a call to `subprocess|os|sys|eval|exec|compile|open|__import__` is refused, no row, `status: "patch_refused"`; human approval stays the second gate | WO-9 |
| F-5 | B4 | `checks` SSRF pin was literal-string only; the remote switch was per-request-able (CWE-918) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Closed** — `design:19`: every resolved address must be `127.0.0.0/8` or `::1`; `QA_CHECKS_ALLOW_REMOTE` read once at startup. **OD-4 settled: env var stays** (a per-call flag would let the `url` input flip it) | WO-5 |
| F-6 | B1/B2 | Runner binary resolved from an env var or `target/debug`, then executed inside the workspace (CWE-426/CWE-829) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` — Low | **Accepted with a recorded narrowing** — `design:24,59`: the binary must be absolute and outside `projects.workspace_path`; with no declared path the check is vacuous and the install path plus an absolute `QA_RUNNER_MCP_BIN` is the trust anchor | WO-9 |
| F-7 | B7 | `insert_healing_patch(project_id=None)` makes the run-ownership equality a no-op when a caller omits the keyword (CWE-639) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Open (compatibility default, unchanged at rev 3)** — the mandatory path is the healer, which passes it; a caller that omits it gains nothing it did not already have. Require the keyword when the run has a `campaign_id` | WO-2/9 |
| F-8 | B7 | OD-2 reuse ignores `build_identity`: two campaigns declaring the same `build_sha` string reuse a PASS although `caller_supplied` was never verified (BR-3) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Open (unchanged at rev 3)** — reuse accepts `caller_supplied` equality; a constant string yields a stale green. Require `git`, or a caller sha equal to the current git resolution | WO-3 |
| F-9 | B7 | `case_set_hash` is `case_id@1` with no version column (`design:18,60`), so editing a case payload keeps the hash and a stale PASS is reused (BR-3/BR-4) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Open (unchanged at rev 3)** — hash a digest of the case payload, not the id alone, or bump on edit | WO-3 |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `run_id`/`case_id` traversal into the evidence tree | Store validates every segment; the runner re-validates the id | `evidence/store.py:49-73`; `main.rs:861` |
| SQL injection / shell metacharacters | Parameterised statements, column allowlists, one writer; literal argv, `Command::new` never shells | `repository.py:139,427-447`; `main.rs:590-597` |
| v3 DB misread after a downgrade | Forward-only guard raises when `user_version > SCHEMA_VERSION` | `migrations.py:173`; `design:29` |
| Cross-origin WS subscribe with the token unset | Pre-existing M-008 surface (`server.py:107-145`); M-013 adds no route or event — belongs to M-008 | `api/server.py:107-145` |
## Closure oracles still to pin
| ID | Owner | Oracle |
|---|---|---|
| F-1 | QA wave-1/2 | A parent-set canary variable must not appear in child output; `_env()` keys ⊆ the 9-name allowlist |
| F-2 | QA wave-1/2 | A title/log carrying `<img src=x onerror=…>` renders escaped, CSP meta present, no event attribute survives |
| F-3 | QA wave-1/2 | Two-project: foreign case id ⇒ `KeyError`; second result for one case ⇒ refused; patch naming another project's `run_id` ⇒ refused |
| F-4 | QA wave-1/2 | A proposal whose `new_source` adds `import subprocess` ⇒ no patch row, `patch_refused` |
| — | QA wave-1/2 | **These four assertions are named in `design:54-57` but absent from the test files**: no `canary`, `onerror`, cross-project refusal or `patch_refused` match under `tests/test/*.py`, and `checks_http_response.rs:397-418` classifies literal hosts only, not resolved addresses. Add them before those done-whens mean anything |
