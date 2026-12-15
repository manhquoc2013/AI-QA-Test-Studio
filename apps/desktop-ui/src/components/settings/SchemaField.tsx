import { useEffect, useRef, useState } from "react";
import { Badge, Field, Select, Switch, TextInput } from "../../ui";
import type { SettingsRecord, SettingsSchemaItem } from "../../api/settings";

/**
 * F-072 AC-13 — the only place a credential may become a wire value.
 *
 * A secret setting is never a literal: the form edits a *reference*
 * (`keyring://<name>` or `env://<NAME>`), the store keeps it, and the screen
 * only ever renders `<scheme>://***`. The allow-list below is what refuses a
 * pasted key: a scheme outside it is reported on the field and never sent.
 */
export const SECRET_SCHEMES = ["keyring", "env"] as const;
export type SecretScheme = (typeof SECRET_SCHEMES)[number];

/** How a stored reference renders: scheme kept, key and value gone. */
export function maskedRef(value: unknown): string {
  const raw = typeof value === "string" ? value : value && typeof value === "object"
    ? String((value as { $secret?: unknown }).$secret ?? "")
    : "";
  const scheme = raw.slice(0, raw.indexOf("://"));
  return SECRET_SCHEMES.includes(scheme as SecretScheme) ? `${scheme}${MASK_SUFFIX}` : MASK_SUFFIX;
}

/** True when the value is the display mask rather than a reference to write. */
export function isMasked(value: unknown): boolean {
  const raw = typeof value === "string" ? value : "";
  return raw.endsWith(MASK_SUFFIX) || raw === "***";
}

// Match credential-bearing names without tripping over benign counters such as
// `max_tokens` or `token_budget`: a bare "token" only counts when it is the
// final segment (`token`, `access_token`, `authToken`).
const SECRET_KEY_HINT =
  /secret|password|passwd|credential|api[_-]?key|apikey|private[_-]?key|token$/i;

/**
 * SEC-R2 — a structured value that carries a credential reference never reaches
 * the DOM as text: `models.providers` items hold `secret_ref`/`$secret`
 * locators, and echoing them into a JSON box would put a real reference (and a
 * writable one) on screen. Such a value is rendered read-only instead.
 */
export function containsSecret(value: unknown, depth = 0): boolean {
  if (depth > 6) return false;
  if (Array.isArray(value)) return value.some((entry) => containsSecret(entry, depth + 1));
  if (value && typeof value === "object") {
    return Object.entries(value as Record<string, unknown>).some(
      ([key, entry]) =>
        key === "$secret" || SECRET_KEY_HINT.test(key) || containsSecret(entry, depth + 1),
    );
  }
  return false;
}

export interface SecretDraft {
  /** A complete, allow-listed reference the caller may PUT. */
  ref: string | null;
  /** What the form shows: the mask, or the typed reference's scheme. */
  display: string;
  error: string | null;
}

/** Parse the field text into a `$secret` reference or a field-level error. */
export function parseSecretDraft(text: string): SecretDraft {
  const trimmed = text.trim();
  if (!trimmed) return { ref: null, display: "", error: null };
  const scheme = trimmed.slice(0, trimmed.indexOf("://"));
  if (!trimmed.includes("://")) {
    return {
      ref: null,
      display: trimmed,
      error: `Cần dạng keyring://<tên> hoặc env://<TÊN>.`,
    };
  }
  if (!SECRET_SCHEMES.includes(scheme as SecretScheme)) {
    return {
      ref: null,
      display: trimmed,
      error: `Scheme “${scheme}” không được phép — chỉ ${SECRET_SCHEMES.join(", ")}.`,
    };
  }
  if (!trimmed.slice(trimmed.indexOf("://") + 3)) {
    return { ref: null, display: trimmed, error: "Tham chiếu còn thiếu tên khoá." };
  }
  return { ref: trimmed, display: `${scheme}${MASK_SUFFIX}`, error: null };
}

/** The request body a secret field writes: `{"$secret": "<scheme>://<key>"}`. */
export function buildSecretRef(ref: string): { $secret: string } {
  return { $secret: ref };
}

export interface SchemaFieldProps {
  item: SettingsSchemaItem;
  /** Draft value; `undefined` means "untouched since load". */
  value: unknown;
  stored?: SettingsRecord;
  error?: string;
  onChange: (key: string, value: unknown) => void;
  onFieldError: (key: string, message: string) => void;
}

/**
 * One schema item -> one control. The control is chosen from `type` alone, so a
 * key added to the registry appears without a code change (AC-11).
 */
export function SchemaField({ item, value, stored, error, onChange, onFieldError }: SchemaFieldProps) {
  const fieldId = `settings-field-${item.key.replace(/[^\w-]+/g, "-")}`;
  const current = value === undefined ? (stored?.isSet ? stored.value : item.defaultValue) : value;
  const hint = item.description || undefined;

  if (item.secret) {
    return (
      <SecretField
        item={item}
        stored={stored}
        fieldId={fieldId}
        hint={hint}
        error={error}
        onChange={onChange}
        onFieldError={onFieldError}
      />
    );
  }

  if (item.type === "boolean") {
    return (
      <Field label={item.key} htmlFor={fieldId} hint={hint} error={error}>
        <Switch
          id={fieldId}
          checked={current === true}
          ariaLabel={item.key}
          onChange={(checked) => onChange(item.key, checked)}
        />
      </Field>
    );
  }

  if (item.type === "enum" && item.enum.length > 0) {
    return (
      <Field label={item.key} htmlFor={fieldId} hint={hint} error={error}>
        <Select
          id={fieldId}
          value={typeof current === "string" ? current : ""}
          onChange={(event) => onChange(item.key, event.target.value)}
        >
          {item.enum.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </Select>
      </Field>
    );
  }

  if (item.type === "number") {
    return (
      <Field label={item.key} htmlFor={fieldId} hint={hint} error={error}>
        <TextInput
          id={fieldId}
          type="number"
          value={typeof current === "number" ? String(current) : ""}
          onChange={(event) => {
            const next = event.target.value;
            onChange(item.key, next === "" ? null : Number(next));
          }}
        />
      </Field>
    );
  }

  if (item.type === "list" || item.type === "object") {
    return (
      <JsonField
        item={item}
        fieldId={fieldId}
        hint={hint}
        error={error}
        current={current}
        onChange={onChange}
        onFieldError={onFieldError}
      />
    );
  }

  return (
    <Field label={item.key} htmlFor={fieldId} hint={hint} error={error}>
      <TextInput
        id={fieldId}
        value={typeof current === "string" ? current : current == null ? "" : String(current)}
        onChange={(event) => onChange(item.key, event.target.value)}
      />
    </Field>
  );
}

interface SecretFieldProps {
  item: SettingsSchemaItem;
  stored?: SettingsRecord;
  fieldId: string;
  hint?: string;
  error?: string;
  onChange: (key: string, value: unknown) => void;
  onFieldError: (key: string, message: string) => void;
}

function SecretField({ item, stored, fieldId, hint, error, onChange, onFieldError }: SecretFieldProps) {
  const [text, setText] = useState("");
  const mask = stored?.isSet ? maskedRef(stored.value) : "";
  const shown = text ? parseSecretDraft(text).display : mask;

  const commit = (next: string) => {
    setText(next);
    const draft = parseSecretDraft(next);
    if (draft.error) {
      onFieldError(item.key, draft.error);
      return;
    }
    if (draft.ref) {
      onChange(item.key, buildSecretRef(draft.ref));
      return;
    }
    // Cleared text: the value stays untouched, so a save never overwrites a
    // stored binding with the mask the form was displaying (TM-2).
    onChange(item.key, undefined);
  };

  return (
    <Field
      label={item.key}
      htmlFor={fieldId}
      hint={hint ?? "Chỉ lưu tham chiếu keyring:// hoặc env://; giá trị thô không vào DB."}
      error={error}
    >
      <div className="settings-row">
        {shown ? (
          <Badge tone={stored?.isSet ? "success" : "neutral"} size="sm">
            {shown}
          </Badge>
        ) : null}
        <TextInput
          id={fieldId}
          mono
          autoComplete="off"
          placeholder="keyring://providers.openai — hoặc env://OPENAI_API_KEY"
          value={text}
          onChange={(event) => commit(event.target.value)}
        />
      </div>
    </Field>
  );
}

interface JsonFieldProps {
  item: SettingsSchemaItem;
  fieldId: string;
  hint?: string;
  error?: string;
  current: unknown;
  onChange: (key: string, value: unknown) => void;
  onFieldError: (key: string, message: string) => void;
}

function JsonField({ item, fieldId, hint, error, current, onChange, onFieldError }: JsonFieldProps) {
  const [text, setText] = useState(() => JSON.stringify(current ?? null, null, 2));
  const [invalid, setInvalid] = useState("");
  // The last parsed value this box emitted. When `current` echoes it back we
  // leave the typed text alone; any other change (Undo, conflict reload) syncs
  // the text to the new value instead of leaving the old JSON on screen.
  const echoRef = useRef<{ value: unknown } | null>(null);

  useEffect(() => {
    if (echoRef.current && Object.is(echoRef.current.value, current)) {
      echoRef.current = null;
      return;
    }
    echoRef.current = null;
    setText(JSON.stringify(current ?? null, null, 2));
    setInvalid("");
  }, [current]);

  if (containsSecret(current)) {
    return (
      <Field
        label={item.key}
        htmlFor={fieldId}
        hint={hint}
        error={error}
      >
        <p className="settings-note">
          Giá trị chứa tham chiếu bí mật nên chỉ đọc ở đây. Sửa qua màn của module
          sở hữu khoá, không sửa tay.
        </p>
      </Field>
    );
  }

  return (
    <Field
      label={item.key}
      htmlFor={fieldId}
      hint={hint ?? "JSON theo đúng kiểu của khoá."}
      error={error ?? (invalid || undefined)}
    >
      <TextInput
        id={fieldId}
        mono
        value={text}
        onChange={(event) => {
          const next = event.target.value;
          setText(next);
          try {
            const parsed: unknown = JSON.parse(next);
            setInvalid("");
            echoRef.current = { value: parsed };
            onChange(item.key, parsed);
          } catch {
            const message = "JSON không hợp lệ.";
            setInvalid(message);
            onFieldError(item.key, message);
          }
        }}
      />
    </Field>
  );
}

// What a stored reference renders as: the kept scheme plus this suffix.
export const MASK_SUFFIX = "://***";
