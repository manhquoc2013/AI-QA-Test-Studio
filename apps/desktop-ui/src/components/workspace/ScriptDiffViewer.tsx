import { Button, StateView } from "../../ui";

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
      <div className="ui-pane-scroll">
        <StateView
          state="empty"
          description="Chưa có diff nào chờ duyệt. Diff xuất hiện khi RunnerHealerAgent đạt ngưỡng tin cậy &gt;= 0.85."
        />
      </div>
    );
  }

  const lines = unifiedDiff.split("\n");

  return (
    <section className="ui-pane-scroll ui-stack" aria-label={`Diff ${filePath}`}>
      <h2 className="ui-heading">{filePath}</h2>
      <pre className="ui-code ui-code--scroll">
        {lines.map((line, i) => (
          <div
            key={i}
            className={
              line.startsWith("+")
                ? "ui-diff__add"
                : line.startsWith("-")
                  ? "ui-diff__del"
                  : undefined
            }
          >
            {line || " "}
          </div>
        ))}
      </pre>
      <div className="ui-actions">
        <Button type="button" variant="primary" onClick={onApprove}>
          Duyệt và áp dụng
        </Button>
        <Button type="button" variant="danger" onClick={onReject}>
          Từ chối
        </Button>
      </div>
    </section>
  );
}
