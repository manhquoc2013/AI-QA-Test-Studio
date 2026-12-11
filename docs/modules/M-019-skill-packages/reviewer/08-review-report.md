---
feature-id: M-019
stage: engineering-code-review
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-11
---

## Revision and gates (HEAD a0e0ec81d, source 5c5b13742)
- `git diff --stat 5c5b13742 a0e0ec81d -- services apps crates` → only `tests/test/acceptance/test_f068_skill_scope_version.py` (+106/−2); production bytes are those I reviewed at 5c5b13742, so the pin fix and every standing control below are unchanged, not re-inherited.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!" · `python scripts/check_layers.py` → exit 0 "check_layers: OK · 129 file(s) scanned, imports clean" · `npm run typecheck --prefix apps/desktop-ui` → exit 0 (`tsc --noEmit`).
- pytest is outside this seat's grants (refused); QA owns execution — `qa/07-qa-report-w2.md` on this revision is the receipt.

## AC-9 pin fix verified in code (both enforcement points)
- Router: `_governing_pins` (`skills_router.py:224-249`) merges `global` → the named project's `workspace` layer (`:236-244`) → its `project` layer (`:245`), resolving ids through `_pin_scope` (`:172-221`), which refuses an unregistered project (`:201-204`) instead of reading zero pins. Preview passes it at `:320` and **apply** at `:342`.
- Library: `apply_upgrade(..., pins=)` (`manage.py:430`) re-checks after staging and before any digest/token work or swap (`manage.py:457-466`), raising the closed code `pinned` (also `MANAGE_REASONS`, `:39`); `preview_upgrade` raises `pinned` rather than `duplicate_conflict` (`:389-393`).
- Oracle now proves it over HTTP: `test_f068_skill_scope_version.py:461-561` pins, gets 422 `code=pinned` on preview **and** on apply of a previously issued token, asserts the installed digest and the whole tree are unchanged, then unpins and applies 1.4.0 — production-reachable (TestClient against the real router) and measured off-disk, not from the report object.

## Standing controls re-confirmed (byte-identical to 0fe5b6afc/5c5b13742)
`prepare()` still raises (`extensions/skills/registry.py:191,203,217,229`), `select()` additive; `LoadReport.shadowed` defaults `()`; `DEFAULT_SETTING_KEYS == ()` (`settings/registry.py:340`) with `SKILL_SETTING_KEYS` only from `run()` (`server.py:503-508`); `SettingsDialog.tsx` untouched; router wholly behind `_require_settings_token` (`server.py:348`) with `_audit_sink` on all six mutating verbs (`skills_router.py:259,293,314,330,354,373` in the pre-fix numbering, shifted by the `_governing_pins` block); apply bound to `source_sha256` + recomputed token + `skill_id`; caps streamed at cap+1; lstat component refusal + 403 root; `_skill_id` on every id route; no exec/importlib/subprocess in `app/skills/**`; no `app/storage/**` path → no migration; loader/manifest widening stays additive.

## Findings (no blockers)
| label | severity | path:line | note | owner |
|---|---|---|---|---|
| defaults diverge from design D-2 | major (release note) | `settings/registry.py:346-363`, `skills/install.py:43-51` | cap 8 MiB vs D-2's 10485760; one `skills.limits` key vs `skills.install_max_bytes`/`skills.install_max_entries`. Re-freeze doc or code. | solution-designer |
| route name drift | minor | `skills_router.py:410` | `/skills/selection` vs D-7 `/skills/trace`. | solution-designer |
| panel not mounted | minor | `src/components/skills/SkillsPanel.tsx` | reachable only after M-020 F-072 (OD-1, deliberate). | — |
| `SelectionTrail.release()` unused | minor | `skills/selection.py` | no shutdown hook; fallback unreachable in-process. | backend-developer |
| security Lows N-1..N-5 | minor | `security/06-security-review.md` | residual hardening, no reachable escalation. | backend-developer |
| note: refusal order | note | `manage.py:457` | apply streams into scratch, then refuses `pinned` (bounded by caps, nothing written to the tree). | — |
| note: unregistered project | note | `skills_router.py:201` | preview/apply now answer 422 `project_root_unregistered` where they used to read zero pins — correct per D-4/N-2; worth a release-note line. | — |

## Verdict
**Releasable from this seat.** The round-2 blocker is fixed at the route and the library seam, its oracle now exists and is strong, no standing control regressed, and the three gates I ran are green on a0e0ec81d. The remaining items are documentation drift and deferred scope, not defects. Release still joins QA's acceptance receipt on this revision.

## Untested edges
- No behavioural execution here (pytest and `node --test` are not in this seat's grants); the fix is verified by code reading plus QA's receipt.
- No rendered-UI receipt for the Skills panel (`docs/intel/_captures/M-019/**` absent; unmounted until F-072), so no rendered claim is made.
- Concurrent installs into one level and a real multi-GiB archive remain unexercised.
