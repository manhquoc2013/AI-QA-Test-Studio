/**
 * Where the UI finds the orchestrator.
 *
 * Packaged shell: the Rust side generates the token, picks the port by starting
 * the sidebar process, and injects `window.__AI_QA_RUNTIME__` through Tauri's
 * `initialization_script` before any app code runs.
 *
 * Browser (`npm run dev` without Tauri): fall back to Vite env
 * (`VITE_QA_ORCH_PORT` / `VITE_QA_ORCH_TOKEN`), then to the orchestrator default.
 */
export interface RuntimeConfig {
  port: number;
  token: string | null;
}

declare global {
  interface Window {
    __AI_QA_RUNTIME__?: { port?: number; token?: string };
  }
}

/** The orchestrator's default port (`app/api/server.py`: DEFAULT_PORT). */
export const DEFAULT_ORCHESTRATOR_PORT = 8765;

function parsePort(value: unknown): number {
  const port = typeof value === "string" ? Number(value) : value;
  return typeof port === "number" &&
    Number.isInteger(port) &&
    port > 0 &&
    port < 65536
    ? port
    : DEFAULT_ORCHESTRATOR_PORT;
}

export function runtimeConfig(): RuntimeConfig {
  const injected = window.__AI_QA_RUNTIME__;
  const envToken = import.meta.env.VITE_QA_ORCH_TOKEN as string | undefined;
  const token =
    (injected && typeof injected.token === "string" ? injected.token : null) ??
    (envToken && envToken.length > 0 ? envToken : null);
  return {
    port: parsePort(injected?.port ?? import.meta.env.VITE_QA_ORCH_PORT),
    token,
  };
}

export function orchestratorWsUrl(config: RuntimeConfig = runtimeConfig()): string {
  return `ws://127.0.0.1:${config.port}/ws`;
}
