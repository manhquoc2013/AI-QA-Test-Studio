/**
 * F-057 provider client: the read/write path over `models.providers`.
 *
 * The record shape is the service's own (`app/models/providers.py:45-56`); the
 * credential travels as a **reference** (`secret_ref`), never as a literal, so
 * nothing here can put a key in a request body. Reads and writes share
 * `requestJson`, which pins `redirect: "error"` and the friendly error text.
 */
import { runtimeConfig, type RuntimeConfig } from "../runtime";
import { requestJson } from "./settings";

/** The masked form GET returns for a secret/header ref: never writable. */
export interface MaskedSecretRef {
  $secret?: string;
  is_set?: boolean;
}

export type ProviderSecretRef = string | MaskedSecretRef | null;
export type ProviderHeaders = Record<string, unknown>;

export interface ProviderRecord {
  id: string;
  kind: string;
  name: string;
  base_url: string;
  /** The default model; always the first entry of `models`. */
  model: string;
  /**
   * Every model this endpoint serves, default first. Absent on a record written
   * before the field existed — callers fall back to `[model]`.
   */
  models?: string[];
  secret_ref: ProviderSecretRef;
  /**
   * Masked preview of a keyring-stored key: first 3 … last 3 characters, or
   * `null` for an env ref / unreadable entry. Server-derived; never writable.
   */
  secret_hint?: string | null;
  /** Allow-listed request headers; GET masks secret header refs. */
  headers?: ProviderHeaders;
  /** List-only: whether the ref currently opens to a value (never the value). */
  secret_ready?: boolean;
  timeout: number;
  retry: number;
  enabled: boolean;
}

export interface ProviderList {
  items: ProviderRecord[];
  revision: number;
  etag: string;
}

export interface ProviderSaveResult {
  provider: ProviderRecord;
  revision: number;
  etag: string;
}

/** Every provider the ladder resolves here, with the layer's own revision. */
export async function listProviders(
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProviderList> {
  const { body } = await requestJson<ProviderList>("/models/providers", {}, config);
  return body;
}

/** One upsert, guarded by the revision the list read. A 409 means "re-read". */
export async function saveProvider(
  record: ProviderRecord,
  ifRevision: number,
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProviderSaveResult> {
  // The id travels in the path only: `WRITABLE_FIELDS` is the record minus `id`
  // plus `if_revision`, and a body that repeats the id is refused as unknown.
  const { id, ...fields } = record;
  const { body } = await requestJson<ProviderSaveResult>(
    `/models/providers/${encodeURIComponent(id)}`,
    { method: "PUT", body: JSON.stringify({ ...fields, if_revision: ifRevision }) },
    config,
  );
  return body;
}

export interface ProviderSecretResult {
  secret_ref: string;
  /** First 3 … last 3 characters of the stored key; the only form it is shown in. */
  secret_hint?: string | null;
}

/** Store an API key in the OS keyring; the record keeps only the returned ref. */
export async function storeProviderApiKey(
  id: string,
  apiKey: string,
  ifRevision?: number,
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProviderSecretResult> {
  const payload: Record<string, unknown> = { api_key: apiKey };
  if (typeof ifRevision === "number") {
    payload.if_revision = ifRevision;
  }
  const { body } = await requestJson<ProviderSecretResult>(
    `/models/providers/${encodeURIComponent(id)}/secret`,
    { method: "PUT", body: JSON.stringify(payload) },
    config,
  );
  return body;
}

/** Roll back a stored secret when a new record's write fails. */
export async function deleteProviderSecret(
  id: string,
  ifRevision?: number,
  config: RuntimeConfig = runtimeConfig(),
): Promise<void> {
  const payload: Record<string, unknown> = {};
  if (typeof ifRevision === "number") {
    payload.if_revision = ifRevision;
  }
  const init: RequestInit =
    Object.keys(payload).length > 0
      ? { method: "DELETE", body: JSON.stringify(payload) }
      : { method: "DELETE" };
  await requestJson<unknown>(
    `/models/providers/${encodeURIComponent(id)}/secret`,
    init,
    config,
  );
}

/** Remove one record. The revision makes the read-then-delete a single CAS. */
export async function deleteProvider(
  id: string,
  ifRevision: number,
  config: RuntimeConfig = runtimeConfig(),
): Promise<{ deleted: string; revision: number }> {
  const { body } = await requestJson<{ deleted: string; revision: number }>(
    `/models/providers/${encodeURIComponent(id)}`,
    { method: "DELETE", body: JSON.stringify({ if_revision: ifRevision }) },
    config,
  );
  return body;
}

/** One bounded connection test: five probe codes, 5 s, never echoes the key. */
export interface ProviderProbeResult {
  ok: boolean;
  /** `AUTH`, `HTTP_4XX`, `TIMEOUT`, `TLS`, `DNS`, `TRANSPORT`, or null when ok. */
  code: string | null;
  http_status: number | null;
  latency_ms: number;
  checked_at: string;
  message: string;
  cached: boolean;
}

/**
 * `POST /models/providers/{id}/test` — the app's own probe over the *stored*
 * record, so it reports what the service can actually reach, keyring key and
 * all. `refresh` spends one more provider request instead of a cached answer.
 */
export async function testProvider(
  id: string,
  refresh = true,
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProviderProbeResult> {
  const query = refresh ? "?refresh=true" : "";
  const { body } = await requestJson<ProviderProbeResult>(
    `/models/providers/${encodeURIComponent(id)}/test${query}`,
    { method: "POST" },
    config,
  );
  return body;
}

/** What the provider itself answers on `GET {base_url}/models`. */
export interface ProviderModelList {
  ok: boolean;
  /** Probe code (`AUTH`, `HTTP_4XX`, `TIMEOUT`, `TLS`, `DNS`, `TRANSPORT`) or null. */
  code: string | null;
  http_status: number | null;
  latency_ms: number;
  models: string[];
  message: string;
}

/**
 * `GET /models/providers/{id}/models` — the catalogue the person picks from
 * instead of typing model ids. It reads the *saved* record, so the key has to be
 * in the keyring already; a refused catalogue comes back as a probe code.
 */
export async function fetchProviderModels(
  id: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProviderModelList> {
  const { body } = await requestJson<ProviderModelList>(
    `/models/providers/${encodeURIComponent(id)}/models`,
    {},
    config,
  );
  return body;
}

/** One role's model assignment (F-059). `fallback` carries no token budget. */
export interface RoleBinding {
  provider_id: string;
  model: string;
  max_tokens: number | null;
  fallback: { provider_id: string; model: string } | null;
}

/** The whole map, every role present in the service's pinned order. */
export interface BindingMap {
  bindings: Record<string, RoleBinding | null>;
  /** The service's pinned role vocabulary, in order (additive; older servers omit it). */
  roles?: string[];
  revision: number;
  etag: string;
  missing_roles: string[];
  scope?: string;
  scope_id?: string;
}

/** `GET /models/bindings` — which provider/model each of the five roles calls. */
export async function fetchBindings(
  config: RuntimeConfig = runtimeConfig(),
): Promise<BindingMap> {
  const { body } = await requestJson<BindingMap>("/models/bindings", {}, config);
  return body;
}

/**
 * `PUT /models/bindings` — one whole map, guarded by the revision the read
 * returned. A role whose entry is `null` is unbound; a 409 means "read again".
 */
export async function saveBindings(
  bindings: Record<string, RoleBinding | null>,
  ifRevision: number,
  config: RuntimeConfig = runtimeConfig(),
): Promise<BindingMap> {
  const { body } = await requestJson<BindingMap>(
    "/models/bindings",
    { method: "PUT", body: JSON.stringify({ bindings, if_revision: ifRevision }) },
    config,
  );
  return body;
}

/** One per-role model suggestion from `GET /models/recommendations` (F-121 OD-4). */
export interface Suggestion {
  role: string;
  from_model: string;
  to_model: string;
  reason: string;
  estimated_saving_pct: number | null;
  quality_comparable: boolean | null;
  calls: number;
}

export interface ModelRecommendations {
  suggestions: Suggestion[];
  thresholds?: Record<string, unknown>;
}

/** `GET /models/recommendations` — suggestions derived from real call history. */
export async function fetchModelRecommendations(
  config: RuntimeConfig = runtimeConfig(),
): Promise<ModelRecommendations> {
  const { body } = await requestJson<ModelRecommendations>(
    "/models/recommendations",
    {},
    config,
  );
  return body;
}
