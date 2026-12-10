// F-070/F-071 contract after the P6.0 gap closure.
//
// Static assertions cover what a type-checker cannot: the desktop window's
// minimum size, the palette shortcut, the project switcher's real data source,
// and that the shell/settings now consume the F-070 primitives instead of
// re-implementing them. The theme module is exercised directly because it is
// plain TypeScript with no JSX.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import {
  applyTheme,
  readTheme,
  THEME_STORAGE_KEY,
  themeDataAttribute,
  writeTheme,
} from "../src/shell/theme.ts";

const HERE = dirname(fileURLToPath(import.meta.url));
const readRel = (path: string): string => readFileSync(resolve(HERE, path), "utf8");

test("desktop window is 1440x900 with a 1100x720 floor", () => {
  const config = JSON.parse(readRel("../src-tauri/tauri.conf.json")) as {
    app: {
      windows: Array<{
        width: number;
        height: number;
        minWidth: number;
        minHeight: number;
        title: string;
      }>;
    };
  };
  const [window] = config.app.windows;
  assert.ok(window, "app.windows must declare the main window");
  assert.equal(window.minWidth, 1100);
  assert.equal(window.minHeight, 720);
  assert.equal(window.width, 1440);
  assert.equal(window.height, 900);
  assert.match(window.title, /AI QA Test Studio/);
});

test("Ctrl/Cmd+K toggles the command palette", () => {
  const app = readRel("../src/App.tsx");
  assert.match(app, /event\.ctrlKey \|\| event\.metaKey/, "checks both ctrl and meta");
  assert.match(app, /event\.key\.toLowerCase\(\) !== "k"/, "binds the K key");
  assert.match(app, /window\.addEventListener\("keydown"/);
  assert.match(app, /<CommandPalette\b/, "the palette is mounted");
  const palette = readRel("../src/shell/CommandPalette.tsx");
  assert.match(palette, /role="listbox"/, "results are a listbox");
  assert.match(palette, /role="option"/, "each result is an option");
  assert.match(palette, /aria-activedescendant/, "the input announces the active row");
  for (const key of ["ArrowDown", "ArrowUp", "Enter"]) {
    assert.match(palette, new RegExp(`"${key}"`), `${key} is handled`);
  }
  assert.match(palette, /<Dialog\b/, "the palette reuses the Dialog primitive");
});

test("project switcher shows the orchestrator's real project list", () => {
  const app = readRel("../src/App.tsx");
  assert.match(app, /<ProjectSwitcher \/>/);
  assert.doesNotMatch(
    app,
    /app-topbar__project">Chưa chọn dự án<\/span>/,
    "the static chip is gone",
  );
  const switcher = readRel("../src/shell/ProjectSwitcher.tsx");
  assert.match(switcher, /getJson<\{ items: ProjectRow\[\] \}>\("\/projects"\)/);
  assert.match(switcher, /app-topbar__project--control/, "the chip is a control");
  assert.match(switcher, /<Table\b/, "rows use the Table primitive");
  assert.match(switcher, /<Dialog\b/);
  assert.match(switcher, /<Button\b/);
  assert.match(switcher, /aria-haspopup="dialog"/);
  assert.match(readRel("../src/api/http.ts"), /Authorization/, "the token travels as a bearer");
});

test("theme choice sets or clears data-theme and survives a reload", () => {
  assert.equal(themeDataAttribute("system"), null, "system leaves the OS in charge");
  assert.equal(themeDataAttribute("light"), "light");
  assert.equal(themeDataAttribute("dark"), "dark");

  const memory = new Map<string, string>();
  const storage = {
    getItem: (key: string) => memory.get(key) ?? null,
    setItem: (key: string, value: string) => void memory.set(key, value),
  };
  assert.equal(readTheme(storage), "system", "unset storage means system");
  writeTheme(storage, "dark");
  assert.equal(memory.get(THEME_STORAGE_KEY), "dark");
  assert.equal(readTheme(storage), "dark");
  assert.equal(readTheme(null), "system", "blocked storage falls back to system");
  storage.setItem(THEME_STORAGE_KEY, "sepia");
  assert.equal(readTheme(storage), "system", "an unknown value is ignored");

  const root = { dataset: { theme: "light" } } as unknown as HTMLElement;
  applyTheme("dark", root);
  assert.equal(root.dataset.theme, "dark");
  applyTheme("system", root);
  assert.equal(root.dataset.theme, undefined, "system removes the attribute");
});

test("theme control lives in Settings and is applied at boot", () => {
  const dialog = readRel("../src/components/settings/SettingsDialog.tsx");
  assert.match(dialog, /readTheme\(window\.localStorage\)/);
  assert.match(dialog, /applyTheme\(choice\)/);
  assert.match(dialog, /writeTheme\(window\.localStorage, choice\)/);
  assert.match(dialog, /THEME_CHOICES\.map/);
  assert.match(dialog, /id="settings-theme"/);
  assert.match(readRel("../src/main.tsx"), /applyTheme\(readTheme\(window\.localStorage\)\)/);
});

test("settings dialog consumes the primitives instead of re-implementing them", () => {
  const dialog = readRel("../src/components/settings/SettingsDialog.tsx");
  assert.match(dialog, /import \{ Badge, Button, Field, Select, TextInput \} from "\.\.\/\.\.\/ui"/);
  assert.doesNotMatch(dialog, /function Field\(/, "the local Field copy is gone");
  assert.doesNotMatch(dialog, /className="settings-input/, "form controls are primitives");
  assert.match(dialog, /<TextInput\b/);
  assert.match(dialog, /<Select\b/);
  assert.match(dialog, /<Button\b/);
  assert.match(dialog, /<Badge>/);
});

test("Dialog primitive owns the focus trap so every modal inherits it", () => {
  const modal = readRel("../src/ui/Dialog.tsx");
  assert.match(modal, /event\.key === "Tab"/);
  assert.match(modal, /shiftKey/);
  assert.match(modal, /event\.key !== "Escape"/);
});

test("shell geometry and responsive breakpoints stay in the token file", () => {
  const css = readRel("../src/styles/tokens.css");
  assert.match(css, /grid-template-columns:\s*56px 280px minmax\(0, 1fr\) 340px/);
  assert.match(css, /grid-template-rows:\s*48px minmax\(0, 1fr\)/);
  assert.match(css, /@media \(max-width: 1200px\)/);
  assert.match(css, /grid-template-columns:\s*56px 240px minmax\(0, 1fr\) 300px/);
  assert.match(css, /@media \(max-width: 1024px\)/);
  assert.match(css, /grid-template-columns:\s*56px 220px minmax\(0, 1fr\)/);
  assert.match(css, /@media \(max-width: 760px\)/);
  assert.match(css, /\.app-pane__tabs\s*\{/);
  assert.match(css, /\.palette__item\[data-active="true"\]/);
  // The removed local Field/input/badge rules must not come back.
  assert.doesNotMatch(css, /\.settings-input\s*\{/);
  assert.doesNotMatch(css, /\.settings-field\s*\{/);
  assert.doesNotMatch(css, /\.settings-badge\s*\{/);
});
