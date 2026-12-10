import { useState } from "react";
import type { AgentStatus, AgentStatusPayload } from "../../types/sop";
import { Badge, Button, StateView } from "../../ui";
import type { BadgeTone } from "../../ui";

export interface StreamEntry extends AgentStatusPayload {
  id: number;
}

interface AgentStreamPanelProps {
  entries: StreamEntry[];
}

/**
 * Status → badge tone. The colour itself lives in tokens.css; this map only
 * names the role pair (F-070: no hex outside tokens.css).
 */
const STATUS_TONE: Record<AgentStatus, BadgeTone> = {
  IDLE: "neutral",
  THINKING: "info",
  CALLING_TOOL: "accent",
  HEALING: "warning",
  WAITING_APPROVAL: "danger",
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
      className="ui-panel ui-panel--bottom-rule"
      style={{ flex: collapsed ? "0 0 auto" : "1 1 0" }}
    >
      <div className="ui-panel__head">
        <strong className="ui-panel__title">Agent Stream</strong>
        <Button
          size="sm"
          variant="ghost"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((c) => !c)}
        >
          {collapsed ? "Hiện" : "Ẩn"}
        </Button>
      </div>
      {!collapsed && (
        <ul
          role="log"
          aria-live="polite"
          className="ui-list"
          style={{
            overflowY: "auto",
            flex: 1,
            minHeight: 0,
          }}
        >
          {entries.length === 0 ? (
            <li className="ui-list__empty">
              <StateView
                state="empty"
                description="Chưa có hoạt động của agent trong phiên này."
              />
            </li>
          ) : (
            entries.map((entry) => (
              <li key={entry.id} className="ui-list__item ui-list__item--stack">
                <div className="ui-row">
                  <Badge size="sm" tone={STATUS_TONE[entry.status]}>
                    {entry.status}
                  </Badge>
                  <strong className="ui-row__main">{entry.agent_name}</strong>
                </div>
                <div className="ui-text-sm ui-text-2">{entry.message}</div>
              </li>
            ))
          )}
        </ul>
      )}
    </section>
  );
}
