import { useState } from "react";
import { Button, Dialog, StateView, Table } from "../ui";
import { getJson } from "../api/http";

export const PROJECT_STORAGE_KEY = "aiqa.project";

interface ProjectRow {
  id: string;
  name: string;
}

function readStoredProject(): string | null {
  try {
    return window.localStorage.getItem(PROJECT_STORAGE_KEY);
  } catch {
    return null;
  }
}

function storeProject(id: string): void {
  try {
    window.localStorage.setItem(PROJECT_STORAGE_KEY, id);
  } catch {
    // Selection survives only this launch when storage is blocked.
  }
}

/**
 * F-071 project switcher: the topbar control that replaced the static
 * "Chưa chọn dự án" text.
 *
 * The list is the orchestrator's own `projects` table through
 * `GET /projects` (token-gated like `/settings`), so the control shows what the
 * backend actually holds instead of a hard-coded sample. The chosen id is kept
 * in `localStorage` until a project-scoped store lands with F-072.
 */
export function ProjectSwitcher() {
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<ProjectRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(readStoredProject);

  const selected = rows?.find((row) => row.id === selectedId) ?? null;

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getJson<{ items: ProjectRow[] }>("/projects");
      setRows(data.items);
    } catch (cause) {
      const detail = cause instanceof Error ? cause.message : "";
      setError(
        `Không đọc được danh sách dự án${detail ? ` (${detail})` : ""}. Kiểm tra orchestrator đang chạy và token của phiên.`,
      );
    } finally {
      setLoading(false);
    }
  };

  const openDialog = () => {
    setOpen(true);
    void load();
  };

  const choose = (id: string) => {
    setSelectedId(id);
    storeProject(id);
    setOpen(false);
  };

  return (
    <>
      <button
        type="button"
        className="app-topbar__project app-topbar__project--control"
        aria-haspopup="dialog"
        aria-expanded={open}
        title="Chọn dự án"
        onClick={openDialog}
      >
        <span className="app-topbar__project-name">
          {selected ? selected.name : "Chưa chọn dự án"}
        </span>
        <svg
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          focusable={false}
        >
          <title>Mở danh sách dự án</title>
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="Chọn dự án"
        description="Danh sách đọc từ orchestrator (GET /projects)."
      >
        {loading ? (
          <StateView state="loading" title="Đang tải danh sách dự án…" />
        ) : error ? (
          <StateView
            state="error"
            title="Không đọc được danh sách dự án"
            description={error}
            action={
              <Button size="sm" onClick={() => void load()}>
                Thử lại
              </Button>
            }
          />
        ) : !rows || rows.length === 0 ? (
          <StateView
            state="empty"
            title="Chưa có dự án nào"
            description="Workspace này chưa có dự án nào. Tạo dự án ở khu Dự án rồi mở lại danh sách."
            action={
              <Button size="sm" onClick={() => void load()}>
                Tải lại
              </Button>
            }
          />
        ) : (
          <Table>
            <caption className="ui-note">Dự án trong workspace</caption>
            <thead>
              <tr>
                <th scope="col">Tên</th>
                <th scope="col">Mã</th>
                <th scope="col">
                  <span className="ui-visually-hidden">Chọn</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} aria-selected={row.id === selectedId}>
                  <td>{row.name}</td>
                  <td className="ui-table__truncate">{row.id}</td>
                  <td>
                    {row.id === selectedId ? (
                      <span className="ui-note">Đang chọn</span>
                    ) : (
                      <Button size="sm" onClick={() => choose(row.id)}>
                        Chọn
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Dialog>
    </>
  );
}
