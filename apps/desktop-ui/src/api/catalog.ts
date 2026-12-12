/**
 * The builtin catalog (F-048 / F-069): what the product declares it can use,
 * before anything is installed or spawned. `GET /catalog/defaults` is a read
 * only — no server starts and no skill is installed by asking for it.
 */
import { runtimeConfig, type RuntimeConfig } from "../runtime";
import { requestJson } from "./settings";

export interface CatalogSkill {
  id: string;
  name: string;
  purpose: string;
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
