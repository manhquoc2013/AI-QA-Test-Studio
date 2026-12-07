import type { EvidenceItem } from "../../types/sop";

interface EvidenceTabProps {
  items: EvidenceItem[];
  runId: string | null;
}

/**
 * Middle pane tab 3: Evidence (F-023 AC-3).
 * Lists collected evidence (screenshots, snapshots, cleaned logs) for the
 * current run (§10.2 qa-runner-mcp collect_evidence).
 */
export function EvidenceTab({ items, runId }: EvidenceTabProps) {
  if (items.length === 0) {
    return (
      <div style={panelStyle}>
        <p role="status" style={{ color: "#666" }}>
          {runId
            ? "Run này chưa có bằng chứng nào được thu thập."
            : "Chưa có run nào. Bằng chứng (screenshot, snapshot, log) xuất hiện sau khi chạy test."}
        </p>
      </div>
    );
  }

  return (
    <section style={panelStyle} aria-label="Evidence">
      <h2 style={{ fontSize: 15, margin: "0 0 8px" }}>
        Bằng chứng {runId ? `— run ${runId}` : ""}
      </h2>
      <ul style={{ margin: 0, padding: 0, listStyle: "none" }}>
        {items.map((item, i) => (
          <li
            key={`${item.run_id}-${item.case_id}-${i}`}
            style={{
              display: "flex",
              gap: 8,
              alignItems: "baseline",
              padding: "6px 0",
              borderBottom: "1px solid #eee",
            }}
          >
            <span
              style={{
                fontSize: 11,
                border: "1px solid #999",
                borderRadius: 4,
                padding: "0 4px",
                flexShrink: 0,
              }}
            >
              {item.kind}
            </span>
            <span style={{ fontSize: 13, minWidth: 0, overflowWrap: "anywhere" }}>
              {item.path}
            </span>
            <span style={{ fontSize: 11, color: "#666", flexShrink: 0 }}>
              {item.case_id}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

const panelStyle: React.CSSProperties = {
  padding: 16,
  overflowY: "auto",
  height: "100%",
  boxSizing: "border-box",
};