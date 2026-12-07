import { useState } from "react";
import type { AgentStatus, AgentStatusPayload } from "../../types/sop";

export interface StreamEntry extends AgentStatusPayload {
  id: number;
}

interface AgentStreamPanelProps {
  entries: StreamEntry[];
}

const STATUS_COLOR: Record<AgentStatus, string> = {
  IDLE: "#666",
  THINKING: "#0969da",
  CALLING_TOOL: "#8250df",
  HEALING: "#9a6700",
  WAITING_APPROVAL: "#cf222e",
};

/**
 * Right pane (top): multi-agent progress stream (F-023 AC-4).
 * Renders agent.status entries (§10.1) newest-last inside a live region so
 * status changes reach assistive technology.
 */
export function AgentStreamPanel({ entries }: AgentStreamPanelProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <section
      aria-label="Agent Stream"
      style={{
        display: "flex",
        flexDirection: "column",
        minHeight: 0,
        flex: collapsed ? "0 0 auto" : "1 1 0",
        overflow: "hidden",
        borderBottom: "1px solid #ddd",
      }}
    >
      <div
        style={{
          padding: "10px 12px",
          borderBottom: "1px solid #ddd",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexShrink: 0,
        }}
      >
        <strong>Agent Stream</strong>
        <button
          type="button"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((c) => !c)}
          style={{ all: "unset", cursor: "pointer", fontSize: 12, color: "#555" }}
        >
          {collapsed ? "Hiện" : "Ẩn"}
        </button>
      </div>
      {!collapsed && (
        <ul
          role="log"
          aria-live="polite"
          style={{
            margin: 0,
            padding: 0,
            listStyle: "none",
            overflowY: "auto",
            flex: 1,
            minHeight: 0,
          }}
        >
          {entries.length === 0 ? (
            <li style={{ padding: 12, fontSize: 13, color: "#666" }}>
              Chưa có hoạt động của agent trong phiên này.
            </li>
          ) : (
            entries.map((entry) => (
              <li
                key={entry.id}
                style={{
                  padding: "8px 12px",
                  borderBottom: "1px solid #f0f0f0",
                  fontSize: 13,
                }}
              >
                <span
                  style={{
                    fontSize: 11,
                    color: STATUS_COLOR[entry.status],
                    border: `1px solid ${STATUS_COLOR[entry.status]}`,
                    borderRadius: 4,
                    padding: "0 4px",
                    marginRight: 6,
                  }}
                >
                  {entry.status}
                </span>
                <strong>{entry.agent_name}</strong>
                <div style={{ marginTop: 2 }}>{entry.message}</div>
              </li>
            ))
          )}
        </ul>
      )}
    </section>
  );
}