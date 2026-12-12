// M-020 UAT remediation (M020-D1 / M020-D2), source-contract level: the dialog
// is a .tsx component and this suite runs without a DOM, so the assertions pin
// the mechanics the campaign measured rather than rendering React.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");

test("AC-17 the settings modal cycles over reachable controls only", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  // The campaign saw Tab 5 focus nothing: the old cycle walked hidden panels and
  // disabled buttons. Both are out of the list now.
  assert.match(dialog, /offsetParent !== null/, "hidden controls are not Tab stops");
  assert.match(dialog, /:not\(\[disabled\]\)/, "disabled controls are not Tab stops");
  // The old wrap only fired on the exact first/last element, so any focus that
  // started outside the dialog walked straight into the page behind it.
  assert.match(dialog, /!node\.contains\(active\)/, "focus outside the modal restarts the cycle");
  assert.match(dialog, /addEventListener\("focusin"/, "a stray focus is pulled back into the modal");
  assert.match(dialog, /previous\?\.focus\(\)/, "closing returns focus to the opener");
});

test("AC-23 an opener exists at every width, the rail included", () => {
  const app = read("App.tsx");
  assert.match(app, /aria-haspopup="dialog"/, "the settings trigger advertises the popup");
  const css = read("styles/tokens.css");
  const narrow = css.slice(css.indexOf("@media (max-width: 760px)"));
  assert.doesNotMatch(
    narrow,
    /\.app-rail\s*\{[\s\S]{0,80}?display:\s*none/,
    "the rail keeps its settings opener at phone width",
  );
});
