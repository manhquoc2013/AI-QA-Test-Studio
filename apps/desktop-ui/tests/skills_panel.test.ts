// F-069 skills catalog in Settings — source-contract oracle.
//
// The tab used to render only `skills.*` schema fields, so a person saw three
// JSON boxes and no skill. These assertions pin the replacement: a real list,
// the three states of its read, and the absence of the raw editor on that tab.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");

test("the Ky nang tab renders the skills list, not the schema editor", () => {
  const dialog = read("components/settings/SettingsDialog.tsx");
  assert.match(dialog, /import \{ SkillsPanel \}/, "the panel is imported");
  assert.match(dialog, /tab === "skills" && <SkillsPanel \/>/, "the tab mounts it");
  assert.doesNotMatch(
    dialog,
    /tab === "skills" && <ConfigurationCenter/,
    "the raw schema renderer is gone from this tab",
  );
});

test("the panel reads the catalog and finishes every state it can reach", () => {
  const panel = read("components/settings/SkillsPanel.tsx");
  assert.match(panel, /fetchCatalogDefaults\(\)/, "the catalog is the source");
  assert.match(panel, /kind: "loading"/, "a loading state exists");
  assert.match(panel, /kind: "error"/, "an error state exists");
  assert.match(panel, /load\.skills\.length === 0/, "an empty state exists");
  assert.match(panel, /Thử lại/, "the error state offers a retry");
  // Declaring is not installing: the panel must say so rather than imply the
  // skills are already usable.
  assert.match(panel, /chưa kỹ năng nào được cài/i, "the note is honest about install state");
});

test("the catalog call carries the bearer through the shared client", () => {
  const api = read("api/catalog.ts");
  assert.match(api, /requestJson<CatalogDefaults>\("\/catalog\/defaults"/);
  assert.match(api, /skills: body\.skills \?\? \[\]/);
});
