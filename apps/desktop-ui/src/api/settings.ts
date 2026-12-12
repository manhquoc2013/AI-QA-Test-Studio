import { runtimeConfig, type RuntimeConfig } from "../runtime";
import { statusMessage, unreachableMessage } from "./http";

/**
 * F-072 configuration client: the one write/read path over the settings store.
 *
 * The wire contract is frozen in `services/agent-orchestrator/app/api/settings_router.py`:
 *   GET  /settings/schema            -> {items: [{key, type, enum, default, allowed_scopes, secret, restart, description}]}
 *   GET  /settings?scope=&scope_id=  -> {items: [{key, value, source, revision, etag, type, secret, restart, is_set}]}
 *   PUT  /settings/{key}             -> body {value, scope, scope_id, if_revision}  (200 | 409 | 422)
 *   POST /settings/validate          -> {valid, errors, normalized_value}           (dry run)
 *   GET  /settings/audit             -> {items, next_before}
 *
 * TM-3: every call pins `redirect: "error"`. The bearer header gates the local
 * API, so a 3xx (a squatted port answering the request) is a refusal, never a
 * hop that would re-send the token to another host.
 */

export interface SettingsSchemaItem {
  key: string;
  type: string;
  enum: string[];
  /** Schema `default`, camel-cased; a secret default arrives already masked. */
  defaultValue: unknown;
  allowedScopes: string[];
  secret: boolean;
  restart: boolean;
  description: string;
}

export interface SettingsRecord {
  key: string;
  value: unknown;
  source: unknown;
  revision: number | null;
  etag: string;
  type: string;
  secret: boolean;
  restart: boolean;
  isSet: boolean;
}

export interface SettingsFieldError {
  code: string;
  key?: string;
  field?: string;
  expected?: string;
}

export interface SettingsValidateResult {
  valid: boolean;
  errors: SettingsFieldError[];
  normalizedValue: unknown;
}

export interface AuditEntry {
  id: number;
  key: string;
  scope: string;
  scopeId: string;
  revision: number;
  actor: string;
  at: string;
  oldValue: unknown;
  newValue: unknown;
}

export interface AuditPage {
  items: AuditEntry[];
  nextBefore: number | null;
}

export interface SettingsWriteRequest {
  key: string;
  value: unknown;
  scope: string;
  scopeId: string;
  ifRevision: number;
}

export interface SettingsWriteResult {
  record: SettingsRecord;
  etag: string;
}

type UnknownRecord = Record<string, unknown>;

const asRecord = (value: unknown): UnknownRecord =>
  value && typeof value === "object" ? (value as UnknownRecord) : {};

const asString = (value: unknown, fallback = ""): string =>
  typeof value === "string" ? value : fallback;

const asBoolean = (value: unknown): boolean => value === true;

const asNumber = (value: unknown): number | null =>
  typeof value === "number" && Number.isFinite(value) ? value : null;

/** D-4: the response is normalized once, here, so the renderer sees one shape. */
export function normalizeSchemaItem(raw: unknown): SettingsSchemaItem {
  const item = asRecord(raw);
  return {
    key: asString(item.key),
    type: asString(item.type, "string"),
    enum: Array.isArray(item.enum) ? item.enum.map((entry) => String(entry)) : [],
    defaultValue: item.default ?? null,
    allowedScopes: Array.isArray(item.allowed_scopes)
      ? item.allowed_scopes.map((entry) => String(entry))
      : [],
    secret: asBoolean(item.secret),
    restart: asBoolean(item.restart),
    description: asString(item.description),
  };
}

export function normalizeRecord(raw: unknown): SettingsRecord {
  const record = asRecord(raw);
  return {
    key: asString(record.key),
    value: record.value ?? null,
    source: record.source ?? null,
    revision: asNumber(record.revision),
    etag: asString(record.etag),
    type: asString(record.type, "string"),
    secret: asBoolean(record.secret),
    restart: asBoolean(record.restart),
    isSet: asBoolean(record.is_set),
  };
}

function normalizeAuditEntry(raw: unknown): AuditEntry {
  const entry = asRecord(raw);
  return {
    id: asNumber(entry.id) ?? 0,
    key: asString(entry.key),
    scope: asString(entry.scope),
    scopeId: asString(entry.scope_id),
    revision: asNumber(entry.revision) ?? 0,
    actor: asString(entry.actor),
    at: asString(entry.at),
    oldValue: entry.old_value ?? null,
    newValue: entry.new_value ?? null,
  };
}

/** Base error: the path and status survive so the caller can offer a next step. */
export class SettingsApiError extends Error {
  constructor(
    readonly path: string,
    readonly status: number,
    message: string,
    readonly detail: unknown = null,
  ) {
    super(message);
    this.name = "SettingsApiError";
  }
}

/** 409: the row moved under the form. `stale_revision` names the winner. */
export class SettingsConflictError extends SettingsApiError {
  readonly currentRevision: number | null;
  readonly etag: string | null;

  constructor(path: string, detail: unknown) {
    const record = asRecord(detail);
    const code = asString(record.code, "stale_revision");
    super(path, 409, `${path} → ${code}`, detail);
    this.name = "SettingsConflictError";
    this.currentRevision = asNumber(record.current_revision);
    this.etag = typeof record.etag === "string" ? record.etag : null;
  }
}

/** 422: one field refused; the message lands on that field, not on the form. */
export class SettingsValidationError extends SettingsApiError {
  readonly fieldErrors: Record<string, string>;

  constructor(path: string, detail: unknown) {
    const record = asRecord(detail);
    const code = asString(record.code, "invalid_value");
    const field = asString(record.field);
    const expected = asString(record.expected);
    const message = [code, field ? `· ${field}` : "", expected ? `→ ${expected}` : ""]
      .filter(Boolean)
      .join(" ");
    super(path, 422, `${path} → ${message}`, detail);
    this.name = "SettingsValidationError";
    const key = asString(record.key);
    this.fieldErrors = key ? { [key]: message } : {};
  }
}

/** A 422 body may also be a list of per-field facts from the dry run. */
export function fieldErrorsFrom(errors: ReadonlyArray<SettingsFieldError>): Record<string, string> {
  const fieldErrors: Record<string, string> = {};
  for (const error of errors) {
    const key = error.key ?? error.field ?? "";
    if (!key) continue;
    fieldErrors[key] = [error.code, error.field ? `· ${error.field}` : "", error.expected]
      .filter(Boolean)
      .join(" ");
  }
  return fieldErrors;
}

function baseHeaders(config: RuntimeConfig, hasBody: boolean): Record<string, string> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (hasBody) headers["Content-Type"] = "application/json";
  if (config.token) headers.Authorization = `Bearer ${config.token}`;
  return headers;
}

async function readBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

async function fail(response: Response, path: string, detail: unknown): Promise<never> {
  if (response.status === 409) throw new SettingsConflictError(path, detail);
  if (response.status === 422) throw new SettingsValidationError(path, detail);
  throw new SettingsApiError(path, response.status, statusMessage(path, response.status), detail);
}

/** One JSON call. Every settings route goes through here, so TM-3 holds once. */
export async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  config: RuntimeConfig = runtimeConfig(),
): Promise<{ body: T; etag: string }> {
  const hasBody = typeof init.body === "string";
  const extra = (init.headers ?? {}) as Record<string, string>;
  let response: Response;
  try {
    response = await fetch(`http://127.0.0.1:${config.port}${path}`, {
      ...init,
      headers: { ...baseHeaders(config, hasBody), ...extra },
      redirect: "error",
    });
  } catch {
    // A stopped service and a refused CORS preflight both surface here; the
    // browser's own text ("Failed to fetch") names neither.
    throw new Error(unreachableMessage(config.port));
  }
  const body = await readBody(response);
  if (!response.ok) {
    await fail(response, path, body);
  }
  return { body: body as T, etag: response.headers.get("ETag") ?? "" };
}

export async function postJson<T>(
  path: string,
  payload: unknown,
  config: RuntimeConfig = runtimeConfig(),
): Promise<T> {
  const { body } = await requestJson<T>(
    path,
    { method: "POST", body: JSON.stringify(payload) },
    config,
  );
  return body;
}

export async function fetchSchema(config: RuntimeConfig = runtimeConfig()): Promise<SettingsSchemaItem[]> {
  const { body } = await requestJson<{ items?: unknown[] }>("/settings/schema", {}, config);
  return (body.items ?? []).map(normalizeSchemaItem);
}

export async function fetchSettings(
  scope = "global",
  scopeId = "",
  config: RuntimeConfig = runtimeConfig(),
): Promise<SettingsRecord[]> {
  const query = `?scope=${encodeURIComponent(scope)}&scope_id=${encodeURIComponent(scopeId)}`;
  const { body } = await requestJson<{ items?: unknown[] }>(`/settings${query}`, {}, config);
  return (body.items ?? []).map(normalizeRecord);
}

export async function putSetting(
  request: SettingsWriteRequest,
  config: RuntimeConfig = runtimeConfig(),
): Promise<SettingsWriteResult> {
  const path = `/settings/${encodeURIComponent(request.key)}`;
  const payload = {
    value: request.value,
    scope: request.scope,
    scope_id: request.scopeId,
    // Compare-and-set: the store refuses a write that saw an older row.
    if_revision: request.ifRevision,
  };
  const { body, etag } = await requestJson<unknown>(
    path,
    { method: "PUT", body: JSON.stringify(payload) },
    config,
  );
  return { record: normalizeRecord(body), etag };
}

export async function deleteSetting(
  key: string,
  ifRevision: number,
  scope = "global",
  scopeId = "",
  config: RuntimeConfig = runtimeConfig(),
): Promise<void> {
  const query = `?scope=${encodeURIComponent(scope)}&scope_id=${encodeURIComponent(scopeId)}`;
  await requestJson<unknown>(
    `/settings/${encodeURIComponent(key)}${query}`,
    { method: "DELETE", headers: { "If-Match": `"${ifRevision}"` } },
    config,
  );
}

export async function fetchAudit(
  path: string,
  options: { before?: number | null; limit?: number; key?: string } = {},
  config: RuntimeConfig = runtimeConfig(),
): Promise<AuditPage> {
  const params = new URLSearchParams();
  params.set("limit", String(options.limit ?? 20));
  if (typeof options.before === "number") params.set("before", String(options.before));
  if (options.key) params.set("key", options.key);
  const { body } = await requestJson<{ items?: unknown[]; next_before?: unknown }>(
    `${path}?${params.toString()}`,
    {},
    config,
  );
  const items = (body.items ?? []).map(normalizeAuditEntry);
  return { items, nextBefore: asNumber(body.next_before) };
}
