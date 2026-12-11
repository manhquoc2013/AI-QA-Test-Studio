import { useCallback, useEffect, useMemo, useState } from "react";
import { Button, Field, StateView } from "../../ui";
import {
  SettingsConflictError,
  SettingsValidationError,
  fetchSchema,
  fetchSettings,
  fieldErrorsFrom,
  postJson,
  putSetting,
  type SettingsRecord,
  type SettingsSchemaItem,
  type SettingsValidateResult,
} from "../../api/settings";
import { SchemaField } from "./SchemaField";
import { domainOwner, groupBySection, sectionById, type SettingsSectionId } from "./sections";
import { themePreferenceFromSchema } from "./themeStore";

/** F-056-AC-7 — the dry run the save button is gated on. Writes nothing. */
const VALIDATE_PATH = "/settings/validate";

const SCOPE = "global";

type LoadState = "loading" | "ready" | "error";

/**
 * F-072 — one section of the Configuration Center, rendered from
 * `GET /settings/schema`.
 *
 * Nothing here names a setting key: the schema item's `type` picks the control,
 * `allowed_scopes` and `secret` come from the same row, and a key is written
 * only through `PUT /settings/{key}` carrying the `if_revision` the load read.
 */
export function ConfigurationCenter({ section }: { section: SettingsSectionId }) {
  const meta = sectionById(section);
  const [schema, setSchema] = useState<SettingsSchemaItem[]>([]);
  const [records, setRecords] = useState<Record<string, SettingsRecord>>({});
  const [drafts, setDrafts] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [validity, setValidity] = useState<Record<string, boolean>>({});
  const [state, setState] = useState<LoadState>("loading");
  const [loadError, setLoadError] = useState("");
  const [conflict, setConflict] = useState("");
  const [saving, setSaving] = useState(false);
  const [note, setNote] = useState("");

  const load = useCallback(async (options: { keepDrafts?: boolean } = {}) => {
    setState("loading");
    setLoadError("");
    try {
      const [items, current] = await Promise.all([fetchSchema(), fetchSettings(SCOPE)]);
      setSchema(items);
      setRecords(Object.fromEntries(current.map((record) => [record.key, record])));
      // A conflict reload refreshes revisions without dropping what the person
      // typed: only a fresh section open starts from a clean draft.
      if (!options.keepDrafts) {
        setDrafts({});
        setValidity({});
      }
      setErrors({});
      setState("ready");
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : String(error));
      setState("error");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const items = useMemo(() => groupBySection(schema).get(section) ?? [], [schema, section]);
  const themePreference = useMemo(() => themePreferenceFromSchema(schema), [schema]);

  const changedKeys = items.filter((item) => drafts[item.key] !== undefined).map((item) => item.key);
  const dirty = changedKeys.length > 0;
  // AC-15: a key counts as valid only when the dry run answered `valid: true`;
  // an unanswered check keeps Save disabled instead of racing the PUT.
  const invalid = changedKeys.some((key) => validity[key] !== true);

  const dryRun = useCallback(async (key: string, value: unknown) => {
    try {
      const result = await postJson<SettingsValidateResult>(VALIDATE_PATH, {
        key,
        value,
        scope: SCOPE,
        scope_id: "",
      });
      setValidity((current) => ({ ...current, [key]: result.valid }));
      setErrors((current) => {
        const next = { ...current };
        if (result.valid) {
          delete next[key];
        } else {
          next[key] = fieldErrorsFrom(result.errors)[key] ?? "Giá trị chưa hợp lệ.";
        }
        return next;
      });
      return result.valid;
    } catch (error) {
      setValidity((current) => ({ ...current, [key]: false }));
      setErrors((current) => ({
        ...current,
        [key]: error instanceof Error ? error.message : String(error),
      }));
      return false;
    }
  }, []);

  const change = useCallback(
    (key: string, value: unknown) => {
      setNote("");
      setDrafts((current) => ({ ...current, [key]: value }));
      if (value === undefined) {
        setValidity((current) => ({ ...current, [key]: true }));
        return;
      }
      void dryRun(key, value);
    },
    [dryRun],
  );

  const fieldError = useCallback(
    (key: string, message: string) => {
      setValidity((current) => ({ ...current, [key]: false }));
      setErrors((current) => ({ ...current, [key]: message }));
    },
    [],
  );

  const save = useCallback(async () => {
    if (!dirty || invalid) return;
    setSaving(true);
    setConflict("");
    try {
      for (const key of changedKeys) {
        const value = drafts[key];
        if (value === undefined) continue;
        await putSetting({
          key,
          value,
          scope: SCOPE,
          scopeId: "",
          ifRevision: records[key]?.revision ?? 0,
        });
      }
      setNote(`Đã lưu ${changedKeys.length} mục vào store.`);
      await load();
    } catch (error) {
      if (error instanceof SettingsConflictError) {
        // 409 stale_revision: the row moved after this form loaded it.
        setConflict(
          `Dữ liệu đã thay đổi ở nơi khác (stale_revision). Bản đang sửa không được ghi đè.`,
        );
      } else if (error instanceof SettingsValidationError) {
        setErrors((current) => ({ ...current, ...error.fieldErrors }));
      } else {
        setNote(error instanceof Error ? error.message : String(error));
      }
    } finally {
      setSaving(false);
    }
  }, [changedKeys, dirty, drafts, invalid, load, records]);

  if (state === "loading") {
    return <StateView state="loading" title={`Đang tải ${meta.label}…`} />;
  }

  if (state === "error") {
    return (
      <StateView
        state="error"
        title="Không đọc được cấu hình"
        description={loadError}
        action={
          <Button type="button" variant="secondary" size="sm" onClick={() => void load()}>
            Thử lại
          </Button>
        }
      />
    );
  }

  return (
    <section className="settings-section" aria-label={meta.label}>
      <div className="settings-stack">
        <div className="settings-row">
          <h3 className="settings-content__title">{meta.label}</h3>
        </div>
        <p className="settings-note">{meta.description}</p>

        {conflict ? (
          <p className="settings-note" role="alert">
            {conflict}{" "}
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => void load({ keepDrafts: true })}
            >
              Tải lại
            </Button>
          </p>
        ) : null}

        {items.length === 0 ? (
          <StateView
            state="empty"
            title="Chưa có khoá nào"
            description={`Store chưa khai báo khoá nào thuộc mục ${meta.label}.`}
            action={
              <Button type="button" variant="secondary" size="sm" onClick={() => void load()}>
                Tải lại
              </Button>
            }
          />
        ) : (
          <div className="settings-stack">
            {items.map((item) => {
              const owner = domainOwner(item.key);
              if (owner) {
                // SEC-R1 route B: a key its domain validates is not a generic
                // write door — show what it is and where it is edited.
                return (
                  <Field
                    key={item.key}
                    label={item.key}
                    htmlFor={`settings-owned-${item.key.replace(/[^\w-]+/g, "-")}`}
                    hint={`${owner.owner} sở hữu và kiểm tra khoá này.`}
                  >
                    <p
                      id={`settings-owned-${item.key.replace(/[^\w-]+/g, "-")}`}
                      className="settings-note"
                    >
                      Chỉ đọc ở đây — sửa tại {owner.route}.
                    </p>
                  </Field>
                );
              }
              return (
                <SchemaField
                  key={item.key}
                  item={item}
                  value={drafts[item.key]}
                  stored={records[item.key]}
                  error={errors[item.key]}
                  onChange={change}
                  onFieldError={fieldError}
                />
              );
            })}
          </div>
        )}

        {themePreference ? (
          <p className="settings-note" role="status">
            Giao diện đang đọc từ settings store ({themePreference.choice}).
          </p>
        ) : null}

        <div className="settings-savebar">
          <Button
            type="button"
            variant="primary"
            disabled={!dirty || invalid || saving}
            onClick={() => void save()}
          >
            {saving ? "Đang lưu…" : "Lưu thay đổi"}
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={!dirty || saving}
            onClick={() => {
              setDrafts({});
              setErrors({});
              setValidity({});
              setConflict("");
              setNote("");
            }}
          >
            Hoàn tác
          </Button>
          {note ? (
            <span className="settings-note" role="status">
              {note}
            </span>
          ) : null}
          {invalid ? (
            <span className="settings-note" role="status">
              Còn trường chưa hợp lệ.
            </span>
          ) : null}
        </div>
      </div>
    </section>
  );
}
