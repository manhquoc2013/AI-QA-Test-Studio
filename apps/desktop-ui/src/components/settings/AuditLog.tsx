import { useCallback, useEffect, useState } from "react";
import { Button, Card, StateView, Table } from "../../ui";
import { fetchAudit, type AuditEntry } from "../../api/settings";

const PAGE_SIZE = 20;
/** F-072 AC-18 — the cursor-paged read this tab owns. */
const AUDIT_PATH = "/settings/audit";

/** Wire body of one page: newest first, the cursor rides in `next_before`. */
export interface AuditPayload {
  items?: AuditEntry[];
  next_before?: number | null;
}

/**
 * F-072 AC-18 — the append-only settings log.
 *
 * Paging is cursor-based (`next_before`), never offset: a row written while the
 * operator reads must not shift the page under them. Secret values are already
 * masked by the store, so the log renders what the service returned.
 */
export function AuditLog() {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [nextBefore, setNextBefore] = useState<number | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState("");

  const load = useCallback(async (before: number | null) => {
    if (before === null) setState("loading");
    setError("");
    try {
      const page = await fetchAudit(AUDIT_PATH, { before, limit: PAGE_SIZE });
      setEntries((current) => (before === null ? page.items : [...current, ...page.items]));
      setNextBefore(page.nextBefore);
      setState("ready");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
      setState("error");
    }
  }, []);

  useEffect(() => {
    void load(null);
  }, [load]);

  if (state === "loading") {
    return <StateView state="loading" title="Đang đọc nhật ký cấu hình…" />;
  }

  if (state === "error") {
    return (
      <StateView
        state="error"
        title="Không đọc được nhật ký"
        description={error}
        action={
          <Button type="button" variant="secondary" size="sm" onClick={() => void load(null)}>
            Thử lại
          </Button>
        }
      />
    );
  }

  if (entries.length === 0) {
    return (
      <StateView
        state="empty"
        title="Chưa có thay đổi nào"
        description="Mọi lần ghi cấu hình đều được ghi vào nhật ký này."
      />
    );
  }

  return (
    <section className="settings-section" aria-label="Nhật ký cấu hình">
      <div className="settings-stack">
        <Card title="Nhật ký cấu hình" bodyPadding="flush">
          <Table>
            <thead>
              <tr>
                <th scope="col">Khoá</th>
                <th scope="col">Phạm vi</th>
                <th scope="col">Người thực hiện</th>
                <th scope="col">Bản</th>
                <th scope="col">Lúc</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td>{entry.key}</td>
                  <td>{entry.scopeId ? `${entry.scope} · ${entry.scopeId}` : entry.scope}</td>
                  <td>{entry.actor}</td>
                  <td>{entry.revision}</td>
                  <td>{entry.at}</td>
                </tr>
              ))}
            </tbody>
          </Table>
        </Card>

        {nextBefore !== null ? (
          <div className="settings-savebar">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => void load(nextBefore)}
            >
              Tải thêm
            </Button>
          </div>
        ) : null}
      </div>
    </section>
  );
}
