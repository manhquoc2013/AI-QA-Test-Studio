---
feature-id: M-014
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
---

# Security review — M-014 extension platform (realised change, rev `c97b99f7`)

**Scope.** Surface: extension ingest → permission gate → MCP spawn/probe → hook seams (agent loop, generator tail, evidence store) → audit + migration v4. Method: OWASP ASVS 5.0 **level 2** (localhost desktop app holding project/run data) for the API-shaped seams, OWASP GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the prompt/tool-call surface (LLM01, LLM06). Basis: `security/03-threat-model.md` rev2, `design/00-design-plan.md` §closure rev4, ADR-008/010/011/012/013. Read in full: `app/extensions/{permissions,manifest,loader,hooks,audit}.py`, `mcp/{registry,process,client}.py`, `rules/{engine,pattern}.py`, `skills/registry.py`, `main.py`, `agents/runtime.py`, `generator/__init__.py`, `evidence/store.py`, `storage/migrations.py`, `security/secrets.py`, five ext test files. **Out of scope:** Tauri/Rust host (unchanged), OS sandboxing (R8), DB-file attacker (R9). **Unverified on this host:** both symlink nodes (`tests/test/test_ext_loader.py:225-237`, `tests/test/test_ext_permissions.py:103-113`) self-skip under WinError 1314 — their oracles did not execute.
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Path, preconditions, controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| S-1 | TB3 fs | Symlink check is per-entry, not per group dir: `loader._level_dirs` accepts a linked `rules/`/`skills/`/`mcp/` dir via `is_dir()` (follows links), so `.json` reached through it is ingested unflagged (CWE-59) | CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N — **Low** | Needs write access to the scan root; `main.py` scans only `extensions_root()`, never the repo tree, and every manifest still passes `parse_manifest` — impact is ingest provenance, not execution. Downgraded from ingest-default on that evidence. | Reject a group dir whose `is_symlink()` is true | backend-developer |
| S-2 | TB3 fs | T-01 symlink-manifest and T-03 link-swap legs have **no executed closure oracle on win32** (both tests skip) | n/a — verification gap | `test_ext_loader.py:233`, `test_ext_permissions.py:109` `pytest.skip` on `OSError`; code path read (`loader` rejects `entry.is_symlink()`; `permissions` re-resolves + compares `(st_dev, st_ino)` before returning the fd) | Run both nodes on a POSIX runner and attach the receipt | qa-engineer |
| S-3 | TB3 fs | Where `os` lacks `O_NOFOLLOW`, the TOCTOU gate degrades to realpath + post-open identity check (CWE-367) | CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N — **Low** | `permissions._open` uses `getattr(os, "O_NOFOLLOW", 0)`; identity check remains; needs local write inside the scope. Chained with S-2 the layered claim is unproven here, not disproven. | Assert the flag's presence or document the Windows fallback | backend-developer |
## Dismissed candidates
| Candidate | Why not a finding | Evidence |
|---|---|---|
| T-14 repo enablement spawns a child | No product code reads `.qa/extensions/enabled-mcp.json`; `start()` needs a caller-supplied `enabled` and has **no product caller**; `main.py` never spawns | `mcp/registry.py:4,140,357-361`; grep over `app/**` finds the file in tests only; `test_ext_mcp_registry.py:159-174` writes it and asserts `_spawns == []` |
| MF-01 / T-02 scope escape | Component-wise match on the `resolve()`+`normcase` path; containment is secondary; absolute/`..` entries refused at C1 | `permissions.check_fs`/`_entry_parts`; `test_ext_permissions.py:100-101` parametrised denies |
| T-05 F-051 enforces the MCP child | Claim downgraded to R8 in brief + ADR-012:49-53; opt-in and minimal env are the real controls | `03-threat-model.md:18,28,43`; manifest env regex `^(env\|keyring)://` |
| T-04 DNS/redirect canonicalisation | LDH-only, rejects `<0x21`, `: / [ ]`, port 1..65535, wildcard limited to one label by dot-count | `permissions._canonical_host`/`_host_entry_matches` |
| T-09 ReDoS | Nested-quantifier/backref screen, 4 KiB line cut, 1000-finding cap; no in-match timeout — accepted in the threat model | `rules/pattern.py`, `rules/engine.py:31,128` |
| T-13/R11 blocked artifact on disk | Accepted residual (owner code-reviewer, closure `blocked.json` + M-013 sees only `GenerateResult`) | `hooks.after_generate`; `03-threat-model.md:46` |
## Per-threat verdicts
| Threat | Verdict | Evidence |
|---|---|---|
| T-01 | Closed-with-gap (S-1, S-2) | `loader._scan`: rejects symlink / non-`.json` / oversize / bad encoding; `test_ext_loader.py:225-237` (skipped here) |
| T-02 | Closed | `permissions.check_fs` component-wise; `test_ext_permissions.py:100` |
| T-03 | Unverified on host (S-2, S-3) | `permissions._open` identity check; `test_ext_permissions.py:103-113` (skipped) |
| T-04 | Closed | `_canonical_host`, `check_net` per hop |
| T-05 | Downgraded → R8 (accepted) | `03-threat-model.md:28,43` |
| T-06 | Closed | `registry.start(specs, enabled)` only; `test_ext_mcp_registry.py:147-156` |
| T-07 | Closed | `process.child_env` allowlist; `secrets.py:26-28,108-109,112-124` denies `ORCH/APP/HOST/AWS/OPENAI/ANTHROPIC` |
| T-08 | Closed, R10 open | restart clamp 0..3 / 500..30000 (`manifest._check_restart`); snapshot-PID tree kill |
| T-09 | Closed as specified | `pattern.compile_pattern` + `MAX_LINE_CHARS`, `MAX_FINDINGS` |
| T-10 | Closed | writer re-entrancy guard; `RuleEngine.enforce` audits before raising (`rules/engine.py:204-211`) |
| T-11 | Closed, R9 open | v4 triggers; `audit.verify_triggers` fail-closed → `main()`=2 |
| T-12 | Closed | `SkillRegistry.prepare` order mcp → budget, `>` not `>=`; `runtime.run_step:162-186` gate precedes the single `.complete(` |
| T-13 | Closed, R11 open | `hooks.after_generate` → `blocked.json`; `runtime.py:186` single `.complete(` |
| T-14 | Closed (dismissed) | `test_ext_mcp_registry.py:159-174` |
| T-15 | Closed as design | `manifest_sha256`+level on every row and in the evidence report; builtin override emits exactly one `override` row |
## MF-01..05 (implemented)
MF-01 CLOSED (`check_fs` component match, C1 rejects absolute/`..`). MF-02 CLOSED (`child_env` allowlist; no `dict(os.environ)`). MF-03 CLOSED as downgrade to R8. MF-04 CLOSED (`_check_restart` bounds + clamp; no FK/CASCADE on `project_id`). MF-05 CLOSED (`append_once` limited to loaded/override/rejected; re-entrancy raises; audit failure ⇒ 0 plugins + exit 2; `verify_triggers`).
## Must-fix items
None — no Critical/High open, every in-scope boundary reviewed. S-1..S-3 are recommendations under a `Pass`.
## Residuals
- **R8** (T-05) the in-process guard does not constrain the MCP child — owner project-owner; unchanged.
- **R9** (T-11) anyone who can write `studio.db` can `DROP TRIGGER`+`DELETE`; mitigated to fail-closed detection at each load; this review found no `DROP TRIGGER` in product code.
- **R10** (T-08) `taskkill /T` on a PID snapshot, no Job Object; re-parented grandchildren may survive — owner solution-designer.
- **R11** (T-13) blocked artifact stays on disk; a consumer reading `artifact_root` directly bypasses the gate — owner code-reviewer.
- **Verification gap** S-2/S-3: T-01 symlink and T-03 TOCTOU oracles skipped here — unverified, not passed, until a POSIX run reports.
