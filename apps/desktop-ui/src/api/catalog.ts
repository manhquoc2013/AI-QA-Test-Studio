/**
 * The builtin catalog (F-048 / F-069): what the product ships and can use.
 * `GET /catalog/defaults` is a read only — no server starts and no skill is
 * installed by asking for it. A skill row carries `builtin`/`active` because the
 * QA skills are packaged with the app and loaded at startup, not installed by a
 * person from an upstream line.
 */
import { runtimeConfig, type RuntimeConfig } from "../runtime";
import { requestJson } from "./settings";

export interface CatalogSkill {
  id: string;
  /** The manifest id the extension loader resolves (e.g. `S-EVIDENCE-FIRST`). */
  manifest_id?: string;
  name: string;
  purpose: string;
  /** The skill ships inside the app package. */
  builtin?: boolean;
  /** The extension loader accepted the manifest, so a step can select it. */
  active?: boolean;
  /** Package-relative path of the manifest, e.g. `app/extensions/builtin/skills/…`. */
  source?: string;
  version?: string | null;
  token_budget?: number | null;
  reference_path?: string;
  install?: string;
  requires_mcp?: string[];
  scope?: string;
  notes?: string;
}

export interface CatalogMcp {
  id: string;
  name: string;
  purpose: string;
  transport: string;
  requires?: string[];
}

export interface CatalogDefaults {
  mcp: CatalogMcp[];
  skills: CatalogSkill[];
  started: string[];
  note?: string;
}

export async function fetchCatalogDefaults(
  config: RuntimeConfig = runtimeConfig(),
): Promise<CatalogDefaults> {
  const { body } = await requestJson<CatalogDefaults>("/catalog/defaults", {}, config);
  return {
    mcp: body.mcp ?? [],
    skills: body.skills ?? [],
    started: body.started ?? [],
    note: body.note,
  };
}
