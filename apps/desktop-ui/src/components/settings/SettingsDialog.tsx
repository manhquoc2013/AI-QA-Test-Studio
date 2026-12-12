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
import { McpConnections } from "./McpConnections";
import { runtimeConfig } from "../../runtime";
import { ReasoningStatus, loadReasoningOverride, type ReasoningOverride } from "./ReasoningStatus";
import { IconButton, StateView } from "../../ui";
import { AuditLog } from "./AuditLog";
import { ConfigurationCenter } from "./ConfigurationCenter";
import { adoptStoredTheme, persistThemeChoice } from "./themeStore";

// F-062-AC-5: the screen owns the Vietnamese copy; the component only maps the
// resolved `reasoning.override` row (level + winning scope) onto this line, so a
// row at any scope shows "high · project" and no row keeps the automatic text.
// The winner's layer is the row's `source.scope`, surfaced here as its
// `override_scope` — the line never names a level without the layer that won.
const AUTOMATIC_REASONING_COPY =
  "Tự động theo độ phức tạp của task giao cho agent — không cần cấu hình.";

/**
 * The effective `reasoning.override` row (F-062-AC-5).
 *
 * Asks `GET /reasoning/status`, which resolves the active project/workspace pair
 * on the server — so a row written at project scope for the active project is
 * the row the line names. No orchestrator, a 401 or an unset row all leave the
 * line in its automatic state: the screen never offers a control and never
 * fakes a level.
 */
function useReasoningOverride(): ReasoningOverride | null {
  const [override, setOverride] = useState<ReasoningOverride | null>(null);
  useEffect(() => {
    let cancelled = false;
    void loadReasoningOverride(runtimeConfig()).then((row) => {
      if (!cancelled && row) {
        setOverride(row);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);
  return override;
}

type SettingsTab =
  | "general"
  | "providers"
  | "reasoning"
  | "tools"
  | "skills"
  | "advanced"
  | "audit";

// F-072 AC-17: the nav is data, so a section is one entry here plus its row in
// `sections.ts` — the body renders whatever the schema declares.
const SETTINGS_TABS: ReadonlyArray<{ id: SettingsTab; label: string }> = [
  { id: "general", label: "Giao diện" },
  { id: "providers", label: "Nhà cung cấp model" },
  { id: "reasoning", label: "Suy luận" },
  { id: "tools", label: "MCP" },
  { id: "skills", label: "Kỹ năng" },
  { id: "advanced", label: "Nâng cao" },
  { id: "audit", label: "Nhật ký" },
];

export function SettingsDialog({ onClose }: { onClose: () => void }) {
  const [tab, setTab] = useState<SettingsTab>("general");
  // F-062-AC-5: the winning `reasoning.override` row (level + the layer that
  // supplied it), read from the orchestrator; null keeps the automatic copy.
  const reasoningOverride = useReasoningOverride();
  const [theme, setTheme] = useState<ThemeChoice>(() => readTheme(window.localStorage));
  const [draft, setDraft] = useState<ProviderDraft>(() => emptyDraft());
  const [saved, setSaved] = useState<ProviderDraft[]>([]);
  const [saveNote, setSaveNote] = useState("");
  const dialogRef = useRef<HTMLDivElement>(null);
  const validation = validateProvider(draft);

  // AC-16: when the settings schema declares `ui.theme`, the store value wins
  // over the boot-time local mirror once the popup opens.
  useEffect(() => {
    let cancelled = false;
    void adoptStoredTheme().then((stored) => {
      if (cancelled || !stored) return;
      setTheme(stored);
      applyTheme(stored);
      writeTheme(window.localStorage, stored);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    dialogRef.current?.focus();

    // Only controls a person can actually reach: a hidden tab panel or a
    // disabled button must never become a Tab stop, or the cycle lands on
    // nothing and the next press escapes to the page behind the modal.
    const reachable = (): HTMLElement[] => {
      const node = dialogRef.current;
      if (!node) return [];
      return Array.from(
        node.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]),' +
            ' select:not([disabled]), textarea:not([disabled]),' +
            ' [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((el) => el.offsetParent !== null);
    };

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key !== "Tab") {
        return;
      }
      const node = dialogRef.current;
      if (!node) {
        return;
      }
      const items = reachable();
      if (items.length === 0) {
        event.preventDefault();
        node.focus();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      if (!first || !last) {
        event.preventDefault();
        node.focus();
        return;
      }
      const active = document.activeElement as HTMLElement | null;
      if (active === null || !node.contains(active)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
        return;
      }
      if (event.shiftKey && active === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    };

    // AC-17: the modal owns focus for as long as it is open. A stray focus that
    // lands behind the overlay (a click on the page, a widget closing) is pulled
    // back to the dialog instead of leaving the cycle one element short.
    const onFocusIn = (event: FocusEvent) => {
      const node = dialogRef.current;
      const target = event.target as Node | null;
      if (node && target && !node.contains(target)) {
        node.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("focusin", onFocusIn);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("focusin", onFocusIn);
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
    // The local write is the mirror; the store write happens behind it as soon
    // as the registry declares `ui.theme` (D-2, done honestly).
    void persistThemeChoice(choice);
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
            Thay đổi được lưu và áp dụng ngay cho phiên làm việc hiện tại.
          </p>
          <IconButton aria-label="Đóng cấu hình" ghost onClick={onClose}>
            ×
          </IconButton>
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

                <ConfigurationCenter section="general" />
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

                {saved.length === 0 && (
                  <StateView
                    state="empty"
                    title="Chưa thêm nhà cung cấp nào trong phiên này"
                    description="Chọn preset bên dưới rồi thêm. Khoá API chỉ được lưu dạng tham chiếu, không phải giá trị thô."
                  />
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

                <ConfigurationCenter section="providers" />
              </div>
            )}

            {tab === "reasoning" && <ConfigurationCenter section="reasoning" />}

            {tab === "tools" && (
              <div className="settings-stack">
                <McpConnections />
                <ConfigurationCenter section="mcp" />
              </div>
            )}

            {tab === "skills" && <ConfigurationCenter section="skills" />}

            {tab === "advanced" && <ConfigurationCenter section="advanced" />}

            {tab === "audit" && <AuditLog />}
          </section>
        </div>
      </div>
    </div>
  );
}
