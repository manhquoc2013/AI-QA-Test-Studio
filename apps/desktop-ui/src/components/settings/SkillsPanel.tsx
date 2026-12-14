/**
 * F-069 skill catalog — the list the Kỹ năng tab shows.
 *
 * The tab used to render only the `skills.*` schema keys, so a person saw three
 * JSON boxes and no skill at all. The catalog is the product's own answer to
 * "what can this agent use": one row per skill that ships in the build, its
 * purpose, what it needs, where the manifest sits, and whether the extension
 * loader accepted it — a built-in skill a person cannot see is a skill nobody
 * uses.
 */
import { useEffect, useState } from "react";
import { Badge, Button, Card, StateView, Table } from "../../ui";
import { fetchCatalogDefaults, type CatalogSkill } from "../../api/catalog";

type Load =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; skills: CatalogSkill[]; note?: string };

/** The manifest's own name, which is what a person looks for in the package. */
function sourceFile(source?: string): string {
  if (!source) return "đi kèm bản cài";
  const cut = source.lastIndexOf("/");
  return cut >= 0 ? source.slice(cut + 1) : source;
}

/** The directory it ships in, dimmed under the file name. */
function sourceDir(source?: string): string {
  if (!source) return "";
  const cut = source.lastIndexOf("/");
  return cut >= 0 ? source.slice(0, cut + 1) : "";
}

export function SkillsPanel() {
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  const activeCount = load.kind === "ready" ? load.skills.filter((s) => s.active).length : 0;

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
          {load.kind === "ready" && (
            <div className="ui-actions">
              <Badge>{load.skills.length} kỹ năng</Badge>
              {activeCount > 0 && (
                <Badge tone="success" dot>
                  {activeCount} đang bật
                </Badge>
              )}
            </div>
          )}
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
            title="Bản cài này không kèm kỹ năng nào"
            description="Không có manifest nào trong app/extensions/builtin/skills của bản cài."
          />
        )}

        {load.kind === "ready" && load.skills.length > 0 && (
          <Card bodyPadding="flush" className="ui-table__scroll">
            <Table caption="Kỹ năng đi kèm sản phẩm">
              {/* The name column keeps room for a two-line Vietnamese title and
                  the status column keeps its two badges on one row; without the
                  widths the table gives every column an equal share and the
                  titles crush into one-word stacks. */}
              <colgroup>
                <col style={{ width: "27%" }} />
                <col />
                <col style={{ width: "19%" }} />
                <col style={{ width: "23%" }} />
              </colgroup>
              <thead>
                <tr>
                  <th scope="col">Kỹ năng</th>
                  <th scope="col">Dùng để làm gì</th>
                  <th scope="col">Trạng thái</th>
                  <th scope="col" className="ui-skills__source">
                    Nguồn
                  </th>
                </tr>
              </thead>
              <tbody>
                {load.skills.map((skill) => (
                  <tr key={skill.id}>
                    <td>
                      <strong>{skill.name}</strong>
                      <div className="ui-text-sm ui-text-3">
                        <span className="ui-mono">{skill.manifest_id ?? skill.id}</span>
                        {skill.version ? ` · v${skill.version}` : ""}
                      </div>
                    </td>
                    <td>{skill.purpose}</td>
                    <td>
                      <div className="ui-actions">
                        {skill.builtin !== false && (
                          <Badge tone="info" size="sm">
                            Đóng gói
                          </Badge>
                        )}
                        {skill.active ? (
                          <Badge tone="success" size="sm" dot>
                            Đang bật
                          </Badge>
                        ) : (
                          <Badge tone="warning" size="sm" dot>
                            Chưa nạp
                          </Badge>
                        )}
                      </div>
                      <div className="ui-text-sm ui-text-3">
                        {skill.requires_mcp && skill.requires_mcp.length > 0
                          ? `Cần MCP: ${skill.requires_mcp.join(", ")}`
                          : "Không cần MCP"}
                      </div>
                    </td>
                    <td className="ui-skills__source">
                      {/* File first, directory under it: a 30-character manifest
                          path in one line breaks mid-word in this column. */}
                      <code className="ui-mono ui-text-sm" title={skill.source}>
                        {sourceFile(skill.source)}
                      </code>
                      <div className="ui-text-sm ui-text-3" style={{ overflowWrap: "anywhere" }}>
                        {sourceDir(skill.source)}
                      </div>
                      {skill.install ? (
                        <div className="ui-text-sm ui-text-3">
                          Bản đầy đủ của upstream:{" "}
                          <span className="ui-mono" style={{ overflowWrap: "anywhere" }}>
                            {skill.install}
                          </span>
                        </div>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        )}

        {load.kind === "ready" && (
          <p className="ui-text-sm ui-text-3">
            {load.note ??
              "Kỹ năng đóng gói sẵn trong bản cài và nạp khi dịch vụ khởi động — không cần cài thêm."}
          </p>
        )}
      </div>
    </section>
  );
}
