---
feature-id: M-013
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
---

# M-013 Execution & Healing — security review, round 3 (revision `17bcbde02`)

## Scope

- **Surface.** F-045 healer, F-047 evidence/report, F-052 campaign lifecycle, F-053 verdict/HTTP-check, MCP runner child spawn. Whole tree read; `changes_walkthrough` returns "No changes to review" ⇒ the bytes cited are the committed ones (HEAD sha not re-read: no shell this turn).
- **Checklist.** OWASP ASVS 5.0 L2 for the report sink (V1 encoding, V5 validation); OWASP GenAI LLM Top 10 2026 (edition named by my role baseline; not fetched this session — no web tool issued) for the heal-proposal surface; `app/api/` has no campaign/patch route, so ASVS web chapters reach only the offline report.
- **Boundaries traced.** parent env→child · payload→argv/cwd · runner binary→spawn · case content→report HTML · proposal→patch · caller→campaign/patch repository and verdict · evidence dir→verdict/reuse.
- **Execution / out of scope.** No shell this turn: every "run" below is a QA receipt (`qa/07-qa-report-w2.md` R1–R16), every "read" is my own read. Tauri rendering of `report.html` (M-007), `knowledges/`, git-history secrets are out of scope.
## Controls — F-1..F-9 and the two re-raised items

| Control | Evidence (file:line, read this pass) | Verified |
|---|---|---|
| **F-1** env allowlist + `env_clear` | Client `playwright_binding.py:50-63,154-160` builds the child env from `_ENV_ALLOWLIST` only (+ the two roots); server `main.rs:593` `env_clear()` then 12 allowlisted names `:594-611`. Real-spawn oracle `test_f045_runner_healer.py:362-384` (canary absent, `PATH` present). | read + run (R1/R16) |
| **F-2** report escaping + CSP | `services/agent-orchestrator/app/evidence/report.py:18,29-30` `CSP` const + `_esc(quote=True)` on every interpolation, `:55` `default-src 'none'; img-src data:`, `store.py:150-165` renders only `verify_bundle` entries. Oracle `test_f047_evidence_v2.py:150`. | read + run (R4/R16) |
| **F-3** tenant refusal | design `service.py:128,151-177` (`KeyError` before `create_campaign`); record `repository.py:667-681` (campaign project equality + pinned-set membership); patch `repository.py:352-363`. One tenant test per seam `test_f052_...:463,478,497`. | read + run (R5/R16) |
| **F-4** patch-scope refusal + `patch_refused` | `runner_healer.py:65-88` `_diff_is_safe` (refuses any `+` line matching `_FORBIDDEN_CALL`, any dunder, deletions), `:191-196` records `patch_refused`, `repository.py:336-377` typed `ValueError`. Oracle `test_f045:393-416` (0 rows, POM sha unchanged, status recorded). | read + run (R1/R16) |
| **F-5** loopback, userinfo, no remote hatch | `main.rs:865-872` resolves once and refuses unless **every** address `is_loopback()`; `:969-973` `@` userinfo refused; `:1028-1035` literal host must be loopback/`::1`. No remote escape: `QA_CHECKS_ALLOW_REMOTE` appears only in `crates/qa-runner-mcp/tests/checks_http_response.rs:69` (`env_remove`). | read + run (R10) |
| **F-6** runner binary containment | `runner_healer.py:112` called before the client exists; `:201-223` absolute-path requirement + `resolve()`d `root in target.parents` refusal against `projects.workspace_path`. Narrowing when `workspace_path` is NULL (design:59) stands. **No oracle exists** (no test references `_assert_runner_contained`). | read only |
| **F-7** mandatory `project_id` | `repository.py:352-362` — a campaign run with no `project_id` raises `ValueError` rather than writing an unattributed patch. | read + run (R5) |
| **F-8** reuse gated on `git` | `service.py:361-368` requires `build_identity == "git"` on the **consuming campaign and the producing run**, plus equal sha and `case_set_hash`; a PASS on an unresolved build is counted `stale` (`:402-406`); `optimizer.py:37-41` mirrors it. | read + run (R2) |
| **F-9** payload fingerprint / hash re-derived | `service.py:68-83` version = `sha256(payload)[:12]`; `:140-145` pinned at design; `:312-322` `_current_case_set_hash` re-derives from live payloads at record time. | read + run (R5) |
| **Item 1 — evidence gate** | `service.py:246-254` calls `_gate_pass` for **every** PASS (unconditional, no `and evidence_dir`); `:275-310` refuses on hash drift, missing `evidence_dir`, missing `run_id`, and incomplete/tampered bundle for the live profile. No kwarg omission reaches a PASS. Oracle `test_f052:356-385`; `-k pass_without_evidence` → 1 passed. | read + run (R15, and inside the gate's `test_f052` group) |
| **Item 2 — profile drift** | Closed on this seam: hash-first at `service.py:294-297`, so an edited payload is UNKNOWN before a profile is chosen. Still open (Low) on the healer seam — SEC-M13-07-R below. | read |
## Findings

| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path & compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-M13-07-R | evidence dir → verdict/reuse | Drift check absent on the healer write path: `runner_healer.py:143,158-170` records PASS via `Repository.record_case_result` with `PROCESS_EVIDENCE_KINDS` and no `case_set_hash` comparison, so a browser case whose payload gained a `command` after `design` can PASS on a log-only bundle, and `service.py:361-368` reuses it for a sibling campaign pinned before the edit (the producer's pinned hash is unchanged). CWE-345/CWE-693. | `CVSS:4.0/AV:L/AC:H/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L/SA:N` — **Low** | Needs DB write to `payload_json` after `design` + a campaign designed before the edit + a payload that yields parsed PASS counts (a browser payload alone raises `ValueError` at `:129`). No route exposes it; PASS still requires a complete log bundle bound to that run/case; single-user loopback. | In `_run_case`, refuse the record when `_current_case_set_hash(campaign_id) != campaign["case_set_hash"]`, or derive the profile from the campaign pin. | backend-developer |
## Dismissed candidates

| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `evidence_dir` not bound to (project, run, case) at the service gate | The caller who chooses the path already holds the ungated repository seam, so no boundary is crossed; only two in-process callers exist | `service.py:303`; `repository.py:628-656` takes `verdict` verbatim; callers `service.py:260`, `runner_healer.py:173` |
| Placeholder payloads `None`/`""`/`"{}"` all version `"1"` | All three also resolve to `V2_KINDS`, so the normalisation cannot move a case to a cheaper profile | `service.py:68-72`, `:325-340` |
| 48-bit per-case hash truncation | A colliding downgrade needs ~2^48 crafted payloads and then a real run | `service.py:72` |
| UNKNOWN run still writes exit-derived `last_run_status` (code review R2) | Display/index column only; `resume` and `select` decide on `verdict`, so no security decision reads it | `runner_healer.py:143`; `service.py:361`; `optimizer.py:33` |
## Must-fix items

| ID | Owner | Closure oracle |
|---|---|---|
| — none: no Critical, High or Medium is open, so release is **not blocked** | — | — |
