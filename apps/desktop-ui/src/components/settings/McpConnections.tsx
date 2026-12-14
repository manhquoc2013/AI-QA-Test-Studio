/**
 * F-064-AC-7 — Settings > MCP.
 *
 * One table over `GET /mcp/connections`: every connection the loader declared
 * plus every record the store carries, with the opt-in switch as the single
 * control. The switch is the only write: `PUT /mcp/connections/{id}` carrying
 * the list's `if_revision`, so a concurrent write answers 409 and the panel
 * re-reads instead of overwriting (M-018 security F-1).
 *
 * The gate itself is server-side (F-064-AC-4): a connection that is enabled but
 * whose manifest digest moved comes back `enabled` with `reason=manifest_changed`
 * and runs nothing. This panel only projects the server's answer — it never
 * decides whether a connection may spawn.
 *
 * WO-M018-ui: primitives come from `src/ui` only, and the endpoint origin/token
 * from the runtime config the workbench already resolves (`src/runtime.ts`);
 * this build has no shared `src/api` module, so the two-route client lives here
 * behind `McpConnectionsClient` and collapses into that module when it lands.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { Badge, Button, StateView, Switch, Table } from "../../ui/index";
import type { BadgeTone } from "../../ui/index";
import { runtimeConfig } from "../../runtime";

/** One row of `GET /mcp/connections` (`mcp_connections_router._item`). */
export interface McpConnectionItem {
  id: string;
  name: string;
  /** Layer the record was read at; null for a declared-but-unstored server. */
  level: string | null;
  enabled: boolean;
  /** Digest the row was pinned to — never rendered, kept for the contract. */
  manifest_sha256: string | null;
  state: string;
  tools_count: number;
  restarts: number;
  reason: string | null;
  last_error: string | null;
  /** The registry's actionable sentence for a failure, when it has one. */
  message?: string | null;
  revision: number;
}

/** A gate decision the server publishes beside the rows. */
export interface McpConnectionRejection {
  id: string;
  decision: string;
  /** Why the gate held it back, in words a person can act on. */
  message?: string;
}

export interface McpConnectionsList {
  items: McpConnectionItem[];
  /** The layer revision the next PUT must CAS against. */
  revision: number;
  etag: string;
  rejected: McpConnectionRejection[];
  /**
   * Legacy: the concurrent bound ADR-012 used to publish. The service stopped
   * sending it when that bound was removed (2026-12-14); kept optional so an
   * older service still renders its note instead of a broken shape.
   */
  capacity?: number;
}

export interface McpConnectionWrite {
  item: McpConnectionItem;
  revision: number;
  etag: string;
  /** True when the gate actually respawned the connection. */
  applied: boolean;
}

/** One step of `GET /mcp/provision` (F-048: uv, tools, node, chromium). */
export interface ProvisionStep {
  id: string;
  label: string;
  state: "pending" | "running" | "done" | "failed";
  detail: string | null;
  /** Bytes fetched so far and the transfer's own total; 0 when unknown. */
  done: number;
  total: number;
}

export interface ProvisionStatus {
  job: string | null;
  state: "idle" | "running" | "done" | "failed";
  steps: ProvisionStep[];
}

export interface McpConnectionsClient {
  list(): Promise<McpConnectionsList>;
  setEnabled(
    id: string,
    enabled: boolean,
    ifRevision: number,
  ): Promise<McpConnectionWrite>;
  /** The live (or last) provisioning job; `idle` when none ever ran. */
  provision(): Promise<ProvisionStatus>;
  startProvision(): Promise<ProvisionStatus>;
  /** Re-run after a failure; finished steps are skipped by artifact. */
  retryProvision(jobId: string): Promise<ProvisionStatus>;
}

export interface McpConnectionsProps {
  /** Injectable seam (tests, a future shared api client); defaults to HTTP. */
  client?: McpConnectionsClient;
}

/** A refusal the panel reports verbatim: status plus the wire `code`. */
export class McpRequestError extends Error {
  readonly status: number;
  readonly code: string | null;

  constructor(status: number, code: string | null) {
    super(code ? `${code} (HTTP ${status})` : `HTTP ${status}`);
    this.name = "McpRequestError";
    this.status = status;
    this.code = code;
  }
}

// Both maps are closed: the server's reason vocabulary is
// opt_in_required | manifest_changed | condition_unmet | restart_cap (+ the
// registry's live reason) and the state is declared | stopped | starting |
// running | failed. An unknown value falls through to its raw code rather than
// being swallowed.
const STATE_BADGE: Record<string, { label: string; tone: BadgeTone }> = {
  running: { label: "Đang chạy", tone: "success" },
  starting: { label: "Đang khởi động", tone: "info" },
  restarting: { label: "Đang khởi động lại", tone: "info" },
  unhealthy: { label: "Không khoẻ", tone: "warning" },
  failed: { label: "Lỗi", tone: "danger" },
  stopped: { label: "Đã tắt", tone: "neutral" },
  declared: { label: "Chưa chạy", tone: "neutral" },
};

const REASON_BADGE: Record<string, { label: string; tone: BadgeTone }> = {
  opt_in_required: { label: "Chưa chấp thuận", tone: "warning" },
  manifest_changed: { label: "Manifest đã đổi", tone: "warning" },
  condition_unmet: { label: "Điều kiện chưa thoả", tone: "warning" },
  restart_cap: { label: "Đạt giới hạn khởi động lại", tone: "danger" },
  spawn_failed: { label: "Khởi động thất bại", tone: "danger" },
  command_missing: { label: "Thiếu lệnh khởi động", tone: "danger" },
  over_capacity: { label: "Đã đủ server đang chạy", tone: "warning" },
  not_started: { label: "Chưa khởi động", tone: "neutral" },
  not_loaded: { label: "Không có trong loader", tone: "neutral" },
};

function stateBadge(state: string): { label: string; tone: BadgeTone } {
  return STATE_BADGE[state] ?? { label: state, tone: "neutral" };
}

// The provisioning step vocabulary is closed: pending | running | done | failed.
const PROVISION_BADGE: Record<string, { label: string; tone: BadgeTone }> = {
  idle: { label: "Chưa cài", tone: "neutral" },
  pending: { label: "Chờ", tone: "neutral" },
  running: { label: "Đang tải", tone: "info" },
  done: { label: "Xong", tone: "success" },
  failed: { label: "Lỗi", tone: "danger" },
};

function reasonBadge(reason: string): { label: string; tone: BadgeTone } {
  return REASON_BADGE[reason] ?? { label: reason, tone: "neutral" };
}

function describeError(error: unknown): string {
  if (error instanceof McpRequestError) {
    if (error.status === 0) {
      return "Không kết nối được orchestrator — kiểm tra service rồi thử lại.";
    }
    if (error.status === 401) {
      return "Chưa xác thực với orchestrator (401) — token TM-1 thiếu hoặc sai.";
    }
    if (error.status === 403) {
      return "Bị từ chối (403) — ngoài phạm vi được phép.";
    }
    if (error.status === 409) {
      return "Bản ghi vừa đổi ở nơi khác — danh sách đang được tải lại.";
    }
    if (error.status === 422) {
      return `Yêu cầu bị từ chối (422${error.code ? ` · ${error.code}` : ""}).`;
    }
    return `Orchestrator trả ${error.status}${error.code ? ` · ${error.code}` : ""}.`;
  }
  return error instanceof Error ? error.message : "Lỗi không xác định.";
}

async function wireCode(response: Response): Promise<string | null> {
  try {
    const body = (await response.json()) as { detail?: { code?: unknown } };
    const code = body?.detail?.code;
    return typeof code === "string" ? code : null;
  } catch {
    return null;
  }
}

/**
 * The two routes over the orchestrator port, with the TM-1 bearer token the
 * runtime already carries. `scope` stays at the default `global` layer (the
 * route's `resolve_scope` default); the body carries only the keys the route
 * accepts — adding `scope` there is a 422 `unknown_field` (F-064-AC-1).
 */
export function createHttpMcpConnectionsClient(): McpConnectionsClient {
  const config = runtimeConfig();
  const origin = `http://127.0.0.1:${config.port}`;
  const auth: Record<string, string> = config.token
    ? { Authorization: `Bearer ${config.token}` }
    : {};

  async function request<T>(path: string, init: RequestInit): Promise<T> {
    let response: Response;
    try {
      response = await fetch(`${origin}${path}`, {
        ...init,
        // A redirect means the request left the local service: refuse it rather
        // than replay the bearer token at wherever it points.
        redirect: "error",
        headers: {
          ...auth,
          ...(init.body ? { "Content-Type": "application/json" } : {}),
        },
      });
    } catch {
      throw new McpRequestError(0, "network_unreachable");
    }
    if (!response.ok) {
      throw new McpRequestError(response.status, await wireCode(response));
    }
    return (await response.json()) as T;
  }

  return {
    list: () =>
      request<McpConnectionsList>(
        "/mcp/connections?scope=global&scope_id=",
        { method: "GET" },
      ),
    setEnabled: (id, enabled, ifRevision) =>
      request<McpConnectionWrite>(`/mcp/connections/${encodeURIComponent(id)}`, {
        method: "PUT",
        body: JSON.stringify({ enabled, if_revision: ifRevision }),
      }),
    provision: () => request<ProvisionStatus>("/mcp/provision", { method: "GET" }),
    startProvision: () =>
      request<ProvisionStatus>("/mcp/provision", { method: "POST" }),
    retryProvision: (jobId) =>
      request<ProvisionStatus>(
        `/mcp/provision/${encodeURIComponent(jobId)}/retry`,
        { method: "POST" },
      ),
  };
}

export function McpConnections({ client }: McpConnectionsProps = {}) {
  const api = useMemo(
    () => client ?? createHttpMcpConnectionsClient(),
    [client],
  );
  const [list, setList] = useState<McpConnectionsList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  // biome-ignore lint/correctness/useExhaustiveDependencies: `reloadKey` is the re-fetch trigger, not a read.
  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    api
      .list()
      .then((next) => {
        if (alive) setList(next);
      })
      .catch((err: unknown) => {
        if (alive) setError(describeError(err));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [api, reloadKey]);

  const toggle = useCallback(
    async (row: McpConnectionItem, enabled: boolean) => {
      // The CAS cursor is the list's revision: every row was read at that layer
      // revision, and a row-level value would drift for a declared-only server.
      const ifRevision = list?.revision ?? row.revision;
      setPendingId(row.id);
      setNote("");
      try {
        const result = await api.setEnabled(row.id, enabled, ifRevision);
        setList((current) =>
          current === null
            ? current
            : {
                ...current,
                revision: result.revision,
                etag: result.etag,
                items: current.items.map((item) =>
                  item.id === result.item.id ? result.item : item,
                ),
              },
        );
        setNote(
          enabled
            ? result.applied
              ? `Đã bật ${row.name}.`
              : `Đã lưu lựa chọn cho ${row.name}; server chưa chạy (xem cột Trạng thái).`
            : `Đã tắt ${row.name}.`,
        );
      } catch (err: unknown) {
        setNote(describeError(err));
        if (err instanceof McpRequestError && err.status === 409) {
          setReloadKey((key) => key + 1);
        }
      } finally {
        setPendingId(null);
      }
    },
    [api, list],
  );

  const [provision, setProvision] = useState<ProvisionStatus | null>(null);
  const [provisionBusy, setProvisionBusy] = useState(false);

  // The job runs server-side, so a reopened panel must show the live one; poll
  // only while it moves, and stop the moment it settles.
  useEffect(() => {
    let alive = true;
    const read = () => {
      api
        .provision()
        .then((next) => {
          if (alive) setProvision(next);
        })
        .catch(() => {
          // An older service has no /mcp/provision; the button's own call then
          // reports the real reason instead of pretending the job is absent.
        });
    };
    read();
    if (provision?.state !== "running") {
      return () => {
        alive = false;
      };
    }
    const timer = setInterval(read, 2000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [api, provision?.state]);

  const runProvision = useCallback(
    async (jobId?: string) => {
      setProvisionBusy(true);
      setNote("");
      try {
        const next = jobId
          ? await api.retryProvision(jobId)
          : await api.startProvision();
        setProvision(next);
        setNote(
          next.state === "running"
            ? "Đang tải thành phần MCP — tiến trình ở bên dưới."
            : "",
        );
      } catch (err: unknown) {
        setNote(describeError(err));
      } finally {
        setProvisionBusy(false);
      }
    },
    [api],
  );

  const rows = list?.items ?? [];
  const provisionBadge =
    provision === null
      ? (PROVISION_BADGE.idle ?? { label: "Chưa cài", tone: "neutral" })
      : (PROVISION_BADGE[provision.state] ?? {
          label: provision.state,
          tone: "neutral" as BadgeTone,
        });
  // `bundled` is the two app-owned servers, not a refusal — hide it so the
  // "held back" list only carries decisions an operator can act on.
  const heldBack = (list?.rejected ?? []).filter(
    (row) => row.decision !== "bundled",
  );

  return (
    <div className="settings-stack">
      <div className="settings-row">
        <h3 className="settings-content__title">MCP</h3>
        {list ? (
          <Badge tone="neutral" size="sm">
            {rows.length} kết nối
          </Badge>
        ) : null}
        <Button
          size="sm"
          variant="ghost"
          style={{ marginLeft: "auto" }}
          disabled={loading}
          onClick={() => setReloadKey((key) => key + 1)}
        >
          Tải lại
        </Button>
      </div>

      <p className="settings-note">
        Bật một kết nối là chấp thuận đúng manifest đang pin (digest do server
        ghi). Manifest đổi thì lựa chọn cũ hết hiệu lực và phải chấp thuận lại.
      </p>

      {list?.capacity ? (
        <p className="settings-note">
          Tối đa {list.capacity} server chạy cùng lúc — server vượt hạn mức đứng
          ở “Chưa khởi động”; tắt bớt một server đang chạy rồi bật lại.
        </p>
      ) : null}

      <div className="settings-row">
        <h4 className="settings-content__title">Thành phần MCP</h4>
        <Badge tone={provisionBadge.tone} size="sm">
          {provisionBadge.label}
        </Badge>
        <Button
          size="sm"
          style={{ marginLeft: "auto" }}
          disabled={provisionBusy || provision?.state === "running"}
          onClick={() =>
            void runProvision(
              provision?.state === "failed"
                ? (provision.job ?? undefined)
                : undefined,
            )
          }
        >
          {provision !== null && provision.state !== "idle"
            ? "Tải lại thành phần"
            : "Cài thành phần MCP"}
        </Button>
      </div>

      <p className="settings-note">
        uv, gói Python (markitdown, browser-use), Node với hai server MCP và
        Chromium cho Playwright được tải khi bấm nút. Mất mạng thì bấm lại; bước
        đã xong được giữ nguyên, không tải lại từ đầu.
      </p>

      {provision !== null && provision.steps.length > 0 ? (
        <ul className="ui-list" aria-label="Tiến trình thành phần MCP">
          {provision.steps.map((step) => {
            const percent =
              step.total > 0
                ? Math.min(100, Math.round((step.done / step.total) * 100))
                : null;
            const badge = PROVISION_BADGE[step.state] ?? {
              label: step.state,
              tone: "neutral" as BadgeTone,
            };
            return (
              <li key={step.id} className="ui-list__item settings-stack">
                <div className="ui-actions">
                  <span className="ui-text-sm">{step.label}</span>
                  <Badge tone={badge.tone} size="sm">
                    {badge.label}
                  </Badge>
                  {percent !== null ? (
                    <span className="ui-text-sm ui-text-3">{percent}%</span>
                  ) : null}
                </div>
                <div
                  role="progressbar"
                  aria-label={step.label}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={percent ?? 0}
                  style={{
                    height: "var(--theme-space-1)",
                    borderRadius: "var(--theme-radius-pill)",
                    background: "var(--theme-bg-inset)",
                    overflow: "hidden",
                  }}
                >
                  <span
                    style={{
                      display: "block",
                      height: "100%",
                      width: `${percent ?? 0}%`,
                      background: "var(--theme-accent)",
                      transition:
                        "width var(--theme-dur-base) var(--theme-ease)",
                    }}
                  />
                </div>
                {step.detail ? (
                  <span className="ui-text-sm ui-text-3">{step.detail}</span>
                ) : null}
              </li>
            );
          })}
        </ul>
      ) : null}

      {loading && list === null ? (
        <StateView state="loading" title="Đang tải kết nối MCP" />
      ) : null}

      {error !== null && list === null ? (
        <StateView
          state="error"
          title="Không tải được danh sách MCP"
          description={error}
          action={
            <Button size="sm" onClick={() => setReloadKey((key) => key + 1)}>
              Thử lại
            </Button>
          }
        />
      ) : null}

      {list !== null && rows.length === 0 ? (
        <StateView
          state="empty"
          title="Chưa có MCP server nào"
          description="Loader chưa khai báo server nào cho workspace này."
        />
      ) : null}

      {rows.length > 0 ? (
        <Table aria-label="Kết nối MCP">
          <thead>
            <tr>
              <th scope="col">Server</th>
              <th scope="col">Trạng thái</th>
              <th scope="col">Công cụ</th>
              <th scope="col">Chạy</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const state = stateBadge(row.state);
              const reason = row.reason === null ? null : reasonBadge(row.reason);
              return (
                <tr key={row.id}>
                  <td>
                    <div className="ui-stack">
                      <strong className="ui-row__main">{row.name}</strong>
                      <span className="ui-text-sm ui-text-3 ui-mono">
                        {row.id}
                      </span>
                      {row.level ? (
                        <span className="ui-text-sm ui-text-3">{row.level}</span>
                      ) : null}
                    </div>
                  </td>
                  <td>
                    <div className="ui-actions">
                      <Badge tone={state.tone} dot>
                        {state.label}
                      </Badge>
                      {reason && row.reason ? (
                        <Badge tone={reason.tone} size="sm" title={row.reason}>
                          {reason.label}
                        </Badge>
                      ) : null}
                    </div>
                    {row.last_error ? (
                      <p
                        className="ui-text-sm ui-text-3 ui-mono ui-table__truncate"
                        title={row.last_error}
                      >
                        {row.last_error}
                      </p>
                    ) : null}
                    {row.message ? (
                      <p className="ui-text-sm ui-text-3">{row.message}</p>
                    ) : null}
                  </td>
                  <td className="ui-text-sm">{row.tools_count}</td>
                  <td>
                    <div className="ui-stack">
                      <Switch
                        checked={row.enabled}
                        ariaLabel={`Chạy ${row.name}`}
                        disabled={pendingId !== null}
                        onChange={(next) => {
                          void toggle(row, next);
                        }}
                      />
                      {row.restarts > 0 ? (
                        <span className="ui-text-sm ui-text-3">
                          {row.restarts} lần khởi động lại
                        </span>
                      ) : null}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </Table>
      ) : null}

      {error !== null && list !== null ? (
        <p className="settings-note" role="alert">
          {error}
        </p>
      ) : null}

      {note ? (
        <p className="settings-note" role="status">
          {note}
        </p>
      ) : null}

      {heldBack.length > 0 ? (
        <div className="ui-stack">
          <p className="settings-note">
            Gate giữ lại {heldBack.length} kết nối (chưa chạy):
          </p>
          <ul className="ui-list">
            {heldBack.map((row) => {
              const reason = reasonBadge(row.decision);
              return (
                <li key={row.id} className="ui-list__item">
                  <span className="ui-mono ui-text-sm">{row.id}</span>
                  <Badge tone={reason.tone} size="sm" title={row.decision}>
                    {reason.label}
                  </Badge>
                  {row.message ? (
                    <span className="ui-text-sm ui-text-3">{row.message}</span>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
