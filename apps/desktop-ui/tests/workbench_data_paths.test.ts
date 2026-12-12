// M-020 workbench data paths — F-070/F-071 UI wiring oracle.
//
// The .tsx sources have no JSX transform in this checkout (see
// `app_shell.test.ts:3-11`), so this is the shipped source-contract pattern:
// every assertion pins text the browser would otherwise have to prove. The
// live proof (a project created, its cases, runs, evidence and MCP rows on the
// running app) is quoted in the wave report, not here.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const readRel = (rel: string): string => readFileSync(new URL(rel, import.meta.url), "utf8");

const RUNS_API = readRel("../src/api/runs.ts");
const APP = readRel("../src/App.tsx");
const SWITCHER = readRel("../src/shell/ProjectSwitcher.tsx");
const EXPLORER = readRel("../src/components/workbench/TestTree.tsx");

test("the workbench client speaks the five frozen routes and one POST", () => {
  assert.match(RUNS_API, /\/projects\/\$\{encodeURIComponent\(projectId\)\}\/test-cases/);
  assert.match(RUNS_API, /\/projects\/\$\{encodeURIComponent\(projectId\)\}\/runs/);
  assert.match(RUNS_API, /\/runs\/\$\{encodeURIComponent\(runId\)\}/);
  assert.match(RUNS_API, /\/runs\/\$\{encodeURIComponent\(runId\)\}\/evidence/);
  assert.match(RUNS_API, /\/mcp\/connections\?scope=global&scope_id=/);
  assert.match(RUNS_API, /method:\s*"POST"/, "createProject posts");
  assert.match(RUNS_API, /from "\.\/http"/, "reads reuse the shared getJson");
  assert.match(RUNS_API, /unreachableMessage/, "a dead service keeps the friendly sentence");
  assert.match(RUNS_API, /statusMessage/, "a non-2xx keeps the friendly sentence");
  assert.doesNotMatch(RUNS_API, /#[0-9a-fA-F]{3,6}\b/, "no raw colour literal");
});

test("create a project from the switcher, then select it", () => {
  assert.match(SWITCHER, /getJson<\{ items: ProjectRow\[\] \}>\("\/projects"\)/, "list route unchanged");
  assert.match(SWITCHER, /createProject/, "the form calls the POST helper");
  assert.match(SWITCHER, /<form\b[\s\S]{0,400}onSubmit=\{submitCreate\}/, "submit is a real form");
  assert.match(SWITCHER, /label="Tên dự án"/, "the name input is labelled");
  assert.match(SWITCHER, /storeProject\(id\)/, "selection persists under aiqa.project");
  assert.match(SWITCHER, /announceProject\(id\)/, "the shell hears about the new selection");
  assert.match(SWITCHER, /PROJECT_CHANGED_EVENT/, "the event name is exported");
  assert.doesNotMatch(SWITCHER, /Failed to fetch/, "no browser string reaches the dialog");
});

test("App loads the selected project's cases and hands them to the explorer", () => {
  assert.match(APP, /listProjectTestCases\(projectId\)/, "cases load when a project is selected");
  assert.match(APP, /import \{ TestTree as ProjectTestTree \} from "\.\/components\/workbench\/TestTree"/);
  assert.match(APP, /<ProjectTestTree\b[\s\S]{0,300}rows=\{cases\}/);
  assert.match(APP, /loading=\{casesLoading\}/);
  assert.match(APP, /error=\{casesError\}/);
  // The live sop.updated path keeps the artifact tree it shipped with.
  assert.match(APP, /<TestTree artifact=\{artifact\}/);
});

test("the explorer pane has loading, empty and error answers", () => {
  assert.match(EXPLORER, /state="loading"/);
  assert.match(EXPLORER, /state="error"/);
  assert.match(EXPLORER, /state="empty"/);
  assert.match(EXPLORER, /rows:\s*TestCaseRow\[\] \| null/, "a null row set is distinguishable from empty");
  assert.match(EXPLORER, /onRetry/, "the error state retries");
});

test("the three rail sections replaced the P6 placeholder with real data", () => {
  assert.doesNotMatch(APP, /Khu vực này sẽ được mở ở giai đoạn P6/, "the placeholder is gone");
  assert.match(APP, /listProjectRuns\(projectId\)/, "Lượt chạy reads the runs route");
  assert.match(APP, /listRunEvidence\(runId\)/, "Hiện vật reads the evidence route");
  assert.match(APP, /listMcpConnections\(\)/, "Tiện ích reads the MCP route");
  for (const panel of ["RunsPanel", "ArtifactsPanel", "ExtensionsPanel"]) {
    assert.match(APP, new RegExp(`<${panel}\\b`), `${panel} is mounted`);
  }
  const tables = APP.match(/<Table>/g) ?? [];
  assert.ok(tables.length >= 3, "each list is the Table primitive");
  assert.match(APP, /run_id === selectedRunId/, "a run row picks the run");
});

test("every new state view can be acted on or explains itself", () => {
  const tags = APP.match(/<StateView\b[\s\S]*?\/>/g) ?? [];
  assert.ok(tags.length >= 9, `expected the new panel states, found ${tags.length}`);
  for (const tag of tags) {
    if (/state="error"/.test(tag)) {
      assert.match(tag, /\baction=/, "an error offers a recovery control");
    }
    if (/state="empty"/.test(tag)) {
      assert.match(tag, /\baction=|\bdescription=/, "an empty state explains itself");
    }
  }
  assert.doesNotMatch(APP, /className="[^"]*?(?:empty|state)__[a-z-]+"/, "no hand-written state block");
});
