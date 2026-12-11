import { useEffect, useRef, useState } from "react";
import {
  draftForPreset,
  emptyDraft,
  PROVIDER_PRESETS,
  validateProvider,
  type ProviderDraft,
  type ProviderPresetId,
} from "./providers";
import { McpConnections } from "./McpConnections";
import { runtimeConfig } from "../../runtime";
import { ReasoningStatus, type ReasoningOverride } from "./ReasoningStatus";

// F-062-AC-5: the screen owns the Vietnamese copy; the component only maps the
// resolved `reasoning.override` row (level + winning scope) onto this line, so a
// row at any scope shows "high · project" and no row keeps the automatic text.
// The winner's layer is the row's `source.scope`, surfaced here as its
// `override_scope` — the line never names a level without the layer that won.
const AUTOMATIC_REASONING_COPY =
  "Tự động theo độ phức tạp của task giao cho agent — không cần cấu hình.";

type SettingsItem = { value?: unknown; is_set?: unknown; source?: unknown };

/**
 * The effective `reasoning.override` row (F-062-AC-5).
 *
 * `source.scope` is the layer that actually supplied the value (M-015 ladder),
 * so a row inherited from workspace/global is named as such. No orchestrator, a
 * missing key or a 401 all leave the line in its automatic state — the screen
 * never offers a control and never fakes a level.
 */
function useReasoningOverride(): ReasoningOverride | null {
  const [override, setOverride] = useState<ReasoningOverride | null>(null);
  useEffect(() => {
    let cancelled = false;
    const config = runtimeConfig();
    const headers: Record<string, string> = config.token
      ? { Authorization: `Bearer ${config.token}` }
      : {};
    const query = "/settings?key=reasoning.override&scope=global&scope_id=";
    fetch(`http://127.0.0.1:${config.port}${query}`, { headers })
      .then(async (response) => (response.ok ? await response.json() : null))
      .then((body: { items?: SettingsItem[] } | null) => {
        if (cancelled) return;
        const item = body?.items?.[0];
        if (!item || item.is_set !== true || typeof item.value !== "string") return;
        const source = item.source as { scope?: unknown } | string | undefined;
        const scope =
          source && typeof source === "object" && typeof source.scope === "string"
            ? source.scope
            : null;
        if (scope) {
          setOverride({ level: item.value, scope });
        }
      })
      .catch(() => {
        // No orchestrator reachable: the automatic copy stands.
      });
    return () => {
      cancelled = true;
    };
  }, []);
  return override;
}

type SettingsTab = "general" | "providers" | "tools" | "skills";

const SETTINGS_TABS: ReadonlyArray<{ id: SettingsTab; label: string }> = [
  { id: "general", label: "Chung" },
  { id: "providers", label: "Nhà cung cấp model" },
  { id: "tools", label: "MCP" },
  { id: "skills", label: "Kỹ năng" },
];

function Field({
  label,
  htmlFor,
  error,
  hint,
  children,
}: {
  label: string;
  htmlFor: string;
  error?: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="settings-field">
      <label className="settings-field__label" htmlFor={htmlFor}>
        {label}
      </label>
      {children}
      {error ? (
        <p className="settings-field__error" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="settings-field__hint">{hint}</p>
      ) : null}
    </div>
  );
}

export function SettingsDialog({ onClose }: { onClose: () => void }) {
  const [tab, setTab] = useState<SettingsTab>("general");
  // F-062-AC-5: the winning `reasoning.override` row (level + the layer that
  // supplied it), read from the orchestrator; null keeps the automatic copy.
  const reasoningOverride = useReasoningOverride();
  const [draft, setDraft] = useState<ProviderDraft>(() => emptyDraft());
  const [saved, setSaved] = useState<ProviderDraft[]>([]);
  const [saveNote, setSaveNote] = useState("");
  const dialogRef = useRef<HTMLDivElement>(null);
  const validation = validateProvider(draft);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    dialogRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key !== "Tab" || !dialogRef.current) {
        return;
      }
      const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
      );
      if (focusable.length === 0) {
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (!first || !last) {
        return;
      }
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previous?.focus();
    };
  }, [onClose]);

  const applyPreset = (presetId: ProviderPresetId) => {
    setDraft((current) => draftForPreset(presetId, current.name));
    setSaveNote("");
  };

  const saveProvider = () => {
    if (!validation.ok) {
      return;
    }
    setSaved((current) => [...current, draft]);
    setSaveNote(
      `Đã thêm "${draft.name}" vào phiên này. Ghi vào store sẽ bật khi M-016 hoàn tất.`,
    );
    setDraft(emptyDraft());
  };

  return (
    <div
      className="settings-overlay"
    >
      <button
        type="button"
        className="settings-overlay__backdrop"
        aria-label="Đóng cấu hình"
        onClick={onClose}
      />
      <div
        className="settings-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="settings-title"
        ref={dialogRef}
        tabIndex={-1}
      >
        <header className="settings-dialog__head">
          <h2 id="settings-title" className="settings-dialog__title">
            Cấu hình
          </h2>
          <p className="settings-dialog__preview">
            Bản xem trước P6.0 — form chưa ghi vào store; API lưu thuộc M-015/M-016.
          </p>
          <button
            type="button"
            className="settings-dialog__close"
            onClick={onClose}
            aria-label="Đóng cấu hình"
          >
            Đóng
          </button>
        </header>

        <div className="settings-dialog__body">
          <nav className="settings-nav" aria-label="Mục cấu hình">
            {SETTINGS_TABS.map((item) => (
              <button
                key={item.id}
                type="button"
                className="settings-nav__btn"
                aria-current={tab === item.id ? "page" : undefined}
                onClick={() => setTab(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <section className="settings-content" aria-label="Nội dung cấu hình">
            {tab === "general" && (
              <div className="settings-stack">
                <h3 className="settings-content__title">Chung</h3>
                <dl className="settings-facts">
                  <div>
                    <dt>Ngôn ngữ</dt>
                    <dd>Tiếng Việt</dd>
                  </div>
                  <div>
                    <dt>Mức suy nghĩ</dt>
                    <dd>
                      <ReasoningStatus
                        automaticCopy={AUTOMATIC_REASONING_COPY}
                        override={reasoningOverride}
                      />
                    </dd>
                  </div>
                  <div>
                    <dt>Giao diện</dt>
                    <dd>Theo hệ điều hành (sáng/tối)</dd>
                  </div>
                </dl>
              </div>
            )}

            {tab === "providers" && (
              <div className="settings-stack">
                <div className="settings-row">
                  <h3 className="settings-content__title">Nhà cung cấp model</h3>
                  <span className="settings-badge">
                    {saved.length} đã thêm
                  </span>
                </div>

                {saved.length > 0 && (
                  <ul className="settings-provider-list" aria-label="Đã thêm">
                    {saved.map((item, index) => (
                      <li key={`${item.name}|${item.model}|${item.baseUrl}`}>
                        <strong>{item.name}</strong>
                        <span>{item.model}</span>
                        <span className="settings-provider-list__url">
                          {item.baseUrl}
                        </span>
                        <button
                          type="button"
                          className="settings-link-btn"
                          onClick={() =>
                            setSaved((current) =>
                              current.filter((_, i) => i !== index),
                            )
                          }
                          aria-label={`Gỡ ${item.name}`}
                        >
                          Gỡ
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <Field
                  label="Nhà cung cấp"
                  htmlFor="provider-preset"
                  hint="Chọn một preset hoặc “Tùy chỉnh” cho endpoint OpenAI-compatible."
                >
                  <select
                    id="provider-preset"
                    className="settings-input"
                    value={draft.presetId}
                    onChange={(event) =>
                      applyPreset(event.target.value as ProviderPresetId)
                    }
                  >
                    {PROVIDER_PRESETS.map((preset) => (
                      <option key={preset.id} value={preset.id}>
                        {preset.label}
                      </option>
                    ))}
                  </select>
                </Field>

                <div className="settings-grid">
                  <Field
                    label="Tên hiển thị"
                    htmlFor="provider-name"
                    error={validation.errors.name}
                  >
                    <input
                      id="provider-name"
                      className="settings-input"
                      value={draft.name}
                      onChange={(event) =>
                        setDraft({ ...draft, name: event.target.value })
                      }
                    />
                  </Field>
                  <Field
                    label="Model"
                    htmlFor="provider-model"
                    error={validation.errors.model}
                    hint="Gợi ý từ preset; vẫn nhập được tên khác."
                  >
                    <input
                      id="provider-model"
                      className="settings-input"
                      list="provider-models"
                      value={draft.model}
                      onChange={(event) =>
                        setDraft({ ...draft, model: event.target.value })
                      }
                    />
                    <datalist id="provider-models">
                      {PROVIDER_PRESETS.find(
                        (preset) => preset.id === draft.presetId,
                      )?.models.map((model) => (
                        <option key={model} value={model} />
                      ))}
                    </datalist>
                  </Field>
                </div>

                <Field
                  label="Base URL"
                  htmlFor="provider-url"
                  error={validation.errors.baseUrl}
                  hint="Ví dụ https://api.openai.com/v1 — http chỉ dùng cho máy cục bộ."
                >
                  <input
                    id="provider-url"
                    className="settings-input settings-input--mono"
                    value={draft.baseUrl}
                    onChange={(event) =>
                      setDraft({ ...draft, baseUrl: event.target.value })
                    }
                  />
                </Field>

                <Field
                  label="API key"
                  htmlFor="provider-key"
                  error={validation.errors.apiKey}
                  hint="Chỉ lưu tham chiếu keyring:// (hoặc env://); giá trị thô không vào DB."
                >
                  <input
                    id="provider-key"
                    className="settings-input settings-input--mono"
                    type="password"
                    autoComplete="off"
                    value={draft.apiKey}
                    onChange={(event) =>
                      setDraft({ ...draft, apiKey: event.target.value })
                    }
                  />
                </Field>

                <div className="settings-actions">
                  <button
                    type="button"
                    className="settings-btn settings-btn--primary"
                    disabled={!validation.ok}
                    onClick={saveProvider}
                  >
                    Thêm nhà cung cấp
                  </button>
                  <button
                    type="button"
                    className="settings-btn"
                    disabled
                    title="Cần backend M-016 để gọi thử endpoint"
                  >
                    Kiểm tra kết nối
                  </button>
                  {saveNote && (
                    <span className="settings-note" role="status">
                      {saveNote}
                    </span>
                  )}
                </div>
              </div>
            )}

            {tab === "tools" && <McpConnections />}

            {tab === "skills" && (
              <div className="settings-stack">
                <h3 className="settings-content__title">Kỹ năng</h3>
                <p className="settings-empty">
                  Chưa cài kỹ năng nào. Cài từ thư mục/zip và duyệt manifest sẽ mở
                  ở M-019.
                </p>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
