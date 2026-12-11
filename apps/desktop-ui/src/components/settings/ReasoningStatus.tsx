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

export function ReasoningStatus({ automaticCopy, override }: ReasoningStatusProps) {
  return (
    <span className="settings-reasoning" aria-live="polite">
      {describeReasoning(override, automaticCopy)}
    </span>
  );
}
