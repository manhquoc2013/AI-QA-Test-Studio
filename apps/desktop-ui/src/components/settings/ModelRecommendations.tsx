/**
 * F-121 "Gợi ý model" tab: per-role model suggestions with a one-click Duyệt.
 *
 * Reads `GET /models/recommendations` on mount only (BR-19: nothing is written
 * before the click). Duyệt re-reads the binding map, checks the role still
 * points at `from_model` (otherwise the suggestion is stale), swaps only that
 * role's `model` to `to_model` and PUTs the whole map with the revision it read
 * (`if_revision`). A 409/422 rejection never renders the applied note.
 */
import { useEffect, useState } from "react";
import { Button, StateView } from "../../ui";
import {
  fetchBindings,
  fetchModelRecommendations,
  saveBindings,
  type Suggestion,
} from "../../api/models";
import { SettingsConflictError, SettingsValidationError } from "../../api/settings";
import { roleInfo } from "./bindings";

const REASON_LABEL: Record<string, string> = {
  cost: "Chi phí",
  error_rate: "Tỷ lệ lỗi",
  catalog: "Danh mục giá",
};

function messageOf(cause: unknown, fallback: string): string {
  if (cause instanceof Error && cause.message) return cause.message;
  return fallback;
}

function reasonLabel(reason: string): string {
  return REASON_LABEL[reason] ?? reason;
}

type ApproveNote = { key: string; tone: "ok" | "error"; text: string };

/** Identity of one suggestion — a note keyed to it cannot attach to a later one. */
function suggestionKey(suggestion: Suggestion): string {
  return `${suggestion.role}:${suggestion.from_model}:${suggestion.to_model}`;
}

export function ModelRecommendations() {
  const [suggestions, setSuggestions] = useState<Suggestion[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [approvingRole, setApprovingRole] = useState<string | null>(null);
  const [approveNote, setApproveNote] = useState<ApproveNote | null>(null);

  useEffect(() => {
    let alive = true;
    void reloadKey;
    setLoading(true);
    setError(null);
    void (async () => {
      try {
        const result = await fetchModelRecommendations();
        if (!alive) return;
        setSuggestions(Array.isArray(result.suggestions) ? result.suggestions : []);
        setLoading(false);
      } catch (cause) {
        if (!alive) return;
        setSuggestions(null);
        setLoading(false);
        setError(messageOf(cause, "Không tải được gợi ý model."));
      }
    })();
    return () => {
      alive = false;
    };
  }, [reloadKey]);

  const approve = async (suggestion: Suggestion) => {
    if (approvingRole !== null) return;
    const { role, from_model, to_model } = suggestion;
    const key = suggestionKey(suggestion);
    setApprovingRole(role);
    setApproveNote(null);
    try {
      const current = await fetchBindings();
      const existing = current.bindings[role] ?? null;
      if (!existing || existing.model !== from_model) {
        setApproveNote({
          key,
          tone: "error",
          text: `Phân vai của ${roleInfo(role).label} không còn dùng ${from_model} — gợi ý đã cũ, chưa áp dụng. Hãy tải lại.`,
        });
        return;
      }
      const nextBindings = {
        ...current.bindings,
        [role]: { ...existing, model: to_model },
      };
      await saveBindings(nextBindings, current.revision);
      setApproveNote({
        key,
        tone: "ok",
        text: `Đã cập nhật ${roleInfo(role).label} sang ${to_model} và làm mới gợi ý.`,
      });
      setReloadKey((currentKey) => currentKey + 1);
    } catch (cause) {
      let text = messageOf(cause, "Không lưu được phân vai model.");
      if (cause instanceof SettingsConflictError) {
        const winner =
          cause.currentRevision !== null ? ` (bản mới: ${cause.currentRevision})` : "";
        text = `Phân vai vừa đổi bởi phiên khác — 409 stale_revision${winner}. Chưa áp dụng; hãy tải lại rồi thử lại.`;
      } else if (cause instanceof SettingsValidationError) {
        text = `Dịch vụ từ chối giá trị phân vai (422): ${cause.message}`;
      }
      setApproveNote({ key, tone: "error", text });
    } finally {
      setApprovingRole(null);
    }
  };

  /** Manual reload drops any earlier approval note; post-approve reload keeps it. */
  const reload = () => {
    setApproveNote(null);
    setReloadKey((currentKey) => currentKey + 1);
  };

  return (
    <div className="settings-stack">
      <div className="settings-role-header">
        <div className="settings-role-heading">
          <h3 className="settings-role-title">Gợi ý model</h3>
          <p className="settings-note">
            Đề xuất đổi model theo cách các vai trò đã gọi thật. Duyệt một gợi ý
            chỉ đổi đúng model của vai đó và gửi kèm revision đã đọc.
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant="ghost"
          disabled={loading}
          onClick={reload}
        >
          Tải lại
        </Button>
      </div>

      {approveNote ? (
        <p
          key={approveNote.key}
          className={approveNote.tone === "error" ? "settings-note ui-note--danger" : "settings-note"}
          role={approveNote.tone === "error" ? "alert" : "status"}
        >
          {approveNote.text}
        </p>
      ) : null}

      {loading ? (
        <StateView
          state="loading"
          title="Đang tải gợi ý model"
          description="Đang đọc đề xuất model từ dịch vụ."
        />
      ) : error ? (
        <StateView
          state="error"
          title="Không tải được gợi ý model"
          description={error}
          action={
            <Button type="button" size="sm" onClick={reload}>
              Thử lại
            </Button>
          }
        />
      ) : !suggestions || suggestions.length === 0 ? (
        <StateView
          state="empty"
          description="Chưa có gợi ý model nào — dịch vụ cần thêm lần gọi thật để đủ ngưỡng đề xuất."
        />
      ) : (
        <ul className="settings-role-list" aria-label="Gợi ý model theo vai trò">
          {suggestions.map((suggestion) => {
            const { role, from_model, to_model, reason, estimated_saving_pct, quality_comparable, calls } =
              suggestion;
            const key = suggestionKey(suggestion);
            return (
              <li key={key} className="settings-role-row">
                <p className="settings-note">
                  Gợi ý: chuyển {roleInfo(role).label} từ {from_model} sang {to_model}
                  {estimated_saving_pct === null
                    ? ""
                    : ` — tiết kiệm ~${Math.round(estimated_saving_pct)}%, chất lượng tương đương`}
                </p>
                <div className="settings-role-head">
                  <span className="ui-row__meta">{role}</span>
                  <span className="ui-row__meta">{calls} lần gọi</span>
                  <span className="ui-row__meta" title={reason}>
                    {reasonLabel(reason)}
                  </span>
                  {quality_comparable === false ? (
                    <span className="ui-row__meta">Cần kiểm chứng chất lượng</span>
                  ) : null}
                  <Button
                    type="button"
                    size="sm"
                    variant="primary"
                    aria-label={`Duyệt gợi ý cho ${role}: ${from_model} → ${to_model}`}
                    disabled={approvingRole !== null}
                    onClick={() => void approve(suggestion)}
                  >
                    Duyệt
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
