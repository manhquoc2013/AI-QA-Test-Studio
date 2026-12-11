/**
 * Settings > Skills read model (M-019 / F-067, F-068, F-069 — UI half).
 *
 * Pure, JSX-free and import-free so `node --test` can execute it directly with
 * type stripping: the panel renders what this module returns, never its own
 * dialect of the `/skills` payload.
 */

export type SkillLevel = "builtin" | "workspace" | "project";

export type ShadowedSource = {
  level: string;
  path: string;
  sha256: string;
  version: string;
};

export type SkillRow = {
  id: string;
  version: string;
  effectiveLevel: string;
  effectiveLabel: string;
  sourcePath: string;
  sha256: string;
  sizeBytes: number;
  pinned: boolean;
  pinLabel: string;
  shadowed: ShadowedSource[];
  shadowedLabel: string;
  upgradeDisabled: boolean;
};

export type RejectedRow = {
  id: string;
  level: string;
  path: string;
  reasonCode: string;
  reasonLabel: string;
  detail: string;
};

const LEVEL_LABELS: Record<string, string> = {
  builtin: "Builtin (read-only)",
  workspace: "Workspace",
  project: "Project",
};

/** The closed refusal/rejection vocabulary of F-067, F-068 and F-069. */
export const REJECTION_LABELS: Record<string, string> = {
  path_escape: "Path escapes the package root",
  symlink_escape: "Package contains a symbolic link",
  size_exceeded: "Package exceeds the size or entry cap",
  manifest_missing: "Package has no SKILL.json",
  schema_invalid: "SKILL.json is not a valid skill manifest",
  checksum_mismatch: "Checksum does not match the expected digest",
  duplicate_conflict: "Another version is already installed at this level",
  io_error: "The filesystem refused the operation",
  already_installed: "This exact package is already installed",
  rolled_back: "The install was rolled back; the previous copy is intact",
  builtin_read_only: "The builtin level is read-only",
  pinned: "A pin selects another copy",
  pin_unavailable: "No copy matches the pinned version",
  when_not_matched: "Its execution condition does not match this step",
  mcp_not_healthy: "A required MCP server is not healthy",
  budget_exceeded: "The step's token charge exceeds its budget",
  unknown_skill: "The skill is not in the resolved set",
  project_root_unregistered: "The project root is not registered",
};

function text(value: unknown, fallback = ""): string {
  if (value === null || value === undefined) return fallback;
  const out = String(value);
  return out.length > 0 ? out : fallback;
}

function sourceRows(payload: unknown): ShadowedSource[] {
  const raw = (payload as { shadowed_sources?: unknown } | null)?.shadowed_sources;
  if (!Array.isArray(raw)) return [];
  return raw.map((item) => {
    const entry = (item ?? {}) as Record<string, unknown>;
    return {
      level: text(entry.level, "unknown"),
      path: text(entry.path),
      sha256: text(entry.sha256),
      version: text(entry.version),
    };
  });
}

/** One row per effective skill: source, shadow copies and pin state. */
export function skillRows(payload: unknown): SkillRow[] {
  const raw = (payload as { skills?: unknown } | null)?.skills;
  if (!Array.isArray(raw)) return [];
  return raw.map((item) => {
    const entry = (item ?? {}) as Record<string, unknown>;
    const level = text(entry.effective_level, "unknown");
    const shadowed = sourceRows(entry);
    const pinned = Boolean(entry.pinned);
    return {
      id: text(entry.skill_id, text(entry.id)),
      version: text(entry.version),
      effectiveLevel: level,
      effectiveLabel: LEVEL_LABELS[level] ?? level,
      sourcePath: text(entry.source_path),
      sha256: text(entry.sha256),
      sizeBytes: Number(entry.size_bytes ?? 0),
      pinned,
      pinLabel: pinned ? `Pinned ${text(entry.version)}` : "Not pinned",
      shadowed,
      shadowedLabel:
        shadowed.length === 0
          ? "No shadowed copy"
          : `Shadowed by: ${shadowed.map((copy) => copy.level).join(", ")}`,
      upgradeDisabled: pinned,
    };
  });
}

/** One row per refusal/rejection the loader or the pin filter reported. */
export function rejectedRows(payload: unknown): RejectedRow[] {
  const raw = (payload as { rejected?: unknown } | null)?.rejected;
  if (!Array.isArray(raw)) return [];
  return raw.map((item) => {
    const entry = (item ?? {}) as Record<string, unknown>;
    const code = text(entry.reason_code, "unknown_skill");
    return {
      id: text(entry.skill_id, text(entry.plugin_id)),
      level: text(entry.level, "unknown"),
      path: text(entry.path),
      reasonCode: code,
      reasonLabel: rejectionLabel(code),
      detail: text(entry.detail),
    };
  });
}

/** A readable label for a closed reason code; an unknown code still renders. */
export function rejectionLabel(code: string): string {
  const key = text(code, "unknown_skill");
  return REJECTION_LABELS[key] ?? `Refused (${key})`;
}

/** A refusal that names its reason code and, when known, the offending entry. */
export function installRefusalText(report: unknown): string {
  const entry = (report ?? {}) as Record<string, unknown>;
  const code = text(entry.reason_code ?? entry.code, "unknown_skill");
  const parts = [rejectionLabel(code), `(${code})`];
  const offending = text(entry.offending_entry);
  if (offending) parts.push(`entry: ${offending}`);
  const detail = text(entry.detail);
  if (detail) parts.push(detail);
  return parts.join(" — ");
}

/** Effective-level label helper for the section header. */
export function levelLabel(level: string): string {
  return LEVEL_LABELS[text(level, "unknown")] ?? text(level, "unknown");
}
