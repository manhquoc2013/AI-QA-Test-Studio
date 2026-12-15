/**
 * F-059 role -> model assignments, inside Configuration › Phân vai model.
 *
 * The service keeps one whole map (`models.bindings`); this panel reads it,
 * shows every role's current model, and writes the whole map back under the
 * revision it read. A role whose provider is left at "chưa gán" is sent as an
 * explicit `null`, which is the service's unbind path. Saving is refused while
 * a draft the server would reject is still on screen.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { Badge, Button, Field, Select, TextInput } from "../../ui";
import { fetchBindings, saveBindings } from "../../api/models";
import {
  ROLE_INFOS,
  bindingsPayload,
  draftsFromMap,
  emptyBindingDraft,
  modelOptions,
  modelsOf,
  summaryOf,
  unboundRoles,
  validateBindingDrafts,
  withFallbackProvider,
  withRoleProvider,
  type BindingDraft,
  type BindingDrafts,
  type ProviderChoice,
} from "./bindings";

export interface RoleBindingsProps {
  /** Saved providers, with the models each one offers. */
  providers: ReadonlyArray<ProviderChoice>;
}

function messageOf(cause: unknown, fallback: string): string {
  if (cause instanceof Error && cause.message) return cause.message;
  return fallback;
}

export function RoleBindings({ providers }: RoleBindingsProps) {
  const [drafts, setDrafts] = useState<BindingDrafts>(() => draftsFromMap(null));
  const [revision, setRevision] = useState<number | null>(null);
  const [loadNote, setLoadNote] = useState("Đang đọc phân vai model…");
  const [saveNote, setSaveNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [loaded, setLoaded] = useState(false);

  const load = useCallback(async () => {
    setLoadNote("Đang đọc phân vai model…");
    try {
      const body = await fetchBindings();
      setDrafts(draftsFromMap(body.bindings));
      setRevision(body.revision);
      setLoaded(true);
      setLoadNote(
        body.missing_roles.length === 0
          ? "Cả 5 vai trò đã được gán model."
          : `Còn ${body.missing_roles.length} vai trò chưa gán model.`,
      );
    } catch (cause) {
      setLoaded(false);
      setLoadNote(messageOf(cause, "Không đọc được phân vai model."));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const errors = useMemo(
    () => validateBindingDrafts(drafts, providers),
    [drafts, providers],
  );
  const invalid = Object.keys(errors).length > 0;
  const unbound = unboundRoles(drafts);

  const setRole = (roleId: string, next: BindingDraft) => {
    setDrafts((current) => ({ ...current, [roleId]: next }));
    setSaveNote("");
  };

  const save = async () => {
    if (revision === null || invalid || saving) return;
    setSaving(true);
    setSaveNote("Đang lưu phân vai model…");
    try {
      const body = await saveBindings(bindingsPayload(drafts), revision);
      setDrafts(draftsFromMap(body.bindings));
      setRevision(body.revision);
      setSaveNote(
        body.missing_roles.length === 0
          ? "Đã lưu phân vai — cả 5 vai trò đều có provider và model."
          : `Đã lưu — còn ${body.missing_roles.length} vai trò chưa gán.`,
      );
    } catch (cause) {
      setSaveNote(messageOf(cause, "Không lưu được phân vai model."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-stack">
      <div className="settings-role-header">
        <div className="settings-role-heading">
          <h3 className="settings-role-title">Phân vai model</h3>
          <p className="settings-note">
            Mỗi vai trò agent gọi model theo bảng này. Vai trò chưa gán (hoặc
            thiếu model) thì app báo chưa sẵn sàng chạy luồng kiểm thử.
          </p>
        </div>
        <Badge tone={unbound.length === 0 ? "success" : "warning"}>
          {`${ROLE_INFOS.length - unbound.length}/${ROLE_INFOS.length} đã gán`}
        </Badge>
      </div>

      <p className="settings-note" role="status">
        {loadNote}
      </p>

      {providers.length === 0 && (
        <p className="settings-model-empty">
          Chưa có nhà cung cấp nào. Thêm nhà cung cấp ở mục “Nhà cung cấp model”
          trước, rồi quay lại đây gán vai trò.
        </p>
      )}

      <ul className="settings-role-list" aria-label="Phân vai model theo vai trò">
        {ROLE_INFOS.map((role) => {
          const draft = drafts[role.id] ?? emptyBindingDraft();
          const roleErrors = errors[role.id] ?? {};
          const bound = draft.providerId !== "";
          const primaryModels = modelsOf(
            providers.find((item) => item.id === draft.providerId) ?? {},
          );
          const primaryModelOptions = bound
            ? modelOptions(primaryModels, draft.model)
            : [];
          const fallbackChoices = providers.filter(
            (item) => item.id !== draft.providerId,
          );
          const fallbackModels = modelsOf(
            providers.find((item) => item.id === draft.fallbackProviderId) ?? {},
          );
          const fallbackModelOptions =
            bound && draft.fallbackProviderId !== ""
              ? modelOptions(fallbackModels, draft.fallbackModel)
              : [];
          const primaryId = `role-${role.id}-provider`;
          const modelId = `role-${role.id}-model`;
          const tokensId = `role-${role.id}-max-tokens`;
          const fallbackId = `role-${role.id}-fallback`;
          const fallbackModelId = `role-${role.id}-fallback-model`;

          return (
            <li
              key={role.id}
              className="settings-role-row"
              aria-labelledby={`${role.id}-label`}
            >
              <div className="settings-role-head">
                <strong id={`${role.id}-label`} className="settings-role-name">
                  {role.label}
                </strong>
                <code className="settings-role-id">{role.id}</code>
                <span
                  className={
                    bound
                      ? "settings-role-state settings-role-state--bound"
                      : "settings-role-state"
                  }
                >
                  {bound ? summaryOf(draft, providers) : "Chưa gán"}
                </span>
              </div>
              <p className="settings-note settings-role-hint">{role.hint}</p>

              <div className="settings-role-grid">
                <Field label="Nhà cung cấp" htmlFor={primaryId}>
                  <Select
                    id={primaryId}
                    value={draft.providerId}
                    onChange={(event) =>
                      setRole(
                        role.id,
                        withRoleProvider(draft, event.target.value, providers),
                      )
                    }
                  >
                    <option value="">— chưa gán —</option>
                    {providers.map((provider) => (
                      <option key={provider.id} value={provider.id}>
                        {provider.name}
                      </option>
                    ))}
                  </Select>
                </Field>

                <Field label="Model" htmlFor={modelId} error={roleErrors.model}>
                  <Select
                    id={modelId}
                    mono
                    disabled={!bound}
                    value={draft.model}
                    onChange={(event) =>
                      setRole(role.id, { ...draft, model: event.target.value })
                    }
                  >
                    {!bound && <option value="">—</option>}
                    {bound && primaryModelOptions.length === 0 && (
                      <option value="">— chưa có model —</option>
                    )}
                    {primaryModelOptions.map((model) => (
                      <option key={model} value={model}>
                        {primaryModels.includes(model) ? model : `${model} (đang dùng)`}
                      </option>
                    ))}
                  </Select>
                </Field>

                <Field
                  label="max_tokens"
                  htmlFor={tokensId}
                  hint="Để trống = theo mặc định của nhà cung cấp."
                  error={roleErrors.maxTokens}
                >
                  <TextInput
                    id={tokensId}
                    mono
                    inputMode="numeric"
                    disabled={!bound}
                    placeholder="mặc định"
                    value={draft.maxTokens}
                    onChange={(event) =>
                      setRole(role.id, { ...draft, maxTokens: event.target.value })
                    }
                  />
                </Field>
              </div>

              <div className="settings-role-grid settings-role-grid--fallback">
                <Field
                  label="Fallback khi 5xx/timeout — nhà cung cấp"
                  htmlFor={fallbackId}
                  error={roleErrors.fallbackModel}
                >
                  <Select
                    id={fallbackId}
                    disabled={!bound}
                    value={draft.fallbackProviderId}
                    onChange={(event) =>
                      setRole(
                        role.id,
                        withFallbackProvider(draft, event.target.value, providers),
                      )
                    }
                  >
                    <option value="">Không có fallback</option>
                    {fallbackChoices.map((provider) => (
                      <option key={provider.id} value={provider.id}>
                        {provider.name}
                      </option>
                    ))}
                  </Select>
                </Field>

                <Field label="Fallback — model" htmlFor={fallbackModelId}>
                  <Select
                    id={fallbackModelId}
                    mono
                    disabled={!bound || draft.fallbackProviderId === ""}
                    value={draft.fallbackModel}
                    onChange={(event) =>
                      setRole(role.id, {
                        ...draft,
                        fallbackModel: event.target.value,
                      })
                    }
                  >
                    {(draft.fallbackProviderId === "" || fallbackModelOptions.length === 0) && (
                      <option value={draft.fallbackModel}>
                        {draft.fallbackModel || "—"}
                      </option>
                    )}
                    {fallbackModelOptions.map((model) => (
                      <option key={model} value={model}>
                        {fallbackModels.includes(model) ? model : `${model} (đang dùng)`}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
            </li>
          );
        })}
      </ul>

      <div className="settings-savebar">
        <Button
          type="button"
          variant="primary"
          disabled={revision === null || invalid || saving || !loaded}
          onClick={() => void save()}
        >
          {saving ? "Đang lưu…" : "Lưu phân vai"}
        </Button>
        <Button type="button" variant="ghost" disabled={saving} onClick={() => void load()}>
          Đọc lại
        </Button>
        <span className="settings-note" role="status">
          {saveNote ||
            (unbound.length === 0
              ? "Cả 5 vai trò đã có model."
              : `Còn ${unbound.length} vai trò chưa gán.`)}
        </span>
      </div>
    </div>
  );
}
