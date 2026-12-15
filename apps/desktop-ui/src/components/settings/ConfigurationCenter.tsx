import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button, Field, StateView } from "../../ui";
import {
  SettingsConflictError,
  SettingsValidationError,
  fetchSchema,
  fetchSettings,
  fieldErrorsFrom,
  putSetting,
  requestJson,
  type SettingsRecord,
  type SettingsSchemaItem,
  type SettingsValidateResult,
} from "../../api/settings";
import { SchemaField } from "./SchemaField";
import { domainOwner, groupBySection, sectionById, type SettingsSectionId } from "./sections";
import { THEME_SETTING_KEY } from "./themeStore";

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

  // Per-key request sequencing + abort: a slow dry run for an older value must
  // never overwrite validity/errors for a newer draft.
  const validationSeqRef = useRef<Record<string, number>>({});
  const validationAbortRef = useRef<Record<string, AbortController>>({});
  // Latest drafts for async save reconciliation (a field edited while its PUT
  // is in flight must keep its new draft instead of being cleared).
  const draftsRef = useRef(drafts);
  draftsRef.current = drafts;

  const cancelPending = useCallback((key?: string) => {
    const keys = key !== undefined ? [key] : Object.keys(validationSeqRef.current);
    for (const entryKey of keys) {
      validationAbortRef.current[entryKey]?.abort();
      delete validationAbortRef.current[entryKey];
      validationSeqRef.current[entryKey] =
        (validationSeqRef.current[entryKey] ?? 0) + 1;
    }
  }, []);

  const load = useCallback(async (options: { keepDrafts?: boolean } = {}) => {
    cancelPending();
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
  }, [cancelPending]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    return () => cancelPending();
  }, [cancelPending]);

  const sectionItems = useMemo(
    () => groupBySection(schema).get(section) ?? [],
    [schema, section],
  );
  const items = useMemo(() => {
    // The dialog carries its own theme control and writes the same store row, so
    // the generic list skips that key instead of showing a second select for it.
    return section === "general"
      ? sectionItems.filter((item) => item.key !== THEME_SETTING_KEY)
      : sectionItems;
  }, [section, sectionItems]);

  const changedKeys = items.filter((item) => drafts[item.key] !== undefined).map((item) => item.key);
  const dirty = changedKeys.length > 0;
  // AC-15: a key counts as valid only when the dry run answered `valid: true`;
  // an unanswered check keeps Save disabled instead of racing the PUT.
  const invalid = changedKeys.some((key) => validity[key] !== true);

  const dryRun = useCallback(async (key: string, value: unknown) => {
    validationAbortRef.current[key]?.abort();
    validationSeqRef.current[key] = (validationSeqRef.current[key] ?? 0) + 1;
    const seq = validationSeqRef.current[key];
    const controller = new AbortController();
    validationAbortRef.current[key] = controller;
    // A new draft is unvalidated until its own dry run answers: a previous
    // `true` must not enable Save while this request is still in flight.
    setValidity((current) => ({ ...current, [key]: false }));
    try {
      const { body: result } = await requestJson<SettingsValidateResult>(
        VALIDATE_PATH,
        {
          method: "POST",
          body: JSON.stringify({
            key,
            value,
            scope: SCOPE,
            scope_id: "",
          }),
          signal: controller.signal,
        },
      );
      if (validationSeqRef.current[key] !== seq || controller.signal.aborted) {
        return false;
      }
      if (validationAbortRef.current[key] === controller) {
        delete validationAbortRef.current[key];
      }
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
      if (validationSeqRef.current[key] !== seq || controller.signal.aborted) {
        return false;
      }
      if (validationAbortRef.current[key] === controller) {
        delete validationAbortRef.current[key];
      }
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
        cancelPending(key);
        setValidity((current) => {
          const next = { ...current };
          delete next[key];
          return next;
        });
        setErrors((current) => {
          const next = { ...current };
          delete next[key];
          return next;
        });
        return;
      }
      void dryRun(key, value);
    },
    [cancelPending, dryRun],
  );

  const fieldError = useCallback(
    (key: string, message: string) => {
      cancelPending(key);
      setValidity((current) => ({ ...current, [key]: false }));
      setErrors((current) => ({ ...current, [key]: message }));
    },
    [cancelPending],
  );

  const save = useCallback(async () => {
    if (!dirty || invalid) return;
    setSaving(true);
    setConflict("");
    const pending = changedKeys.map((key) => ({ key, value: drafts[key] }));
    let savedCount = 0;
    try {
      for (const { key, value } of pending) {
        if (value === undefined) continue;
        const result = await putSetting({
          key,
          value,
          scope: SCOPE,
          scopeId: "",
          ifRevision: records[key]?.revision ?? 0,
        });
        savedCount += 1;
        // Reconcile each key as soon as it lands: its revision advances and (if
        // untouched since the request) its draft clears. A later key's failure
        // therefore leaves this key clean, and a retry only re-sends keys that
        // are still dirty — never an already-saved key with a stale revision.
        setRecords((current) => {
          const prior = current[key];
          const revision = result.record.revision;
          if (revision === null) return current;
          return {
            ...current,
            [key]: {
              ...(prior ?? {
                key,
                value,
                source: null,
                revision,
                etag: result.etag,
                type: "",
                secret: false,
                restart: false,
                isSet: true,
              }),
              value,
              revision,
              etag: result.etag || prior?.etag || "",
              isSet: true,
            },
          };
        });
        if (draftsRef.current[key] === value) {
          setDrafts((current) => {
            if (current[key] !== value) return current;
            const next = { ...current };
            delete next[key];
            return next;
          });
          setValidity((current) => {
            const next = { ...current };
            delete next[key];
            return next;
          });
          setErrors((current) => {
            const next = { ...current };
            delete next[key];
            return next;
          });
        }
      }
      setNote(savedCount === 1 ? "Đã lưu thay đổi." : `Đã lưu ${savedCount} thay đổi.`);
      await load();
    } catch (error) {
      if (error instanceof SettingsConflictError) {
        // 409 stale_revision: the row moved after this form loaded it.
        setConflict(
          `Cấu hình vừa được thay đổi ở nơi khác. Bản đang sửa không được ghi đè.${
            savedCount > 0 ? ` Đã lưu ${savedCount} mục trước đó; chỉ còn mục này cần tải lại.` : ""
          }`,
        );
      } else if (error instanceof SettingsValidationError) {
        setErrors((current) => ({ ...current, ...error.fieldErrors }));
      } else {
        const message = error instanceof Error ? error.message : String(error);
        setNote(savedCount > 0 ? `Đã lưu ${savedCount} mục, nhưng còn lỗi: ${message}` : message);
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

  // Nothing left to render: this section only held the theme row the dialog owns.
  if (items.length === 0 && sectionItems.length > 0) {
    return null;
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
            title="Chưa có mục nào"
            description={`Phần ${meta.label} chưa có mục nào để cấu hình.`}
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
                    hint={`${owner.owner} quản lý mục này.`}
                  >
                    <p
                      id={`settings-owned-${item.key.replace(/[^\w-]+/g, "-")}`}
                      className="settings-note"
                    >
                      Chỉ đọc ở đây — sửa trong {owner.route}.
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
