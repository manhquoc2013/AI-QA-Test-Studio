/**
 * `/skills` client (M-019 / D-7): the eight routes the settings panel drives.
 *
 * Same token gate as `/settings` (TM-1), so the bearer header travels exactly
 * like `getJson` does. A refusal is returned as a typed `SkillRefusal` instead of
 * throwing, because the panel has to render the reason code and the offending
 * entry rather than a stack trace.
 */
import { runtimeConfig, type RuntimeConfig } from "../../runtime";
import type { SkillRow } from "./skillsSettings";

export const SKILLS_ROUTES = {
  list: "/skills",
  /** POST /skills/install */
  install: "/skills/install",
  preview: (id: string) => `/skills/${encodeURIComponent(id)}/upgrade/preview`,
  apply: (id: string) => `/skills/${encodeURIComponent(id)}/upgrade/apply`,
  uninstall: (id: string) => `/skills/${encodeURIComponent(id)}`,
  pin: (id: string) => `/skills/${encodeURIComponent(id)}/pin`,
  selection: "/skills/selection",
} as const;

export type SkillListPayload = {
  skills: Record<string, unknown>[];
  rejected: Record<string, unknown>[];
  digest: string;
};

export type SkillRefusal = {
  code: string;
  reason_code?: string;
  detail?: string;
  offending_entry?: string;
  field?: string;
};

export type SkillDiff = {
  skill_id: string;
  from_version: string;
  to_version: string;
  files: { rel_path: string; change: string }[];
  manifest_changes: { field: string; before: unknown; after: unknown }[];
  apply_token: string;
  source: string;
};

function configOf(config?: RuntimeConfig): RuntimeConfig {
  return config ?? runtimeConfig();
}

async function send<T>(
  method: string,
  path: string,
  body?: unknown,
  config?: RuntimeConfig,
): Promise<T | SkillRefusal> {
  const resolved = configOf(config);
  const headers: Record<string, string> = { Accept: "application/json" };
  if (resolved.token) headers.Authorization = `Bearer ${resolved.token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(`http://127.0.0.1:${resolved.port}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = (payload ?? {}) as Record<string, unknown>;
    return {
      code: String(detail.code ?? `http_${response.status}`),
      reason_code: detail.reason_code ? String(detail.reason_code) : undefined,
      detail: detail.detail ? String(detail.detail) : undefined,
      offending_entry: detail.offending_entry ? String(detail.offending_entry) : undefined,
      field: detail.field ? String(detail.field) : undefined,
    };
  }
  return payload as T;
}

export function isRefusal(value: unknown): value is SkillRefusal {
  return Boolean(value && typeof value === "object" && "code" in (value as object));
}

export function listSkills(
  projectRoot?: string,
  config?: RuntimeConfig,
): Promise<SkillListPayload | SkillRefusal> {
  const query = projectRoot ? `?project_root=${encodeURIComponent(projectRoot)}` : "";
  return send<SkillListPayload>("GET", `${SKILLS_ROUTES.list}${query}`, undefined, config);
}

export function installSkill(
  source: string,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("POST", SKILLS_ROUTES.install, { source, ...options }, config);
}

export function previewUpgrade(
  skillId: string,
  source: string,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<SkillDiff | SkillRefusal> {
  return send("POST", SKILLS_ROUTES.preview(skillId), { source, ...options }, config);
}

export function applyUpgrade(
  diff: SkillDiff,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send(
    "POST",
    SKILLS_ROUTES.apply(diff.skill_id),
    {
      apply_token: diff.apply_token,
      from_version: diff.from_version,
      to_version: diff.to_version,
      source: diff.source,
      ...options,
    },
    config,
  );
}

export function uninstallSkill(
  skillId: string,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("DELETE", SKILLS_ROUTES.uninstall(skillId), options, config);
}

export function pinSkill(
  skillId: string,
  version: string,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("PUT", SKILLS_ROUTES.pin(skillId), { version, ...options }, config);
}

export function unpinSkill(
  skillId: string,
  options: { scope?: string; projectRoot?: string } = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("DELETE", SKILLS_ROUTES.pin(skillId), options, config);
}

export function selectionTraces(
  config?: RuntimeConfig,
): Promise<{ steps: SkillRow[] } | SkillRefusal> {
  return send("GET", SKILLS_ROUTES.selection, undefined, config);
}
