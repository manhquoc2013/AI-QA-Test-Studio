---
feature-id: M-019
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# Security review — M-019 Skill Packages (HEAD 5c5b13742)
## Scope
Surface: `app/skills/{loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/agents/runtime.py`, `app/llm/factory.py`, `app/extensions/{loader,manifest,skills/registry,audit}.py`, `app/settings/{registry,resolve}.py`, `apps/desktop-ui/src/components/skills/**`.
Checklist: OWASP ASVS 5.0 **L2** (validation, file handling, authorization, logging) then Top 10:2025 as coverage; OWASP GenAI LLM Top 10 **2026** for the prompt surface. **Caveat: neither normative text is in the workspace — requirements stay chapter-level and anchor to the module's AC/BR ids.**
Boundaries: TB-1 ingest · TB-2 `/skills` router · TB-3 prompt/trail→LLM · TB-4 settings ladder↔pins · TB-5 mutation→audit. Out of scope: MCP lifecycle (M-018), F-049 `prepare` order, settings shell (F-072); git history **not checked** (no shell); nothing executed.
## Controls — re-verified at this HEAD
Delta since c66b7307b touches only `api/skills_router.py` and `skills/manage.py` (pin guard); `skills/{loader,install}.py`, `selection.py`, `agents/runtime.py`, `extensions/**` are byte-identical.
| Item | Verdict | File:line |
|---|---|---|
| SEC-1 | **CLOSED**, no regression | one cap path `services/agent-orchestrator/app/skills/loader.py:136-148`; bounded reads `.../skills/loader.py:220` (dir) and `249` (zip); `file_size` only sizes the floor `235`; re-measure `300-313` |
| SEC-2 | **CLOSED**, no regression | `refuse_linked_components` `.../skills/loader.py:167-192` before create (`.../skills/install.py:205-206`), every replace (`.../skills/install.py:373`), every delete/read (`.../skills/manage.py:184`), membership re-check `534-538` |
| SEC-3 | **CLOSED**, gate order now stricter | token `{sha256,target,from,to}` `.../skills/manage.py:382-390`, digest gate `469-473`, `skill_id` `478-483`, `from_version` `484-491`, recompute+compare `492-502` — all now run **after** the pin gate, so a pin can never be traded for a token |
| SEC-4 | **CLOSED**, no regression | masked prompt `services/agent-orchestrator/app/agents/runtime.py:360-366,378,464`; masked head+tail consent `.../skills/install.py:331-338` (`262/287/320`) |
| SEC-5 | **CLOSED** (R-1 caveat) | six verbs `.../api/skills_router.py:236,262,283,299,324,342`; rows install `.../skills/install.py:215/295/324`, preview `.../skills/manage.py:395-400`, uninstall `521/539/544`, pin `584`, unpin `606/615`; fallback proven at `.../extensions/audit.py:223` + `.../skills/install.py:113-119` |
| F-1 | **CLOSED** | anchored id `.../extensions/manifest.py:58`, routes `.../api/skills_router.py:48-52,293,315`, store guard `.../skills/manage.py:191-195` |
## Pin guard (AC-9) — lines re-read for this review
Re-read at 5c5b13742: `.../api/skills_router.py:224-250` (`_governing_pins`), `:172-221` (`_pin_scope`, incl. the workspace branch `206-220` and the write-refusal `197-204`), `:307-348` (preview and apply wiring); `.../skills/manage.py:386-396` (preview reason), `:427-440` (new `pins` parameter), `:453-468` (apply gate), `:469-502` (digest/token), `:509-514` (deny row), `:139-150` (`_pin_map`), `:39` (`MANAGE_REASONS` now `("pinned","pin_unavailable")`).
| Check | Result |
|---|---|
| Refusal before any write | **Holds** — the gate at `.../skills/manage.py:462-468` runs after staging into `TEMP` (`452-456`, no target touched), before digest/token (`469-502`) and before `_commit` (`508`); scratch is removed in `finally` (`515-517`) |
| Forged diff cannot drop the pin | **Holds** — `pins` is an explicit keyword from the server-resolved map (`.../api/skills_router.py:342`), not read out of the diff dict; a `pins` key inside the body cannot override it |
| Leaked/stale preview token | **Holds** — the token binds sha/target/versions only (`382-390`) and the pin gate precedes it, so a token minted before the pin still refuses |
| Deny audit | **Holds** — exactly one row per refusal, `.../skills/manage.py:509-514` (`reason_code="pinned"`); the router's `_chip` writes nothing (N-2) |
| Workspace vs project layers | **Holds for any request that names a project** — `_governing_pins` merges global → that project's workspace path → project, most specific last (`224-250`); an unregistered root is 403 (`197-204`), never widened to global. **Residual N-6 below** applies when no project is named |
## Open findings — all Low, owner backend-developer
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Closure oracle |
|---|---|---|---|---|
| N-6 | TB-4 | A request that names no registered project reads only the global layer (`.../api/skills_router.py:235-240`), so a workspace-layer pin does not govern a `scope=workspace` apply that omits `project_root` (it still targets `<base>/workspace/skills/<id>`, `.../skills/manage.py:503-507`). CWE-863; bounded — the caller holds the bearer and the shipped panel always sends the root | `AV:L/AC:L/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f068_skill_scope_version.py::test_ac9_workspace_pin_governs_a_workspace_apply_without_project_root` (to add) |
| N-1 | TB-1→TB-3 | Import not bound to the reviewed digest: `installSkill` sends only `{source, …scopeBody}` (`apps/desktop-ui/src/components/skills/skillsClient.ts:130-138`) though the server honours `expected_sha256` (`.../skills/install.py:218-221`) (CWE-367) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f067…::test_ac1_import_refuses_a_source_swapped_after_consent` (to add) |
| N-2 | TB-2→TB-5 | Router-level refusals unaudited: `_chip` writes nothing, so `DELETE /skills/%2E%2E` answers 422 with zero rows (CWE-778) | `AV:L/AC:L/AT:N/PR:H/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f068…::test_ac17_router_refusal_writes_one_deny_row` (to add) |
| N-3 | TB-1 | Directory source tests `Path.is_symlink()` (`.../skills/loader.py:199,209`), false for a junction, so files outside the supplied tree can be staged (CWE-59, read side) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:L/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f067…::test_ac3_dir_source_refuses_a_junction_inside_the_tree` (to add) |
Closed since the last pass: **N-5** (preview now reads `_governing_pins`, so the AC-9 gate fires — `.../api/skills_router.py:320`) and **N-4** (per-app trail store, `.../skills/selection.py:99-117`, `.../api/server.py:310-321`).
## Dismissed
| Candidate | Why not a finding | Evidence |
|---|---|---|
| `apply_upgrade(pins=None)` as a library default | The shipped route always supplies the server-resolved map; a direct in-process caller already holds every privilege | `.../skills/manage.py:430`, `.../api/skills_router.py:342` |
| A project pin overriding a workspace pin | Documented most-specific-wins, one operator, no RBAC (Q-04); the override is an operator decision, not a bypass | `.../api/skills_router.py:224-250` |
| Pinned reason code reaching the UI untranslated | Functional labelling only; no trust boundary | `.../skills/manage.py:39` |
| Forgeable `apply_token`, id path escape, TOCTOU, zip-slip | Unchanged and still dismissed on the earlier evidence | `.../skills/manage.py:382-390,191-195`; `.../extensions/manifest.py:58` |
## Compliance and journal
ASVS 5.0 L2 and GenAI LLM Top 10 2026 at chapter level only (texts absent); no supply-chain change (no new dependency, no secret in source or config; history not scanned). intel-drift: none — no canonical intel listed for this module. Nothing executed here; oracles are the owners' to run.
Journal (docs/JOURNAL.md is outside this seat's write grant; paste verbatim): `2026-12-11 — M-019 security review of 5c5b13742: AC-9 pin guard realised — preview reads _governing_pins (global+workspace+project), apply re-checks the pin right after staging before digest/token/swap and writes one deny row; N-5 and N-4 closed; N-6 new Low (workspace pin not read when no project is named); SEC-1..SEC-5 and F-1 hold. Releasable.`
Releasable: **yes** — no Critical or High open, all five boundaries reviewed at 5c5b13742, the pin guard refuses before any write with one deny row, and N-1/N-2/N-3/N-6 are Low with an owner and a named oracle.
