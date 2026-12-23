/**
 * F-121 suite client: the read/run path over `test_suites` / `suite_cases`.
 *
 * Wire contract settled in `design/00-design-plan.md` OD-2 (routes owned by
 * M-032/F-108):
 *   GET  /projects/{project_id}/suites  -> {items: [SuiteRow]}
 *   POST /suites/{suite_id}/cases       -> {suite_id, items: [{suite_id, case_id, order_no}]}
 *   POST /suites/{suite_id}/run         -> {campaign_id, project_id, status, run_ids, case_count}
 *
 * Every call goes through `requestJson`, which pins `redirect: "error"` and the
 * bearer header (TM-3) and keeps the HTTP status + detail on the rejection so
 * the caller can tell 404 / 409 / 422 apart.
 */
import { requestJson } from "./settings";
import { runtimeConfig, type RuntimeConfig } from "../runtime";

/** One `(suite_id, case_id, order_no)` membership row; server order wins. */
export interface SuiteCaseMember {
  suite_id: string;
  case_id: string;
  order_no: number;
}

/** One suite of `GET /projects/{id}/suites`; `cases` is already in `order_no` order. */
export interface SuiteRow {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  criteria_json: unknown;
  created_at: string;
  updated_at: string;
  cases: SuiteCaseMember[];
}

export interface SuiteCasesResult {
  suite_id: string;
  items: SuiteCaseMember[];
}

export interface RunSuiteResult {
  campaign_id: string;
  project_id: string;
  status: string;
  run_ids: string[];
  case_count: number;
}

interface SuitesResponse {
  items?: SuiteRow[];
}

/** Every suite of one project, each with its member cases in `order_no` order. */
export async function listProjectSuites(
  projectId: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<SuiteRow[]> {
  const path = `/projects/${encodeURIComponent(projectId)}/suites`;
  const { body } = await requestJson<SuitesResponse>(path, {}, config);
  const items = Array.isArray(body.items) ? body.items : [];
  return items.map((suite) => ({
    ...suite,
    cases: Array.isArray(suite.cases) ? suite.cases : [],
  }));
}

/** Append cases to a suite; the response carries the memberships the server wrote. */
export async function addSuiteCases(
  suiteId: string,
  projectId: string,
  caseIds: string[],
  config: RuntimeConfig = runtimeConfig(),
): Promise<SuiteCasesResult> {
  const { body } = await requestJson<SuiteCasesResult>(
    `/suites/${encodeURIComponent(suiteId)}/cases`,
    { method: "POST", body: JSON.stringify({ project_id: projectId, case_ids: caseIds }) },
    config,
  );
  return body;
}

/** Run one suite as a campaign; `run_ids[0]` is the run to open. */
export async function runSuite(
  suiteId: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<RunSuiteResult> {
  const { body } = await requestJson<RunSuiteResult>(
    `/suites/${encodeURIComponent(suiteId)}/run`,
    { method: "POST" },
    config,
  );
  return body;
}
