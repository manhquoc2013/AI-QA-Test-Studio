---
feature-id: M-013
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
---
# M-013 — Execution & Healing · Threat model (design stage, rev 5 — plan rev 3 re-check)
**Method.** Threats are classified per trust boundary with STRIDE and one traced data path each; severity is a CVSS v4.0 vector justified from that path. Agent surface: OWASP GenAI LLM Top 10 **2026** (LLM01, LLM05, LLM06 — https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/). Web surface: ASVS 5.0 **L2** (loopback only; M-013 adds no route). **Deployment fact** setting every precondition: single-user desktop, `127.0.0.1`, no hosted multi-tenancy (`api/server.py:3-15,34`) — the attacker is *content*, not a remote client. **Rev 5:** design plan rev 3 reconciles F-3/F-5/F-7/F-8/F-9 with concrete predicates; F-1/F-2/F-4/F-5 are already verified in source, while **F-3's predicate is specified but not yet in `campaigns/service.py`** — that is WO-3's gate, not a design gap. **Out of scope:** the other six MCP tools, TLS/redirect/proxy of `checks`, the UI patch-apply path (M-007), hosted deployment.
## Trust boundaries and traced paths
| ID | Boundary | STRIDE | Path traced |
|---|---|---|---|
| B1 | orchestrator → `qa-runner-mcp` child | T, I | `playwright_binding.py:154-160`; `main.rs:51-52`, `:78`, `:861` containment |
| B2 | runner → test process (`payload_json.command/args`) | E, I | `test_f045_runner_healer.py:70-81`; `main.rs:596-606` no shell, `cwd` |
| B3 | orchestrator/runner env → test child | I | `playwright_binding.py:155` allowlist; `main.rs:602-606` `env_clear` |
| B4 | runner → target URL (`checks`) | E | `main.rs:855-863` resolve-then-loopback; `:945` userinfo refused |
| B5 | target/page text → proposer → diff → M-007 apply | T, S | `runner_healer.py:52-60` `_diff_is_safe`; `repository.py:306-340` |
| B6 | evidence text → `report.html` → browser | S, X | `evidence/report.py:29-30` `_esc`, `:55` CSP meta |
| B7 | caller → campaign/patch repository and verdict | E, I | `campaigns/service.py:87-126`, `:211-238`; `repository.py:348`, `:551-563` |
| B8 | v3 migration over an existing DB | T | `migrations.py:173`; `db.py:166-182` |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Status after plan rev 3 | Owner |
|---|---|---|---|---|---|
| F-1 | B3 | Operator secrets reached every spawned test process (CWE-526) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N` — Medium | **Closed in code** — `playwright_binding.py:155` allowlist, `main.rs:602-606` `env_clear` + 12 names; canary `QA_CANARY_9f3a17` absent, `PATH` arrives | WO-5/6 |
| F-2 | B6 | `report.html` interpolated target/LLM text unescaped, no CSP (CWE-79/CWE-116) | `AV:N/AC:L/AT:N/PR:N/UI:A/VC:H/VI:L/VA:N/SC:N/SI:N/SA:N` — Medium | **Closed in code** — `report.py:29-30` `quote=True`, `:55` CSP, no script/handler; `<img src=x` escaped | WO-7 |
| F-3 | B7 | Case set not tenant-checked at design time: campaign A pins project B's case, whose arbitrary `payload_json` then runs under A's attribution (CWE-639/CWE-863) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:H/VA:N/SC:N/SI:L/SA:N` — Medium | **Design closed (plan:18), CODE STILL OPEN** — `service.py:87-126` has no ownership lookup and `campaign_cases` (`db.py:174-177`) FKs only to `test_cases(id)`. WO-3's predicate: resolve every id via `test_cases→test_scenarios→test_stories.project_id` before `create_campaign`, `KeyError` on first foreign/unknown, zero rows left | WO-3 |
| F-4 | B5 | Diff could carry arbitrary code into a `PENDING_APPROVAL` patch (CWE-94; LLM05/06) | `AV:L/AC:L/AT:N/PR:L/UI:A/VC:N/VI:H/VA:N/SC:N/SI:N/SA:N` — Medium | **Closed in code** — `runner_healer.py:40,52-60` refuses added imports and shell/process/filesystem calls; no row, `patch_refused` | WO-9 |
| F-5 | B4 | `checks` SSRF pin was literal-string only (CWE-918) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Closed in code and in text** — `main.rs:857-863` resolves and requires every address loopback; plan:19 now states the crate never reads `QA_CHECKS_ALLOW_REMOTE` (OD-4 closed: no hatch) | WO-5 |
| F-6 | B1/B2 | Runner binary resolved from an env var or `target/debug`, then executed (CWE-426/CWE-829) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` — Low | **Accepted with the recorded narrowing** (plan:60) — absolute, outside `projects.workspace_path`; vacuous without a declared path, so an absolute `QA_RUNNER_MCP_BIN` is the trust anchor | WO-9 |
| F-7 | B7 | `insert_healing_patch` ownership guard could no-op by omission (CWE-639) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Design closed (plan:16)** — `project_id` required for a campaign run (absent ⇒ `ValueError`), optional only for legacy M-006 runs | WO-2/9 |
| F-8 | B7 | OD-2 reuse accepted `caller_supplied` equality (BR-3) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Design closed (plan:9)** — reuse requires `build_identity == "git"`; `service.py:230-233` still tests truthiness only until WO-3 lands | WO-3 |
| F-9 | B7 | `case_set_hash` = `case_id@1`, so an edited payload kept a stale PASS (BR-3/BR-4) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | **Design closed (plan:18,59)** — `version` becomes the payload fingerprint (`sha256(payload_json)[:12]`); the QA literal `case_id@1` assertion must be re-expressed against the derived token | WO-3 / QA |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `run_id`/`case_id` traversal into the evidence tree | Store validates every segment; the runner canonicalises and confines | `evidence/store.py`; `main.rs:1218-1225` |
| SQL injection / shell metacharacters | Parameterised statements, column allowlists, one writer; literal argv, `Command::new` never shells | `repository.py`; `main.rs:596-606` |
| v3 DB misread after a downgrade | Forward-only guard raises when `user_version > SCHEMA_VERSION` | `migrations.py:173` |
| Cross-origin WS subscribe with the token unset | Pre-existing M-008 surface (`server.py:107-145`); M-013 adds no route or event | `api/server.py:107-145` |
## Must-fix and open items
| ID | Owner | Closure oracle |
|---|---|---|
| F-3 | WO-3 | `pytest tests/test/test_f052_campaign_lifecycle.py::test_f3_cross_project_case_is_refused_by_design -q` from `services/agent-orchestrator` goes green; red on the current tree by static trace |
| F-8, F-9 | WO-3 | Equal `caller_supplied` sha on a changed tree ⇒ no reuse; edited payload ⇒ `stale` |
| — | QA | Re-express the `case_id@1` hash assertion against the payload fingerprint (plan:59); and settle the refusal wording: plan:16 says a second `(campaign, case)` result is refused, while `service.py:160-208` forwards an optional `run_id` and itself refuses nothing — state whether a repeat updates that run row or is rejected, so AC-34 and the plan agree |
