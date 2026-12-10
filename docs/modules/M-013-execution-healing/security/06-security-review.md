---
feature-id: M-013
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
---
# M-013 — Execution & Healing · Security review (fresh pass, review stage)

**Scope.** F-045/046/047/052/053: `campaigns/{service,verdict}.py`, the v3 writer in `repository.py` + `storage/{db,migrations}.py`, `agents/{runner_healer,optimizer,analyzer}.py`, `evidence/{store,report}.py`, `browser/playwright_binding.py`, `crates/qa-runner-mcp/src/main.rs`. Checklist: OWASP GenAI LLM Top 10 **2026** (LLM01/05/06 — https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) + ASVS 5.0 **L2** (loopback single-user desktop, M-013 adds no route), then Top 10:2025 as coverage. No dependency or lockfile change in the reviewed paths ⇒ empty supply-chain branch.
**Boundaries traced (threat model B1–B8).** B1/B2/B3 runner child, payload, env (`main.rs:587-631`); B4 checks (`main.rs:857-871,958-997`); B5 proposer→diff→patch (`runner_healer.py:41-88,285-308`); B6 report (`report.py:18-99`); B7 campaign/patch/verdict writers (`service.py:108-412`, `repository.py:341-377,628-749`); B8 v3 migration (`migrations.py`, `db.py:196-229`).
**Revision.** Work order names `00630a2c5`; ticket validation revision `b00b5f6fa6a7`. `changes_walkthrough` shows **no uncommitted change under the M-013 product paths** (the dirty set is docs/M-010/M-001), so the bytes cited are the branch's committed bytes. This seat holds no shell: every item is **verified-by-read**; run evidence is the ticket's white-box gate at this revision (16 commands, `failed: []`, M-013 acceptance group green, both cargo targets) plus QA w1 receipts R1–R8.
**Out of scope.** M-007 apply path and the Tauri renderer of `report.html`, the six other MCP tools, TLS/redirect/proxy, hosted deployment (threat model §Out of scope).

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path · verification | Remediation | Owner |
|---|---|---|---|---|---|---|
| F-1 | B3 | operator secrets reached every spawned child (CWE-526) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N` Medium | **read, both sides**: `playwright_binding.py:50-63,154-160,166-172` builds the child env from the 12-name allowlist, never `os.environ`; `main.rs:593-611` `env_clear()` then re-adds the same 12. Canary oracle `test_f045_runner_healer.py:362-386`. **Closed.** | keep both lists equal | WO-5/6 |
| F-2 | B6 | report interpolated target/LLM text unescaped, no CSP (CWE-79/116) | `AV:N/AC:L/AT:N/PR:N/UI:A/VC:H/VI:L/VA:N/SC:N/SI:N/SA:N` Medium | **read**: `report.py:29-30` `html.escape(quote=True)` on every interpolation (`:56,59,65,83,90,99`), log in `<pre>`, `:18`+`:55` CSP `default-src 'none'; img-src data:; style-src 'unsafe-inline'`, no script/handler. Oracle `test_f047_evidence_v2.py` (R3). **Closed.** | — | WO-7 |
| F-3 | B7 | case set not tenant-checked (CWE-639/863) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:H/VA:N/SC:N/SI:L/SA:N` Medium | **read, all three seams**: design `service.py:151-177` resolves every id via `test_cases→test_scenarios→test_stories.project_id` and raises `KeyError` before `create_campaign`; record `service.py:211-273` takes the tenant from the stored campaign and `repository.py:670-681` refuses an unpinned case; patch `repository.py:352-363` resolves the run's owner. Oracles `test_f052_campaign_lifecycle.py:489-542` (R2). **Closed.** | — | WO-2/3 |
| F-4 | B5 | code-adding diff into a `PENDING_APPROVAL` patch (CWE-94) | `AV:L/AC:L/AT:N/PR:L/UI:A/VC:N/VI:H/VA:N/SC:N/SI:N/SA:N` Medium | **read**: `runner_healer.py:41-45,65-88` refuses added imports, `__`, shell/process/fs calls, quote-concatenation and deletion-only diffs; `:191-196` writes no row and records `patch_refused`. Oracle `test_f045_runner_healer.py:393-416` (R1). Deny-list residual = SEC-M13-06, Low, accepted (human approval compensates). | — | WO-9 |
| F-5 | B4 | `checks` SSRF pin was literal-string only (CWE-918) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N` Low | **read**: `main.rs:865-871` resolves the host and accepts only when **every** address `is_loopback()`; `:958-997` allows `http://` only and refuses userinfo (`:971-973`); grep of `crates/` finds `QA_CHECKS_ALLOW_REMOTE` only as the test's `env_remove` ⇒ **no remote hatch**. Oracle `checks_http_response.rs:405-424`. **Closed.** | — | WO-5 |
| F-6 | B1/B2 | runner binary resolved from an env var or `target/debug`, then executed (CWE-426/829) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N` Low | **read**: `runner_healer.py:201-223` requires an absolute path and refuses one inside the project's resolved `workspace_path`, called at `:112` before `McpRunnerClient` is built. Vacuous with no declared path (absolute `QA_RUNNER_MCP_BIN` is the anchor) — the accepted narrowing. No test exercises the refusal. | add the CLI oracle | WO-9 |
| F-7 | B7 | `insert_healing_patch` ownership guard no-op by omission (CWE-639) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` Low | **read**: `repository.py:352-363` — unknown `run_id` ⇒ `KeyError`; a campaign run with `project_id=None` ⇒ `ValueError`; a foreign `project_id` ⇒ `ValueError`. Keyword optional only for a legacy run with `campaign_id IS NULL`. Oracle `test_f052...:523-542`. **Closed.** | — | WO-2/9 |
| F-8 | B7 | reuse accepted `caller_supplied` equality (BR-3, OD-2) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` Low | **read**: `service.py:361-369` and `optimizer.py:29-42` both require the **consuming** campaign `build_identity=="git"` **and** the **producing** run `build_identity=="git"` (join `repository.py:739-749`), plus equal sha and `case_set_hash`. Oracles `test_f052...:278-299`, `test_f047_optimizer.py`. **Closed.** | — | WO-3/10 |
| F-9 | B7 | `case_set_hash` was `case_id@1`, so an edited payload kept a stale PASS (BR-3/4) | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` Low | **read**: `service.py:68-83` version = `sha256(payload_json)[:12]` (empty payload ⇒ `"1"`, the blessed reading); `design` hashes the live payloads `:140-145`; record re-derives the hash from live payloads `:294-297,312-322`. Oracle `test_f052...:128`. **Closed.** | — | WO-3 |
| RC-1 (re-raised: evidence gate) | B7 | a PASS could be recorded with no bundle, or by omitting a kwarg | — **closed** | **read**: `service.py:246-254` routes **every** PASS through `_gate_pass`, unconditional; `:275-310` → pinned-set drift ⇒ UNKNOWN, missing `evidence_dir` ⇒ UNKNOWN, missing `run_id` ⇒ UNKNOWN, incomplete or tampered bundle for the case's profile ⇒ UNKNOWN. Both kwargs are optional only for non-PASS verdicts, so omission cannot reach a PASS. Oracle `test_f052...:382-411` (`-k pass_without_evidence`: stored verdict UNKNOWN, `resume` ⇒ missing); that file is one of the M-013 acceptance files the gate reports green at this revision. **Closed.** | — | backend-dev |
| RC-2 (re-raised: profile drift) | B7 | a `payload_json` edit after `design` downgrades a browser case to a cheaper profile | `AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` Low | **read**: service seam **closed** — `:294-297` compares the live-payload hash to the pinned one before any PASS, and a browser→process edit changes the version, so it records UNKNOWN. Healer seam **open as SEC-M13-07-R**: `runner_healer.py:158-190` calls `repo.record_case_result` directly with only a `PROCESS_EVIDENCE_KINDS` bundle check and no hash comparison. | SEC-M13-07-R | backend-dev |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `evidence_dir` is a bare path, not re-derived from `(project, run, case)` | the caller is in-process trusted code; the shipped path is the store's own directory, never payload- or content-derived | `service.py:303-305`; `runner_healer.py:140,182` |
| healer records `case_status='PASS'` after the bundle gate turned the verdict UNKNOWN | `last_run_status` has no security consumer: grep of `app/` finds only writes plus the `load_tree` projection; `execution_runs.verdict` is authoritative and is UNKNOWN | `runner_healer.py:142-143,190`; `repository.py:710-713`; `service.py:381-401` |
| command/`cwd` injection through `payload_json` | the case child is arbitrary code by design (AC-42) and runs with no shell and literal argv; `cwd` grants nothing beyond that command | `main.rs:587-618`; threat model dismissed #2 |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none — no Critical, High or Medium is open on this change | — | — |

## Open Lows (accepted, non-blocking)
| ID | Owner | Closure oracle |
|---|---|---|
| SEC-M13-07-R — the healer write seam does not re-derive `case_set_hash`, so a drifted case set can still yield a reusable PASS (Low, same vector as F-9) | backend-developer | `pytest services/agent-orchestrator/tests/test/test_f045_runner_healer.py -q -k healer_refuses_a_drifted_case_set` (to be added; red today) |
| SEC-M13-05/06 — F-4 stays an advisory deny-list; human `PENDING_APPROVAL` is the compensating control | backend-developer | human review of every patch (accepted residual) |
| F-6 — containment is vacuous without a declared `workspace_path`, and no test exercises the refusal | qa-engineer | `pytest services/agent-orchestrator/tests/test/test_f045_runner_healer.py -q -k runner_binary_inside_the_workspace` (to be added) |
