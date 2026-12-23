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
  deleteProviderSecret,
  deleteProvider as removeProviderRecord,
  fetchProviderModels,
  listProviders,
  saveProvider as persistProvider,
  storeProviderApiKey,
  testProvider as probeProviderRecord,
  type ProviderRecord,
  type ProviderSaveResult,
} from "../../api/models";

/**
 * The five probe codes in the person's language; the server's own English
 * sentence stays available in the title attribute for support.
 */
const PROBE_TEXT: Record<string, string> = {
  AUTH: "Khoá bị từ chối",
  // The service's probe taxonomy spells this code `HTTP_4xx`
  // (app/models/provider_probe.py), so the key must keep that casing.
  HTTP_4xx: "Endpoint trả lỗi",
  TIMEOUT: "Quá 5 giây không có phản hồi",
  TLS: "Bắt tay TLS thất bại",
  DNS: "Không phân giải được tên miền",
  TRANSPORT: "Lỗi truyền tải tới endpoint",
};

import {
  draftForPreset,
  emptyDraft,
  maskKeyPreview,
  MAX_MODELS,
  plainSecretRef,
  presetOfDraft,
  providerId,
  PROVIDER_PRESETS,
  recordModels,
  validateProvider,
  withBaseUrl,
  withDefaultModel,
  withModelToggled,
  type ProviderDraft,
  type ProviderPresetId,
} from "./providers";
import { McpConnections } from "./McpConnections";
import { RoleBindings } from "./RoleBindings";
import { ModelRecommendations } from "./ModelRecommendations";
import { runtimeConfig } from "../../runtime";
import { ReasoningStatus, loadReasoningOverride, type ReasoningOverride } from "./ReasoningStatus";
import { IconButton, StateView } from "../../ui";
import { AuditLog } from "./AuditLog";
import { ConfigurationCenter } from "./ConfigurationCenter";
import { SkillsPanel } from "./SkillsPanel";
import { SkillsPanel as SkillsInstallPanel } from "../skills/SkillsPanel";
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
  | "recommendations"
  | "general"
  | "providers"
  | "bindings"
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
  { id: "bindings", label: "Phân vai model" },
  { id: "recommendations", label: "Gợi ý model" },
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
  type SavedProvider = ProviderDraft & {
    id: string;
    secretRef: string;
    /** Masked preview of the stored key (first 3 … last 3); null for env refs. */
    secretHint?: string | null;
    timeout: number;
    retry: number;
    enabled: boolean;
    ready?: boolean;
  };
  const [saved, setSaved] = useState<SavedProvider[]>([]);
  // A provider list that failed to load must not look like "no providers":
  // consumers that depend on it (role bindings) wait for the first answer.
  const [providersLoaded, setProvidersLoaded] = useState(false);
  const [saveNote, setSaveNote] = useState("");
  const [saving, setSaving] = useState(false);
  //: The record being edited, or null while the form adds a new one.
  const [editingId, setEditingId] = useState<string | null>(null);
  //: The ids the provider itself listed, tied to the endpoint they came from: a
  //: catalogue from another host must never be shown under this one.
  const [fetched, setFetched] = useState<{ baseUrl: string; models: string[] } | null>(
    null,
  );
  const [catalogNote, setCatalogNote] = useState<{
    baseUrl: string;
    text: string;
  } | null>(null);
  const [catalogBusy, setCatalogBusy] = useState(false);
  //: Filter over the catalogue: 300 ids are unusable without one.
  const [modelQuery, setModelQuery] = useState("");
  const [manualModel, setManualModel] = useState("");
  const dialogRef = useRef<HTMLDivElement>(null);
  // App passes an inline onClose; keying the focus effect on it re-ran the
  // effect on every parent render (e.g. a WebSocket event), grabbing focus
  // back from the field the person was typing in. Keep it in a ref instead.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  // While editing, an empty key field keeps the stored credential (the service
  // reuses the ref), so it must not block the save.
  const validation = validateProvider(draft, { keyStored: editingId !== null });
  // The masked preview (first 3 … last 3) of the key already saved for the
  // record being edited; null for an env ref, an old record or a new provider.
  const savedHint = editingId
    ? (saved.find((item) => item.id === editingId)?.secretHint ?? null)
    : null;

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
        onCloseRef.current();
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
  }, []);

  const applyPreset = (presetId: ProviderPresetId) => {
    setDraft((current) => draftForPreset(presetId, current.name));
    setFetched(null);
    setCatalogNote(null);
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
            // A record written before `models` existed carries only `model`; it
            // must not break the list (that threw and blanked every row).
            models:
              Array.isArray(item.models) && item.models.length > 0
                ? item.models
                : [item.model],
            // The list only ever shows a ref's scheme, so it is not echoed back
            // into the form: an empty key field on an edit keeps the stored one.
            apiKey: "",
            // Non-form fields travel with the row so a later edit/save keeps
            // them instead of resetting the record to hard-coded defaults.
            // GET masks secret_ref as an object; only a plain string is a ref,
            // and an unchanged key is never sent back.
            secretRef: plainSecretRef(item.secret_ref),
            secretHint: item.secret_hint ?? null,
            headers:
              item.headers && typeof item.headers === "object" && !Array.isArray(item.headers)
                ? { ...item.headers }
                : {},
            timeout: item.timeout ?? 60,
            retry: item.retry ?? 0,
            enabled: item.enabled ?? true,
            // Whether the ref opens to a value; tells the fallback picker which
            // providers can actually be called.
            ready: item.secret_ready !== false,
          })),
        );
        setProvidersLoaded(true);
      })
      .catch((cause: unknown) => {
        if (!cancelled) {
          setSaveNote(cause instanceof Error ? cause.message : "Không đọc được nhà cung cấp.");
          setProvidersLoaded(true);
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
    const recordId = editingId ?? providerId(draftToSave.name);
    const entered = draftToSave.apiKey.trim();
    setSaving(true);
    setSaveNote("Đang lưu…");
    try {
      const current = await listProviders();
      const prior = current.items.find((item) => item.id === recordId);
      const savedPrior = saved.find((item) => item.id === recordId);
      // A name that lands on an existing slug is treated as an edit, so a new
      // key is never stored before the record it belongs to is known to exist.
      const exists = editingId !== null || prior !== undefined || savedPrior !== undefined;
      const headers =
        draftToSave.headers && typeof draftToSave.headers === "object"
          ? { ...draftToSave.headers }
          : { ...(prior?.headers ?? savedPrior?.headers ?? {}) };
      // The key typed here never reaches the settings database: it goes to the
      // OS keyring and the record keeps only the keyring:// reference returned.
      // `secret_ref` stays "" here: on an edit that tells the service to keep
      // the stored ref, and a masked GET object is never echoed back (H-02).
      const record: ProviderRecord = {
        id: recordId,
        kind: draftToSave.presetId,
        name: draftToSave.name.trim(),
        base_url: draftToSave.baseUrl.trim(),
        model: draftToSave.model.trim(),
        models: recordModels(draftToSave),
        secret_ref: "",
        timeout: prior?.timeout ?? savedPrior?.timeout ?? 60,
        retry: prior?.retry ?? savedPrior?.retry ?? 0,
        headers,
        enabled: prior?.enabled ?? savedPrior?.enabled ?? true,
      };
      let result: ProviderSaveResult;
      let storedRef = "";
      let storedHint: string | null = savedPrior?.secretHint ?? null;
      if (exists && entered) {
        // H-09: existing provider + new key -> PUT the provider first (empty
        // secret_ref keeps the old ref), then PUT the secret with if_revision
        // of that write. A failed provider save never rotates the old key.
        const updated = await persistProvider(record, current.revision);
        setSaveNote("Đang lưu khoá vào kho bảo mật…");
        const stored = await storeProviderApiKey(recordId, entered, updated.revision);
        storedRef = stored.secret_ref;
        storedHint = stored.secret_hint ?? storedHint;
        result = {
          ...updated,
          provider: { ...updated.provider, secret_ref: storedRef, secret_hint: storedHint },
        };
      } else if (!exists && entered) {
        // New provider + key -> PUT the secret first so the provider carries
        // its ref; if the provider write fails, DELETE the secret to roll back.
        setSaveNote("Đang lưu khoá vào kho bảo mật…");
        const stored = await storeProviderApiKey(recordId, entered);
        storedRef = stored.secret_ref;
        storedHint = stored.secret_hint ?? storedHint;
        try {
          result = await persistProvider(
            { ...record, secret_ref: storedRef },
            current.revision,
          );
        } catch (cause) {
          try {
            await deleteProviderSecret(recordId);
          } catch {
            // Best-effort rollback: the provider save error is the one shown.
          }
          throw cause;
        }
      } else {
        // No new key: an existing record keeps its stored ref server-side and
        // a new local provider is written without one.
        result = await persistProvider(record, current.revision);
      }
      const savedHeaders =
        result.provider.headers && typeof result.provider.headers === "object"
          ? { ...result.provider.headers }
          : headers;
      setSaved((items) => [
        ...items.filter((item) => item.id !== result.provider.id),
        {
          id: result.provider.id,
          presetId: record.kind as ProviderPresetId,
          name: result.provider.name,
          baseUrl: record.base_url,
          model: record.model,
          models: recordModels(draftToSave),
          apiKey: "",
          secretRef: storedRef || plainSecretRef(result.provider.secret_ref),
          secretHint: result.provider.secret_hint ?? storedHint,
          headers: savedHeaders,
          timeout: result.provider.timeout ?? record.timeout,
          retry: result.provider.retry ?? record.retry,
          enabled: result.provider.enabled ?? record.enabled,
          // A key just stored in the keyring opens; an edit without a new key
          // keeps whatever readiness the list reported before.
          ready: entered ? true : (savedPrior?.ready ?? true),
        },
      ]);
      setSaveNote(`Đã lưu "${result.provider.name}" vào cấu hình.`);
      // Stay on the record that was just written: the form keeps showing what is
      // stored (instead of silently jumping back to the OpenAI preset, which is
      // what made "which provider am I editing?" impossible to answer).
      setDraft({
        presetId: record.kind as ProviderPresetId,
        name: result.provider.name,
        baseUrl: record.base_url,
        model: result.provider.model,
        models:
          Array.isArray(result.provider.models) && result.provider.models.length > 0
            ? result.provider.models
            : [result.provider.model],
        apiKey: "",
        headers: savedHeaders,
      });
      setEditingId(result.provider.id);
      // The record now exists with its key, so the provider can be asked what it
      // serves: the picker fills itself instead of asking for ids from memory.
      void loadCatalog(result.provider.id, result.provider.name);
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

  // F-057: editing reopens the same record — the id is kept, and the credential
  // field starts empty because the list only ever shows a ref's scheme. An empty
  // key on save means "keep the stored credential"; typing a new one replaces it.
  const startEdit = (item: SavedProvider) => {
    setDraft({
      presetId: item.presetId,
      name: item.name,
      baseUrl: item.baseUrl,
      model: item.model,
      models: item.models.length > 0 ? item.models : [item.model],
      apiKey: "",
      headers: item.headers ? { ...item.headers } : {},
    });
    // This record's own list lives in the draft, so the picker shows exactly its
    // models; a catalogue fetched for another host is dropped, not reused.
    setFetched(null);
    setCatalogNote(null);
    setEditingId(item.id);
    setSaveNote(`Đang sửa "${item.name}".`);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setDraft(emptyDraft());
    setSaveNote("");
  };

  // F-057: the catalogue comes from the provider's own `GET {base_url}/models`,
  // through the saved record (that is where the key is). A refusal is reported
  // with the probe's own codes and leaves the preset suggestions in place.
  const loadCatalog = async (id: string, name: string) => {
    // The answer belongs to the endpoint the request went to: record that URL
    // with the list so a later edit of another provider cannot read it back.
    const baseUrl = draft.baseUrl.trim().replace(/\/+$/, "");
    setCatalogBusy(true);
    setCatalogNote({ baseUrl, text: "Đang lấy danh sách model từ nhà cung cấp…" });
    try {
      const result = await fetchProviderModels(id);
      if (!result.ok || result.models.length === 0) {
        setCatalogNote({
          baseUrl,
          text: `${
            PROBE_TEXT[result.code ?? ""] ?? "Không lấy được danh sách model"
          } — ${name} không trả danh sách; vẫn chọn được từ gợi ý preset.`,
        });
        return;
      }
      setFetched({ baseUrl, models: result.models });
      setCatalogNote({
        baseUrl,
        text: `${result.models.length} model lấy từ ${name} · ${result.latency_ms} ms`,
      });
    } catch (cause) {
      setCatalogNote({
        baseUrl,
        text:
          cause instanceof Error
            ? cause.message
            : "Không lấy được danh sách model của nhà cung cấp.",
      });
    } finally {
      setCatalogBusy(false);
    }
  };

  //: Everything the picker shows belongs to *this* draft: a catalogue fetched for
  //: this exact endpoint, the preset's suggestions for it, and the models already
  //: on the record. Nothing fetched for another provider can survive here.
  const baseUrlKey = draft.baseUrl.trim().replace(/\/+$/, "");
  const fetchedHere =
    fetched !== null && fetched.baseUrl === baseUrlKey ? fetched.models : [];
  const catalogModels = Array.from(
    new Set([...fetchedHere, ...(presetOfDraft(draft)?.models ?? []), ...draft.models]),
  );
  const noteForUrl =
    catalogNote !== null && catalogNote.baseUrl === baseUrlKey ? catalogNote.text : "";
  //: What the list actually renders, filtered by the search box.
  const needle = modelQuery.trim().toLowerCase();
  const visibleModels =
    needle.length === 0
      ? catalogModels
      : catalogModels.filter((model) => model.toLowerCase().includes(needle));

  //: A provider whose endpoint lists nothing still needs a way in: type the id.
  const addManualModel = () => {
    const name = manualModel.trim();
    if (name.length === 0) {
      return;
    }
    setDraft((current) =>
      current.models.includes(name) ? current : withModelToggled(current, name),
    );
    setManualModel("");
  };

  return (
    <div
      className="settings-overlay"
    >
      <button
        type="button"
        className="settings-overlay__backdrop"
        aria-label="Đóng cấu hình"
        onClick={() => onClose()}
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
          <IconButton aria-label="Đóng cấu hình" ghost onClick={() => onClose()}>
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
                        <li key={item.id}>
                        <strong>{item.name}</strong>
                        <span
                          className="settings-provider-list__model"
                          title={item.models.join(", ")}
                        >
                          {item.models.length > 1
                            ? `${item.model} +${item.models.length - 1}`
                            : item.model}
                        </span>
                        <span className="settings-provider-list__url">
                          {item.baseUrl}
                        </span>
                        <span
                          className="settings-provider-list__key"
                          title="Khoá đã lưu — chỉ hiện 3 ký tự đầu và 3 ký tự cuối, không xem lại được"
                        >
                          {item.secretHint
                            ? `khoá ${item.secretHint}`
                            : item.ready === false
                              ? "khoá chưa dùng được"
                              : "khoá env"}
                        </span>
                        <div className="settings-provider-list__actions">
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            disabled={testing !== null}
                            onClick={() => startEdit(item)}
                            aria-label={`Sửa ${item.name}`}
                          >
                            Sửa
                          </Button>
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
                    label="Base URL"
                    htmlFor="provider-url"
                    error={validation.errors.baseUrl}
                    hint="Dán đúng endpoint; app nhận ra preset từ chính URL này."
                  >
                    <TextInput
                      id="provider-url"
                      mono
                      value={draft.baseUrl}
                      onChange={(event) =>
                        setDraft((current) => withBaseUrl(current, event.target.value))
                      }
                    />
                  </Field>
                </div>

                <section
                  className="settings-model-block"
                  aria-labelledby="provider-models-title"
                >
                  <div className="settings-model-head">
                    <h4 className="settings-model-title" id="provider-models-title">
                      Model của nhà cung cấp
                    </h4>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      disabled={editingId === null || catalogBusy}
                      onClick={() => {
                        if (editingId !== null) {
                          void loadCatalog(editingId, draft.name);
                        }
                      }}
                    >
                      {catalogBusy ? "Đang lấy…" : "Lấy danh sách"}
                    </Button>
                  </div>
                  <p className="settings-note" role="status">
                    {editingId === null
                      ? "Lưu nhà cung cấp trước; sau đó app hỏi chính endpoint của nó danh sách model."
                      : noteForUrl ||
                        `${catalogModels.length} model trong danh sách — bấm “Lấy danh sách” để làm mới từ nhà cung cấp.`}
                  </p>
                  <TextInput
                    mono
                    fill
                    placeholder="Tìm model… (ví dụ kilo-auto)"
                    aria-label="Tìm model"
                    value={modelQuery}
                    onChange={(event) => setModelQuery(event.target.value)}
                  />
                  {validation.errors.model.length > 0 && (
                    <p className="settings-model-error" role="alert">
                      {validation.errors.model}
                    </p>
                  )}
                  <div
                    className="settings-model-list"
                    role="listbox"
                    aria-multiselectable="true"
                    aria-label="Model của nhà cung cấp"
                  >
                    {visibleModels.length === 0 && (
                      <p className="settings-note settings-model-empty">
                        {catalogModels.length === 0
                          ? "Chưa có danh sách model: chọn preset hoặc bấm “Lấy danh sách”."
                          : "Không model nào khớp từ khoá."}
                      </p>
                    )}
                    {visibleModels.map((model) => {
                      const included = draft.models.includes(model);
                      const isDefault = draft.model === model;
                      return (
                        <div
                          key={model}
                          className="settings-model-row"
                          data-included={included ? "true" : "false"}
                        >
                          <button
                            type="button"
                            className="settings-model-row__pick"
                            aria-pressed={included}
                            title={model}
                            onClick={() =>
                              setDraft((current) => withModelToggled(current, model))
                            }
                          >
                            {model}
                          </button>
                          {isDefault ? (
                            <span className="settings-model-row__badge">mặc định</span>
                          ) : (
                            included && (
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                onClick={() =>
                                  setDraft((current) =>
                                    withDefaultModel(current, model),
                                  )
                                }
                              >
                                Đặt mặc định
                              </Button>
                            )
                          )}
                        </div>
                      );
                    })}
                  </div>
                  <div className="settings-model-manual">
                    <TextInput
                      mono
                      fill
                      placeholder="Hoặc nhập id model rồi Enter…"
                      aria-label="Thêm model bằng tay"
                      value={manualModel}
                      onChange={(event) => setManualModel(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter") {
                          event.preventDefault();
                          addManualModel();
                        }
                      }}
                    />
                    <Button type="button" variant="ghost" size="sm" onClick={addManualModel}>
                      Thêm
                    </Button>
                  </div>
                  <p className="settings-note">
                    Đã chọn {draft.models.length}/{MAX_MODELS} · mặc định:{" "}
                    <strong>{draft.model || "chưa chọn"}</strong> — agent dùng model
                    mặc định.
                  </p>
                </section>

                <Field
                  label="Khoá API"
                  htmlFor="provider-api-key"
                  error={
                    draft.apiKey.trim().length > 0 ? validation.errors.apiKey : ""
                  }
                  hint={
                    draft.apiKey.trim().length > 0
                      ? "Khoá được mã hoá vào kho bảo mật của hệ điều hành (DPAPI/Keychain) ngay khi lưu, không vào tệp cấu hình. Ô nhập chỉ hiện 3 ký tự đầu … 3 ký tự cuối và không có nút xem lại."
                      : editingId
                        ? `${savedHint ? `Khoá đã lưu: ${savedHint} — không xem lại được. ` : ""}Để trống giữ nguyên khoá đã lưu; dán khoá mới để thay.`
                        : "Dán thẳng khoá API: nó vào kho bảo mật của hệ điều hành (DPAPI/Keychain), không vào tệp cấu hình. Ô nhập chỉ hiện 3 ký tự đầu … 3 ký tự cuối và không có nút xem lại."
                  }
                >
                  <div className="settings-secret-row">
                    <TextInput
                      id="provider-api-key"
                      mono
                      fill
                      autoComplete="off"
                      spellCheck={false}
                      /* Write-only: masked at the keystroke, no reveal control. */
                      type="password"
                      aria-describedby="provider-api-key-masked"
                      placeholder={editingId ? "để trống = giữ khoá đã lưu" : ""}
                      value={draft.apiKey}
                      onChange={(event) =>
                        setDraft({ ...draft, apiKey: event.target.value })
                      }
                    />
                    <span
                      id="provider-api-key-masked"
                      className="settings-secret-preview"
                      aria-live="polite"
                      title="Chỉ hiển thị 3 ký tự đầu và 3 ký tự cuối; khoá đầy đủ không xem lại được."
                    >
                      {maskKeyPreview(draft.apiKey) ||
                        (editingId
                          ? (savedHint ?? "chưa có khoá hiển thị")
                          : "chưa nhập khoá")}
                    </span>
                  </div>
                </Field>

                <div className="settings-actions">
                  <Button
                    type="button"
                    variant="primary"
                    disabled={!validation.ok || saving}
                    onClick={() => void saveProvider()}
                  >
                    {saving
                      ? "Đang lưu…"
                      : editingId
                        ? "Lưu thay đổi"
                        : "Thêm nhà cung cấp"}
                  </Button>
                  {editingId && (
                    <Button type="button" variant="ghost" onClick={cancelEdit}>
                      Huỷ
                    </Button>
                  )}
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

            {tab === "bindings" && (
              <RoleBindings
                providers={saved.map((item) => ({
                  id: item.id,
                  name: item.name,
                  models: recordModels(item),
                  secretReady: item.ready !== false,
                }))}
                providersLoading={!providersLoaded}
              />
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
                {/* H-05: the M-019 install/upgrade/pin surface
                    (components/skills/SkillsPanel -> SkillsSection), then the
                    catalog list and the `skills.` schema section. */}
                <SkillsInstallPanel />
                <SkillsPanel />
                <ConfigurationCenter section="skills" />
              </div>
            )}

            {tab === "advanced" && <ConfigurationCenter section="advanced" />}

            {tab === "audit" && <AuditLog />}
            {tab === "recommendations" && <ModelRecommendations />}
          </section>
        </div>
      </div>
    </div>
  );
}
