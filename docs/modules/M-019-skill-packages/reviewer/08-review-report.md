---
feature-id: M-019
stage: engineering-code-review
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-11
---

## Revision and gates (HEAD 5c5b13742)
- Fix diff read whole: `git show --stat 5c5b13742` → docs + `app/api/skills_router.py` (+32/−5) + `app/skills/manage.py` (+25/−3). `git diff --stat 0fe5b6afc 5c5b13742 -- services apps crates` = those two files only, so every control verified last round is byte-identical; nothing else re-read.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!" · `python scripts/check_layers.py` → exit 0 "129 file(s) scanned, imports clean" · `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`).
- pytest is outside this seat's grants (refused) — the dev's 49-passed receipt and QA's re-run own execution; not claimed here.

## AC-9 fix verified in code
- Router resolves the governing pin map instead of a path-as-scope-id: `_governing_pins` (`skills_router.py:224-249`) merges `global` then the named project's `workspace` layer (`:236-244`) then its `project` layer (`:245`), and `_pin_scope` (`:172-221`) refuses an unregistered project (`:201-204`) rather than reading zero pins. Preview passes it at `:320`, **apply** at `:342` — the route that previously had no pin input at all.
- Library gate: `apply_upgrade(..., pins=)` (`manage.py:430`) re-checks after staging and **before** digest/token work or any swap (`manage.py:457-466`), raising the closed code `pinned`; `preview_upgrade` now raises `pinned` rather than `duplicate_conflict` (`manage.py:389-393`). Failure path leaves the tree untouched and audits one deny row (same except-block as before).
- Failure scenario removed: pin SK-9 at 1.2.0 (`PUT /pin`, scope `project`) → `upgrade/preview` and `/apply` now return the `pinned` refusal at both layers, including a forged/stale diff, so neither a direct API call nor any client can move a pinned copy. Workaround surface left is only the panel's disabled button, which is now UI sugar rather than the guard.

## Standing controls re-confirmed (unchanged since my 0fe5b6afc review)
`prepare()` still raises (`extensions/skills/registry.py:191,203,217,229`), `select()` additive; `LoadReport.shadowed` defaults `()`; `DEFAULT_SETTING_KEYS == ()` (`settings/registry.py:340`), `SKILL_SETTING_KEYS` only from `run()` (`server.py:503`); `SettingsDialog.tsx` untouched; router wholly behind `_require_settings_token` (`server.py:348`) with `_audit_sink` on all six mutating verbs; apply bound to `source_sha256` + recomputed token + `skill_id`; caps streamed at cap+1; lstat component refusal + 403 root; `_skill_id` validation on every id route; no exec/importlib/subprocess in `app/skills/**`; no `app/storage/**` path → no migration.

## Findings
| label | severity | path:line | note | owner |
|---|---|---|---|---|
| pin→upgrade gate has no oracle | major (non-blocking) | `tests/test/acceptance/test_f068_skill_scope_version.py:419-456`; `qa/acceptance-map.json:30` | AC-9's tests still never preview/apply a pinned skill — the new refusal at `manage.py:389,457` is proven only by the dev's scratch repro. Acceptance map's AC-9 row is a UI-list test. | qa-engineer |
| defaults diverge from D-2 | major (non-blocking, release note) | `settings/registry.py:346-363`, `skills/install.py:43-51` | cap 8 MiB vs D-2 10485760; one `skills.limits` key vs spec `skills.install_max_bytes`/`skills.install_max_entries`. Re-freeze doc or code. | solution-designer |
| route name drift | minor | `skills_router.py:410` | `/skills/selection` vs D-7 `/skills/trace`. | solution-designer |
| panel not mounted | minor | `src/components/skills/SkillsPanel.tsx` | reachable only after M-020 F-072 (OD-1, deliberate). | — |
| `SelectionTrail.release()` unused | minor | `skills/selection.py` | no shutdown hook; fallback path unreachable in-process. | backend-developer |
| security Lows N-1..N-5 | minor | `security/06-security-review.md` | residual hardening, no reachable escalation. | backend-developer |
| note: pin refusal order | note | `manage.py:457` | apply streams the archive into scratch, then refuses `pinned` (bounded by caps, nothing written to the tree) — intentional "refuse before digest/token". | — |
| note: unregistered project on preview/apply | note | `skills_router.py:201` | now 422 `project_root_unregistered` where it used to read zero pins; correct per D-4/N-2 — mention in the release note since the code is router-level. | — |

## Verdict
**Releasable from this seat**: the single blocker from the previous round is fixed at both the route and the library seam, no previously verified control regressed, and the three gates I ran are green on 5c5b13742. Release still needs QA's acceptance receipt on this exact revision (the module's only shipped defects left are documentation drift and one missing oracle, both listed above).

## Untested edges
- No behavioural execution here (pytest not in grant, and `node --test` belongs to QA); the fix is verified by code reading plus the dev's receipt.
- No rendered-UI receipt for the Skills panel (`docs/intel/_captures/M-019/**` absent) — panel unmounted until F-072, so no rendered claim is made.
- Concurrent installs into one level and a real multi-GiB archive remain unexercised.
