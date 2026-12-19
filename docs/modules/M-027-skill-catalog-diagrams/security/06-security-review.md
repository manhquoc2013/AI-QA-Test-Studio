---
feature-id: M-027
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-19T04:50:00Z
---
# Security review — M-027 Skill Catalog & Evidence Diagrams

## Scope
- **Surface:** loopback HTTP route `GET /skills/catalog` (`app/api/skills_catalog_router.py`, mounted at `app/api/server.py:408`); manifest/mapping edge (`app/extensions/manifest.py`); catalog + progressive disclosure (`app/skills/selection.py`, `app/extensions/skills/registry.py`); inline SVG in `app/evidence/report.py` and `app/evidence/campaign_report.py`. No design plan/threat model exists in the module (`design/.gitkeep` only) — boundaries mapped from the diff and `dev/05-dev-w1-skill-catalog-diagrams.md`.
- **Checklist:** OWASP ASVS 5.0 **Level 2** (level unnamed; loopback service holding app data) — chapters V1 Encoding & Sanitization, V2 Validation & Business Logic, V4 API & Web Service, V5 File Handling, V8 Authorization, V13 Configuration; OWASP Top 10:2025 coverage pass; OWASP GenAI LLM Top 10 **2026** (`https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/`) for prompt assembly (LLM01, LLM06). Supply chain: no dependency or build-file change in the diff; no advisory feed held (not checked); git-history secret scan not run (no shell).
- **Boundaries traced:** B1 anonymous loopback caller → `_require_settings_token` → `/skills/catalog` loader; B2 pack author files in extensions root / `QA_SKILL_MAPPINGS_DIR` → manifest + mapping validation; B3 untrusted case/campaign strings (case_id, run_id, evidence kinds, missing labels) → HTML/SVG → offline browser; B4 skill metadata/body → prompt assembly (`SkillRegistry.select`/`prepare`).
- **Out of scope:** pre-existing report file reads (`shot["file"]`, `log["file"]`), `campaign_report._link` `file://` fallback, M-013/M-019/M-026 frozen behaviour, OS multi-user isolation.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| S-01 | B2 | Catalog loader bypasses the extension loader's hardened read invariants — follows symlinks/junctions and reads unbounded file size before parse (CWE-59, CWE-400) | `CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L/SC:N/SI:N/SA:N` — Low | `skills_catalog_router.py:56-67` (`path.read_bytes()`) and `:70-92` (`path.read_text()` + raw `json.loads`) have no `_lstat`/link check and no `MAX_MANIFEST_BYTES` ceiling, unlike `extensions/loader.py:113-131`. Precondition: write access to `mappings/` or `QA_SKILL_MAPPINGS_DIR`. Impact bounded to metadata-shaped JSON via symlink or memory/CPU on an authenticated GET; no code exec (`extra="forbid"` + `EXECUTABLE_FIELDS` still refuse). | Reuse `loader._read_manifest_bytes` (or mirror its `symlink_manifest`/64 KiB checks) in both `_builtin_entries` and `_mapping_entries`. | backend-developer |
| S-02 | B2 | Mapping entry with a builtin skill id silently replaces the builtin's catalog metadata (CWE-345) | `CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — Low | `skills_catalog_router.py:101-107` — `merged.setdefault` then unconditional `merged[entry.id] = entry`. Precondition: write access to mappings dir. Only `/skills/catalog` output is spoofed; `SkillRegistry.select` still gates on the real loaded manifest, so selection/prompt are unaffected. | Make builtin win on collision, or reject mapped ids colliding with builtin ids with `ManifestInvalid`. | backend-developer |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Stored XSS via labels/case_id/evidence kinds in report SVG | Every interpolated text passes `_diagram_text` (`html.escape(..., quote=True)`, control/whitespace folded); all attributes are constant colours or ints, none from data | `report.py:53-59,105-186`; `test_report_diagram.py:172-221` (AC-7) |
| Script/remote load via CSP or SVG namespace | `CSP` unchanged: `default-src 'none'; img-src data:; style-src 'unsafe-inline'` — no script-src or remote-origin directive added; diagrams emit no `xmlns`/`href`/`src`/`on*`/`foreignObject`/`<script>` | `report.py:18,39-50`; `campaign_report.py:27,207`; `test_report_diagram.py:125-166` (AC-6) |
| Unauthenticated catalog read or 401-after-read | Router-level dependency runs before endpoint; constant-time bearer compare; test proves loader is not called on 401 | `server.py:209-229,408`; `test_skill_catalog_budget.py:303-331` (AC-5) |
| Skill body leak through catalog/API or prompt of unselected skill | `CatalogEntry` drops `prompt`/`instructions`; `to_dict` allowlists 7 fields; `_clean` folds newlines and `|` (no line/field forgery in fixed serialization); selection path unchanged | `selection.py:103-213`; `registry.py:183-193,297-366`; `test_skill_catalog_budget.py:87-119,164-214` (AC-1/AC-2) |
| Executable field spawns process or slips through | `_refuse_executable_fields` runs before model build on skill manifests and mapping entries (`schema_invalid`); nested/unknown keys refused by `extra="forbid"`; MCP `command/args` untouched (kind-guarded); zero spawn asserted | `manifest.py:73-75,360-382,425-426`; `test_skill_catalog_budget.py:220-251` (AC-3) |
| Test token literal is a secret | `s3cret` is an in-memory test bearer for `TestClient`, not a real credential; no secret in changed source | `test_skill_catalog_budget.py:76-81`; dev summary gate-fix note |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | None: no Critical/High open, no unprotected reviewed boundary; S-01/S-02 are Low — close with `pytest tests/test/test_skill_catalog_budget.py -q` after adding a symlinked-mapping and a >64 KiB mapping case that expect refusal/ignore. |
