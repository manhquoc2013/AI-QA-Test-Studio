import { runtimeConfig, type RuntimeConfig } from "../runtime";

/**
 * Read-only JSON call against the orchestrator's local HTTP API.
 *
 * The same per-launch token that gates `/ws` gates `/settings` and `/projects`
 * (TM-1), so it travels as a bearer header. Errors keep the path and status so
 * the caller can show a message a person can act on.
 */
export async function getJson<T>(
  path: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (config.token) {
    headers.Authorization = `Bearer ${config.token}`;
  }
  const response = await fetch(`http://127.0.0.1:${config.port}${path}`, { headers });
  if (!response.ok) {
    throw new Error(`${path} → HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}
