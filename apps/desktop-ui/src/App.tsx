import { useEffect, useRef, useState } from "react";
import { TestTree } from "./components/explorer/TestTree";
import { IsoCaseForm } from "./components/workspace/IsoCaseForm";
import { ScriptDiffViewer } from "./components/workspace/ScriptDiffViewer";
import { EvidenceTab } from "./components/workspace/EvidenceTab";
import {
  AgentStreamPanel,
  type StreamEntry,
} from "./components/agents/AgentStreamPanel";
import { QuickChatBox } from "./components/agents/QuickChatBox";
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

/**
 * 3-column desktop shell locked to 100vh (F-023 AC-1..AC-4): left Test
 * Explorer, middle tabbed Workspace, right Agent Stream + Quick Chat.
 * Each column scrolls independently; no nested mixed-scroll region (AC-6).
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

  return (
    <div
      style={{
        height: "100vh",
        display: "grid",
        gridTemplateColumns: "280px 1fr 340px",
        overflow: "hidden",
        fontFamily: "system-ui, sans-serif",
        color: "#1f2328",
        background: "white",
      }}
    >
      {/* Left: Test Explorer — scrolls on its own (AC-1, AC-2, AC-6) */}
      <aside
        style={{
          borderRight: "1px solid #ddd",
          overflowY: "auto",
          minHeight: 0,
        }}
      >
        <TestTree artifact={artifact} onSelectCase={setSelectedCase} />
      </aside>

      {/* Middle: Workspace with tab switching (AC-3, AC-6) */}
      <main
        style={{
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
          overflow: "hidden",
        }}
      >
        <div
          role="tablist"
          aria-label="Workspace"
          style={{
            display: "flex",
            gap: 4,
            padding: "8px 12px 0",
            borderBottom: "1px solid #ddd",
            flexShrink: 0,
          }}
        >
          {(Object.keys(TAB_LABELS) as WorkspaceTab[]).map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              id={`workspace-tab-${tab}`}
              aria-selected={activeTab === tab}
              aria-controls={`workspace-panel-${tab}`}
              onClick={() => setActiveTab(tab)}
              style={{
                padding: "6px 12px",
                border: "1px solid #ddd",
                borderBottom: "none",
                borderRadius: "6px 6px 0 0",
                background: activeTab === tab ? "white" : "#f6f8fa",
                cursor: "pointer",
                fontSize: 13,
              }}
            >
              {TAB_LABELS[tab]}
            </button>
          ))}
        </div>
        <div
          role="tabpanel"
          id={`workspace-panel-${activeTab}`}
          aria-labelledby={`workspace-tab-${activeTab}`}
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
      <aside
        style={{
          borderLeft: "1px solid #ddd",
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            padding: "6px 12px",
            fontSize: 11,
            color: connectionState === "open" ? "#1a7f37" : "#9a6700",
            borderBottom: "1px solid #ddd",
            flexShrink: 0,
          }}
        >
          Orchestrator: {connectionState}
        </div>
        <AgentStreamPanel entries={stream} />
        <QuickChatBox
          onSend={(message) =>
            send(JSON.stringify({ event: "chat.message", text: message }))
          }
          disabled={connectionState !== "open"}
        />
      </aside>
    </div>
  );
}