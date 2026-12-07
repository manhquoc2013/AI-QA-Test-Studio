---
feature-id: M-007
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-07
---

# Security Review — M-007 Tauri Desktop UI & Supervisor (realised diff)

## Scope
- Surface: apps/desktop-ui/** (13 files) + crates/qa-supervisor/** (4 files) + workspace Cargo.toml, from the committed M-007 diff (triage head 60059a65; working tree adds docs only).
- Method: OWASP ASVS 5.0 Level 1 (local single-user desktop utility, §13 Q-04 no auth; not internet-facing, no personal data). Chapters: V5 Validation, V9 Client-side, V14 Configuration. Coverage check: OWASP Top 10:2025 (A04/A05/A07) and OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the generated-output display surface.
- Boundaries traced: B1 supervisor↔spawned children (spawn→stop/timeout/Drop→kill_tree); B2 UI←orchestrator WS bridge ws://127.0.0.1:8000 (onmessage→parseWsEvent→dispatch→App state→components); B3 render of agent/LLM text; B4 UI outbound chat JSON; B5 evidence paths.
- Out of scope: orchestrator WS server side (Origin/auth — not in this diff), src-tauri shell (deferred), docs.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-1 | B1 | TOCTOU: tree-kill on a recycled pid kills an unrelated process (CWE-672/367) | AV:L/AC:H/AT:P/PR:N/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:L — Low | Child exits → healthcheck reaps it (lib.rs:213-216) → OS reuses the pid → stop()/stop_all()/Drop kill the stale pid with no liveness re-check (lib.rs:238, 257, 357; taskkill /T /F :438-440, killpg :532); wait_timeout keeps the dead-pid handle tracked (lib.rs:303), widening the window. No compensating control; downgraded from Medium — narrow reuse window, local user, an attacker with local code exec can already kill processes directly. | Re-check try_wait before kill; adopt Windows Job Object (KILL_ON_JOB_CLOSE) / Linux pidfd — upgrade paths the code comments already name | agent-785 (M-007 backend) |
| SEC-2 | B1 | Orphan escape defeats the no-orphan guarantee; kill failure silently reported as success (CWE-754) | AV:L/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:L — Medium | Deterministic on Windows: child double-forks then exits → taskkill "not found" → Ok(false); TerminateProcess fallback reaches only the dead direct pid (lib.rs:452-477) → grandchild survives Drop/timeout (AC-13/§7.2 broken); Unix: setsid() escapes killpg; Err→AlreadyExited mapping (lib.rs:426, 519) hides real kill failures and stop()'s wait() can then block forever on a live child (lib.rs:240). Tests cover only parent-stays-alive. | Job Object KILL_ON_JOB_CLOSE at spawn; propagate kill failure as Err; bound wait() | agent-785 (M-007 backend) |
| SEC-3 | B2 | Unvalidated WS payload crashes the shell (CWE-20/790) | AV:L/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:L — Low | parseWsEvent validates only the event name (useWebSocket.ts:24-40); any sender on the unauth ws:// bridge sends sop.updated {artifact:{}} → App.tsx:51 setArtifact({}) → TestTree.tsx:42 artifact.stories.map TypeError → no error boundary → blank shell; healing.diff_ready with non-string diff → split() crash (ScriptDiffViewer.tsx:30). Compensating: React JSX escapes all text (grep: zero dangerouslySetInnerHTML/innerHTML/eval/document.write) — crash only, no code exec. | Runtime payload schema validation in parseWsEvent + root error boundary + CSP meta | agent-790 (M-007 frontend) |

## Dismissed candidates
| Candidate | Why not a finding | Evidence |
|---|---|---|
| Command/path injection into spawn | No shell anywhere: Command::new + args vec, pid is u32-formatted | lib.rs:174-190, 438-440 |
| XSS via WS/LLM content | Zero unsafe sinks; React text nodes escape | grep: 0 hits for dangerouslySetInnerHTML/innerHTML/eval/document.write |
| Unsafe FFI misuse | Signatures match Win32/POSIX ABI; extern "system"/"C"; handle closed on every path | lib.rs:408-413, 482-496, 505-507 |
| Evidence-path exploitation | Display-only string; no open/link/fetch | EvidenceTab.tsx:54-56 |
| Secret leakage outbound (UI) | Only outbound channel is chat→orchestrator, JSON-escaped; masking owed server-side (KB-006) | App.tsx:194; grep mask → 0 hits |
| sup_helper pidfile write | Test-only bin, same trust domain | sup_helper.rs:1-11 |

## Must-fix
| ID | Owner | Closure oracle |
|---|---|---|
| SEC-1 | agent-785 | Test: stop after the child was reaped must not kill a stale pid; Job Object/pidfd integration test |
| SEC-2 | agent-785 | Integration test: grandchild spawned by a parent that double-forks+exits does not survive stop/Drop (Windows + Unix); stop() returns Err when both kill paths fail |
| SEC-3 | agent-790 | Unit test: malformed payloads rejected by parseWsEvent; error boundary render test; CSP meta present |

## Key findings (should-fix / notes)
- CSP absent from index.html (ASVS 5.0 V14): add `default-src 'self'; connect-src ws://127.0.0.1:8000` — Low.
- wait_timeout holds the registry mutex for its whole poll (lib.rs:278-308): stop_all/Drop/spawn block up to the full timeout — self-DoS foot-gun; per-child locks recommended.
- spawn()'s Timeout is never stored or enforced (lib.rs:174-196): F-024-BR-1 "mandatory timeout" is caller-discipline only — accept or fix.
- taskkill "not found" matching is locale-dependent (lib.rs:462): AC-12 idempotence breaks on non-English Windows (functional note).
- Orchestrator WS bridge must enforce Origin + loopback auth before its events are trusted — held by services/agent-orchestrator (outside this diff).
- SecretMasker: UI renders backend text unmasked — defense-in-depth gap only; no outbound leak path.
- Supply chain: qa-supervisor std-only (0 deps); desktop-ui pinned via package-lock.json, dev `npm audit` = 0 vulnerabilities; advisory coverage limited (no advisory feed held here); no SBOM/SLSA claim in the workspace.
- apps/desktop-ui/test/ referenced by the briefs does not exist: AC-16/17/18/20 are compile-verified only; behavioral coverage owed by QA wave-2.
- intel-drift: n/a — no canonical intel (actor-registry/permission-matrix/sitemap/integrations/data-model) was named in this brief.
