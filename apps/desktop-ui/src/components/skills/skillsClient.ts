/**
 * `/skills` client (M-019 / D-7): the eight routes the settings panel drives.
 *
 * The wire contract is the router's, not the component's: snake_case body keys
 * (`project_root`, `scope`) and query parameters on the verbs that take no body.
 * A refusal comes back as a typed `SkillRefusal` instead of throwing, because the
 * panel shows the reason code and the offending entry, not a stack trace.
 */
import { runtimeConfig, type RuntimeConfig } from "../../runtime";

export const SKILLS_ROUTES = {
  list: "/skills",
  install: "/skills/install",
  preview: (id: string) => `/skills/${encodeURIComponent(id)}/upgrade/preview`,
  apply: (id: string) => `/skills/${encodeURIComponent(id)}/upgrade/apply`,
  uninstall: (id: string) => `/skills/${encodeURIComponent(id)}`,
  pin: (id: string) => `/skills/${encodeURIComponent(id)}/pin`,
  selection: "/skills/selection",
} as const;

export type SkillScopeOptions = { scope?: string; projectRoot?: string };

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

export type SkillConsent = {
  status: string;
  skill_id: string | null;
  version: string | null;
  sha256: string;
  size_bytes: number;
  entry_count: number;
  reason_code?: string | null;
  prompt_excerpt?: string;
  requires_mcp?: string[];
  permissions?: Record<string, unknown>;
};

export type SkillDiff = {
  skill_id: string;
  from_version: string;
  to_version: string;
  files: { rel_path: string; change: string }[];
  manifest_changes: { field: string; before: unknown; after: unknown }[];
  apply_token: string;
  /** The digest the preview was bound to; the router refuses an apply without it. */
  source_sha256: string;
  source: string;
};

function configOf(config?: RuntimeConfig): RuntimeConfig {
  return config ?? runtimeConfig();
}

/** The body the router reads: `scope` and `project_root`, never camelCase. */
function scopeBody(options: SkillScopeOptions = {}): Record<string, unknown> {
  return {
    scope: options.scope ?? "project",
    project_root: options.projectRoot ?? null,
  };
}

function scopeQuery(options: SkillScopeOptions = {}): string {
  const params = new URLSearchParams({ scope: options.scope ?? "project" });
  if (options.projectRoot) params.set("project_root", options.projectRoot);
  return `?${params.toString()}`;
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
  let response: Response;
  try {
    response = await fetch(`http://127.0.0.1:${resolved.port}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      // TM-3: a bearer call never follows a redirect to another host.
      redirect: "error",
    });
  } catch (cause) {
    return {
      code: "transport_error",
      reason_code: "transport_error",
      detail: cause instanceof Error ? cause.message : String(cause),
    };
  }
  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    payload = {};
  }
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

/** Stage and validate without committing — the consent payload (SEC-4). */
export function reviewSkill(
  source: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<SkillConsent | SkillRefusal> {
  return send("POST", SKILLS_ROUTES.install, { source, dry_run: true, ...scopeBody(options) }, config);
}

/**
 * The real write. `expectedSha256` is the digest `reviewSkill` showed at consent
 * (SEC-4), and it travels as `expected_sha256` so the router can refuse a
 * package swapped between review and install with `checksum_mismatch` (N-1).
 *
 * With no digest there is nothing to bind the install to, and the router would
 * read a missing field as "do not verify the staged copy" — so this refuses
 * locally instead of sending an unverified write.
 */
export function installSkill(
  source: string,
  expectedSha256: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  const digest = (expectedSha256 ?? "").trim();
  if (!digest) {
    return Promise.resolve({
      code: "consent_required",
      reason_code: "consent_required",
      detail: "Review the package first; the install is bound to the reviewed digest",
      offending_entry: source,
    });
  }
  return send(
    "POST",
    SKILLS_ROUTES.install,
    { source, expected_sha256: digest, ...scopeBody(options) },
    config,
  );
}

export function previewUpgrade(
  skillId: string,
  source: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<SkillDiff | SkillRefusal> {
  return send("POST", SKILLS_ROUTES.preview(skillId), { source, ...scopeBody(options) }, config);
}

export function applyUpgrade(
  diff: SkillDiff,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send(
    "POST",
    SKILLS_ROUTES.apply(diff.skill_id),
    {
      apply_token: diff.apply_token,
      source_sha256: diff.source_sha256,
      from_version: diff.from_version,
      to_version: diff.to_version,
      source: diff.source,
      ...scopeBody(options),
    },
    config,
  );
}

export function uninstallSkill(
  skillId: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("DELETE", `${SKILLS_ROUTES.uninstall(skillId)}${scopeQuery(options)}`, undefined, config);
}

export function pinSkill(
  skillId: string,
  version: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("PUT", SKILLS_ROUTES.pin(skillId), { version, ...scopeBody(options) }, config);
}

export function unpinSkill(
  skillId: string,
  options: SkillScopeOptions = {},
  config?: RuntimeConfig,
): Promise<Record<string, unknown> | SkillRefusal> {
  return send("DELETE", `${SKILLS_ROUTES.pin(skillId)}${scopeQuery(options)}`, undefined, config);
}

export function selectionTraces(
  config?: RuntimeConfig,
): Promise<{ steps: Record<string, unknown>[] } | SkillRefusal> {
  return send("GET", SKILLS_ROUTES.selection, undefined, config);
}
