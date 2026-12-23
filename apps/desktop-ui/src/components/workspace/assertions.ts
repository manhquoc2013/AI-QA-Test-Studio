/**
 * F-121 assertion summaries for the ISO 29119 case form (AC-29, OD-3).
 *
 * `payload_json.assertions` is an open list of `{kind, target, expected}` rows
 * (M-032/F-109 owns the kinds). This module groups them by `kind` in first-seen
 * order without closing the vocabulary: an unknown kind keeps its raw name.
 */

export interface AssertionSummary {
  kind: string;
  count: number;
}

/** Known kinds get a Vietnamese label; anything new falls back to its raw kind. */
const ASSERTION_KIND_LABELS: Record<string, string> = {
  visible: "Hiển thị",
  text: "Nội dung",
  url: "URL",
  status: "Trạng thái",
  schema: "Lược đồ",
};

export function assertionKindLabel(kind: string): string {
  return ASSERTION_KIND_LABELS[kind] ?? kind;
}

/**
 * Accepts `test_cases.payload_json` as text or as an already-parsed object.
 * Absent, corrupt, non-array `assertions` or rows without a string `kind` are
 * ignored, so a malformed payload renders "Chưa có assertion" instead of failing.
 */
export function parseAssertionSummaries(payload: unknown): AssertionSummary[] {
  let source: unknown = payload;
  if (typeof payload === "string") {
    if (payload.trim().length === 0) return [];
    try {
      source = JSON.parse(payload) as unknown;
    } catch {
      return [];
    }
  }
  if (!source || typeof source !== "object") return [];
  const assertions = (source as { assertions?: unknown }).assertions;
  if (!Array.isArray(assertions)) return [];

  const counts = new Map<string, number>();
  const order: string[] = [];
  for (const entry of assertions) {
    if (!entry || typeof entry !== "object") continue;
    const kind = (entry as { kind?: unknown }).kind;
    if (typeof kind !== "string" || kind.length === 0) continue;
    if (!counts.has(kind)) {
      counts.set(kind, 0);
      order.push(kind);
    }
    counts.set(kind, (counts.get(kind) ?? 0) + 1);
  }
  return order.map((kind) => ({ kind, count: counts.get(kind) ?? 0 }));
}
