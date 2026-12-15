import { runtimeConfig, type RuntimeConfig } from "../runtime";

/**
 * Read-only JSON call against the orchestrator's local HTTP API.
 *
 * The same per-launch token that gates `/ws` gates `/settings` and `/projects`
 * (TM-1), so it travels as a bearer header. A failure becomes one sentence a
 * person can act on: a browser's own "Failed to fetch" says nothing about
 * whether the service is stopped, the token is stale or the route is missing.
 */

/** The service never answered: nothing is listening, or it is still booting. */
export function unreachableMessage(port: number): string {
  return `Không kết nối được dịch vụ nội bộ ở cổng ${port}. Hãy mở lại ứng dụng rồi thử lại.`;
}

/** The service answered with a non-2xx status. */
export function statusMessage(path: string, status: number): string {
  if (status === 401 || status === 403) {
    return `Dịch vụ từ chối phiên làm việc (HTTP ${status}). Hãy mở lại ứng dụng để nhận phiên mới.`;
  }
  if (status === 404) {
    return `Dịch vụ không có ${path} (HTTP 404). Bản dịch vụ có thể cũ hơn ứng dụng.`;
  }
  if (status >= 500) {
    return `Dịch vụ gặp lỗi khi xử lý ${path} (HTTP ${status}). Xem nhật ký ứng dụng để biết chi tiết.`;
  }
  return `Yêu cầu ${path} không thực hiện được (HTTP ${status}).`;
}

export async function getJson<T>(
  path: string,
  config: RuntimeConfig = runtimeConfig(),
): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (config.token) {
    headers.Authorization = `Bearer ${config.token}`;
  }
  let response: Response;
  try {
    response = await fetch(`http://127.0.0.1:${config.port}${path}`, {
      headers,
      // TM-3: a bearer call never follows a redirect to another host.
      redirect: "error",
    });
  } catch {
    throw new Error(unreachableMessage(config.port));
  }
  if (!response.ok) {
    throw new Error(statusMessage(path, response.status));
  }
  return (await response.json()) as T;
}
