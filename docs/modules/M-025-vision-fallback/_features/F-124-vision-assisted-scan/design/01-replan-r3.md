---
module: M-025
feature: F-124
stage: engineering-solution-designer
output: replan-check-r3
addendum-to: design/00-design-plan.md (left byte-identical: signed evidence validated at 698dcc6e4)
inputs: design/00-design-plan.md; feature-brief.md (AC-21..AC-27); dev/05-dev-w1-F-124-vision-assisted-scan.md; qa/07-qa-report-w2.md; reviewer/08-review-report.md; app/vision/scan_assist.py; app/targets/desktop.py
validation-revision: 698dcc6e4b7bf7505e4d3dc051162d93acc606f0
last-updated: 2026-12-23
---
# F-124 — Re-plan check (round 3)

## Trigger and evidence
Round-3 Changes-requested is not a product finding: `reviewer/08-review-report.md` verdict is **Pass** (AC-21..AC-27 / D1..D6 conform; prior blocker `VISION_ENVELOPE_REDACTION_DROPPED` fixed at `scan_assist.py:411-461,674-682`, regression oracle `test_vision_scan_assist.py:1245-1411` green) and the engine's [seat-mutation] shadow charge (`docs/intel/_run-claim.json` changed by another session during review) produced an empty blocker list. QA w2 at `698dcc6e4` is Pass: 8/8 F-124, 21/21 F-086/87/88, 7/7 F-123, ruff clean, `check_layers.py` OK, schema v10.

## Design outcome: no change required to D1..D6
- **D1 (trigger/opt-in/fail-closed), D2 (reply as data), D4 (capture/redact/zero-leak), D6 (hook seam):** delivered code matches the recorded contracts (`scan_assist.py`, `desktop.py:1126-1186,746-771`); no blocker, no criterion conflict. D1–D6 stand as written in `design/00-design-plan.md`.
- **D3 (trace identity/one-row outcomes):** delivered identity and outcomes conform; reviewer S2 is a bounded dev-conformance gap on non-persisted failure branches (`scan_assist.py:632-802` ignores `_insert` return where parsed branches return `GUARD_ERROR trace_insert_failed` at `:817-827,919-931`). D3's text already states the invariant; no design edit needed.
- **D5 (hit-test + locators):** reviewer S1 (`scan_assist.py:367-377`) counts `unique` for the role locator against `a11y_elements` only; with ≥2 accepted assisted elements sharing role+name both would carry `unique=true`. Bounded gap against D5's `<role+name count on page == 1>`; low blast radius (labels are `review_flag=true`, generated POM uses the ladder's 5 rungs), no design edit needed.

## Disposition of reviewer notes
- **S1, S2 — non-blocking recommendations, not re-planned.** Carry as follow-up backend-developer items in the next change touching `app/vision/scan_assist.py` (S1: include accepted assisted elements in the role uniqueness count; S2: check `trace_id` on every branch for one-row parity). Owner: software-project-manager to cut a bounded follow-up row if release gate wants them closed before tag.
- **R1 — resolved:** F-123's `scan_desktop_app` has landed with the additive `vision_assist` kw-only hook intact; F-123's former `assert "app.vision" not in source` guard was relaxed and `test_target_desktop_scan.py` is 7/7 green.
- **R2 (in-memory page summary), R3 (bounds convention / non-persisted `source`/`bbox_px` / 80-char truncation) — stand as recorded.**
- **OD-2 (mobile hook target) — still open:** F-122 hook not cut; android parity proven only via android-shaped envelopes (`target_kind="android"`). Owner: F-122 engineering-solution-designer + software-project-manager.

## Check run
`ai-kit verify --scopes brief_contract_resolution --module M-025` → exit 0, 0 findings on F-124 artifacts; 8 pre-existing observe-only `brief-symbol-unresolved` warnings on module-level `design/00-design-plan.md` (none introduced here). No app/**, tests, feature-brief, `_state.md` edited; no git commit run.
