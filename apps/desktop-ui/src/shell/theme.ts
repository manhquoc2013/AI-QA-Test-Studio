/**
 * Theme preference (F-070): `system | light | dark`.
 *
 * The token layer already carries three blocks — light defaults, the
 * `prefers-color-scheme: dark` media block, and an explicit
 * `[data-theme="dark"]` block — so the choice only has to set (or clear)
 * `data-theme` on <html>; no colour is written from JS.
 *
 * The preference lives in the browser's local store on purpose. The typed
 * settings store (M-015) has no `ui.theme` key yet, and adding one belongs to
 * F-072 when the Configuration Center binds the UI to `/settings/schema`.
 * `themeStore.ts` holds that seam; this module keeps the choice <-> attribute
 * mapping and the storage-shaped read/write the popup calls.
 */
export type ThemeChoice = "system" | "light" | "dark";

export const THEME_STORAGE_KEY = "aiqa.theme";

export const THEME_CHOICES: ReadonlyArray<{ id: ThemeChoice; label: string }> = [
  { id: "system", label: "Theo hệ thống" },
  { id: "light", label: "Sáng" },
  { id: "dark", label: "Tối" },
];

export function isThemeChoice(value: unknown): value is ThemeChoice {
  return value === "system" || value === "light" || value === "dark";
}

/** `null` means "leave it to the OS" — the attribute is removed. */
export function themeDataAttribute(choice: ThemeChoice): "light" | "dark" | null {
  return choice === "system" ? null : choice;
}

type Readable = { getItem(key: string): string | null } | null | undefined;
type Writable = { setItem(key: string, value: string): void } | null | undefined;

export function readTheme(storage: Readable): ThemeChoice {
  if (!storage) return "system";
  try {
    const raw = storage.getItem(THEME_STORAGE_KEY);
    return isThemeChoice(raw) ? raw : "system";
  } catch {
    // A blocked storage (private mode, sandbox) must not stop the app booting.
    return "system";
  }
}

export function writeTheme(storage: Writable, choice: ThemeChoice): void {
  if (!storage) return;
  try {
    storage.setItem(THEME_STORAGE_KEY, choice);
  } catch {
    // Preference is lost for this launch; the UI stays usable.
  }
}

export function applyTheme(
  choice: ThemeChoice,
  root: HTMLElement = document.documentElement,
): void {
  const attribute = themeDataAttribute(choice);
  if (attribute) {
    root.dataset.theme = attribute;
  } else {
    delete root.dataset.theme;
  }
}
