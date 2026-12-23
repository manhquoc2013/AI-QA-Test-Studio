import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { TestTree } from "./components/explorer/TestTree";
import { TestTree as ProjectTestTree } from "./components/workbench/TestTree";
import { IsoCaseForm } from "./components/workspace/IsoCaseForm";
import { ScriptDiffViewer } from "./components/workspace/ScriptDiffViewer";
import { EvidenceTab } from "./components/workspace/EvidenceTab";
import { Badge, Button, StateView, Table, Tabs } from "./ui";
import type { BadgeTone } from "./ui";
import { CommandPalette, type PaletteCommand } from "./shell/CommandPalette";
import {
  ProjectSwitcher,
  PROJECT_CHANGED_EVENT,
  PROJECT_STORAGE_KEY,
  announceProject,
  forgetStoredProject,
  loadProjectRows,
} from "./shell/ProjectSwitcher";
import {
  listMcpConnections,
  listProjectRuns,
  listProjectTestCases,
  listRunEvidence,
  type EvidenceEntry as RunEvidenceEntry,
  type McpConnectionRow,
  type RunRow,
  type TestCaseRow,
} from "./api/runs";
import { addSuiteCases, listProjectSuites, runSuite, type SuiteRow } from "./api/suites";
import {
  AgentStreamPanel,
  type StreamEntry,
} from "./components/agents/AgentStreamPanel";
import { QuickChatBox, type QuickChatNotice } from "./components/agents/QuickChatBox";
import { SettingsDialog } from "./components/settings/SettingsDialog";
import { useWebSocket } from "./hooks/useWebSocket";
import { orchestratorWsUrl, runtimeConfig } from "./runtime";
import type {
  EvidenceItem,
  HealingPatch,
  RunStatus,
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

/** Run status → badge tone; the colour is a role pair, never a literal. */
const RUN_STATUS_TONE: Record<string, BadgeTone> = {
  PENDING: "neutral",
  RUNNING: "info",
  PASSED: "success",
  FAILED: "danger",
  HEALED: "info",
  SKIPPED: "neutral",
  CANCELLED: "neutral",
};

function readStoredProjectId(): string | null {
  try {
    return window.localStorage.getItem(PROJECT_STORAGE_KEY);
  } catch {
    return null;
  }
}

const RUN_STATUSES: ReadonlyArray<RunStatus> = ["PENDING", "PASSED", "FAILED", "HEALED", "SKIPPED"];

function asRunStatus(value: string | null): RunStatus | undefined {
  return RUN_STATUSES.find((status) => status === value);
}

/**
 * Project store rows carry the case header; fill the ISO test-case shape the
 * workspace form expects so a picked row opens in the middle pane (H-14).
 */
function caseRowToTestCase(row: TestCaseRow): TestCase {
  return {
    case_id: row.id,
    title: row.title,
    objective: row.objective,
    test_type: row.test_type,
    priority: row.priority,
    binding_status: row.binding_status === "BOUND" ? "BOUND" : "UNBOUND",
    review_flag: row.review_flag === "VERIFIED" ? "VERIFIED" : "ASSUMPTION_NEEDS_REVIEW",
    preconditions: [],
    test_data: {},
    steps: [],
    postconditions: [],
    last_run_status: asRunStatus(row.last_run_status),
  };
}

/** `http.ts` already turns a failure into a sentence a person can act on. */
function describeError(cause: unknown, fallback: string): string {
  const detail = cause instanceof Error ? cause.message.trim() : "";
  return detail.length > 0 ? detail : fallback;
}

function formatDuration(ms: number | null): string {
  if (ms === null || !Number.isFinite(ms)) return "—";
  return ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function formatTimestamp(iso: string): string {
  const parsed = new Date(iso);
  return Number.isNaN(parsed.getTime()) ? iso : parsed.toLocaleString();
}

function formatBytes(size: number): string {
  if (!Number.isFinite(size)) return "—";
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

function runTone(status: string): BadgeTone {
  return RUN_STATUS_TONE[status] ?? "neutral";
}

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

  const [projectId, setProjectId] = useState<string | null>(null);
  const [cases, setCases] = useState<TestCaseRow[] | null>(null);
  const [casesLoading, setCasesLoading] = useState(false);
  const [casesError, setCasesError] = useState<string | null>(null);
  const [casesReloadKey, setCasesReloadKey] = useState(0);
  const [suites, setSuites] = useState<SuiteRow[] | null>(null);
  const [suitesLoading, setSuitesLoading] = useState(false);
  const [suitesError, setSuitesError] = useState<string | null>(null);
  const [suitesReloadKey, setSuitesReloadKey] = useState(0);
  const [selectedSuiteId, setSelectedSuiteId] = useState<string | null>(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string | null>(null);
  const [selectedPayloadJson, setSelectedPayloadJson] = useState<unknown>(null);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [projectValidating, setProjectValidating] = useState(
    () => readStoredProjectId() !== null,
  );
  const [chatNotice, setChatNotice] = useState<QuickChatNotice | null>(null);
  const projectValidationSeq = useRef(0);

  const { connectionState, subscribe, send } = useWebSocket(
    orchestratorWsUrl(RUNTIME),
    RUNTIME.token,
  );

  const validateProject = useCallback((next: string | null, resetWorkspace = true) => {
    if (resetWorkspace) {
      setSelectedRunId(null);
      setSelectedCampaignId(null);
      setSelectedSuiteId(null);
      setSelectedPayloadJson(null);
      setCases(null);
      setCasesError(null);
      setSuites(null);
      setSuitesError(null);
      setSelectedCase(null);
      setPendingDiff(null);
      setArtifact(null);
      setStream([]);
      setChatNotice(null);
    }
    const seq = projectValidationSeq.current + 1;
    projectValidationSeq.current = seq;
    if (!next) {
      setProjectId(null);
      setProjectValidating(false);
      return;
    }
    // Hold the shell on "no project" until the server confirms the id still
    // exists: nothing may request a deleted or foreign project (H-06).
    setProjectId(null);
    setProjectValidating(true);
    loadProjectRows().then(
      (rows) => {
        if (seq !== projectValidationSeq.current) return;
        setProjectValidating(false);
        if (rows.some((row) => row.id === next)) {
          setProjectId(next);
        } else {
          forgetStoredProject();
          announceProject(null);
        }
      },
      () => {
        if (seq !== projectValidationSeq.current) return;
        // Could not verify: ignore the id rather than request it blindly.
        setProjectValidating(false);
      },
    );
  }, []);

  useEffect(() => {
    const stored = readStoredProjectId();
    if (!stored) {
      setProjectValidating(false);
      return;
    }
    validateProject(stored, false);
  }, [validateProject]);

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
        case "session.error": {
          // H-06: the server answers inbound frames it has no handler for with
          // session.error / unsupported_event; surface that in Quick Chat
          // instead of silently dropping it.
          if (event.payload.code === "unsupported_event") {
            const detail = event.payload.message?.trim();
            setChatNotice({
              tone: "error",
              text: detail
                ? `Máy chủ chưa xử lý được tin nhắn chat (unsupported_event): ${detail}. Tin nhắn chưa được gửi tới agent.`
                : "Máy chủ chưa hỗ trợ tin nhắn chat (unsupported_event). Tin nhắn chưa được gửi tới agent.",
            });
          }
          break;
        }
        case "session.started":
        case "session.completed":
          break;
      }
    });
  }, [subscribe]);

  const activeSection =
    RAIL_SECTIONS.find((item) => item.id === section) ?? {
      id: "projects" as const,
      label: "Dự án",
    };

  // The switcher owns the pick; the shell reloads on its event (localStorage's
  // `storage` event never fires in the window that wrote the key).
  useEffect(() => {
    const onProjectChanged = (event: Event) => {
      const detail = (event as CustomEvent<{ id?: string | null }>).detail;
      const next = detail && typeof detail.id === "string" ? detail.id : null;
      validateProject(next, true);
    };
    window.addEventListener(PROJECT_CHANGED_EVENT, onProjectChanged);
    return () => window.removeEventListener(PROJECT_CHANGED_EVENT, onProjectChanged);
  }, [validateProject]);

  useEffect(() => {
    // Read so the explorer's retry control re-runs this effect.
    void casesReloadKey;
    if (!projectId) {
      setCases(null);
      setCasesLoading(false);
      setCasesError(null);
      return;
    }
    let alive = true;
    setCasesLoading(true);
    setCasesError(null);
    listProjectTestCases(projectId).then(
      (rows) => {
        if (!alive) return;
        setCases(rows);
        setCasesLoading(false);
      },
      (cause: unknown) => {
        if (!alive) return;
        setCases(null);
        setCasesLoading(false);
        setCasesError(describeError(cause, "Không tải được test case của dự án."));
      },
    );
    return () => {
      alive = false;
    };
  }, [projectId, casesReloadKey]);

  useEffect(() => {
    // Read so the Bộ test retry control re-runs this effect.
    void suitesReloadKey;
    if (!projectId) {
      setSuites(null);
      setSuitesLoading(false);
      setSuitesError(null);
      return;
    }
    let alive = true;
    setSuitesLoading(true);
    setSuitesError(null);
    listProjectSuites(projectId).then(
      (rows) => {
        if (!alive) return;
        setSuites(rows);
        setSuitesLoading(false);
      },
      (cause: unknown) => {
        if (!alive) return;
        setSuites(null);
        setSuitesLoading(false);
        setSuitesError(
          cause instanceof Error && cause.message
            ? cause.message
            : "Không tải được bộ test của dự án.",
        );
      },
    );
    return () => {
      alive = false;
    };
  }, [projectId, suitesReloadKey]);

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

  // Stable callbacks keep modal effects from re-running on every shell render.
  const closePalette = useCallback(() => setPaletteOpen(false), []);
  const closeSettings = useCallback(() => setSettingsOpen(false), []);

  const selectProjectCase = useCallback((row: TestCaseRow) => {
    setSelectedCase(caseRowToTestCase(row));
    setSelectedPayloadJson((row as { payload_json?: unknown }).payload_json);
  }, []);

  const addCaseToSuite = useCallback(
    async (suiteId: string, caseId: string) => {
      if (!projectId) return;
      await addSuiteCases(suiteId, projectId, [caseId]);
      setSuitesReloadKey((key) => key + 1);
    },
    [projectId],
  );

  const runSuiteForProject = useCallback(async (suiteId: string) => {
    const result = await runSuite(suiteId);
    const firstRunId = result.run_ids[0] ?? null;
    setSelectedRunId(firstRunId);
    setSelectedCampaignId(result.campaign_id);
    setSection("runs");
    return result;
  }, []);

  const sendChat = useCallback(
    (message: string): boolean => {
      if (connectionState !== "open") {
        setChatNotice({
          tone: "error",
          text: "Chưa gửi được tin nhắn: máy chủ chưa kết nối. Nội dung vẫn được giữ trong ô nhập.",
        });
        return false;
      }
      send(JSON.stringify({ event: "chat.message", text: message }));
      // Honest pending state: no positive delivery ack exists for chat.message.
      setChatNotice({
        tone: "info",
        text: "Đã gửi tới máy chủ; đang chờ máy chủ phản hồi tin nhắn chat.",
      });
      return true;
    },
    [connectionState, send],
  );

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
        <span className="status-pill" data-state={connectionState}>
          <span className="status-pill__dot" />
          <span className="status-pill__label">
            Máy chủ: {CONNECTION_LABELS[connectionState] ?? connectionState}
          </span>
        </span>
      </header>

      {section === "projects" ? (
        <>
          {/* Left: Test Explorer — the selected project's store rows, or the
              live artifact tree until a project is chosen (AC-1, AC-2, AC-6) */}
          <aside className="app-pane app-pane--explorer">
            {projectValidating ? (
              <StateView
                state="loading"
                title="Đang kiểm tra dự án"
                description="Đang đối chiếu dự án đã lưu với danh sách trên máy chủ."
              />
            ) : projectId ? (
              <ProjectTestTree
                projectId={projectId}
                rows={cases}
                loading={casesLoading}
                error={casesError}
                onRetry={() => setCasesReloadKey((key) => key + 1)}
                selectedCaseId={selectedCase?.case_id ?? null}
                onSelectCase={selectProjectCase}
                suites={suites}
                suitesLoading={suitesLoading}
                suitesError={suitesError}
                onRetrySuites={() => setSuitesReloadKey((key) => key + 1)}
                onAddCaseToSuite={addCaseToSuite}
                onRunSuite={runSuiteForProject}
                selectedSuiteId={selectedSuiteId}
                onSelectSuite={setSelectedSuiteId}
              />
            ) : (
              <TestTree artifact={artifact} onSelectCase={setSelectedCase} />
            )}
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
                  payloadJson={selectedPayloadJson}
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
              onSend={sendChat}
              notice={chatNotice}
              disabled={connectionState !== "open"}
            />
          </aside>
        </>
      ) : section === "runs" ? (
        <RailPanel label={activeSection.label}>
          <RunsPanel
            projectId={projectId}
            campaignId={selectedCampaignId}
            selectedRunId={selectedRunId}
            onSelectRun={setSelectedRunId}
            onOpenProjects={() => setSection("projects")}
          />
        </RailPanel>
      ) : section === "artifacts" ? (
        <RailPanel label={activeSection.label}>
          <ArtifactsPanel runId={selectedRunId} onOpenRuns={() => setSection("runs")} />
        </RailPanel>
      ) : (
        <RailPanel label={activeSection.label}>
          <ExtensionsPanel onOpenSettings={() => setSettingsOpen(true)} />
        </RailPanel>
      )}

      <CommandPalette
        open={paletteOpen}
        onClose={closePalette}
        commands={paletteCommands}
      />

      {settingsOpen && <SettingsDialog onClose={closeSettings} />}
    </div>
  );
}

/**
 * The rail sections other than the workbench replace the three-pane body, so
 * they take the same grid cell `.app-fallback` owns. `align-content: start` and
 * `overflow: auto` keep a long table usable at any height — the shell itself
 * stays locked to 100vh and never grows a second scroll container.
 */
function RailPanel({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section
      className="app-fallback"
      aria-label={label}
      style={{ alignContent: "start", justifyItems: "stretch", overflow: "auto" }}
    >
      {children}
    </section>
  );
}

interface RunsPanelProps {
  projectId: string | null;
  campaignId?: string | null;
  selectedRunId: string | null;
  onSelectRun: (runId: string) => void;
  onOpenProjects: () => void;
}

/** Rail › Lượt chạy: the selected project's runs, with the row picking a run. */
function RunsPanel({
  projectId,
  campaignId = null,
  selectedRunId,
  onSelectRun,
  onOpenProjects,
}: RunsPanelProps) {
  const [runs, setRuns] = useState<RunRow[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    // Read so the retry control re-runs this effect.
    void reloadKey;
    if (!projectId) {
      setRuns(null);
      setLoading(false);
      setError(null);
      return;
    }
    let alive = true;
    setLoading(true);
    setError(null);
    listProjectRuns(projectId).then(
      (rows) => {
        if (!alive) return;
        setRuns(rows);
        setLoading(false);
      },
      (cause: unknown) => {
        if (!alive) return;
        setRuns(null);
        setLoading(false);
        setError(describeError(cause, "Không tải được lượt chạy của dự án."));
      },
    );
    return () => {
      alive = false;
    };
  }, [projectId, reloadKey]);

  const retry = () => setReloadKey((key) => key + 1);

  if (!projectId) {
    return (
      <StateView
        state="empty"
        title="Chưa chọn dự án"
        description="Chọn một dự án ở góc trên để xem các lượt chạy của dự án đó."
        action={
          <Button size="sm" onClick={onOpenProjects}>
            Mở Workbench
          </Button>
        }
      />
    );
  }
  if (loading) {
    return (
      <StateView
        state="loading"
        title="Đang tải lượt chạy"
        description="Đang đọc các lượt chạy của dự án đang chọn."
      />
    );
  }
  if (error) {
    return (
      <StateView
        state="error"
        title="Không tải được lượt chạy"
        description={error}
        action={
          <Button size="sm" onClick={retry}>
            Thử lại
          </Button>
        }
      />
    );
  }
  if (!runs || runs.length === 0) {
    return (
      <StateView
        state="empty"
        title="Chưa có lượt chạy"
        description={`Dự án ${projectId} chưa có lượt chạy nào. Chạy một campaign để bản ghi đầu tiên xuất hiện.`}
        action={
          <Button size="sm" onClick={retry}>
            Tải lại
          </Button>
        }
      />
    );
  }

  return (
    <div className="ui-stack">
      <div className="ui-row">
        <h2 className="ui-heading">Lượt chạy</h2>
        <span className="ui-row__meta">{runs.length} lượt</span>
        <span className="app-topbar__spacer" />
        <Button size="sm" onClick={retry}>
          Tải lại
        </Button>
      </div>
      <Table>
        <caption className="ui-note">
          Lượt chạy của dự án {projectId} — chọn một dòng để xem hiện vật của nó.
          {campaignId ? ` Mã chiến dịch đang mở: ${campaignId}.` : ""}
        </caption>
        <thead>
          <tr>
            <th scope="col">Mã</th>
            <th scope="col">Case</th>
            <th scope="col">Trạng thái</th>
            <th scope="col">Thời lượng</th>
            <th scope="col">Tạo lúc</th>
            <th scope="col">
              <span className="ui-visually-hidden">Chọn</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {runs.map((row) => {
            const inCampaign = campaignId !== null && row.campaign_id === campaignId;
            return (
              <tr
                key={row.run_id}
                aria-selected={row.run_id === selectedRunId}
                data-campaign={inCampaign ? "true" : undefined}
                onClick={() => onSelectRun(row.run_id)}
              >
                <td className="ui-mono ui-table__truncate" title={row.run_id}>
                  {row.run_id}
                </td>
                <td className="ui-table__truncate" title={row.case_id}>
                  {row.case_id}
                </td>
                <td>
                  <Badge size="sm" tone={runTone(row.status)}>
                    {row.status}
                  </Badge>
                </td>
                <td>{formatDuration(row.duration_ms)}</td>
                <td>{formatTimestamp(row.created_at)}</td>
                <td>
                  {inCampaign ? (
                    <Badge size="sm" tone="info">
                      Campaign
                    </Badge>
                  ) : null}
                  {row.run_id === selectedRunId ? (
                    <span className="ui-note">Đang chọn</span>
                  ) : (
                    <Button
                      size="sm"
                      onClick={(event) => {
                        event.stopPropagation();
                        onSelectRun(row.run_id);
                      }}
                    >
                      Chọn
                    </Button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </Table>
    </div>
  );
}

interface ArtifactsPanelProps {
  runId: string | null;
  onOpenRuns: () => void;
}

/** Rail › Hiện vật: the files the chosen run wrote, or why nothing is shown. */
function ArtifactsPanel({ runId, onOpenRuns }: ArtifactsPanelProps) {
  const [entries, setEntries] = useState<RunEvidenceEntry[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    // Read so the retry control re-runs this effect.
    void reloadKey;
    if (!runId) {
      setEntries(null);
      setLoading(false);
      setError(null);
      return;
    }
    let alive = true;
    setLoading(true);
    setError(null);
    listRunEvidence(runId).then(
      (rows) => {
        if (!alive) return;
        setEntries(rows);
        setLoading(false);
      },
      (cause: unknown) => {
        if (!alive) return;
        setEntries(null);
        setLoading(false);
        setError(describeError(cause, "Không tải được hiện vật của lượt chạy."));
      },
    );
    return () => {
      alive = false;
    };
  }, [runId, reloadKey]);

  const retry = () => setReloadKey((key) => key + 1);

  if (!runId) {
    return (
      <StateView
        state="empty"
        title="Chưa chọn lượt chạy"
        description="Chọn một lượt chạy ở mục Lượt chạy để xem hiện vật (ảnh, snapshot, log) của nó."
        action={
          <Button size="sm" onClick={onOpenRuns}>
            Mở Lượt chạy
          </Button>
        }
      />
    );
  }
  if (loading) {
    return (
      <StateView
        state="loading"
        title="Đang tải hiện vật"
        description={`Đang đọc hiện vật của lượt chạy ${runId}.`}
      />
    );
  }
  if (error) {
    return (
      <StateView
        state="error"
        title="Không tải được hiện vật"
        description={error}
        action={
          <Button size="sm" onClick={retry}>
            Thử lại
          </Button>
        }
      />
    );
  }
  if (!entries || entries.length === 0) {
    return (
      <StateView
        state="empty"
        title="Lượt chạy chưa có hiện vật"
        description={`Lượt chạy ${runId} không ghi tệp nào vào thư mục bằng chứng.`}
        action={
          <Button size="sm" onClick={retry}>
            Tải lại
          </Button>
        }
      />
    );
  }

  return (
    <div className="ui-stack">
      <div className="ui-row">
        <h2 className="ui-heading">Hiện vật</h2>
        <span className="ui-row__meta">{entries.length} tệp</span>
        <span className="app-topbar__spacer" />
        <Button size="sm" onClick={retry}>
          Tải lại
        </Button>
      </div>
      <Table>
        <caption className="ui-note">Hiện vật của lượt chạy {runId}</caption>
        <thead>
          <tr>
            <th scope="col">Tệp</th>
            <th scope="col">Loại</th>
            <th scope="col">Kích thước</th>
            <th scope="col">Tạo lúc</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.path}>
              <td className="ui-table__truncate ui-mono" title={entry.path}>
                {entry.name}
              </td>
              <td>
                <Badge size="sm" tone="neutral">
                  {entry.kind}
                </Badge>
              </td>
              <td>{formatBytes(entry.size_bytes)}</td>
              <td>{formatTimestamp(entry.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
}

const MCP_STATE_LABEL: Record<string, string> = {
  running: "Đang chạy",
  starting: "Đang khởi động",
  stopped: "Đã dừng",
  error: "Lỗi",
};

/** Rail › Tiện ích: the MCP servers the service knows, read-only. */
function ExtensionsPanel({ onOpenSettings }: { onOpenSettings: () => void }) {
  const [items, setItems] = useState<McpConnectionRow[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    // Read so the retry control re-runs this effect.
    void reloadKey;
    let alive = true;
    setLoading(true);
    setError(null);
    listMcpConnections().then(
      (rows) => {
        if (!alive) return;
        setItems(rows);
        setLoading(false);
      },
      (cause: unknown) => {
        if (!alive) return;
        setItems(null);
        setLoading(false);
        setError(describeError(cause, "Không đọc được danh sách kết nối MCP."));
      },
    );
    return () => {
      alive = false;
    };
  }, [reloadKey]);

  const retry = () => setReloadKey((key) => key + 1);

  if (loading) {
    return (
      <StateView
        state="loading"
        title="Đang tải tiện ích"
        description="Đang đọc danh sách kết nối MCP của dịch vụ."
      />
    );
  }
  if (error) {
    return (
      <StateView
        state="error"
        title="Không tải được tiện ích"
        description={error}
        action={
          <Button size="sm" onClick={retry}>
            Thử lại
          </Button>
        }
      />
    );
  }
  if (!items || items.length === 0) {
    return (
      <StateView
        state="empty"
        title="Chưa có kết nối MCP nào"
        description="Dịch vụ chưa khai báo MCP server nào. Thêm ở Cấu hình › MCP rồi tải lại."
        action={<Button size="sm" onClick={onOpenSettings}>Mở Cấu hình</Button>}
      />
    );
  }

  return (
    <div className="ui-stack">
      <div className="ui-row">
        <h2 className="ui-heading">Tiện ích</h2>
        <span className="ui-row__meta">{items.length} kết nối</span>
        <span className="app-topbar__spacer" />
        <Button size="sm" onClick={retry}>
          Tải lại
        </Button>
        <Button size="sm" onClick={onOpenSettings}>
          Mở Cấu hình
        </Button>
      </div>
      <Table>
        <caption className="ui-note">Kết nối MCP mà dịch vụ đang giữ</caption>
        <thead>
          <tr>
            <th scope="col">Tên</th>
            <th scope="col">Mã</th>
            <th scope="col">Trạng thái</th>
            <th scope="col">Công cụ</th>
            <th scope="col">Ghi chú</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td className="ui-table__truncate" title={item.name}>
                {item.name}
              </td>
              <td className="ui-mono ui-table__truncate" title={item.id}>
                {item.id}
              </td>
              <td>
                <Badge size="sm" tone={item.state === "error" ? "danger" : "neutral"}>
                  {MCP_STATE_LABEL[item.state] ?? item.state}
                </Badge>
                {item.enabled ? null : <span className="ui-row__meta"> (tắt)</span>}
              </td>
              <td>{item.tools_count}</td>
              <td className="ui-table__truncate" title={item.last_error ?? item.reason ?? ""}>
                {item.last_error ?? item.reason ?? item.level ?? "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
}
