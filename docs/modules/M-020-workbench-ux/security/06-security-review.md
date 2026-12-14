---
feature-id: M-020
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
last-updated: 2026-12-14T04:10:00Z
---
# Security review — M-020 Workbench UX, re-review at dbb75a547

## Scope
Surface: the four contract points at candidate `dbb75a547` — `SettingsDialog.tsx:47,563-571`; `McpConnections.tsx` (client `:201-250`, panel `:393-646`); `SkillsPanel.tsx`; `api/catalog.ts`; `provision.py`; `nsis/provision-hooks.nsh`; `orchestrator_entry.py:20-60`; `stage-sidecars.mjs`; `vendor-mcp.mjs`; `tauri.conf.json:30-45`; and the routes they reach (`mcp_connections_router.py:115-128,354-386`, `server.py:206-227,381,437`).
Checklist: **OWASP ASVS 5.0 Level 2**; V2, V4, V8, V12, V13, V14, V16. OWASP Top 10:2025 coverage — A01, A02, A03, A05, A08 reached; A06 not (no dependency-manifest change). Model/agent surface, [OWASP GenAI LLM Top 10 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/): no category reached — these files compose no prompt, retrieve nothing, call no tool.
Boundaries traced: **TB-6** upstream → installed machine (`provision-hooks.nsh:30` → `orchestrator_entry.py:59-60` → `provision.py:264-284`; and `POST /mcp/provision` → same job); **TB-2** server string → DOM (`step.detail` → `McpConnections.tsx:500-502`); **TB-1** renderer → loopback (`McpConnections.tsx:208-228`).
Delta verified: `changes_walkthrough 78241e62f..dbb75a547` and `502192f01..dbb75a547` each return 4 files (`skills_panel.test.ts`, `_state.md`, `qa/07-qa-report-w2.md`, this report) — `provision.py`, `McpConnections.tsx`, `SchemaField.tsx` and the packaging files are byte-unchanged since the audited revision. The uncommitted tree holds only `_state.md` plus the archived `08-review-report.md` and `06-security-review.md`; product bytes equal HEAD. The oracle amendment is test-only: `readFileSync` of source plus regex, node builtins only, no product import, no network — it strengthens (requires both mounts in the tab) and adds no capability or data flow.
Evidence limit: this session holds files only (`capability_status`: no exec/browser), so `npm run typecheck`, the node suites and the installer were **not** run by me; QA's receipts are cited and source-level evidence caps confidence at `medium`.
Out of scope: installer Authenticode signing and `"csp": null` (`tauri.conf.json:26-28`, M-007); the MCP spawn gate and manifest pin (M-018, unchanged); whether github.com, nodejs.org, npm or PyPI are themselves compromised — this review asks only whether the local side checks.

## Findings
| ID | Status | Finding and evidence at dbb75a547 | CVSS v4.0 / severity | Owner |
|---|---|---|---|---|
| S-1 | **Closed** | Digest gate holds: `UV_SHA256` `:42` and `NODE_SHA256` `:45`; the finished `.part` is hashed and a mismatch unlinks it and raises before the rename (`provision.py:189-196`); extraction is reachable only through a returning `_download` (`:301-303,342-344`). Packages are exact-version pinned (`:50-51`). `uv`/`node` shortcuts require a stamp binding version **and** digest (`:295-296,340-341`). | n/a (carried `High` cleared) | backend-developer |
| S-2 | **Closed** | Children no longer inherit the app environment: `CHILD_ENV_ALLOW` `provision.py:55-72`, `_child_env` `:105-109`, used at `:318,359,379`; panel text is one line, URL-userinfo-redacted and capped at 300 (`_safe` `:96-102`) at `:280,332,362,382`. | n/a (carried `Low` cleared) | backend-developer |
| S-3 | **Closed** | The provision client refuses redirects: `redirect: "error"` `McpConnections.tsx:215` (comment `:213-214`), all three calls route through it (`:230-248`). | n/a (carried `Low` cleared) | frontend-developer |
| R-1 | Open (residual S-1c) | **python-tools stamp written without installing when the dirs already exist.** `missing` is computed before the stamp test (`provision.py:313`); a stale or absent stamp skips the install loop (`:324`) and still writes the new pins (`:334`). A `PY_TOOLS`/`UV_VERSION` bump or an interrupted first install leaves the old or partial tree attested as current. Attestation defect, not code execution. (CWE-345) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L/SA:N` — **Low** | backend-developer |
| R-2 | Open | **Three stamps bind specs, not digests; the browser revision is not bound.** `python-tools` `:314`, `node-packages` `:349`, `chromium` `:370` record version strings; the chromium shortcut accepts any `chromium-*` (`:371`) while the fetched revision is chosen by the `playwright` transitive `npm install` resolves (`:356-359`, no lockfile). Registry-side substitution or a changed transitive cannot be told by the stamp. (CWE-345, CWE-494) | `AV:N/AC:H/AT:P/PR:N/UI:A/VC:N/VI:L/VA:N/SC:N/SI:L/SA:N` — **Low** | backend-developer |
| R-3 | Open (residual S-2) | **`_safe` redacts only `://user:pass@`.** A bare credential (a private-registry 401 body, a `?token=` query) survives, truncated at 300 (`provision.py:96-102`). The env allowlist blocks `PIP_INDEX_URL`/`UV_*`, but npm/uv still read `%USERPROFILE%\.npmrc` and `%APPDATA%\uv` (allowlisted `:64-69`); sinks are the same user's panel (`McpConnections.tsx:500-502`) and installer log (`orchestrator_entry.py:49`). (CWE-209) | `AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:L/SI:N/SA:N` — **Low** | backend-developer |

## Contract answers (points 1–4)
| # | Contract | Answer at dbb75a547 | Evidence |
|---|---|---|---|
| 1 | No stored secret bound to a control in either new panel; SchemaField/AC-13 intact | **Holds** — `SkillsPanel` renders name/purpose/requires/install/reference only; `McpConnections` renders id/name/level/counts/reason/`last_error`/`message`, never `manifest_sha256`, command, argv or env; the catalog is static. `SchemaField.tsx` untouched and `value={stored…}`/`type="password"` absent, `buildSecretRef(draft.ref)` `:217`, mask `:311` | `SkillsPanel.tsx:95-113`; `McpConnections.tsx:26-42,545-604`; `mcp_connections_router.py:115-128`; `ac13_secret_negative.test.ts:14-44` |
| 2 | `/mcp/provision` as the renderer sees it: no credential in URL/query, no client-side token, error text does not echo secrets | **Holds (residual R-3)** — no query carries a secret (`?scope=global&scope_id=` only), the job id is server hex, the bearer is a header, `redirect:"error"`, and no storage write exists in the two panels | `McpConnections.tsx:230-248`; `provision.py:230`; grep `localStorage` = 0 in the panels |
| 3 | Installer downloads: what/where/transport/integrity; whether a failure path can install an unverified binary | **Holds** — HTTPS to pinned `github.com/astral-sh/uv/releases/download/0.13.14/…` and `nodejs.org/dist/v22.14.0/…` (`provision.py:38-45`), SHA-256-gated before rename (`:189-196`); a non-zero exit raises the retry/cancel prompt and cancel completes with no new artifact (`provision-hooks.nsh:30-36`; `orchestrator_entry.py:50-54`). Residual attestation gaps = R-1/R-2 | `provision.py:37-51,189-196,301-344`; `provision-hooks.nsh:30-36` |
| 4 | Shell/NSIS injection or unquoted path reaching a privileged context | **None** — `"$R2" --provision` is double-quoted (`provision-hooks.nsh:30`), `nsExec` uses `CreateProcess` (no shell), a Windows path cannot contain `"`, `$INSTDIR` is installer-set, the install is per-user (`tauri.conf.json:41`) so nothing elevates, and Push/Pop balance across the early `Goto` (`:11-13,21,40-42`) | `provision-hooks.nsh:15-18,30`; `tauri.conf.json:41,43` |

## Dismissed candidates
| Candidate | Why not a finding | Evidence |
|---|---|---|
| Digest mismatch or a failed step reaching extraction/execution | The rename is after the comparison; a mismatch unlinks the `.part` and raises, `_unzip`/spawn are reachable only via a returning `_download`, and a non-zero exit stops the job so cancel installs nothing further | `provision.py:189-196,301-303,342-344`; `provision-hooks.nsh:32-36`; `orchestrator_entry.py:50-54` |
| `vendor-mcp.mjs` downloads reaching users | Not wired to any npm script; `stage-sidecars.mjs` deletes `uv`/`uv-cache`/`node`/`pw-browsers` from `binaries/` before packaging | `package.json:13`; `stage-sidecars.mjs:39-45` |

## Must-fix items (open Lows — non-blocking, each needs an oracle)
| ID | Owner | Closure oracle |
|---|---|---|
| R-1 | backend-developer | A test seeds `uv-tools/markitdown-mcp` + `browser-use` with no stamp and asserts `_run_with_retry` is invoked for both and that no stamp is written on failure; covers a `PY_TOOLS` bump. |
| R-2 | backend-developer | A committed lockfile (or `playwright` pinned as a direct `NODE_PACKAGES` entry) and a chromium stamp naming `chromium-<revision>`; a `pw-browsers` revision the stamp does not name re-runs the install. |
| R-3 | backend-developer | `_safe("… _authToken=abc123 … https://h/x?token=abc123")` redacts both, asserted in `test_provision_integrity.py` beside the URL-userinfo case. |

`note:` Verdict Pass at dbb75a547: no open Critical/High, all three in-scope boundaries reviewed, three open Lows owned with closure oracles; the amended `skills_panel.test.ts` closes the prior red gap and changes no product byte. `intel-drift: n/a` — no canonical intel listed. Journal line for its author: `2026-12-14 — M-020 security re-review Pass at dbb75a547: provisioner digest gate unchanged since 502192f01; open Lows R-1/R-2/R-3 (attestation/redaction).`
