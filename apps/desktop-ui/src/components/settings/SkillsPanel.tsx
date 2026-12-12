/**
 * F-069 skill catalog — the list the Kỹ năng tab shows.
 *
 * The tab used to render only the `skills.*` schema keys, so a person saw three
 * JSON boxes and no skill at all. The catalog is the product's own answer to
 * "what can this agent use": one row per declared skill, its purpose, what it
 * needs, and where it comes from. Declaring is not installing — the note under
 * the table says so, because the service spawns and installs nothing here.
 */
import { useEffect, useState } from "react";
import { Badge, Button, Card, StateView, Table } from "../../ui";
import { fetchCatalogDefaults, type CatalogSkill } from "../../api/catalog";

type Load =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; skills: CatalogSkill[]; note?: string };

export function SkillsPanel() {
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setLoad({ kind: "loading" });
    void fetchCatalogDefaults()
      .then((catalog) => {
        if (!cancelled) {
          setLoad({ kind: "ready", skills: catalog.skills, note: catalog.note });
        }
      })
      .catch((cause: unknown) => {
        if (!cancelled) {
          setLoad({
            kind: "error",
            message:
              cause instanceof Error ? cause.message : "Không đọc được danh mục kỹ năng.",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  return (
    <section className="settings-section" aria-label="Kỹ năng">
      <div className="settings-stack">
        <div className="settings-row">
          <h3 className="settings-content__title">Kỹ năng</h3>
          {load.kind === "ready" && <Badge>{load.skills.length} kỹ năng</Badge>}
        </div>

        {load.kind === "loading" && (
          <StateView
            state="loading"
            title="Đang tải kỹ năng…"
            description="Đọc danh mục kỹ năng đi kèm sản phẩm."
          />
        )}

        {load.kind === "error" && (
          <StateView
            state="error"
            title="Không tải được kỹ năng"
            description={load.message}
            action={
              <Button type="button" variant="ghost" onClick={() => setAttempt((n) => n + 1)}>
                Thử lại
              </Button>
            }
          />
        )}

        {load.kind === "ready" && load.skills.length === 0 && (
          <StateView
            state="empty"
            title="Chưa khai báo kỹ năng nào"
            description="Sản phẩm này không kèm kỹ năng nào trong bản cài hiện tại."
          />
        )}

        {load.kind === "ready" && load.skills.length > 0 && (
          <Card bodyPadding="flush">
            <Table caption="Kỹ năng đi kèm sản phẩm">
              <thead>
                <tr>
                  <th scope="col">Kỹ năng</th>
                  <th scope="col">Dùng để làm gì</th>
                  <th scope="col">Cần thêm</th>
                  <th scope="col">Nguồn</th>
                </tr>
              </thead>
              <tbody>
                {load.skills.map((skill) => (
                  <tr key={skill.id}>
                    <td>
                      <strong>{skill.name}</strong>
                      <div className="settings-hint">{skill.id}</div>
                    </td>
                    <td>{skill.purpose}</td>
                    <td>
                      {skill.requires_mcp && skill.requires_mcp.length > 0
                        ? `MCP: ${skill.requires_mcp.join(", ")}`
                        : "Không cần gì thêm"}
                    </td>
                    <td>
                      {skill.install ? (
                        <code className="settings-mono">{skill.install}</code>
                      ) : (
                        <span>{skill.reference_path ?? skill.scope ?? "đi kèm"}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        )}

        {load.kind === "ready" && (
          <p className="settings-hint">
            {load.note ??
              "Danh mục chỉ để khai báo: chưa kỹ năng nào được cài và chưa server nào được chạy."}
          </p>
        )}
      </div>
    </section>
  );
}
