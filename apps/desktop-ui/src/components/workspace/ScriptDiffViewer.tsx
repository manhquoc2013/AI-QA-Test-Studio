interface ScriptDiffViewerProps {
  filePath: string | null;
  unifiedDiff: string | null;
  onApprove?: () => void;
  onReject?: () => void;
}

/**
 * Middle pane tab 2: Automation & Diff side-by-side viewer (F-023 AC-3).
 * Renders a healing unified diff with approve/reject actions (§10.1
 * healing.diff_ready approval flow).
 */
export function ScriptDiffViewer({
  filePath,
  unifiedDiff,
  onApprove,
  onReject,
}: ScriptDiffViewerProps) {
  if (!filePath || !unifiedDiff) {
    return (
      <div style={panelStyle}>
        <p role="status" style={{ color: "#666" }}>
          Chưa có diff nào chờ duyệt. Diff xuất hiện khi RunnerHealerAgent đạt
          ngưỡng tin cậy &gt;= 0.85.
        </p>
      </div>
    );
  }

  const lines = unifiedDiff.split("\n");

  return (
    <section style={panelStyle} aria-label={`Diff ${filePath}`}>
      <h2 style={{ fontSize: 15, margin: "0 0 8px" }}>{filePath}</h2>
      <pre
        style={{
          ...preStyle,
          maxHeight: "60%",
          fontSize: 12,
          lineHeight: 1.4,
        }}
      >
        {lines.map((line, i) => (
          <div
            key={i}
            style={{
              color: line.startsWith("+")
                ? "#1a7f37"
                : line.startsWith("-")
                  ? "#cf222e"
                  : undefined,
            }}
          >
            {line || " "}
          </div>
        ))}
      </pre>
      <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
        <button type="button" onClick={onApprove} style={approveStyle}>
          Duyệt và áp dụng
        </button>
        <button type="button" onClick={onReject} style={rejectStyle}>
          Từ chối
        </button>
      </div>
    </section>
  );
}

const panelStyle: React.CSSProperties = {
  padding: 16,
  overflowY: "auto",
  height: "100%",
  boxSizing: "border-box",
  display: "flex",
  flexDirection: "column",
};

const preStyle: React.CSSProperties = {
  background: "#f6f8fa",
  border: "1px solid #ddd",
  padding: 10,
  overflow: "auto",
  margin: 0,
  flexShrink: 0,
};

const approveStyle: React.CSSProperties = {
  padding: "6px 14px",
  background: "#1a7f37",
  color: "white",
  border: "none",
  borderRadius: 6,
  cursor: "pointer",
};

const rejectStyle: React.CSSProperties = {
  padding: "6px 14px",
  background: "white",
  color: "#cf222e",
  border: "1px solid #cf222e",
  borderRadius: 6,
  cursor: "pointer",
};