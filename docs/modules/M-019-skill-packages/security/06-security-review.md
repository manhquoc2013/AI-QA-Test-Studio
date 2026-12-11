---
feature-id: M-019
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# Security review — M-019 Skill Packages (candidate c66b7307b)
## Scope
Surface: `app/skills/{loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/agents/runtime.py`, `app/llm/factory.py`, `app/extensions/{loader,manifest,skills/registry}.py`, `app/settings/{registry,resolve}.py`, `apps/desktop-ui/src/components/skills/**`.
Checklist: OWASP ASVS 5.0 **L2** (validation, file handling, authorization, logging) then Top 10:2025 as coverage; OWASP GenAI LLM Top 10 **2026** for the prompt surface. **Caveat: neither normative text is in the workspace — requirements stay chapter-level and anchor to this module's AC/BR ids.**
Boundaries: TB-1 ingest (zip **and** directory) · TB-2 `/skills` router · TB-3 prompt/trail→LLM · TB-4 settings ladder↔pins · TB-5 mutation→audit. Out of scope: MCP lifecycle (M-018), F-049 `prepare` order (read, not changed), settings shell (F-072), git history (no shell — **not checked**).
## Re-review c66b7307b — per-item verdict
Delta `1f72e5970..c66b7307b` touches only `skills/selection.py`, `agents/runtime.py`, `llm/factory.py`, `api/server.py`, `api/skills_router.py` (+1 QA test); `skills/{loader,install,manage}.py` and `extensions/**` are byte-identical, so the controls keep their lines.
| Item | Verdict | File:line at c66b7307b |
|---|---|---|
| SEC-1 | **CLOSED**, no regression | one cap path `services/agent-orchestrator/app/skills/loader.py:136-148`; bounded reads `.../skills/loader.py:220` (dir) and `249` (zip); `file_size` only sizes the floor estimate `235`; re-measure `300-313` |
| SEC-2 | **CLOSED**, no regression | `refuse_linked_components` (`.../skills/loader.py:167-192`) before create (`.../skills/install.py:205-206`), every replace (`.../skills/install.py:373`) and every delete/read (`.../skills/manage.py:184`), membership re-check `534-538` |
| SEC-3 | **CLOSED**, no regression | token `{sha256,target,from,to}` `.../skills/manage.py:350-358`, issued `411-413`, digest/`skill_id`/`from_version` gates `448-470`, recompute+compare `474-481`; client sends both `apps/desktop-ui/src/components/skills/skillsClient.ts:156-160` |
| SEC-4 | **CLOSED**, masking lines shifted +8 | masked system+skill prompt `services/agent-orchestrator/app/agents/runtime.py:360-366`, retry suffix `378`, the only outbound call `464`; masked head+tail consent `.../skills/install.py:331-338` (`262/287/320`) |
| SEC-5 | **CLOSED** (R-1 caveat) | six verbs `.../api/skills_router.py:220,246,267,283,307,326`; rows install `.../skills/install.py:215/295/324`, preview `.../skills/manage.py:395`, uninstall `521/539/544`, pin `584`, unpin `606/615`; six-value fallback proven at `.../extensions/audit.py:223` + `.../skills/install.py:113-119`. **`rolled_back` is now a 500**, never a success body (`.../api/skills_router.py:264-275`) |
| F-1 | **CLOSED** | anchored id `.../extensions/manifest.py:58`, routes `.../api/skills_router.py:48-52,258,283`, store guard `.../skills/manage.py:191-195` |
| N-4 trail | **CLOSED** | store keyed by the app object (`.../skills/selection.py:99-103,107-117`), `for_app` never falls back to `_current` (`115-117`), `create_app` opens the store before the factory and passes app identity (`.../api/server.py:310-321`), factory forwards both (`.../llm/factory.py:120-121,150-156`), runtime resolves `for_app(app)` (`.../agents/runtime.py:196-203`). Cross-app read needs the other app's object, held only by its own route; `release` (`.../skills/selection.py:119-123`) has no caller, and the `WeakKeyDictionary` drops a store when its app is collected — no early-drop path, ring bounded at 500 |
| N-5 pin | **OPEN — Low, unchanged** | write side fixed (`.../api/skills_router.py:172-221`: project write keys a registered id, workspace keys `normalize_workspace_id(path)`, a write naming no project is 403 at `197-204`), but preview still reads `_pins(settings, scope, project_root)` with a **path** as a project scope_id (`.../api/skills_router.py:291`); `check_scope` refuses it (`.../settings/resolve.py:193-200`) and `_pins` maps that `ScopeError` to `{}` (`.../api/skills_router.py:144-152`), so the gate at `.../skills/manage.py:388-393` never fires and a pinned skill upgrades (CWE-863) |
New refusal paths fail closed: only `installed|ready|already_installed` are 200 (`.../api/skills_router.py:264-275`); `_registered_roots`/`_pin_scope` re-raise anything but "no such table" (`182-185`), so a store fault is a 500, never a 403 blaming the caller or a silent empty pin map — fail loud, no bypass.
## Findings — open, all Low, all owned by backend-developer
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Closure oracle |
|---|---|---|---|---|
| N-5 | TB-4 | Project-scope pin invisible to preview: read side keys a path as a project id (`.../api/skills_router.py:291,144-152`; `.../settings/resolve.py:193-200`), so AC-9 does not block upgrade over HTTP | `AV:L/AC:L/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f068_skill_scope_version.py::test_ac9_pin_blocks_upgrade_through_the_router` (to add) |
| N-1 | TB-1→TB-3 | Import not bound to the reviewed digest: `installSkill` sends only `{source, …scopeBody}` (`.../skills/skillsClient.ts:130-138`) although the server honours `expected_sha256` (`.../skills/install.py:218-221`) (CWE-367) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f067…::test_ac1_import_refuses_a_source_swapped_after_consent` (to add) |
| N-2 | TB-2→TB-5 | Router-level refusals unaudited: `_chip` (`.../api/skills_router.py:61-71`) writes nothing, so `DELETE /skills/%2E%2E` answers 422 with zero rows (CWE-778) | `AV:L/AC:L/AT:N/PR:H/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f068…::test_ac17_router_refusal_writes_one_deny_row` (to add) |
| N-3 | TB-1 | Directory source tests `Path.is_symlink()` (`.../skills/loader.py:199,209`), false for a junction, so files outside the supplied tree can be staged (CWE-59, read side) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:L/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f067…::test_ac3_dir_source_refuses_a_junction_inside_the_tree` (to add) |
Residual Lows carried: zip-only free-space floor (`.../skills/loader.py:235`); a None audit sink makes `audit_row` a silent no-op (`.../api/skills_router.py:42-45`, `.../skills/install.py:113-114`).
## Dismissed
| Candidate | Why not a finding | Evidence |
|---|---|---|
| Forgeable `apply_token` | Caller already holds the bearer; the token binds replay, not privilege | `.../skills/manage.py:350-358` |
| Path escape via the route id | Anchored alphabet at router, manage, manifest | `.../api/skills_router.py:48-52`, `.../skills/manage.py:191-195`, `.../extensions/manifest.py:58` |
| One app reading another's trail | Route reads `for_app(request.app)`; no API path accepts a foreign app | `.../skills/selection.py:107-117`, `.../api/skills_router.py:330-340` |
| Trail `release` dropping rows early | No caller; lifetime is the weakref, and only observability is affected | `.../skills/selection.py:119-123` |
| TOCTOU check→`os.replace`/`rmtree` | Needs local write; still confined to the checked tree | `.../skills/install.py:370-395`, `.../skills/manage.py:527-538` |
## Must-fix and compliance
| ID | Owner | Closure oracle |
|---|---|---|
| MF-1..MF-4 | none open | green: `test_f067…::test_ac3_zip_lies_about_file_size_and_is_refused_at_cap`, `test_f068…::test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside`, `::test_ac10_install_through_the_router_refuses_a_linked_component`, `::test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused`, `::test_ac6_skills_routes_mount_behind_the_token_and_refuse_bad_scopes` |
ASVS 5.0 L2 and GenAI LLM Top 10 2026 applied at chapter level only (texts absent); no supply-chain change (no new dependency, no secret in source or config; history not scanned). intel-drift: none — no canonical intel listed for this module. Nothing executed here; oracles are the owners' to run.
Journal (docs/JOURNAL.md is outside this seat's write grant; paste verbatim): `2026-12-11 — M-019 security re-review of c66b7307b: per-app trail closed (WeakKeyDictionary keyed by the app, factory passes selection_trail+selection_app, no _current fallback); rolled_back install is now 500, a pin write naming no project is 403, pin/store faults fail loud; N-5 still open — preview reads pins with a path as a project scope_id (skills_router.py:291). Releasable.`
Releasable: **yes** — no Critical or High open, all five boundaries reviewed at c66b7307b, SEC-1..SEC-5 and F-1 hold, N-4 closed on code evidence, and N-1/N-2/N-3/N-5 stay Low with an owner and a named oracle.
