import type { SettingsSchemaItem } from "../../api/settings";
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
