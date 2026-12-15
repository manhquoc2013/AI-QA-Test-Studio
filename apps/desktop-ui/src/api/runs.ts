/**
 * Workbench data client (M-020/F-070, F-071): projects, test cases, runs,
 * evidence and the MCP connection list the rail reads.
 *
 * Reads go through `getJson`, so a failure keeps the one sentence `http.ts`
 * owns instead of a browser's "Failed to fetch". The single write — create a
 * project — posts through a local helper that borrows the same two message
 * builders; its 422 is translated to the field the server actually named.
 */
import { getJson, statusMessage, unreachableMessage } from "./http";
import { runtimeConfig, type RuntimeConfig } from "../runtime";

/** One row of `GET /projects` (`repository._PROJECT_KEYS`). */
export interface ProjectRow {
  id: string;
  name: string;
}

/** One row of `GET /projects/{id}/test-cases` (`repository._CASE_KEYS`). */
export interface TestCaseRow {
  id: string;
  scenario_id: string;
  code: string;
  title: string;
  objective: string;
  test_type: string;
  priority: string;
  binding_status: string;
  review_flag: string;
  script_path: string | null;
  last_run_status: string | null;
  updated_at: string;
}

/** One row of `GET /projects/{id}/runs` (`repository._RUN_KEYS_V2`). */
export interface RunRow {
  run_id: string;
  project_id: string;
  case_id: string;
  runner_type: string;
  status: string;
  exit_code: number | null;
  duration_ms: number | null;
  summary_text: string | null;
  evidence_dir: string | null;
  created_at: string;
  campaign_id: string | null;
  verdict: string | null;
}

/** One entry of `GET /runs/{id}/evidence` (`runs_router._evidence_entries`). */
export interface EvidenceEntry {
  name: string;
  kind: string;
  path: string;
  size_bytes: number;
  created_at: string;
}

/** The fields of `GET /mcp/connections` rows this screen renders. */
export interface McpConnectionRow {
  id: string;
  name: string;
  level: string | null;
  enabled: boolean;
  state: string;
  tools_count: number;
  reason: string | null;
  last_error: string | null;
}

interface ItemsResponse<T> {
  items: T[];
}

interface ConnectionsResponse {
  items: McpConnectionRow[];
  revision: number;
}

/** The `name` refusal `runs_router._invalid("name", ...)` returns at 422. */
const EMPTY_NAME_MESSAGE = "Tên dự án không được để trống. Hãy nhập một tên rồi tạo lại.";

async function failureMessage(path: string, response: Response): Promise<string> {
  if (response.status === 422) {
    try {
      const payload = (await response.json()) as {
        detail?: { code?: string; field?: string };
      };
      const detail = payload.detail;
      if (detail?.code === "invalid_type" && detail.field === "name") {
        return EMPTY_NAME_MESSAGE;
      }
    } catch {
      // A body that is not JSON falls through to the status sentence.
    }
  }
  return statusMessage(path, response.status);
}

async function postJson<T>(
  path: string,
  body: unknown,
  config: RuntimeConfig = runtimeConfig(),
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "Content-Type": "application/json",
  };
  if (config.token) {
    headers.Authorization = `Bearer ${config.token}`;
  }
  return fetch(`http://127.0.0.1:${config.port}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    // TM-3: a bearer call never follows a redirect to another host.
    redirect: "error",
  }).then(
    async (response) => {
      if (!response.ok) {
        throw new Error(await failureMessage(path, response));
      }
      return (await response.json()) as T;
    },
    () => {
      throw new Error(unreachableMessage(config.port));
    },
  );
}

/** `POST /projects` → 201 `{id, name}`. */
export function createProject(
  name: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<ProjectRow> {
  return postJson<ProjectRow>("/projects", { name }, config);
}

/** Every case of one project, or the 404 sentence for an unknown project. */
export async function listProjectTestCases(
  projectId: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<TestCaseRow[]> {
  const path = `/projects/${encodeURIComponent(projectId)}/test-cases`;
  const payload = await getJson<ItemsResponse<TestCaseRow>>(path, config);
  return payload.items;
}

/** Every campaign run of one project, oldest first. */
export async function listProjectRuns(
  projectId: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<RunRow[]> {
  const path = `/projects/${encodeURIComponent(projectId)}/runs`;
  const payload = await getJson<ItemsResponse<RunRow>>(path, config);
  return payload.items;
}

/** One run row; the route answers 404 for an id the store never held. */
export function getRun(runId: string, config: RuntimeConfig = runtimeConfig()): Promise<RunRow> {
  return getJson<RunRow>(`/runs/${encodeURIComponent(runId)}`, config);
}

/** The files a run wrote under its evidence directory (empty when it wrote none). */
export async function listRunEvidence(
  runId: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<EvidenceEntry[]> {
  const payload = await getJson<ItemsResponse<EvidenceEntry>>(
    `/runs/${encodeURIComponent(runId)}/evidence`,
    config,
  );
  return payload.items;
}

/** `GET /mcp/connections` — the same rows the settings panel lists. */
export async function listMcpConnections(
  config: RuntimeConfig = runtimeConfig(),
): Promise<McpConnectionRow[]> {
  const payload = await getJson<ConnectionsResponse>(
    "/mcp/connections?scope=global&scope_id=",
    config,
  );
  return payload.items;
}
