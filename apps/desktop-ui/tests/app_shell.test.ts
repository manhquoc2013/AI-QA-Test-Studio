// Acceptance tests for F-023 (3-pane desktop shell) — M-007 QA wave 2.
//
// The shell components are .tsx, which Node 26 type-stripping cannot execute
// (no JSX transform), and the briefs make `tsc --noEmit` the done-signal with
// no dev server / runtime browser in this environment. These tests therefore
// verify the criteria at the executable level the environment supports: real
// file assertions over the shipped sources (structure, imports, scroll
// regions, empty-state wiring), with the exit-0 halves (tsc / cargo) recorded
// as gate receipts in qa/07-qa-report-w2.md.
//
// Run: node --test apps/desktop-ui/tests/ (Node >= 23.6 type stripping).

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";

const readRel = (rel: string): string =>
  readFileSync(new URL(rel, import.meta.url), "utf8");
const existsRel = (rel: string): boolean =>
  existsSync(new URL(rel, import.meta.url));

// AC-1: exactly three columns in a container locked to 100vh (§8).
test("three_columns_locked_to_100vh", () => {
  const app = readRel("../src/App.tsx");
  assert.match(app, /height:\s*"100vh"/, "container locked to 100vh");
  assert.match(app, /display:\s*"grid"/, "3-column grid");
  assert.match(app, /gridTemplateColumns:\s*"280px 1fr 340px"/);
  assert.match(app, /overflow:\s*"hidden"/, "no page-level scroll");
  const asides = app.match(/<aside\b/g) ?? [];
  const mains = app.match(/<main\b/g) ?? [];
  assert.equal(asides.length, 2, "exactly two aside columns");
  assert.equal(mains.length, 1, "exactly one main column");

  const main = readRel("../src/main.tsx");
  assert.match(main, /createRoot\(rootEl\)\.render/, "main.tsx mounts App");
  assert.match(main, /<App\s*\/>/, "main.tsx renders App");
  const html = readRel("../index.html");
  assert.match(html, /id="root"/, "index.html declares the #root mount point");
});

// AC-2: left column hosts TestTree at src/components/explorer/TestTree.tsx.
test("left_column_hosts_test_tree", () => {
  const app = readRel("../src/App.tsx");
  assert.match(
    app,
    /import\s*\{\s*TestTree\s*\}\s*from\s*"\.\/components\/explorer\/TestTree"/,
  );
  assert.ok(
    existsRel("../src/components/explorer/TestTree.tsx"),
    "TestTree.tsx must exist at the §9 folder path",
  );
  const leftAside = app.slice(app.indexOf("<aside"), app.indexOf("</aside>") + "</aside>".length);
  assert.match(leftAside, /<TestTree\s+artifact=/, "left aside hosts TestTree");
});

// AC-3: middle column is a tabbed Workspace with exactly the three tabs.
test("middle_workspace_tabs_iso_case_script_diff_evidence", () => {
  const app = readRel("../src/App.tsx");
  for (const comp of ["IsoCaseForm", "ScriptDiffViewer", "EvidenceTab"]) {
    assert.match(
      app,
      new RegExp(
        `import\\s*\\{\\s*${comp}\\s*\\}\\s*from\\s*"\\.\\/components\\/workspace\\/${comp}"`,
      ),
      `App.tsx must import ${comp} from ./components/workspace/${comp}`,
    );
  }
  assert.match(app, /case:\s*"Test Case \(ISO 29119\)"/);
  assert.match(app, /diff:\s*"Automation & Diff"/);
  assert.match(app, /evidence:\s*"Evidence"/);
  assert.match(app, /role="tablist"/);
  assert.match(app, /role="tab"/);
  for (const tab of ["case", "diff", "evidence"]) {
    assert.match(app, new RegExp(`activeTab === "${tab}"`), `tab ${tab} switches a panel`);
  }
});

// AC-4: right column hosts AgentStreamPanel + QuickChatBox.
test("right_column_hosts_agent_stream_quick_chat", () => {
  const app = readRel("../src/App.tsx");
  assert.match(app, /from\s*"\.\/components\/agents\/AgentStreamPanel"/);
  assert.match(app, /from\s*"\.\/components\/agents\/QuickChatBox"/);
  assert.match(app, /<AgentStreamPanel\s+entries=\{\s*stream\s*\}\s*\/>/);
  assert.match(app, /<QuickChatBox\b/);
});

// AC-5: shell files exist; package.json script typecheck = "tsc --noEmit".
test("shell_files_exist_and_typecheck_script_is_tsc_no_emit", () => {
  for (const f of ["package.json", "tsconfig.json", "index.html", "src/main.tsx"]) {
    assert.ok(existsRel(`../${f}`), `shell file ${f} must exist`);
  }
  const pkg = JSON.parse(readRel("../package.json")) as { scripts: { typecheck: string } };
  assert.equal(pkg.scripts.typecheck, "tsc --noEmit");
  const tscfg = JSON.parse(readRel("../tsconfig.json")) as {
    compilerOptions: { noEmit: boolean; strict: boolean };
    include: string[];
  };
  assert.equal(tscfg.compilerOptions.noEmit, true);
  assert.equal(tscfg.compilerOptions.strict, true);
  assert.deepEqual(tscfg.include, ["src"]);
  // The exit-0 half of AC-5 is the gate receipt G1
  // (node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui).
});

// AC-6: each column scrolls independently; no nested mixed-scroll region.
test("columns_scroll_independently_no_nested_mixed_scroll", () => {
  const app = readRel("../src/App.tsx");
  // Left aside scrolls; middle tabpanel scrolls; root and right column do not.
  const auto = app.match(/overflowY:\s*"auto"/g) ?? [];
  assert.equal(
    auto.length,
    2,
    "exactly one overflowY:auto region per scrolling column (left aside + middle tabpanel)",
  );
  assert.match(app, /overflow:\s*"hidden"/, "root overflow hidden");
  const stream = readRel("../src/components/agents/AgentStreamPanel.tsx");
  assert.match(stream, /overflowY:\s*"auto"/, "agent stream list scrolls on its own");
});

// AC-7: empty project state -> TestTree renders an empty state, no crash.
test("empty_project_state_renders_empty_state", () => {
  const tree = readRel("../src/components/explorer/TestTree.tsx");
  assert.match(tree, /if \(!artifact\) return \[\];/, "null artifact -> empty list");
  assert.match(tree, /const isEmpty = visibleStories\.length === 0;/);
  assert.match(tree, /isEmpty\s*\?/, "empty state branch is wired");
  assert.match(tree, /role="status"/, "empty state is announced to assistive tech");
});

// AC-19: the six components exist, are imported, and the tsc gate compiles them.
test("six_components_exist_and_typecheck_gate_covers_them", () => {
  const dirOf: Record<string, string> = {
    TestTree: "explorer",
    IsoCaseForm: "workspace",
    ScriptDiffViewer: "workspace",
    EvidenceTab: "workspace",
    AgentStreamPanel: "agents",
    QuickChatBox: "agents",
  };
  for (const [comp, dir] of Object.entries(dirOf)) {
    assert.ok(
      existsRel(`../src/components/${dir}/${comp}.tsx`),
      `${comp}.tsx must exist under src/components/${dir}`,
    );
  }
  const app = readRel("../src/App.tsx");
  for (const [comp, dir] of Object.entries(dirOf)) {
    assert.ok(
      app.includes(`./components/${dir}/${comp}`),
      `App.tsx must import ${comp} from ./components/${dir}/${comp}`,
    );
  }
  // tsconfig include: ["src"] means the typecheck gate compiles all six
  // components; the exit-0 half of AC-19 is the gate receipt G1.
  const tscfg = JSON.parse(readRel("../tsconfig.json")) as { include: string[] };
  assert.deepEqual(tscfg.include, ["src"]);
});
