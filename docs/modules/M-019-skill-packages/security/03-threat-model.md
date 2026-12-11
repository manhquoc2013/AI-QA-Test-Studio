---
feature-id: M-019
stage: utility-security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# Threat Model — M-019 Skill Packages (revision 2, after the D-1/D-9 rework)

## Scope
Surface: ingest (`app/skills/loader.py`⭑, `install.py`⭑), management (`manage.py`⭑), selection (`selection.py`⭑ + `extensions/skills/registry.py`), the eight `/skills` routes⭑ (`app/api/skills_router.py`), extended `extensions/{loader,manifest,hooks}.py`, `src/components/skills/**`⭑. Checklist: **OWASP ASVS 5.0, level 2** (file handling, validation/business logic, authorization, logging) for router and writer, and **OWASP GenAI LLM Top 10 2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the prompt/tool surface — categories reached: Prompt Injection, Sensitive Information Disclosure, Excessive Agency, Unbounded Consumption. Neither normative text is in the workspace, so ids below stay chapter-/title-level and findings anchor to the module's AC/BR ids. Revised against design plan sha `ec009b64` (D-1 streamed cap, D-9 write-root and token binding).
| TB | Boundary | STRIDE | Traced data path |
|---|---|---|---|
| TB-1 | operator-supplied dir/zip on disk → ingest | T,E,D,I | `POST /skills/install` → `install_package(source…)` → entry normalise/contain → `.staging-<id>-<rand>` through one counter → caps → `SKILL.json` → `parse_manifest` → `sha256` → `os.replace` → `<level>/skills/<id>/` |
| TB-2 | loopback UI → `/skills` router | S,E,T,R,D,I | Tauri fetch + `Bearer` → `_require_settings_token` (`api/server.py:173`) → body `scope`/`project_id` → D-9 root resolution (`storage/db.py:23`) → component link refusal → `manage`/`install` → `<level>/skills/**` |
| TB-3 | installed package → model prompt + tool use | S,T,E | `SkillManifest.prompt/instructions` (`manifest.py:165`) → `PreparedSkills.prompt` (`extensions/skills/registry.py:78`) → caller-composed prompt (**no live consumer today**: `agents/runtime.py:340` discards `before_step`'s return) → mask → `complete()`; `requires.mcp` → gate → that server's own tools |
| TB-4 | settings ladder ↔ pins | T,E,R | `PUT /skills/{id}/pin` → `skills.pins` at the ladder scope (`app_settings`, v6) → `manage.list_skills` filter → `load_extensions(pins=…)` |
| TB-5 | mutation → `plugin_audit` | R | `PluginAuditWriter.append(event, decision, detail)` → CHECK `('loaded','rejected','override','deny','restart','failed')` (`storage/migrations.py:274`) → append-only triggers |
Out of scope: signing/provenance and marketplace install (spec non-goals); MCP lifecycle (M-018); `SkillRegistry.prepare` gate order (F-049, frozen); the settings shell (F-072). Supply chain: no new dependency, no secret in source/config; git *history* was not scanned (no shell). Everything below is read from source or the design plan — nothing was executed.

## Findings — open
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-4 | TB-3 | The consent surface is a masked prompt *excerpt* of unspecified length, so a padded package can push its instruction past the excerpt the operator approves (OWASP GenAI LLM01/LLM06; nearest CWE-74) | `CVSS:4.0/AV:N/AC:H/AT:P/PR:N/UI:P/VC:L/VI:L/VA:N/SC:N/SI:L/SA:N` **Low** (recorded at **High**, downgraded: SecretMasker masks both prompt sides, no execution path (D-8), and `registry.py:78` has no live consumer) | Path: package → report excerpt → mask → operator approval. Preconditions: the operator installs and later selects the skill. Controls now present: D-9 exposes prompt excerpt + `requires_mcp` + `permissions`; digest in the audit row | Show the full `prompt` and `instructions` (both bounded by `MAX_PROMPT_CHARS`) or state the window and sample head *and* tail, so a long prompt cannot hide an instruction | backend-developer (WO-M019-05) |
| SEC-5 | TB-5 | The event column still cannot distinguish install, upgrade, uninstall and pin (all `event='loaded'`, operation in `decision`) — CWE-778. R-1 reports it; D-7 deliberately does not block on it | `CVSS:4.0/AV:L/AC:L/AT:N/PR:H/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` **Low** | Path: `PluginAuditWriter.append(event='loaded', decision='uninstall')` → CHECK (`migrations.py:274`). Precondition: post-incident review. Controls: exactly one row per operation, append-only triggers, `manifest_sha256` column, masked 512-char `detail` | Business-analyst rules R-1: widen to v7 (their scope call, non-goal applies) or write into the spec that `decision` carries the operation | business-analyst (R-1) |

## Closed in this rework (were blocking)
| ID | Control adopted (evidence) | Review oracle that keeps it closed |
|---|---|---|
| SEC-1 (was Medium, blocking) | D-1 (design line 9) streams every entry through one counter that aborts at cap+1 — bytes counted as written, entries counted per actual entry, `ZipInfo.file_size` never trusted, free-space floor before the first byte, then re-verify; WO-01 done-when repeats it (line 32) | `test_ac3_zip_lies_about_file_size_and_is_refused_at_cap` (line 43) green together with `test_ac3_byte_cap_boundary_*` and `test_ac3_entry_cap_boundary_*` |
| SEC-2 (was Medium, blocking) | D-9 (design line 17) resolves `project_root` from `projects.workspace_path` and answers 403 for an unregistered root; every component of the target path is lstat-refused when linked, before create, replace and delete | `test_ac6_unregistered_project_root_is_refused` (line 46) and `test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside` (line 50) — note the shipped helper guards one component (`loader.py:221,241`), so the oracle must also cover a junction at `.qa` and `.qa/extensions`, not only `skills`; design line 26 still says only "absolute+existing" and predates D-9 — follow D-9 |
| SEC-3 (was Medium, blocking) | D-9 binds `apply_token` to `{source_sha256, target_path, from_version, to_version}`; `apply_upgrade` recomputes the digest and a mismatch is `duplicate_conflict` with nothing written | `test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused` (line 47) alongside `test_ac7_preview_reports_diff_and_writes_nothing_until_applied` |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Package entry paths escape the root (zip-slip, absolute, symlink, junction) | The design carries the control and oracles it: normalise, then per-component containment, refusals `path_escape`/`symlink_escape` with nothing written | ADR-010; D-1/D-8; `test_ac2_*` ×4 |
| Code execution from a package | No exec surface: a skill manifest carries only prompt/instructions/token_budget/description — no command field — and the reader only parses JSON | `manifest.py:164-175`; D-8 review check (no `importlib`/`subprocess`/`exec` in `app/skills/**`) |
| Drive-by page → loopback router (CSRF / token theft) | No CORS middleware is mounted, so a JSON POST/DELETE cannot pass preflight from any origin; the per-launch bearer is unreadable from a page; the WS refuses a foreign `Origin` before upgrade | `api/server.py:173-193,368-375`; no `CORSMiddleware` anywhere in `app/` |
| Stored XSS via skill-controlled strings (`requires.mcp` names, `description`, `version`, `offending_entry`) in the panel | React escapes by default and the UI tree contains no `dangerouslySetInnerHTML`/`innerHTML`; `detail` is masked and 512-char-bounded before the audit row | grep of `apps/desktop-ui/src`; `extensions/audit.py` |
| `/skills/trace` discloses another run's rows | Process-global `SelectionTrail` (500 entries) is readable only behind the token; the trace shape carries no prompt text — ids, closed reasons, charges; one operator, no RBAC (Q-04) | D-6, design line 24 |
| Secret leak in package content, report excerpt or audit `detail` | SecretMasker runs on both prompt sides before every call and on the excerpt (`SecretMasker`ed per D-9); placeholders are the fixed set | `agents/runtime.py:6,291-295`; AGENTS.md KB-006 |

## Must-fix items (all four closed — measured oracles)
| ID | Owner | Closure oracle |
|---|---|---|
| MF-1 | backend-developer, WO-M019-01 | the AC-3 trio green: lying-metadata test plus both `>` boundary tests, with no write outside `<level>/skills/` in any refusal |
| MF-2 | backend-developer, WO-M019-02 + WO-M019-04 | D-9's two oracles green, including the `.qa` / `.qa/extensions` junction cases; review that no delete/replace in `app/skills/manage.py` runs before the per-component link check |
| MF-3 | backend-developer, WO-M019-02 | `test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused` green; preview still writes nothing |
| MF-4 | backend-developer, WO-M019-05 | **Closed — measured, green on c66b7307b:** `test_f067_skill_package_install.py::test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements` and `skills_settings.test.ts::AC-1 consent renders the masked excerpt, requires_mcp and permissions before Import` — both mapped to MF-4 at `docs/modules/M-019-skill-packages/qa/acceptance-map.json:95-96` with `due_stage: utility-evidence-auditor` |
