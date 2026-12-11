import { useEffect, useRef, useState, type ReactNode } from "react";
import { TestTree } from "./components/explorer/TestTree";
import { IsoCaseForm } from "./components/workspace/IsoCaseForm";
import { ScriptDiffViewer } from "./components/workspace/ScriptDiffViewer";
import { EvidenceTab } from "./components/workspace/EvidenceTab";
import { Button, StateView, Tabs } from "./ui";
import { CommandPalette, type PaletteCommand } from "./shell/CommandPalette";
import { ProjectSwitcher } from "./shell/ProjectSwitcher";
import {
  AgentStreamPanel,
  type StreamEntry,
} from "./components/agents/AgentStreamPanel";
import { QuickChatBox } from "./components/agents/QuickChatBox";
import { SettingsDialog } from "./components/settings/SettingsDialog";
import { useWebSocket } from "./hooks/useWebSocket";
import { orchestratorWsUrl, runtimeConfig } from "./runtime";
import type {
  EvidenceItem,
  HealingPatch,
  SopArtifact,
  TestCase,
} from "./types/sop";

const RUNTIME = runtimeConfig();

type WorkspaceTab = "case" | "diff" | "evidence";

const TAB_LABELS: Record<WorkspaceTab, string> = {
  case: "Test Case (ISO 29119)",
  diff: "Automation & Diff",
  evidence: "Evidence",
};

type SectionId = "projects" | "runs" | "artifacts" | "extensions";

const RAIL_SECTIONS: ReadonlyArray<{ id: SectionId; label: string }> = [
  { id: "projects", label: "Dự án" },
  { id: "runs", label: "Lượt chạy" },
  { id: "artifacts", label: "Hiện vật" },
  { id: "extensions", label: "Tiện ích" },
];

const CONNECTION_LABELS: Record<string, string> = {
  open: "Đã kết nối",
  connecting: "Đang kết nối",
  closed: "Mất kết nối",
  error: "Lỗi kết nối",
};

function RailIcon({ name, label }: { name: SectionId; label: string }): ReactNode {
  const common = {
    width: 18,
    height: 18,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
    focusable: false,
  };
  switch (name) {
    case "projects":
      return (
        <svg {...common}>
          <title>{label}</title>
          <rect x="3" y="4" width="7" height="7" rx="1.5" />
          <rect x="14" y="4" width="7" height="7" rx="1.5" />
          <rect x="3" y="14" width="7" height="7" rx="1.5" />
          <rect x="14" y="14" width="7" height="7" rx="1.5" />
        </svg>
      );
    case "runs":
      return (
        <svg {...common}>
          <title>{label}</title>
          <path d="M7 5.5v13l11-6.5-11-6.5z" />
        </svg>
      );
    case "artifacts":
      return (
        <svg {...common}>
          <title>{label}</title>
          <path d="M7 3h7l4 4v14H7z" />
          <path d="M14 3v4h4" />
        </svg>
      );
    case "extensions":
      return (
        <svg {...common}>
          <title>{label}</title>
          <rect x="4" y="4" width="7" height="7" rx="1.5" />
          <rect x="13" y="13" width="7" height="7" rx="1.5" />
          <path d="M13 4h7v7" />
          <path d="M4 13h7v7" />
        </svg>
      );
  }
}

function GearIcon(): ReactNode {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      focusable={false}
    >
      <title>Cấu hình</title>
      <path d="M4 7h10" />
      <path d="M18 7h2" />
      <circle cx="16" cy="7" r="2" />
      <path d="M4 17h2" />
      <path d="M10 17h10" />
      <circle cx="8" cy="17" r="2" />
    </svg>
  );
}

/**
 * Desktop shell (F-023 AC-1', ADR-014): 56px rail + 48px topbar above a
 * three-pane workbench — left Test Explorer, middle tabbed Workspace, right
 * Agent Stream + Quick Chat. Locked to 100vh; panes scroll independently.
 * Settings is a modal popup, not a fourth column.
 */
export function App() {
  const [artifact, setArtifact] = useState<SopArtifact | null>(null);
  const [selectedCase, setSelectedCase] = useState<TestCase | null>(null);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("case");
  const [pendingDiff, setPendingDiff] = useState<HealingPatch | null>(null);
  // SIMPLIFICATION: evidence items are populated by the run store once
  // qa-runner-mcp collect_evidence lands; the tab renders from this state.
  const [evidence] = useState<EvidenceItem[]>([]);
  const [stream, setStream] = useState<StreamEntry[]>([]);
  const [section, setSection] = useState<SectionId>("projects");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const entryIdRef = useRef(0);

  const { connectionState, subscribe, send } = useWebSocket(
    orchestratorWsUrl(RUNTIME),
    RUNTIME.token,
  );

  useEffect(() => {
    return subscribe((event) => {
      switch (event.event) {
        case "sop.updated":
          if (event.payload.artifact) {
            setArtifact(event.payload.artifact);
          }
          break;
        case "agent.status":
          entryIdRef.current += 1;
          setStream((prev) => [
            ...prev,
            { id: entryIdRef.current, ...event.payload },
          ]);
          break;
        case "healing.diff_ready":
          setPendingDiff(event.payload);
          setActiveTab("diff");
          break;
        case "test.progress":
          // Per-case progress is folded into the artifact's last_run_status
          // by the workspace store; nothing to do until then.
          break;
        case "session.started":
        case "session.completed":
        case "session.error":
          break;
      }
    });
  }, [subscribe]);

  const activeSection =
    RAIL_SECTIONS.find((item) => item.id === section) ?? {
      id: "projects" as const,
      label: "Dự án",
    };

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "k") return;
      event.preventDefault();
      setPaletteOpen((open) => !open);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const paletteCommands: PaletteCommand[] = [
    ...RAIL_SECTIONS.map((item) => ({
      id: `go-${item.id}`,
      label: `Mở ${item.label}`,
      hint: "Điều hướng",
      run: () => setSection(item.id),
    })),
    {
      id: "open-settings",
      label: "Mở Cấu hình",
      hint: "Hộp thoại",
      run: () => setSettingsOpen(true),
    },
  ];

  return (
    <div className="app-shell">
      <nav className="app-rail" aria-label="Điều hướng chính">
        {RAIL_SECTIONS.map((item) => (
          <button
            key={item.id}
            type="button"
            className="app-rail__btn"
            aria-label={item.label}
            title={item.label}
            aria-current={section === item.id ? "page" : undefined}
            onClick={() => setSection(item.id)}
          >
            <RailIcon name={item.id} label={item.label} />
          </button>
        ))}
        <button
          type="button"
          className="app-rail__btn"
          aria-label="Cấu hình"
          title="Cấu hình"
          aria-haspopup="dialog"
          aria-expanded={settingsOpen}
          onClick={() => setSettingsOpen(true)}
          style={{ marginTop: "auto" }}
        >
          <GearIcon />
        </button>
      </nav>

      <header className="app-topbar">
        <span className="app-topbar__title">AI QA Test Studio</span>
        <ProjectSwitcher />
        <span className="app-topbar__spacer" />
        <button
          type="button"
          className="settings-btn"
          aria-haspopup="dialog"
          aria-expanded={settingsOpen}
          onClick={() => setSettingsOpen(true)}
        >
          Cấu hình
        </button>
        <span className="status-pill" data-state={connectionState}>
          <span className="status-pill__dot" />
          <span className="status-pill__label">
            Máy chủ: {CONNECTION_LABELS[connectionState] ?? connectionState}
          </span>
        </span>
      </header>

      {section === "projects" ? (
        <>
          {/* Left: Test Explorer — scrolls on its own (AC-1, AC-2, AC-6) */}
          <aside className="app-pane app-pane--explorer">
            <TestTree artifact={artifact} onSelectCase={setSelectedCase} />
          </aside>

          {/* Middle: Workspace with tab switching (AC-3, AC-6) */}
          <main className="app-pane app-pane--workspace">
            <Tabs
              items={(Object.keys(TAB_LABELS) as WorkspaceTab[]).map((tab) => ({
                id: tab,
                label: TAB_LABELS[tab],
              }))}
              value={activeTab}
              onChange={(id: string) => setActiveTab(id as WorkspaceTab)}
              label="Workspace"
              idPrefix="workspace"
              className="app-pane__tabs"
            />
            <div
              role="tabpanel"
              id={`workspace-panel-${activeTab}`}
              aria-labelledby={`workspace-${activeTab}`}
              style={{ flex: 1, minHeight: 0, overflowY: "auto" }}
            >
              {activeTab === "case" && (
                <IsoCaseForm
                  testCase={selectedCase}
                  onSave={(tc) => setSelectedCase(tc)}
                />
              )}
              {activeTab === "diff" && (
                <ScriptDiffViewer
                  filePath={pendingDiff?.file_path ?? null}
                  unifiedDiff={pendingDiff?.unified_diff ?? null}
                  onApprove={() => setPendingDiff(null)}
                  onReject={() => setPendingDiff(null)}
                />
              )}
              {activeTab === "evidence" && (
                <EvidenceTab items={evidence} runId={null} />
              )}
            </div>
          </main>

          {/* Right: Agent Stream + Quick Chat (AC-4) */}
          <aside className="app-pane app-pane--inspector">
            <AgentStreamPanel entries={stream} />
            <QuickChatBox
              onSend={(message) =>
                send(JSON.stringify({ event: "chat.message", text: message }))
              }
              disabled={connectionState !== "open"}
            />
          </aside>
        </>
      ) : (
        <section
          className="app-fallback"
          aria-label={activeSection.label}
          style={{
            gridColumn: "2 / -1",
            alignContent: "center",
            padding: "var(--theme-space-6)",
            background: "var(--theme-bg-panel)",
          }}
        >
          <StateView
            state="empty"
            title={activeSection.label}
            description="Khu vực này sẽ được mở ở giai đoạn P6. Trong lúc đó workbench vẫn là màn hình làm việc chính."
            action={
              <Button size="sm" onClick={() => setSection("projects")}>
                Quay lại Workbench
              </Button>
            }
          />
        </section>
      )}

      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        commands={paletteCommands}
      />

      {settingsOpen && <SettingsDialog onClose={() => setSettingsOpen(false)} />}
    </div>
  );
}
