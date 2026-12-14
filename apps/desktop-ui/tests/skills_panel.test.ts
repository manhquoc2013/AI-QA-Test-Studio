// F-069 skills catalog in Settings — source-contract oracle.
//
// The tab used to render only `skills.*` schema fields, so a person saw three
// JSON boxes and no skill. These assertions pin the replacement: the install
// list and the schema-driven section mounted together in the tab, and the three
// states of the list's read.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");

test("the Ky nang tab renders the skills list and its schema section", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(dialog, /import \{ SkillsPanel \}/, "the panel is imported");
  // F-072 AC-11/AC-12: the tab owns BOTH mounts — the M-019 install surface and
  // the schema-driven `skills.` section (design/00-design-plan.md:49). Pinning the
  // single `<…/>` right after `&&` is what enshrined the drifted mount and let
  // the `skills.limits/pins/selection` section fall out of the tree
  // (reviewer/08-review-report.md:22), so both are asserted inside the tab block.
  const start = dialog.indexOf('{tab === "skills" &&');
  assert.notEqual(start, -1, "the skills tab is mounted");
  const end = dialog.indexOf('{tab === "advanced"', start);
  assert.notEqual(end, -1, "the skills tab block closes before the next tab");
  const tabBody = dialog.slice(start, end);
  assert.match(tabBody, /<SkillsPanel \/>/, "the skills list is mounted in the tab");
  assert.match(
    tabBody,
    /<ConfigurationCenter section="skills" \/>/,
    "the schema-driven skills section is mounted in the same tab",
  );
});

test("the panel reads the catalog and finishes every state it can reach", () => {
  const panel = read("components/settings/SkillsPanel.tsx");
  assert.match(panel, /fetchCatalogDefaults\(\)/, "the catalog is the source");
  assert.match(panel, /kind: "loading"/, "a loading state exists");
  assert.match(panel, /kind: "error"/, "an error state exists");
  assert.match(panel, /load\.skills\.length === 0/, "an empty state exists");
  assert.match(panel, /Thử lại/, "the error state offers a retry");
  // Built in and loaded: the panel must show both, not an install line standing
  // in for a skill the agent cannot reach.
  assert.match(panel, /skill\.builtin/, "the panel reads the built-in flag");
  assert.match(panel, /skill\.active/, "the panel reads the loaded flag");
  assert.match(panel, /Đóng gói/, "a built-in badge is rendered");
  assert.match(panel, /Đang bật/, "a loaded badge is rendered");
  assert.match(panel, /Chưa nạp/, "a shipped-but-rejected skill is visible");
  assert.match(panel, /đóng gói sẵn trong bản cài/i, "the note states what ships");
});

test("the catalog call carries the bearer through the shared client", () => {
  const api = read("api/catalog.ts");
  assert.match(api, /requestJson<CatalogDefaults>\("\/catalog\/defaults"/);
  assert.match(api, /skills: body\.skills \?\? \[\]/);
});
