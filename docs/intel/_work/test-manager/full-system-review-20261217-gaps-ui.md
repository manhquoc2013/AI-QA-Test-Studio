# Desktop UI test coverage-gap analysis — full-system-review-20261217

Campaign: `full-system-review-20261217` (seat `test-manager`, read-only analysis).
Repo root: `D:\Works\Tools\AI-QA-Test-Studio`.
Scope analysed: `apps/desktop-ui/src/**`, `apps/desktop-ui/scripts/check-tokens.mjs`, `apps/desktop-ui/tests/**/*.test.ts`,
requirements `docs/MASTER_SPECIFICATION.md` §8 / §10.1 / §12, `docs/MODULE_PLAN.md` §1.2 (P6 outlook),
`docs/modules/M-020-*/_features/F-072-configuration-center/feature-brief.md`,
`F-073-states-a11y-metrics/feature-brief.md`, `docs/modules/M-007-*/_features/F-025-react-components-hooks/feature-brief.md`,
`docs/adr/ADR-014..017`.

Revision note: brief names HEAD `15f0184d6`; at analysis time `git rev-parse HEAD` = `c03a445a9` (merge of session branch
after `15f0184d6`, `git log --oneline -5`). Working tree has CRLF-only churn in several `apps/desktop-ui` files plus
untracked `docs/intel/_work/test-manager/full-system-review-20261217-*.md`; no source/test file was modified by this seat.

Method / limits: static read of the real source and all 22 existing test files; **no new tests were authored and no
test was executed by this seat** (read-only brief). Baseline context given in the brief (typecheck, 22 node --test files /
134 tests, build pass) was not re-run here. Every listed test command is the exact-file form used by the repo:
run from `apps/desktop-ui`, e.g. `node --test tests/reasoning_status.test.ts` (Node 24 type stripping; `.tsx` cannot be
imported directly, so the repo uses pure-module imports, source-contract regex, or slice-to-temp-module like
`tests/reasoning_status.test.ts:1-60`).

## What is already covered (so gaps are not double-counted)

- Token gate: `tests/design_tokens_contract.test.ts` spawns `scripts/check-tokens.mjs`, checks AC-1/2/4/24, barrel exports, focus contrast; `check-tokens.mjs` itself checks namespace, roles, selector and contrast (`scripts/check-tokens.mjs:1-358`).
- Shell/theme local seam: `tests/f070_f071_contract.test.ts:80-112` executes `readTheme/writeTheme/applyTheme` from `src/shell/theme.ts`; `configuration_center.test.ts:101-108` only regex-checks `themeStore.ts`.
- Provider catalog/validation: `tests/providers.test.ts` (15 tests, pure import of `src/components/settings/providers.ts`).
- Role bindings: `tests/bindings.test.ts` (13 tests, pure import of `src/components/settings/bindings.ts`).
- Skills: `tests/skills_settings.test.ts` (10 tests) and `tests/skills_panel.test.ts` (3 tests).
- Reasoning line: `tests/reasoning_status.test.ts` (8 tests, slice-extracted `describeReasoning/loadReasoningOverride`) + `tests/reasoning_settings.test.ts` (5 source-contract).
- Settings shell/a11y/states: `workbench_a11y.test.ts`, `workbench_states.test.ts`, `settings_focus.test.ts`, `workbench_data_paths.test.ts`, `app_shell.test.ts`, `f070_f071_contract.test.ts`.
- Settings review fixes: `review_settings_fixes.test.ts` (open-provider key rollback H-09, ConfigurationCenter per-key reconciliation, JsonField resync, AuditLog load-more) — mostly source-contract regex.
- MCP: `mcp_connections.test.ts` (4 source-contract), `mcp_provision.test.ts` (4 source-contract).
- Secret negative: `tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` (1 regex test over `SchemaField.tsx`).
- WS: `use_web_socket.test.ts` (parseWsEvent executable slice + 3 regex), `review_shell_fixes.test.ts:94` (source regex).

---

## High-value missing UI tests (ordered by value)

### 1. Secret draft parsing refuses raw literals / unknown schemes and never echoes them
- Target file (new): `apps/desktop-ui/tests/configuration_secret_field.test.ts`
- Test function: `parseSecretDraft refuses raw literals and unknown schemes without echoing the secret`
- Scenario / input: slice `SchemaField.tsx:13-91` into a temp `.mjs` (pattern `reasoning_status.test.ts:1-60`), then call `parseSecretDraft` with:
  `"[REDACTED_API_KEY]"` (raw key, no `://`), `"bearer://tok_123"` (unknown scheme), `"keyring://"` (missing key name),
  `"keyring://providers.openai"`, `"env://OPENAI_API_KEY"`, `"  env://X  "`, `""`.
- Expected: all invalid inputs return `ref: null` + non-empty `error`, and `display` must be `""` or `***`-masked — it must never equal/contain the pasted key or scheme value. Valid inputs return `ref` = trimmed and `display` = `<scheme>://***`. (Currently fails for raw literal / unknown scheme — see Bug UI-1.)
- Source justifying: `apps/desktop-ui/src/components/settings/SchemaField.tsx:64-86` (`display: trimmed` at 71, 78, 83), `:211` (`shown = text ? parseSecretDraft(text).display : mask`), `:237-241` (Badge renders `shown`).
- Nearest existing test: `tests/acceptance/workbench-ux/ac13_secret_negative.test.ts:14-44` only regex-checks that `stored.value` is not bound and `type="password"` is absent; `tests/configuration_center.test.ts:70` only regex-checks `$secret`/allow-list. No executable test of `parseSecretDraft`.
- Command: `node --test tests/configuration_secret_field.test.ts`

### 2. maskedRef / containsSecret cover every credential-bearing shape (nested + false positives)
- Target file (new): `apps/desktop-ui/tests/configuration_secret_field.test.ts`
- Test function: `maskedRef and containsSecret mask references and ignore benign keys`
- Scenario / input (pure exports, same temp slice):
  `maskedRef({ $secret: "keyring://a" })` → `"keyring://***"`; `maskedRef("env://X")` → `"env://***"`;
  `maskedRef("https://x")` → `"://***"`; `maskedRef(null)` → `"://***"`;
  `containsSecret({ models: [{ secret_ref: "keyring://a" }] })` → true;
  `containsSecret([{ nested: [{ apiKey: "x" }] }])` → true;
  `containsSecret({ $secret: "env://X" })` → true;
  `containsSecret({ max_tokens: 10, token_budget: 5 })` → false;
  `containsSecret({ token: "abc" })` → true (bare `token` suffix);
  deeply nested at depth 8 → false (documents the depth cap).
- Expected: exactly these values; mask keeps only allow-listed scheme.
- Source justifying: `SchemaField.tsx:17-53` (`maskedRef`, `isMasked`, `SECRET_KEY_HINT`, `containsSecret` depth>6).
- Nearest existing test: none executable; `ac13_secret_negative.test.ts:30-44` regex-checks only the constants and `buildSecretRef(draft.ref)`. `JsonField` read-only path `SchemaField.tsx:283-297` is untested behaviourally.
- Command: `node --test tests/configuration_secret_field.test.ts`

### 3. SecretField local text resets when the draft is cleared (Undo / save / conflict reload)
- Target file (new): `apps/desktop-ui/tests/configuration_secret_field.test.ts`
- Test function: `SecretField clears typed text when parent drops the draft`
- Scenario / input: source-contract assertion over `SchemaField.tsx:208-253`: `SecretField` holds local `useState("")` text with no `useEffect` keyed on `stored?.value`/parent value; contrast with `JsonField` which has the resync effect (`SchemaField.tsx:273-281`, tested at `review_settings_fixes.test.ts:197`). Behavioural expectation to lock in: after `ConfigurationCenter` runs Hoàn tác (`ConfigurationCenter.tsx:397-403`) or deletes a saved draft (`:248-265`), the secret input must be empty and the badge must return to `maskedRef(stored.value)`; currently text and `shown` persist (Bug UI-2).
- Expected: Resync effect (or keyed remount) resets `text` to `""` when no draft exists; no typed literal remains visible after Undo/save.
- Source justifying: `SchemaField.tsx:209-227`; `ConfigurationCenter.tsx:248-265`, `:397-403`.
- Nearest existing test: `review_settings_fixes.test.ts:197-207` covers only JsonField resync; `review_settings_fixes.test.ts:32` (H-02 masked secret_ref) is about provider form state, not `SecretField`.
- Command: `node --test tests/configuration_secret_field.test.ts`

### 4. themeStore: settings-backed theme write, 409 retry-once, fallback to local
- Target file (new): `apps/desktop-ui/tests/theme_store_contract.test.ts`
- Test function: `persistThemeChoice writes only when ui.theme exists and retries once on 409`
- Scenario / input: load `src/components/settings/themeStore.ts` with its imports stubbed (slice-to-temp-module as in `reasoning_status.test.ts`, since `../../api/settings` is extensionless):
  1) schema without `ui.theme` → `persistThemeChoice("dark")` returns `"local"` and never calls `fetchSettings`/`putSetting`;
  2) schema has `ui.theme` with `defaultValue: "system"` → `fetchSettings` returns `[{key:"ui.theme", revision:3}]` → `putSetting` called once with `{key:"ui.theme", value:"dark", scope:"global", scopeId:"", ifRevision:3}` and returns `"settings"`;
  3) first `putSetting` throws `SettingsConflictError` with `currentRevision: 7` → second call with `ifRevision: 7`, returns `"settings"`;
  4) second call throws again or `fetchSchema` rejects → returns `"local"` (never throws);
  5) `resolveThemePreference([], "dark")` → `{choice:"dark", source:"local"}`; schema item with invalid `defaultValue` → `{choice:"system", source:"settings"}`.
- Expected: as above.
- Source justifying: `src/components/settings/themeStore.ts:29-48`, `:62-93`; contract F-072 AC-16 (`feature-brief.md`), ADR-015 revision semantics.
- Nearest existing test: `configuration_center.test.ts:101-108` only regex-matches `readTheme`/`writeTheme` in `theme.ts`; `f070_f071_contract.test.ts:80` exercises `shell/theme.ts` localStorage only. **grep for `themeStore|persistThemeChoice|adoptStoredTheme|resolveThemePreference` in `tests/` → 0 hits.**
- Command: `node --test tests/theme_store_contract.test.ts`

### 5. ConfigurationCenter: dry-run sequencing, save gating, and in-flight race
- Target file (new): `apps/desktop-ui/tests/configuration_center_state.test.ts`
- Test function: `only the newest dry-run answer decides validity and Save stays disabled while one is in flight`
- Scenario / input: source-contract + extracted assertion on `ConfigurationCenter.tsx`:
  assert `setValidity(... [key]: false)` runs before `await requestJson` (`:122`); stale-response guards compare `validationSeqRef.current[key] !== seq || controller.signal.aborted` (`:137`, `:155`); `change(key, undefined)` cancels pending and deletes validity/error (`:174-186`); Save button `disabled={!dirty || invalid || saving}` (`:387`) and `invalid = changedKeys.some(k => validity[k] !== true)` (`:112`). Optional executable: extract a small pure reducer if refactored; until then assert guard order and that no `setValidity(true)` exists outside the seq-guarded success branch.
- Expected: a slow validation for value v1 answered after v2 is discarded; Save is disabled while validation is unanswered; clearing a field cancels its pending request.
- Source justifying: `ConfigurationCenter.tsx:108-191`, `:202-286`, `:383-417`.
- Nearest existing test: `configuration_center.test.ts:93-99` (AC-15 regex only: exists `/settings/validate`, setValidity); `review_settings_fixes.test.ts:181-195` checks sequential reconciliation regex only.
- Command: `node --test tests/configuration_center_state.test.ts`

### 6. ConfigurationCenter: 409 conflict → reload keeps drafts but drops error reasons
- Target file (new): `apps/desktop-ui/tests/configuration_center_state.test.ts`
- Test function: `conflict reload keeps drafts and keeps an actionable reason for still-invalid keys`
- Scenario / input: two keys dirty & valid; second `putSetting` throws `SettingsConflictError`; assert conflict alert text includes partial-save count (`ConfigurationCenter.tsx:270-276`), reload button calls `load({keepDrafts:true})` (`:327`), and assert `load({keepDrafts:true})` does not clear `errors`/`validity` asymmetrically (`:76-80` currently `setErrors({})` while `validity` retained → Save stays disabled with only generic "Còn trường chưa hợp lệ."). Expected: after reload the user still sees which field is invalid or validity is re-derived.
- Source justifying: `ConfigurationCenter.tsx:76-80`, `:110-112`, `:269-282`, `:320-332`, `:412-416`.
- Nearest existing test: `configuration_center.test.ts:80-92` (AC-14 regex: `if_revision`, 409 text, reload); `review_settings_fixes.test.ts:181` (per-key reconciliation regex). No test of keepDrafts reload error/validity state.
- Command: `node --test tests/configuration_center_state.test.ts`

### 7. SchemaField: JsonField invalid text and number-field edge states
- Target file (new): `apps/desktop-ui/tests/configuration_secret_field.test.ts`
- Test function: `JsonField never submits stale JSON and number fields map empty to null`
- Scenario / input: pure/contract checks:
  - valid `{"a":1}` calls `onChange(key, parsed)` with echoRef; invalid `{` calls `onFieldError(key, "JSON không hợp lệ.")` and **not** `onChange` (`SchemaField.tsx:310-323`);
  - externally changed `current` (Undo) resyncs text unless it is the echoed value (`:273-281`);
  - `type === "number"`: `onChange(key, "")` → `null`; `"12"` → `12` (`:157-171`);
  - `containsSecret(current)` switches the field to read-only `<p>` (`:283-297`).
- Expected: as above; Save gating in parent then depends on `onFieldError` (coupled with Gap 5).
- Source justifying: `SchemaField.tsx:157-171`, `:265-327`.
- Nearest existing test: `review_settings_fixes.test.ts:197` only regex-asserts JsonField has a resync effect; `ac13_secret_negative.test.ts` does not cover `containsSecret` read-only branch.
- Command: `node --test tests/configuration_secret_field.test.ts`

### 8. Provider form: empty-key validation feedback on create and secret rollback on failed persist
- Target file (new): `apps/desktop-ui/tests/settings_provider_form.test.ts`
- Test function: `new hosted provider shows the missing-key error and a failed secret rollback deletes the stored secret`
- Scenario / input: source-contract (SettingsDialog.tsx is `.tsx`, not importable):
  (a) hosted preset, new form, `apiKey` empty → `validation.ok === false` (providers.ts) and Save disabled (`SettingsDialog.tsx:1034-1038`), yet the Field error expression suppresses `validation.errors.apiKey` when `draft.apiKey.trim().length === 0` (`:989-994`) → assert an error message is still visible (Bug UI-5);
  (b) editing/new with entered key: `storeProviderApiKey` succeeds, `persistProvider` throws → `deleteProviderSecret(recordId)` must be called in the catch (`SettingsDialog.tsx:446-465`), and `saveNote` must show an error, with `saved` list unchanged; if `deleteProviderSecret` also throws it is swallowed.
- Expected: user sees why create is blocked; orphaned secret removed on failed provider PUT.
- Source justifying: `SettingsDialog.tsx:398-470`, `:989-1001`, `:1033-1060`; `src/components/settings/providers.ts:validateProvider`; ADR-017, ADR-015 §4.
- Nearest existing test: `providers.test.ts:158,237` (pure validation/form contract); `review_settings_fixes.test.ts:152-180` (H-09 ordering/rollback regex) — H-09 only asserts ordering regex; no assertion on the empty-key feedback or the delete-secret catch branch.
- Command: `node --test tests/settings_provider_form.test.ts`

### 9. Reasoning status: stale override is not cleared and never refreshes on `settings.changed`
- Target file (new): `apps/desktop-ui/tests/reasoning_override_lifecycle.test.ts`
- Test function: `a null override answer or a settings.changed event returns the line to automatic copy`
- Scenario / input: on the slice-extracted `loadReasoningOverride` / `describeReasoning` (see `reasoning_status.test.ts:1-75`): first call resolves a row `{ level: "high", scope: "project" }`, second call resolves `null` (override deleted) → `useReasoningOverride` only calls `setOverride` when `row` is truthy (`SettingsDialog.tsx:82-92`), so the old `high · project` remains; and no `settings.changed` subscription exists in `SettingsDialog.tsx` (WS emits it per ADR-015 §5 / `useWebSocket.ts:58-60`). Expected: null response resets to null/automatic copy; a `settings.changed` event refetches the reasoning status.
- Source justifying: `SettingsDialog.tsx:82-92`, `:125`, `:1078`; `ReasoningStatus.tsx:1-113`; ADR-016; `useWebSocket.ts:58-60`.
- Nearest existing test: `reasoning_status.test.ts:167-237` covers initial null/401/unreachable, and `:191` covers project-scoped answer; none covers null after non-null or invalidation on WS event. `reasoning_settings.test.ts:76-91` only regex-checks the override prop is passed.
- Command: `node --test tests/reasoning_override_lifecycle.test.ts`

### 10. MCP connections state: toggle CAS, 409 reload, provision poll lifecycle, retry job id
- Target file (new): `apps/desktop-ui/tests/mcp_connections_state.test.ts`
- Test function: `MCP panel sends the list revision, reloads on 409, and polls provisioning only while running`
- Scenario / input: source-contract over `McpConnections.tsx`:
  - `toggle` uses `list?.revision ?? row.revision` (`:293`), sends `PUT /mcp/connections/{id}` body `{enabled, if_revision}` (`:240-243`), all switches disabled while `pendingId !== null` (`:594`);
  - 409 catch sets note and bumps `reloadKey` (`:317-321`); other errors keep list;
  - `runProvision(jobId)` calls `retryProvision` on failed job id and `startProvision` when absent (`:360-381`, button `:437-449`);
  - polling effect dependency `[api, provision?.state]` only sets an interval while state is `"running"` and clears it on terminal states (`:334-358`);
  - error taxonomy map in `describeError` (`:167-186`): status 0 / 401 / 403 / 409 / 422 → distinct Vietnamese messages, other → `Orchestrator trả <status>`.
- Expected: as above (and preferably refactor `describeError` / revision picker into a pure export so they can be executed, not only regex-asserted).
- Source justifying: `McpConnections.tsx:167-186`, `:256-381`, `:406-449`, `:594`; F-064-AC-7, F-048.
- Nearest existing test: `mcp_connections.test.ts:26-59` (routes + fields rendered regex), `mcp_provision.test.ts:18-35` (install/retry strings regex). No test for 409 reload, pending disable, poll stop, or error-message mapping.
- Command: `node --test tests/mcp_connections_state.test.ts`

### 11. WebSocket reconnect/auth-settle state machine (executable, fake socket + timers)
- Target file (new): `apps/desktop-ui/tests/websocket_reconnect_state.test.ts`
- Test function: `rejected token never opens, backoff doubles and caps at 15s, and unmount tears down timers`
- Scenario / input: mock global `WebSocket` and `setTimeout`/`setInterval` (node:test `t.mock.timers`), and load `useWebSocket.ts` via a temp slice with the React hooks stubbed or with a minimal hook harness:
  - token sent as first frame on `onopen`; socket closes before `AUTH_SETTLE_MS` (400 ms) → `connectionState` never becomes `"open"`, reconnect delays 500 → 1000 → 2000 … capped at 15000 (`:9-17`, `:108-116`);
  - `token = null` → `onopen` returns without scheduling settle (`:149-163`);
  - server `onmessage` with a valid §10.1 frame marks open and resets attempt (`:118-128`, `:170-177`);
  - malformed/unknown frame ignored (`parseWsEvent` already tested at `use_web_socket.test.ts:32-63`);
  - a throwing listener does not stop dispatch to the next listener (`:98-106`);
  - unsubscribe removes listener; unmount clears timers, nulls `onclose`, closes inside try/catch (`:197-218`).
- Expected: exact state/backoff sequence; no leaked timers/listeners.
- Source justifying: `src/hooks/useWebSocket.ts:9-17`, `:94-219`; F-025 AC-17/18/20, §10.1; `review_shell_fixes.test.ts:94`.
- Nearest existing test: `use_web_socket.test.ts:64-88` only regex-checks that backoff multiplies and delays increase; `review_shell_fixes.test.ts:94` regex-checks "never marks open without sent token or frame". No executable reconnect/settle test.
- Command: `node --test tests/websocket_reconnect_state.test.ts`

### 12. Workbench status mapping contract across App and both TestTree panes
- Target file (new): `apps/desktop-ui/tests/workbench_status_mapping.test.ts`
- Test function: `last-run status vocabulary is identical in App and both tree panes`
- Scenario / input: source-contract over `App.tsx:71-93`, `src/components/workbench/TestTree.tsx:30-49`, `src/components/explorer/TestTree.tsx:20-24`: extract the declared status keys/tone maps and compare the sets. Currently `App.tsx:71-79` declares `RUNNING` and `CANCELLED` tones while `App.tsx:89` `RUN_STATUSES` and both TestTree arrays list only `PENDING/PASSED/FAILED/HEALED/SKIPPED`; `RunStatus` type (types/sop) has 5 members. Scenario values `"RUNNING"`, `"CANCELLED"`, `"BOGUS"`, `null`: expected one documented policy (either map all seven everywhere or remove the dead tones) and unknown/null yields no badge tone.
- Expected: sets identical across the three call sites; no unreachable tone keys.
- Source justifying: `App.tsx:71-93`, `:140`; `components/workbench/TestTree.tsx:30-49`; `components/explorer/TestTree.tsx:20-24`.
- Nearest existing test: `workbench_data_paths.test.ts` and `workbench_states.test.ts` test routes/states/StateView, not status mapping.
- Command: `node --test tests/workbench_status_mapping.test.ts`

### Bonus (lower value, optional)
- `apps/desktop-ui/tests/project_switcher_state.test.ts`: `ProjectSwitcher.tsx` storage key `aiqa.project` (`:6`), create-project validation and dialog reload (`:130-170`, `:230-283`) only have source regex (`f070_f071_contract.test.ts:62`, `workbench_data_paths.test.ts:32`); assert `openDialog` resets the error/name and that create refusal keeps the dialog open with the server message. Command: `node --test tests/project_switcher_state.test.ts`.
- `apps/desktop-ui/tests/skills_consent_state.test.ts`: `SkillsSection.tsx` consent gating (`reviewed = consent.status === "ready" && reviewedSource === source`, `:99`) — assert editing source after a successful review revokes the enabled Import and that a successful/refused install clears or re-keys the consent; nearest `skills_settings.test.ts:174` only checks the consent render contract. Command: `node --test tests/skills_consent_state.test.ts`.

---

## Suspected product bugs

### Bug UI-1 — High — typed raw secret echoed in clear into the badge (`SchemaField.tsx:64-86`, `:211`, `:237-241`)
`parseSecretDraft` returns `display: trimmed` for a raw literal with no `://` (`:71`), an unknown scheme (`:78`) and a missing key name (`:83`).
`SecretField` sets `shown = text ? parseSecretDraft(text).display : mask` (`:211`) and renders `<Badge>{shown}</Badge>` (`:237-241`).
Repro: open Configuration Center on any `secret: true` settings key, paste a raw key (no `://`, or `bearer://secret-value`) into the input without saving. Expected per ADR-015/AC-13 ("a secret literal never reaches…", `ac13_secret_negative.test.ts:14`): only the input echo (user's own typing) exists; the display badge/mask must stay `***` or empty and the error must not repeat the value. Actual: the full pasted literal is rendered as a badge beside the field, and if the value was pasted from clipboard it stays on screen. Fix: return `display: ""` or `MASK_SUFFIX` on every error branch and add test idea #1.

### Bug UI-2 — Medium — SecretField keeps typed text after Undo / save / conflict reload (`SchemaField.tsx:209-227` vs `ConfigurationCenter.tsx:248-265`, `:397-403`)
`SecretField` owns local `text` state and has no effect that clears it when the parent deletes the draft (Undo `:397-403`, post-save delete `:248-265`, conflict reload `:74-79`). `shown` derives from `text`, not from the parent draft.
Repro: enter `keyring://providers.openai` in a secret field (draft registered, badge `keyring://***`), click “Hoàn tác”. Parent clears drafts/errors/validity; the input still contains the text and the badge still shows `keyring://***`, while Save is disabled (not dirty) and the stored value is unchanged. Worse, paste a raw literal (Bug UI-1), then Undo: the literal stays in the input with the error cleared. Fix: reset `text` when the draft is cleared/saved (mirror `JsonField`'s resync effect at `:273-281`).

### Bug UI-3 — Medium-low — conflict reload drops per-field errors while keeping the form invalid (`ConfigurationCenter.tsx:76-80`, `:110-112`, `:327`, `:412-416`)
`load({keepDrafts:true})` keeps `drafts` and `validity` (so `invalid` stays true, Save disabled) but unconditionally calls `setErrors({})`. After a 409 conflict on the second of two dirty keys, pressing “Tải lại” refreshes revisions and removes every field error message while the only feedback left is the generic “Còn trường chưa hợp lệ.” Repro: edit two keys, one failing validation dry-run or 422, trigger 409 on save, click “Tải lại”. Expected: per-field reason remains visible (or validity is reset/recomputed with drafts). Fix: keep `errors` on keepDrafts reload or re-validate dirty keys.

### Bug UI-4 — Low — reasoning override never clears / never refreshes on `settings.changed` (`SettingsDialog.tsx:82-92`, `:125`, `:1078`)
`useReasoningOverride` runs once (`[]` deps) and only calls `setOverride(row)` when `row` is truthy; a later `null` (override removed) or a `settings.changed` WS event (emitted per ADR-015 §5, consumed by `useWebSocket.ts:58-60`) cannot update the line. Repro: with Settings open, delete the winning override row from another surface (or receive `settings.changed`), the line still shows `high · project`. Even if the dialog remounts on reopen, the open dialog is stale. Fix: clear on null, subscribe to `settings.changed`, and refetch on scope change. Severity low because closing/reopening refreshes.

### Bug UI-5 — Low — new hosted provider has a disabled Save with no visible missing-key error (`SettingsDialog.tsx:989-1001` vs `:1033-1038`)
The API-key `Field` receives `error={draft.apiKey.trim().length > 0 ? validation.errors.apiKey : ""}`. For a new hosted preset with an empty key, `validateProvider` reports `errors.apiKey` (providers.ts; covered in `providers.test.ts:237` for the edit case) and Save is disabled, but the error slot is blank; only the generic hint and a disabled button remain. Repro: open Settings › Nhà cung cấp, choose OpenAI, leave “Khoá API” empty. Expected: the error text explains the missing key (or a visible reason near the disabled button). Fix: show `validation.errors.apiKey` whenever `!editingId || draft.apiKey.trim().length > 0`.

### Bug UI-6 — Low — dead/contradictory run-status vocabulary across panes (`App.tsx:71-79`, `:89-93`; `components/workbench/TestTree.tsx:30-49`; `components/explorer/TestTree.tsx:20-24`)
`App.tsx` `RUN_STATUS_TONE` declares `RUNNING` and `CANCELLED` tones, but `RUN_STATUSES`/`asRunStatus` and both TestTree panes drop both states (and `RunStatus` type has only the 5). If the orchestrator emits `last_run_status: "RUNNING" | "CANCELLED"`, the tree row shows no status badge (workbench/TestTree falls back to null tone) instead of the intended tone. Repro: test case row with `last_run_status="CANCELLED"` from `/projects/{id}/test-cases`; no status badge rendered while `runBadgeTone("CANCELLED")` exists. Expected: either add states to the shared union/maps or remove unreachable tone entries. Low (cosmetic/contract drift), covered by test idea #12.

### Bug UI-7 — Low — provision read failure silently shows “Chưa cài” (`McpConnections.tsx:342-345`, `:384-390`)
The provision GET `.catch(() => {})` is intentionally empty (comment: older service has no `/mcp/provision`), so on a 5xx/timeout the badge falls back to `PROVISION_BADGE.idle` (“Chưa cài”) and the panel looks like provisioning never ran until the user clicks the button. Repro: stub `api.provision()` to reject; badge = “Chưa cài”, no error message. Expected: neutral/unknown state or a non-blocking note rather than a misleading “not installed”. Documented as deliberate, so report as low/observation.

### Bug UI-8 — Low — injected empty token blocks Vite env-token fallback (`runtime.ts:35-45`)
`(injected && typeof injected.token === "string" ? injected.token : null) ?? (envToken && envToken.length > 0 ? envToken : null)`: when `window.__AI_QA_RUNTIME__.token === ""`, nullish coalescing keeps `""`, so `token` is `""` and every `getJson` request omits `Authorization` (`http.ts:36-38`) despite `VITE_QA_ORCH_TOKEN` being set. Repro: unit-test `runtimeConfig()` with `window.__AI_QA_RUNTIME__ = { port: 8765, token: "" }` and env token `"t"` → token `""` instead of `"t"`. Fix: treat empty injected token as absent.

---

## Not verified by this seat
- No test, typecheck, lint or build was run here (read-only analysis; baseline numbers come from the brief and `full-system-review-20261217-baseline-ui.md`).
- All new test files above are proposals; none were created.
- Pure-function import feasibility under Node 24 type stripping was inferred from existing test patterns; `.tsx`-hosted logic (ConfigurationCenter, McpConnections, SettingsDialog, useWebSocket reconnect) needs the repo's slice-extraction or pure-helper refactor before an executable test (source-contract tests are always runnable).
- Line numbers refer to the working tree at `c03a445a9`; CRLF churn does not change them.
