import type { EvidenceItem } from "../../types/sop";
import { Badge, StateView } from "../../ui";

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
      <div className="ui-pane-scroll">
        <StateView
          state="empty"
          description={
            runId
              ? "Run này chưa có bằng chứng nào được thu thập."
              : "Chưa có run nào. Bằng chứng (screenshot, snapshot, log) xuất hiện sau khi chạy test."
          }
        />
      </div>
    );
  }

  return (
    <section className="ui-pane-scroll" aria-label="Evidence">
      <h2 className="ui-heading">Bằng chứng {runId ? `— run ${runId}` : ""}</h2>
      <ul className="ui-list">
        {items.map((item, i) => (
          <li key={`${item.run_id}-${item.case_id}-${i}`} className="ui-list__item">
            <Badge size="sm" tone="neutral">
              {item.kind}
            </Badge>
            <span className="ui-row__main" title={item.path}>
              {item.path}
            </span>
            <span className="ui-row__meta">{item.case_id}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
