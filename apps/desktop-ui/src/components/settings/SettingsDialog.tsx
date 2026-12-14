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
  deleteProvider as removeProviderRecord,
  listProviders,
  saveProvider as persistProvider,
  storeProviderApiKey,
  testProvider as probeProviderRecord,
  type ProviderRecord,
} from "../../api/models";

/**
 * The five probe codes in the person's language; the server's own English
 * sentence stays available in the title attribute for support.
 */
const PROBE_TEXT: Record<string, string> = {
  AUTH: "Khoá bị từ chối",
  HTTP_4XX: "Endpoint trả lỗi 4xx",
  TIMEOUT: "Quá 5 giây không có phản hồi",
  TLS: "Bắt tay TLS thất bại",
  DNS: "Không phân giải được tên miền",
  TRANSPORT: "Lỗi truyền tải tới endpoint",
};

/**
 * A stable, URL-safe id from the display name: the record id is the PUT path key,
 * so it is slugged once and reused on a re-save of the same name.
 */
function providerId(name: string): string {
  const slug = name
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
  return slug.length > 0 ? `p-${slug}` : `p-${Date.now().toString(36)}`;
}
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
import { SkillsPanel } from "./SkillsPanel";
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
  const [saved, setSaved] = useState<Array<ProviderDraft & { id: string }>>([]);
  const [saveNote, setSaveNote] = useState("");
  const [saving, setSaving] = useState(false);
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

  // F-058: the probe answer belongs to one saved record, so it is keyed by id —
  // a row keeps its own result and a re-save clears it. `testing` holds the row
  // being probed so its button reports progress instead of letting a second
  // press start a parallel request.
  const [probes, setProbes] = useState<
    Record<string, { ok: boolean; text: string; detail?: string }>
  >({});
  const [testing, setTesting] = useState<string | null>(null);
  const [revealKey, setRevealKey] = useState(false);

  // The probe reads the *stored* record, so it runs from the saved row, once the
  // key the person typed has reached the keyring. `refresh` spends one provider
  // request rather than reporting a cached answer from an earlier key.
  const runProbe = async (id: string, name: string) => {
    if (testing !== null) {
      return;
    }
    setTesting(id);
    setProbes((current) => ({ ...current, [id]: { ok: true, text: "Đang kiểm tra…" } }));
    try {
      const result = await probeProviderRecord(id, true);
      setProbes((current) => ({
        ...current,
        [id]: {
          ok: result.ok,
          text: result.ok
            ? `Kết nối OK · ${result.latency_ms} ms`
            : `${PROBE_TEXT[result.code ?? ""] ?? result.code ?? "Lỗi không rõ"}${
                result.http_status ? ` (HTTP ${result.http_status})` : ""
              }`,
          detail: result.message,
        },
      }));
    } catch (cause) {
      setProbes((current) => ({
        ...current,
        [id]: {
          ok: false,
          text:
            cause instanceof Error
              ? `${name}: ${cause.message}`
              : `Không kiểm tra được kết nối của "${name}".`,
        },
      }));
    } finally {
      setTesting(null);
    }
  };

  // A preset may carry a caveat (the free Kilo router does): shown where the
  // choice is made, not buried in a hint under a different field.
  const presetNote =
    PROVIDER_PRESETS.find((preset) => preset.id === draft.presetId)?.note ?? "";

  const changeTheme = (choice: ThemeChoice) => {
    setTheme(choice);
    applyTheme(choice);
    writeTheme(window.localStorage, choice);
    // The local write is the mirror; the store write happens behind it as soon
    // as the registry declares `ui.theme` (D-2, done honestly).
    void persistThemeChoice(choice);
  };

  // F-057: the list is the store's, not this session's. A read that fails leaves
  // the form usable and says why instead of pretending the list is empty.
  useEffect(() => {
    let cancelled = false;
    void listProviders()
      .then((body) => {
        if (cancelled) return;
        setSaved(
          body.items.map((item) => ({
            id: item.id,
            presetId: item.kind as ProviderPresetId,
            name: item.name,
            baseUrl: item.base_url,
            model: item.model,
            apiKey: item.secret_ref,
          })),
        );
      })
      .catch((cause: unknown) => {
        if (!cancelled) {
          setSaveNote(cause instanceof Error ? cause.message : "Không đọc được nhà cung cấp.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const saveProvider = async () => {
    if (!validation.ok || saving) {
      return;
    }
    const draftToSave = draft;
    const recordId = providerId(draftToSave.name);
    setSaving(true);
    setSaveNote("Đang lưu…");
    try {
      // A raw key typed here never reaches the settings database: it goes to the
      // OS keyring and the record keeps only the keyring:// reference that comes
      // back. A value that already is a reference (env://, keyring://) is saved
      // as typed, so the environment path still works.
      const entered = draftToSave.apiKey.trim();
      let secretRef = entered;
      if (entered && !/^[a-z]+:\/\//i.test(entered)) {
        setSaveNote("Đang lưu khoá vào kho bảo mật…");
        secretRef = await storeProviderApiKey(recordId, entered);
      }
      const record: ProviderRecord = {
        id: recordId,
        kind: draftToSave.presetId,
        name: draftToSave.name.trim(),
        base_url: draftToSave.baseUrl.trim(),
        model: draftToSave.model.trim(),
        secret_ref: secretRef,
        timeout: 60,
        retry: 0,
        enabled: true,
      };
      const current = await listProviders();
      const result = await persistProvider(record, current.revision);
      setSaved((items) => [
        ...items.filter((item) => item.name !== result.provider.name),
        {
          id: result.provider.id,
          presetId: record.kind as ProviderPresetId,
          name: result.provider.name,
          baseUrl: record.base_url,
          model: record.model,
          apiKey: result.provider.secret_ref,
        },
      ]);
      setSaveNote(`Đã lưu "${result.provider.name}" vào cấu hình.`);
      setDraft(emptyDraft());
    } catch (cause) {
      setSaveNote(
        cause instanceof Error ? cause.message : "Không lưu được nhà cung cấp.",
      );
    } finally {
      setSaving(false);
    }
  };

  // A removal is a store write too: the row leaves the list only after the
  // service answered, so "Gỡ" cannot look successful while the record stays.
  const removeSaved = async (id: string, name: string) => {
    setSaveNote(`Đang gỡ "${name}"…`);
    try {
      const current = await listProviders();
      await removeProviderRecord(id, current.revision);
      setSaved((items) => items.filter((item) => item.id !== id));
      setSaveNote(`Đã gỡ "${name}" khỏi cấu hình.`);
    } catch (cause) {
      setSaveNote(cause instanceof Error ? cause.message : "Không gỡ được nhà cung cấp.");
    }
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
                    {saved.map((item) => {
                      const probe = probes[item.id];
                      return (
                        <li key={`${item.name}|${item.model}|${item.baseUrl}`}>
                        <strong>{item.name}</strong>
                        <span
                          className="settings-provider-list__model"
                          title={item.model}
                        >
                          {item.model}
                        </span>
                        <span className="settings-provider-list__url">
                          {item.baseUrl}
                        </span>
                        <div className="settings-provider-list__actions">
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            disabled={testing !== null}
                            onClick={() => void runProbe(item.id, item.name)}
                            aria-label={`Kiểm tra kết nối ${item.name}`}
                          >
                            {testing === item.id ? "Đang thử…" : "Kiểm tra"}
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() => void removeSaved(item.id, item.name)}
                            aria-label={`Gỡ ${item.name}`}
                          >
                            Gỡ
                          </Button>
                        </div>
                        {probe !== undefined && (
                          <span
                            className="settings-provider-list__probe"
                            data-ok={probe.ok ? "true" : "false"}
                            role="status"
                            title={probe.detail}
                          >
                            {probe.text}
                          </span>
                        )}
                        </li>
                      );
                    })}
                  </ul>
                )}

                {saved.length === 0 && (
                  <StateView
                    state="empty"
                    title="Chưa có nhà cung cấp nào được lưu"
                    description="Chọn preset bên dưới rồi thêm. Khoá API bạn dán được lưu trong kho bảo mật của hệ điều hành; bản ghi chỉ giữ tham chiếu keyring://."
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

                {presetNote.length > 0 && (
                  <p className="settings-preset-note" role="note">
                    {presetNote}
                  </p>
                )}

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
                  label="Khoá API"
                  htmlFor="provider-api-key"
                  error={
                    draft.apiKey.trim().length > 0 ? validation.errors.apiKey : ""
                  }
                  hint="Dán thẳng khoá API: nó vào kho bảo mật của hệ điều hành (DPAPI/Keychain), không vào tệp cấu hình. Hoặc nhập env://TEN_BIEN nếu khoá đã có trong biến môi trường."
                >
                  <div className="settings-secret-row">
                    <TextInput
                      id="provider-api-key"
                      mono
                      fill
                      autoComplete="off"
                      spellCheck={false}
                      type={revealKey ? "text" : "password"}
                      value={draft.apiKey}
                      onChange={(event) =>
                        setDraft({ ...draft, apiKey: event.target.value })
                      }
                    />
                    <Button
                      type="button"
                      variant="secondary"
                      onClick={() => setRevealKey((current) => !current)}
                      aria-pressed={revealKey}
                      aria-label={revealKey ? "Ẩn khoá API" : "Hiện khoá API"}
                    >
                      {revealKey ? "Ẩn" : "Hiện"}
                    </Button>
                  </div>
                </Field>

                <div className="settings-actions">
                  <Button
                    type="button"
                    variant="primary"
                    disabled={!validation.ok || saving}
                    onClick={() => void saveProvider()}
                  >
                    {saving ? "Đang lưu…" : "Thêm nhà cung cấp"}
                  </Button>
                  <span className="settings-note">
                    Mỗi nhà cung cấp đã lưu có nút “Kiểm tra”: một lần gọi thật
                    tới endpoint, tối đa 5 giây.
                  </span>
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

            {tab === "skills" && (
              <div className="settings-stack">
                {/* The M-019 install surface, then the section its `skills.`
                    prefix owns (sections.ts:52): dropping the second mount
                    renders skills.limits/pins/selection in no section at all. */}
                <SkillsPanel />
                <ConfigurationCenter section="skills" />
              </div>
            )}

            {tab === "advanced" && <ConfigurationCenter section="advanced" />}

            {tab === "audit" && <AuditLog />}
          </section>
        </div>
      </div>
    </div>
  );
}
