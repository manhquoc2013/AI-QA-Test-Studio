import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Button, Dialog, Field, StateView, Table, TextInput } from "../ui";
import { getJson } from "../api/http";
import { createProject } from "../api/runs";

export const PROJECT_STORAGE_KEY = "aiqa.project";

/**
 * Fired on success so the shell reloads the project's data without the switcher
 * having to own it: `storage` does not fire in the window that wrote it.
 */
export const PROJECT_CHANGED_EVENT = "aiqa:project-changed";

export function announceProject(id: string | null): void {
  try {
    window.dispatchEvent(new CustomEvent(PROJECT_CHANGED_EVENT, { detail: { id } }));
  } catch {
    // A blocked dispatch only costs the live refresh; storage still holds the id.
  }
}

export interface ProjectRow {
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

/** Drop a stored selection the server no longer lists (H-06 stale project id). */
export function forgetStoredProject(): void {
  try {
    window.localStorage.removeItem(PROJECT_STORAGE_KEY);
  } catch {
    // Nothing to clear when storage is blocked.
  }
}

/** `GET /projects` — shared by App's stale-id check and the switcher list. */
export async function loadProjectRows(): Promise<ProjectRow[]> {
  const data = await getJson<{ items: ProjectRow[] }>("/projects");
  return data.items;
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
  const [draftName, setDraftName] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const selectedIdRef = useRef(selectedId);
  selectedIdRef.current = selectedId;

  const selected = rows?.find((row) => row.id === selectedId) ?? null;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const items = await loadProjectRows();
      setRows(items);
      // Validate the chosen/stored id against what the server still lists:
      // a deleted or foreign id is cleared instead of shown as selected.
      const current = selectedIdRef.current ?? readStoredProject();
      if (current && !items.some((row) => row.id === current)) {
        selectedIdRef.current = null;
        setSelectedId(null);
        forgetStoredProject();
        announceProject(null);
      } else if (current && current !== selectedIdRef.current) {
        selectedIdRef.current = current;
        setSelectedId(current);
      }
    } catch (cause) {
      const detail = cause instanceof Error ? cause.message : "";
      setError(
        `Không đọc được danh sách dự án${detail ? ` (${detail})` : ""}. Kiểm tra orchestrator đang chạy và token của phiên.`,
      );
    } finally {
      setLoading(false);
    }
  }, []);

  // Load the catalog on mount so a persisted selection shows its name without
  // waiting for the dialog to be opened.
  useEffect(() => {
    void load();
  }, [load]);

  // Keep the chip in lockstep when the shell rejects an id this control
  // announced (for example a project deleted between list and pick).
  useEffect(() => {
    const onChanged = (event: Event) => {
      const detail = (event as CustomEvent<{ id?: string | null }>).detail;
      const next = detail && typeof detail.id === "string" ? detail.id : null;
      selectedIdRef.current = next;
      setSelectedId(next);
    };
    window.addEventListener(PROJECT_CHANGED_EVENT, onChanged);
    return () => window.removeEventListener(PROJECT_CHANGED_EVENT, onChanged);
  }, []);

  const openDialog = () => {
    setOpen(true);
    void load();
  };

  const closeDialog = useCallback(() => setOpen(false), []);

  const choose = (id: string) => {
    selectedIdRef.current = id;
    setSelectedId(id);
    storeProject(id);
    announceProject(id);
    setOpen(false);
  };

  const submitCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const name = draftName.trim();
    if (!name) {
      setCreateError("Tên dự án không được để trống.");
      return;
    }
    setCreating(true);
    setCreateError(null);
    try {
      const created = await createProject(name);
      setRows((prev) =>
        prev ? [...prev.filter((row) => row.id !== created.id), created] : [created],
      );
      setDraftName("");
      choose(created.id);
      // Refresh from the server too: the optimistic row only keeps this launch honest.
      void load();
    } catch (cause) {
      setCreateError(cause instanceof Error ? cause.message : "Không tạo được dự án.");
    } finally {
      setCreating(false);
    }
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
        onClose={closeDialog}
        title="Chọn dự án"
        description="Tạo dự án mới, hoặc chọn một dự án đã có."
      >
        <form className="ui-stack" aria-label="Tạo dự án mới" onSubmit={submitCreate}>
          <Field
            label="Tên dự án"
            htmlFor="project-create-name"
            hint="Mã dự án do dịch vụ sinh; tên dùng để hiển thị và tìm lại."
            error={createError ?? undefined}
          >
            <TextInput
              id="project-create-name"
              value={draftName}
              onChange={(e) => setDraftName(e.target.value)}
              placeholder="Ví dụ: Cổng thanh toán"
              autoComplete="off"
              disabled={creating}
            />
          </Field>
          <div className="ui-actions">
            <Button type="submit" variant="primary" size="sm" disabled={creating}>
              {creating ? "Đang tạo…" : "Tạo dự án"}
            </Button>
          </div>
        </form>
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
            description="Workspace này chưa có dự án nào. Nhập tên ở trên rồi bấm Tạo dự án."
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
