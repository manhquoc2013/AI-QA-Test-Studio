---
feature-id: M-019
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# Security review — M-019 Skill Packages (final delivery, source 62f9ef0c7 / HEAD a5a4c276)
## Scope
Surface: `app/skills/{loader,install,manage,selection}.py`, `app/api/{skills_router,server}.py`, `app/agents/runtime.py`, `app/extensions/{loader,hooks,manifest,audit,skills/registry}.py`, `app/llm/factory.py`, `app/settings/{registry,resolve}.py`, `apps/desktop-ui/src/components/skills/**`.
Checklist: ASVS 5.0 **L2** (file handling, validation, authorization, logging) then Top 10:2025 as coverage; OWASP GenAI LLM Top 10 **2026** for the prompt surface. **Caveat: neither normative text is in the workspace — requirements stay chapter-level and anchor to this module's AC/BR ids.**
Boundaries: TB-1 ingest · TB-2 `/skills` router · TB-3 load→prompt→LLM (now incl. the pinned view) · TB-4 settings ladder↔pins · TB-5 mutation→audit. Out of scope: MCP lifecycle (M-018), F-049 `prepare` order, settings shell (F-072); git history **not checked**; nothing executed.
## Controls — re-read at this source
| Item | Verdict | File:line |
|---|---|---|
| SEC-1 | **CLOSED** | one cap path `services/agent-orchestrator/app/skills/loader.py:136-148`; bounded reads `.../skills/loader.py:220` (dir) / `249` (zip); `file_size` only sizes the floor `235`; re-measure `300-313` — untouched by this delta |
| SEC-2 | **CLOSED** | `refuse_linked_components` `.../skills/loader.py:167-192` before create (`.../skills/install.py:205-206`), every replace (`.../skills/install.py:373`), every delete/read (`.../skills/manage.py:184`), membership re-check `534-538` (now `579-585`) |
| SEC-3 | **CLOSED** | token over `{sha256,target,from,to}` `.../skills/manage.py:373-381`, issued `437-442`; pin gate `485-489` **before** digest `492-499`, `skill_id` `501-505`, `from_version` `507-512`, recompute+compare `518-524`, swap `526` |
| SEC-4 | **CLOSED** | masked system/user `services/agent-orchestrator/app/agents/runtime.py:405-406`, **pinned prompt join masked** `410-411`, retry suffix masked `419-423`, only outbound call `469`; consent head+tail masked `.../skills/install.py:331-338` |
| SEC-5 | **CLOSED** (R-1 caveat) | six verbs `.../api/skills_router.py:280,314,336,352,376,395`; rows install `.../skills/install.py:215/295/324`, preview-deny `.../skills/manage.py:421`, apply `533/542`, uninstall `565/586/595`, pin `634`, unpin `656/665`; six-value fallback proven at `.../extensions/audit.py:223` + `.../skills/install.py:113-119` |
| F-1 | **CLOSED** | anchored id `.../extensions/manifest.py:58`, routes `.../api/skills_router.py:48-52`, store guard `.../skills/manage.py:191-195` |
| AC-10 | **CLOSED** | uninstall accumulates `removed` (`.../skills/manage.py:572-593`) and writes **one** row after the loop (`595-599`, `removed_paths` at `598`), never one per removed dir; deny row `586`; oracle `test_f068:1558` |
## Pin-at-load (D-4) — lines re-read for this review
`.../extensions/loader.py:620-631` (`pin_map_of`), `632-722` (`apply_pins`), `724-745` (`_pinned_copy`), `595-601` (cache untouched); `.../agents/runtime.py:221-245` (`governing_pins`), `401-411`; `.../extensions/hooks.py:331-337`; `.../skills/manage.py:149-171` (`read_pins`); `.../api/skills_router.py:216-250` (`_governing_pins`), `312,334`.
| Question | Answer |
|---|---|
| Can a pinned copy bypass the digest re-check? | **No** — `_pinned_copy` re-reads the bytes and refuses unless they still hash to the scanned `manifest_sha256` (`.../extensions/loader.py:724-745`); a changed or swapped file loads nothing and reports `pin_unavailable` (`711-720`). Bodies were never verified at load on the tree path either, so the pin view is not weaker |
| Can a pin make an unapproved copy load? | **No** — candidates come only from `report.shadowed` (declared level dirs that passed the scan, non-builtin, `663-669`), are re-parsed with `parse_manifest`, and a pin nothing satisfies loads nothing (`pin_unavailable`, never a fallback to the winner) |
| Does the global cache stay unpinned? | **Yes** — `apply_pins` returns a new `LoadOutcome` and never calls `_remember`; `load_extensions(..., pins=)` returns before `_remember` (`.../extensions/loader.py:595-601`), so an unpinned step still sees the tree winner |
| Does anything reach the model unmasked? | **No** — the pinned prompt is masked at the join (`.../agents/runtime.py:410-411`), system/user at `405-406`, retry suffix at `419-423`; the gated prompt passed to `hooks.before_step` is the same masked string (`472-474`) |
Refusal ordering holds: `_governing_pins` feeds preview and apply (`.../api/skills_router.py:312,334`), the apply pin gate (`.../skills/manage.py:485-489`) precedes digest/token and the swap, and a storage fault raises rather than yielding `{}` (`.../skills/manage.py:149-171`), so a broken store cannot unpin silently.
## Open findings — all Low, owner backend-developer
| ID | Boundary | Finding (CWE) | CVSS v4.0 | Closure oracle |
|---|---|---|---|---|
| N-6 | TB-4 | A request naming no registered project reads only the global layer (`.../api/skills_router.py:216-250`), so a workspace-layer pin does not govern a `scope=workspace` apply that omits `project_root` (it still targets `<base>/workspace/skills/<id>`, `.../skills/manage.py:526-531`). CWE-863; bounded — the caller holds the bearer and the panel always sends the root | `AV:L/AC:L/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f068_skill_scope_version.py::test_ac9_workspace_pin_governs_a_workspace_apply_without_project_root` (to add) |
| N-1 | TB-1→TB-3 | Import not bound to the reviewed digest: `installSkill` sends only `{source, …scopeBody}` (`apps/desktop-ui/src/components/skills/skillsClient.ts:130-138`) though the server honours `expected_sha256` (`.../skills/install.py:218-221`) (CWE-367) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:N/VI:L/VA:N/SC:N/SI:L` **Low** | `test_f067…::test_ac1_import_refuses_a_source_swapped_after_consent` (to add) |
| N-2 | TB-2→TB-5 | Router-level refusals unaudited: `_chip` writes nothing, so `DELETE /skills/%2E%2E` answers 422 with zero rows (CWE-778) | `AV:L/AC:L/AT:N/PR:H/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f068…::test_ac17_router_refusal_writes_one_deny_row` (to add) |
| N-3 | TB-1 | Directory source tests `Path.is_symlink()` (`.../skills/loader.py:199,209`), false for a junction, so files outside the supplied tree can be staged (CWE-59, read side) | `AV:L/AC:H/AT:P/PR:L/UI:R/VC:L/VI:L/VA:N/SC:N/SI:N` **Low** | `test_f067…::test_ac3_dir_source_refuses_a_junction_inside_the_tree` (to add) |
Closed on measured oracles now on disk: **N-5** upgrade pin (preview/apply refuse `pinned`, tree untouched) — `test_f068:422::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest`; **pin-at-load** — `test_f068:1678::test_ac9_pin_governs_the_load_path_and_the_step_prompt` asserts the pinned 1.2.0 body reaches the prompt and the displaced 1.3.0 body does not. **N-4** stays closed (per-app trail store, `.../skills/selection.py:99-117`, `.../api/server.py:310-321`).
## Dismissed and compliance
| Candidate | Why not a finding | Evidence |
|---|---|---|
| `apply_pins` picking a lower-ranked copy when two non-builtin copies share the pinned version | Both copies lie in the operator's declared dirs and passed the scan; ordering is a display/consistency question, not provenance | `.../extensions/loader.py:663-669` |
| A pinned-only load never priming `last_load` | Fail-closed: an unpinned step sees the previous cache or nothing, never a pinned view | `.../extensions/loader.py:595-601` |
| `runtime_for(skill_pins={})` / `apply_upgrade(pins=None)` as in-process defaults | A direct caller already holds every privilege; the shipped routes always pass the resolved map | `.../llm/factory.py:141-160`, `.../api/skills_router.py:312,334` |
| Forgeable token, id path escape, TOCTOU, zip-slip | Unchanged; dismissed on the earlier traced evidence | `.../skills/manage.py:373-381,191-195`; `.../extensions/manifest.py:58` |
ASVS 5.0 L2 and GenAI LLM Top 10 2026 at chapter level only (texts absent); no supply-chain change (no new dependency, no secret in source or config; history not scanned). intel-drift: none — no canonical intel listed for this module. Nothing executed here; oracles are the owners' to run.
Journal (docs/JOURNAL.md is outside this seat's write grant; paste verbatim): `2026-12-11 — M-019 security review of 62f9ef0c7: pin-at-load realised (apply_pins re-hashes each pinned copy, never primes the cache, loads nothing on pin_unavailable) and the pinned prompt is masked before the outbound call; AC-10 uninstall cadence is one row with removed_paths; SEC-1..SEC-5 and F-1 hold; N-5 closed on test_f068:422/1678; N-6/N-1/N-2/N-3 Low. Releasable.`
Releasable: **yes** — no Critical or High open, all five boundaries reviewed at this source, the load and upgrade pin paths refuse before acting and cannot bypass the digest, and every remaining Low has an owner (backend-developer) and a named oracle.
