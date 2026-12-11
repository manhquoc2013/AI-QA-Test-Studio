import {
  SettingsConflictError,
  fetchSchema,
  fetchSettings,
  putSetting,
  type SettingsSchemaItem,
} from "../../api/settings";
import { isThemeChoice, type ThemeChoice } from "../../shell/theme";

/**
 * F-072 D-2 — the theme preference seam.
 *
 * Today the choice lives in `localStorage` (`shell/theme.ts` owns the read/write
 * seams). When the registry declares `ui.theme`, the same choice is read from
 * the settings store instead; this module is the one place that names the key,
 * so the switch is a one-line change here rather than a rewrite of the popup.
 *
 * The switch is deliberately NOT flipped in this wave: `app_shell.test.ts` and
 * `f070_f071_contract.test.ts` pin the localStorage-backed seam.
 */
export const THEME_SETTING_KEY = "ui.theme";

export interface ThemePreference {
  choice: ThemeChoice;
  /** `settings` once the registry declares the key; `local` until then. */
  source: "settings" | "local";
}

function declaredTheme(items: ReadonlyArray<SettingsSchemaItem>): SettingsSchemaItem | undefined {
  return items.find((item) => item.key === THEME_SETTING_KEY);
}

/** The store-backed choice, or `null` while the key is not declared. */
export function themePreferenceFromSchema(
  items: ReadonlyArray<SettingsSchemaItem>,
): ThemePreference | null {
  const item = declaredTheme(items);
  if (!item) return null;
  return { choice: isThemeChoice(item.defaultValue) ? item.defaultValue : "system", source: "settings" };
}

/** Resolve the effective choice for a schema that may or may not declare it. */
export function resolveThemePreference(
  items: ReadonlyArray<SettingsSchemaItem>,
  localChoice: ThemeChoice,
): ThemePreference {
  return themePreferenceFromSchema(items) ?? { choice: localChoice, source: "local" };
}

/** What a theme write actually did — the popup shows the local mirror only. */
export type ThemeWriteOutcome = "settings" | "local";

/**
 * AC-16 — write the choice through the settings store when `ui.theme` exists.
 *
 * The key is not registered yet (OD-1), so the common path here is
 * `"local"`: the caller keeps `writeTheme(localStorage, …)` as the mirror and
 * nothing else changes. The moment M-015 registers `ui.theme`, this function
 * performs the real `PUT /settings/ui.theme` with `if_revision`, so the flip
 * needs no source edit.
 */
export async function persistThemeChoice(choice: ThemeChoice): Promise<ThemeWriteOutcome> {
  try {
    const schema = await fetchSchema();
    if (!themePreferenceFromSchema(schema)) return "local";
    const rows = await fetchSettings();
    const current = rows.find((row) => row.key === THEME_SETTING_KEY);
    try {
      await putSetting({
        key: THEME_SETTING_KEY,
        value: choice,
        scope: "global",
        scopeId: "",
        ifRevision: current?.revision ?? 0,
      });
    } catch (error) {
      if (!(error instanceof SettingsConflictError)) throw error;
      // The row moved between read and write: retry once on the winner's revision.
      await putSetting({
        key: THEME_SETTING_KEY,
        value: choice,
        scope: "global",
        scopeId: "",
        ifRevision: error.currentRevision ?? 0,
      });
    }
    return "settings";
  } catch {
    // No orchestrator, no token, or the key is not registered: the local
    // mirror stays the source of truth for this launch.
    return "local";
  }
}

/** The store-declared choice, or `null` while `ui.theme` is not registered. */
export async function adoptStoredTheme(): Promise<ThemeChoice | null> {
  try {
    const schema = await fetchSchema();
    if (!themePreferenceFromSchema(schema)) return null;
    const rows = await fetchSettings();
    const row = rows.find((entry) => entry.key === THEME_SETTING_KEY);
    return isThemeChoice(row?.value) ? row.value : null;
  } catch {
    return null;
  }
}
