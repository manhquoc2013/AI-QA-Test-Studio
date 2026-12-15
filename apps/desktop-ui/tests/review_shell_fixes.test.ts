// Shell-side review remediation (TRI-1797320300290-9b48): H-14, H-06 UI,
// modal focus loss, WS token handshake, Tabs keyboard navigation and stale
// project ids.
//
// The shell components are .tsx and this checkout runs without a JSX transform
// or a DOM (see app_shell.test.ts:3-11), so each finding is pinned as a
// source-contract assertion over the shipped source.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = resolve(HERE, "../src");
const read = (path: string): string => readFileSync(resolve(SRC, path), "utf8");

const APP = read("App.tsx");
const TEST_TREE = read("components/workbench/TestTree.tsx");
const QUICK_CHAT = read("components/agents/QuickChatBox.tsx");
const WS = read("hooks/useWebSocket.ts");
const TABS = read("ui/Tabs.tsx");
const DIALOG = read("ui/Dialog.tsx");
const SWITCHER = read("shell/ProjectSwitcher.tsx");
const PALETTE = read("shell/CommandPalette.tsx");

test("H-14 project test-tree rows are selectable buttons wired to the workspace", () => {
  assert.match(TEST_TREE, /onSelectCase\?:\s*\(row:\s*TestCaseRow\)\s*=>\s*void/);
  assert.match(TEST_TREE, /selectedCaseId\?\:\s*string \| null/);
  assert.doesNotMatch(
    TEST_TREE,
    /<li key=\{row\.id\} className="ui-list__item/,
    "rows are no longer static, inert <li> elements",
  );
  assert.match(
    TEST_TREE,
    /<button[\s\S]{0,200}type="button"[\s\S]{0,500}onClick=\{\(\) => onSelectCase\?\.\(row\)\}/,
    "each row is a real button with a selection callback",
  );
  assert.match(
    TEST_TREE,
    /onKeyDown=\{\(event\) => \{[\s\S]{0,200}event\.key !== "Enter"[\s\S]{0,120}event\.key !== " "[\s\S]{0,200}onSelectCase\?\.\(row\)/,
    "Enter and Space select the focused row",
  );
  assert.match(TEST_TREE, /aria-current=\{selected \? "true" : undefined\}/);

  assert.match(APP, /setSelectedCase\(caseRowToTestCase\(row\)\)/);
  assert.match(APP, /onSelectCase=\{selectProjectCase\}/);
  assert.match(APP, /selectedCaseId=\{selectedCase\?\.case_id \?\? null\}/);
  // Switching project clears the selection along with the rest of the state.
  assert.match(APP, /setSelectedCase\(null\)/);
});

test("H-06 Quick Chat does not silently clear an unsupported send", () => {
  assert.doesNotMatch(
    QUICK_CHAT,
    /onSend\(trimmed\);\s*setValue\(""\);/,
    "submit no longer clears the draft unconditionally",
  );
  assert.match(QUICK_CHAT, /const accepted = onSend\(trimmed\);/);
  assert.match(QUICK_CHAT, /if \(accepted === false\)[\s\S]{0,400}return;/);
  assert.match(QUICK_CHAT, /notice\?: QuickChatNotice \| null/);
  assert.match(QUICK_CHAT, /role=\{shown\.tone === "error" \? "alert" : "status"\}/);
  assert.match(QUICK_CHAT, /ui-note--danger/);

  assert.match(APP, /event\.payload\.code === "unsupported_event"/, "App handles the contract error frame");
  assert.match(APP, /case "session\.error"[\s\S]{0,700}unsupported_event/);
  assert.match(APP, /setChatNotice\(\{[\s\S]{0,300}tone: "error"/);
  assert.match(APP, /notice=\{chatNotice\}/);
  assert.match(APP, /connectionState !== "open"[\s\S]{0,500}return false;/, "offline send keeps the draft");
  assert.match(APP, /event: "chat\.message", text: message/, "chat.message frame keeps its frozen shape");
});

test("focus loss: Dialog keys its focus effect on open only and callers pass stable callbacks", () => {
  assert.match(DIALOG, /const onCloseRef = useRef\(onClose\);/);
  assert.match(DIALOG, /onCloseRef\.current = onClose;/);
  assert.match(DIALOG, /onCloseRef\.current\(\)/);
  assert.match(DIALOG, /\}, \[open\]\);/, "focus setup no longer depends on inline onClose identity");
  assert.doesNotMatch(DIALOG, /\[open, onClose\]/);
  // The focus trap and opener restore are preserved.
  assert.match(DIALOG, /event\.key === "Tab"/);
  assert.match(DIALOG, /shiftKey/);
  assert.match(DIALOG, /previous\?\.focus\(\)/);

  assert.match(APP, /const closePalette = useCallback\(\(\) => setPaletteOpen\(false\), \[\]\);/);
  assert.match(APP, /const closeSettings = useCallback\(\(\) => setSettingsOpen\(false\), \[\]\);/);
  assert.match(APP, /onClose=\{closePalette\}/);
  assert.match(APP, /onClose=\{closeSettings\}/);
  assert.match(SWITCHER, /const closeDialog = useCallback\(\(\) => setOpen\(false\), \[\]\);/);
  assert.match(SWITCHER, /onClose=\{closeDialog\}/);
  assert.match(PALETTE, /<Dialog[\s\S]{0,160}onClose=\{onClose\}/);
});

test("useWebSocket never marks open without a sent token or a server frame", () => {
  assert.match(WS, /let tokenSent = false;/);
  assert.match(WS, /socket\.send\(JSON\.stringify\(\{ token \}\)\);[\s\S]{0,120}tokenSent = true;/);
  assert.match(WS, /if \(!tokenSent\) return;/, "missing/unsent token never settles to open");
  assert.match(WS, /if \(!tokenSent\) return;[\s\S]{0,200}settleTimerRef\.current = setTimeout/);
  assert.match(WS, /socket\.onmessage = [\s\S]{0,1000}markOpen\(socket\)/, "an inbound frame still proves the socket");
  assert.doesNotMatch(
    WS,
    /if \(token\) \{\s*try \{[\s\S]{0,200}\}\s*\}\s*settleTimerRef\.current = setTimeout/,
    "the settle timer is not scheduled unconditionally after the token block",
  );
});

test("Tabs implements WAI-ARIA arrow/Home/End navigation with roving tabIndex", () => {
  assert.match(TABS, /"ArrowRight"[\s\S]{0,140}"ArrowLeft"[\s\S]{0,100}"Home"[\s\S]{0,80}"End"/);
  assert.match(TABS, /case "ArrowRight":[\s\S]{0,140}% enabledItems\.length/);
  assert.match(TABS, /case "ArrowLeft":[\s\S]{0,180}% enabledItems\.length/);
  assert.match(TABS, /case "Home":[\s\S]{0,80}nextIndex = 0;/);
  assert.match(TABS, /case "End":[\s\S]{0,100}enabledItems\.length - 1/);
  assert.match(TABS, /event\.preventDefault\(\)/);
  assert.match(TABS, /tabIndex=\{item\.id === activeId \? 0 : -1\}/, "roving tabIndex");
  assert.match(TABS, /onChange\(next\.id\)/);
  assert.match(TABS, /tabRefs\.current\.get\(next\.id\)\?\.focus\(\)/, "focus follows selection");
  assert.match(TABS, /onKeyDown=\{\(event\) => handleKeyDown\(event, item\.id\)\}/);
  assert.match(TABS, /role="tablist"/);
  assert.match(TABS, /role="tab"/);
  assert.match(TABS, /aria-selected=\{value === item\.id\}/);
});

test("stale stored project id is validated before any project-scoped request", () => {
  assert.match(
    APP,
    /const \[projectId, setProjectId\] = useState<string \| null>\(null\)/,
    "the shell no longer trusts localStorage at state init",
  );
  assert.match(APP, /const validateProject = useCallback\(\(next: string \| null, resetWorkspace = true\)/);
  assert.match(APP, /loadProjectRows\(\)\.then/);
  assert.match(APP, /rows\.some\(\(row\) => row\.id === next\)/);
  assert.match(APP, /forgetStoredProject\(\)/);
  assert.match(APP, /announceProject\(null\)/);
  assert.match(APP, /validateProject\(stored, false\)/, "the stored id is checked on mount");
  assert.match(APP, /setProjectValidating\(true\)/);
  assert.match(APP, /projectValidating \? \([\s\S]{0,240}state="loading"/);
  // The project-scoped fetch still starts only from the validated projectId.
  assert.match(APP, /if \(!projectId\) \{[\s\S]{0,220}return;[\s\S]{0,220}listProjectTestCases\(projectId\)/);

  // ProjectSwitcher validates its chip against the same list and clears it.
  assert.match(SWITCHER, /getJson<\{ items: ProjectRow\[\] \}>\("\/projects"\)/);
  assert.match(SWITCHER, /const items = await loadProjectRows\(\);/);
  assert.match(SWITCHER, /if \(current && !items\.some\(\(row\) => row\.id === current\)\)/);
  assert.match(SWITCHER, /setSelectedId\(null\)/);
  assert.match(SWITCHER, /forgetStoredProject\(\);/);
  assert.match(SWITCHER, /announceProject\(null\)/);
  assert.match(SWITCHER, /window\.addEventListener\(PROJECT_CHANGED_EVENT, onChanged\)/);
});
