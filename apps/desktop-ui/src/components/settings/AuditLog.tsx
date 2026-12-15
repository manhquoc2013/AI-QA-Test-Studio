import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Card, StateView, Table } from "../../ui";
import { fetchAudit, type AuditEntry } from "../../api/settings";

const PAGE_SIZE = 20;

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
  const [moreError, setMoreError] = useState("");
  const [loadingMore, setLoadingMore] = useState(false);
  // One request at a time: a double-click on Tải thêm must not fetch/append the
  // same cursor twice. Cursors that already answered are remembered too.
  const inFlightRef = useRef(false);
  const loadedCursorsRef = useRef<Set<number>>(new Set());

  const load = useCallback(async (before: number | null) => {
    if (inFlightRef.current) return;
    if (before !== null && loadedCursorsRef.current.has(before)) return;
    inFlightRef.current = true;
    if (before === null) {
      loadedCursorsRef.current.clear();
      setState("loading");
      setError("");
    } else {
      setLoadingMore(true);
      setMoreError("");
    }
    try {
      const page = await fetchAudit("/settings/audit", { before, limit: PAGE_SIZE });
      if (before !== null) loadedCursorsRef.current.add(before);
      setEntries((current) => {
        if (before === null) return page.items;
        const seen = new Set(current.map((entry) => entry.id));
        return [...current, ...page.items.filter((entry) => !seen.has(entry.id))];
      });
      setNextBefore(() => {
        const next = page.nextBefore;
        if (next === null) return null;
        // A cursor that made no progress (or already answered) stops paging.
        if (before !== null && (next === before || loadedCursorsRef.current.has(next))) {
          return null;
        }
        return next;
      });
      setState("ready");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : String(cause);
      if (before === null) {
        setError(message);
        setState("error");
      } else {
        // Load-more failure keeps the rows already shown; the error is inline
        // and the Tải thêm control stays available for a retry.
        setMoreError(message);
      }
    } finally {
      inFlightRef.current = false;
      if (before !== null) setLoadingMore(false);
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
              disabled={loadingMore}
              onClick={() => void load(nextBefore)}
            >
              {loadingMore ? "Đang tải…" : "Tải thêm"}
            </Button>
          </div>
        ) : null}
        {moreError ? (
          <p className="settings-note" role="alert">
            {moreError}
          </p>
        ) : null}
      </div>
    </section>
  );
}
