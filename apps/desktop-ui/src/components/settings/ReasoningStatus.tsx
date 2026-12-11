/**
 * The read-only "Mức suy nghĩ" line (M-017 / F-062-AC-5).
 *
 * The app decides the reasoning level from task complexity, so the settings
 * screen shows an information line and nothing else: no select, no input, no
 * toggle, no number field. When an override row wins at a scope the line names
 * the level and that scope; with no row it shows the automatic copy.
 *
 * This module stays dependency-free (no imports) so the line's mapping can be
 * executed on its own: the screen that owns the orchestrator call is
 * `SettingsDialog`, which passes the resolved row in as `override`.
 */

export type ReasoningOverride = {
  /** One of minimal | low | medium | high — the pinned `reasoning.override`. */
  level: string;
  /** The layer that won: project | workspace | global. */
  scope: string;
};

export type ReasoningStatusProps = {
  /** The automatic copy, owned by the screen (Vietnamese wording). */
  automaticCopy: string;
  /** The winning override, or null/undefined when no row is set. */
  override?: ReasoningOverride | null;
};

/** `<level> · <scope>` for the winning override, else the automatic copy. */
export function describeReasoning(
  override: ReasoningOverride | null | undefined,
  automaticCopy: string,
): string {
  if (!override?.level) {
    return automaticCopy;
  }
  const scope = override.scope ? ` · ${override.scope}` : "";
  return `${override.level}${scope}`;
}

/** The read-only route the dialog asks which override wins (M-017 / F-062-AC-5). */
export const REASONING_STATUS_PATH = "/reasoning/status";

/** The body `GET /reasoning/status` answers; nothing else is read. */
export type ReasoningStatusBody = {
  is_set?: unknown;
  level?: unknown;
  scope?: unknown;
  scope_id?: unknown;
  reason?: unknown;
};

/**
 * Map that body onto the line's override, or null for the automatic path.
 *
 * `is_set` must be literally true and both `level` and `scope` must be strings:
 * an unset row, a 401 body or a missing scope never becomes a level on screen.
 */
export function overrideFromStatus(
  body: ReasoningStatusBody | null | undefined,
): ReasoningOverride | null {
  if (body?.is_set !== true) {
    return null;
  }
  if (typeof body.level !== "string" || !body.level) {
    return null;
  }
  if (typeof body.scope !== "string" || !body.scope) {
    return null;
  }
  return { level: body.level, scope: body.scope };
}

/** The shape of `fetch` this module needs, so a test can stub the seam. */
export type ReasoningFetch = (
  input: string,
  init?: { headers?: Record<string, string> },
) => Promise<{ ok: boolean; json: () => Promise<unknown> }>;

/**
 * Resolve the winning override through `GET /reasoning/status`.
 *
 * Same bearer header as every other orchestrator call and the caller cancels by
 * ignoring the result. Any failure (no orchestrator, 401, non-2xx, bad JSON)
 * resolves to null so the line stays on its automatic copy.
 */
export async function loadReasoningOverride(
  config: { port: number; token?: string | null },
  fetchImpl: ReasoningFetch = (input, init) => globalThis.fetch(input, init),
): Promise<ReasoningOverride | null> {
  const headers: Record<string, string> = config.token
    ? { Authorization: `Bearer ${config.token}` }
    : {};
  try {
    const response = await fetchImpl(
      `http://127.0.0.1:${config.port}${REASONING_STATUS_PATH}`,
      { headers },
    );
    if (!response.ok) {
      return null;
    }
    return overrideFromStatus((await response.json()) as ReasoningStatusBody);
  } catch {
    return null;
  }
}

export function ReasoningStatus({ automaticCopy, override }: ReasoningStatusProps) {
  return (
    <span className="settings-reasoning" aria-live="polite">
      {describeReasoning(override, automaticCopy)}
    </span>
  );
}
