---
feature-id: M-020
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
revision: 78241e62f6eafa858c0fdcf4528b7b131898fccb
last-updated: 2026-12-14T03:25:00Z
---
# Security review — M-020 Workbench UX, re-review at 78241e62f (provisioner fix 502192f01)

## Scope
Surface: the provisioning change this re-review owns — `app/mcp/provision.py` (whole file, HEAD bytes), `McpConnections.tsx:195-250` (the provision client), `orchestrator_entry.py:20-60`, `mcp_connections_router.py:354-386`, `nsis/provision-hooks.nsh`, `stage-sidecars.mjs`, `vendor-mcp.mjs`, `tauri.conf.json:39-45`; the previously reviewed panels `SkillsPanel.tsx`, `api/catalog.ts`, `SettingsDialog.tsx:47,563-571` are unchanged by 502192f01 and carry their prior evidence. Commits read: 502192f01 (provisioner + client), and the test 077d3e714 committed unchanged.
Checklist: **OWASP ASVS 5.0 Level 2**; chapters V2, V4, V8, V12, V13, V14, V16. OWASP Top 10:2025 as a coverage check — A01, A02, A03, A05, A08 reached, A06 not (no dependency-manifest change). Model/agent surface, [OWASP GenAI LLM Top 10 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/): no category reached — these files compose no prompt, retrieve nothing, call no tool.
Boundaries traced: **TB-6** upstream distribution → installed machine (installer `provision-hooks.nsh:30` → `orchestrator_entry.py:59-60` → `Provisioner._run` `:264-284`; and `POST /mcp/provision` → same job); **TB-2** server string → DOM (`step.detail` → `McpConnections.tsx:497-499`); **TB-1** renderer → loopback (`McpConnections.tsx:208-228`).
Evidence limit: this session holds no shell or computer capability (`capability_status`: files only), so `python -m pytest .../test_provision_integrity.py .../test_mcp_provision.py -q` and `npm run typecheck` were **not** run by me; every oracle below is for its owner. Source-level evidence caps confidence at `medium`.
Out of scope: installer Authenticode signing and the `"csp": null` webview gap (`tauri.conf.json:26-28`, M-007); the spawn gate and manifest pin (M-018); whether github.com/nodejs.org/registry.npmjs.org are themselves compromised — this review asks only whether the local side checks, and at this revision it does.

## Findings (S-items adjudicated, then new/surviving)
| ID | Status | Finding and evidence at this revision | CVSS v4.0 / severity | Owner |
|---|---|---|---|---|
| S-1 | **Closed** | Digest gate holds: `UV_SHA256` `:42` and `NODE_SHA256` `:45` are compared against the finished `.part` and a mismatch deletes it before the rename (`:189-196`), so no unverified archive can be renamed into `target`; extraction is reachable only through a returning `_download` (`:301-302`, `:342-343`). Packages carry exact versions (`:50-51`). uv and node shortcuts require a stamp binding **version and digest** (`:295-296`, `:339-340`); python-tools, node-packages and chromium require a stamp (`:315`, `:350-352`, `:371-373`). Oracle added at `tests/test_provision_integrity.py:63-71`. Surviving gap split out as R-1. | n/a (carried `High` cleared) | backend-developer |
| S-2 | **Closed** | Children no longer inherit the app environment: `CHILD_ENV_ALLOW` `:55-72`, `_child_env` `:105-109`, used at `:318`, `:359`, `:379`. Panel text is one line, URL-userinfo-redacted and capped at 300 (`_safe` `:99-102`), applied at `:280`, `:332`, `:362`, `:382`. Oracle `:74-90`. Residual redaction scope split out as R-3. | n/a (carried `Low` cleared) | backend-developer |
| S-3 | **Closed** | The provision client now refuses redirects: `redirect: "error"` at `McpConnections.tsx:215` with the reasoning comment `:213-214`, and all three provision calls route through it (`:241-248`). | n/a (carried `Low` cleared) | frontend-developer |
| R-1 | Open (new, surviving S-1(c)) | **The python-tools stamp is written without installing when the directories already exist.** `missing` is computed before the stamp test (`:313`), the stamp test falls through when stale (`:315`), and the install loop iterates `missing` only (`:324`) — so a stale or absent stamp yields zero installs and `:334` still writes the new pins. A `PY_TOOLS`/`UV_VERSION` bump, or an interrupted first install (the stamp is written only after the loop, `:334`), leaves the old or partial tree attested as current. Not re-rated High: the only actor who can plant that tree already writes as this user, and the benign path is an availability/attestation defect, not code execution. (CWE-345) | `AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L/SA:N` — **Low** | backend-developer |
| R-2 | Open (new) | **Three stamps bind specs, not digests, and the browser revision is not bound at all.** `python-tools` `:314`, `node-packages` `:349` and `chromium` `:370` record version strings; the chromium shortcut accepts any `chromium-*` revision (`:371`), while the revision fetched is chosen by the `playwright` transitive that `npm install` resolves at `:357` with no lockfile — so a changed transitive or a registry-side substitution changes what lands and the stamp cannot tell. (CWE-345, CWE-494) | `AV:N/AC:H/AT:P/PR:N/UI:A/VC:N/VI:L/VA:N/SC:N/SI:L/SA:N` — **Low** | backend-developer |
| R-3 | Open (new, residual of S-2) | **`_safe` redacts only `://user:pass@`.** A credential echoed bare — a private-registry 401 body, a `?token=` query — survives, truncated at 300 (`:96-102`). The env allowlist stops `PIP_INDEX_URL`/`UV_*` crossing, but npm and uv still read `%USERPROFILE%\.npmrc` and `%APPDATA%\uv` (allowlisted `:64-69`), so a stderr echo remains possible; the sinks are the same user's panel and the installer log. (CWE-209) | `AV:L/AC:H/AT:P/PR:L/UI:N/VC:L/VI:N/VA:N/SC:L/SI:N/SA:N` — **Low** | backend-developer |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| A digest mismatch still reaching extraction or execution | The rename is after the comparison, a mismatch unlinks the `.part` and raises, and `_unzip`/spawn are reachable only through a returning `_download`; the `except Exception` retry re-runs the whole transfer, it never reuses the refused bytes | `provision.py:189-196,155-165,301-303,342-344` |
| A tampered archive shape (zip-slip, nested flatten collision) | The bytes are now byte-identical to the pinned upstream release, and `extractall` still strips absolute paths and `..`; the flatten step only moves children inside the destination | `:199-211` |
| A planted `uv.exe`/`node.exe` surviving the shortcut | The shortcut needs the stamp; without it the step re-downloads and `_unzip` overwrites the planted file from the verified archive | `:296-306`, `:340-347` |
| Credential in a provisioning URL or query, or a client-side token | Unchanged: no query carries a secret, the bearer is a header, the job id is server hex, and neither panel writes storage | `McpConnections.tsx:230-248`; `provision.py:230`; no `localStorage` in the two panels |
| Cross-site `POST /mcp/provision` | The router sits behind `_require_settings_token`, so an unauthenticated bodyless post is refused before the handler; no permissive CORS layer answers it | `server.py:206-227,381` |
| NSIS command injection or a privileged context | The path is quoted, `nsExec` runs `CreateProcess` with no shell, a Windows path cannot contain `"`, and the install is per-user so nothing elevates; a cancelling failure installs no artifact at all | `provision-hooks.nsh:15-18,30-36`; `tauri.conf.json:41` |
| AC-13 regression, or a secret bound to a control in the new panels | Neither commit touches `SchemaField.tsx` or `api/settings.ts`, so the oracle's inputs are byte-identical; `/mcp/connections` still emits no command, argv or env | commit 502192f01 (2 files); `tests/configuration_center.test.ts:70-78`; `mcp_connections_router.py:115-128` |

## Must-fix items (open Lows — non-blocking, each needs an oracle)
| ID | Owner | Closure oracle |
|---|---|---|
| R-1 | backend-developer | A test seeds `uv-tools/markitdown-mcp` + `browser-use` with no stamp and asserts the install command is invoked for both (a monkeypatched `_run_with_retry` recording its argv) and that no stamp is written when it fails; the same test covers a `PY_TOOLS` bump. |
| R-2 | backend-developer | A committed lockfile (or `playwright` pinned as a direct `NODE_PACKAGES` entry) and a chromium stamp naming `chromium-<revision>`; a test asserts a `pw-browsers` holding a revision the stamp does not name re-runs the install. |
| R-3 | backend-developer | `_safe("... _authToken=abc123 ... https://h/x?token=abc123")` redacts both, asserted in `test_provision_integrity.py` beside the existing URL-userinfo case (`:74-82`). |

## Notes (key_findings)
- `note:` the four contract questions at this revision — (1) no stored secret bound to a control in either panel; (2) no credential in a URL or query and no client-side token; (3) the installer fetches over HTTPS to pinned `github.com/astral-sh/uv/releases` and `nodejs.org/dist` (`:38-45`), now digest-gated, and a failure path fetches nothing further so it cannot install an unverified binary; (4) no injection or unquoted path reaches a privileged context.
- `gap:` **still red at HEAD and not mine to fix:** `tests/skills_panel.test.ts:19` asserts `/tab === "skills" && <SkillsPanel \/>/`, but the mount is `SettingsDialog.tsx:563` `&& (` with `<SkillsPanel />` on `:568` — the assertion cannot match. Owner `qa-engineer`.
- `note:` `step["detail"] = f"đã có sẵn {uv_exe}"` (`provision.py:297`) sets an absolute local path outside `_safe`, contradicting `summary()`'s "no local paths" (`:405`) — same-user disclosure, cosmetic; `_download`'s `except Exception` also retries a digest mismatch three times (wasteful, not a hole). `intel-drift: n/a` — no canonical intel listed for this module.
