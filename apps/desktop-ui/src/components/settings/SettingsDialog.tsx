import { useEffect, useRef, useState } from "react";
import { Badge, Button, Field, Select, TextInput } from "../../ui";
import {
  applyTheme,
  readTheme,
  THEME_CHOICES,
  writeTheme,
  type ThemeChoice,
} from "../../shell/theme";
import {
  draftForPreset,
  emptyDraft,
  PROVIDER_PRESETS,
  validateProvider,
  type ProviderDraft,
  type ProviderPresetId,
} from "./providers";

type SettingsTab = "general" | "providers" | "tools" | "skills";

const SETTINGS_TABS: ReadonlyArray<{ id: SettingsTab; label: string }> = [
  { id: "general", label: "Chung" },
  { id: "providers", label: "Nhà cung cấp model" },
  { id: "tools", label: "MCP" },
  { id: "skills", label: "Kỹ năng" },
];

export function SettingsDialog({ onClose }: { onClose: () => void }) {
  const [tab, setTab] = useState<SettingsTab>("general");
  const [theme, setTheme] = useState<ThemeChoice>(() => readTheme(window.localStorage));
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

  const changeTheme = (choice: ThemeChoice) => {
    setTheme(choice);
    applyTheme(choice);
    writeTheme(window.localStorage, choice);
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
          <Button
            type="button"
            variant="ghost"
            onClick={onClose}
            aria-label="Đóng cấu hình"
          >
            Đóng
          </Button>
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
                      Tự động theo độ phức tạp của task giao cho agent — không cần
                      cấu hình.
                    </dd>
                  </div>
                </dl>

                <Field
                  label="Giao diện"
                  htmlFor="settings-theme"
                  hint="Áp dụng ngay. “Theo hệ thống” bỏ ghi đè và theo cài đặt sáng/tối của máy."
                >
                  <Select
                    id="settings-theme"
                    value={theme}
                    onChange={(event) => changeTheme(event.target.value as ThemeChoice)}
                  >
                    {THEME_CHOICES.map((choice) => (
                      <option key={choice.id} value={choice.id}>
                        {choice.label}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
            )}

            {tab === "providers" && (
              <div className="settings-stack">
                <div className="settings-row">
                  <h3 className="settings-content__title">Nhà cung cấp model</h3>
                  <Badge>{saved.length} đã thêm</Badge>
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
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() =>
                            setSaved((current) =>
                              current.filter((_, i) => i !== index),
                            )
                          }
                          aria-label={`Gỡ ${item.name}`}
                        >
                          Gỡ
                        </Button>
                      </li>
                    ))}
                  </ul>
                )}

                <Field
                  label="Nhà cung cấp"
                  htmlFor="provider-preset"
                  hint="Chọn một preset hoặc “Tùy chỉnh” cho endpoint OpenAI-compatible."
                >
                  <Select
                    id="provider-preset"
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
                  </Select>
                </Field>

                <div className="settings-grid">
                  <Field
                    label="Tên hiển thị"
                    htmlFor="provider-name"
                    error={validation.errors.name}
                  >
                    <TextInput
                      id="provider-name"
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
                    <TextInput
                      id="provider-model"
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
                  <TextInput
                    id="provider-url"
                    mono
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
                  <TextInput
                    id="provider-key"
                    mono
                    type="password"
                    autoComplete="off"
                    value={draft.apiKey}
                    onChange={(event) =>
                      setDraft({ ...draft, apiKey: event.target.value })
                    }
                  />
                </Field>

                <div className="settings-actions">
                  <Button
                    type="button"
                    variant="primary"
                    disabled={!validation.ok}
                    onClick={saveProvider}
                  >
                    Thêm nhà cung cấp
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    disabled
                    title="Cần backend M-016 để gọi thử endpoint"
                  >
                    Kiểm tra kết nối
                  </Button>
                  {saveNote && (
                    <span className="settings-note" role="status">
                      {saveNote}
                    </span>
                  )}
                </div>
              </div>
            )}

            {tab === "tools" && (
              <div className="settings-stack">
                <h3 className="settings-content__title">MCP</h3>
                <p className="settings-empty">
                  Chưa có MCP server nào. Danh sách, điều kiện sử dụng và nút
                  start/stop sẽ mở ở M-018.
                </p>
              </div>
            )}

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
