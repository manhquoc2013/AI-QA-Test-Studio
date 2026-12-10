/**
 * UI types mirroring the SOP artifact exchanged between agents
 * (docs/MASTER_SPECIFICATION.md §4.2) plus the Run/Heal model (§4.3, §10.1).
 * Kept in lockstep with the SOP/Heal contract — no free-form JSON in the UI (F-025-BR-3).
 */

/** §4.3: UNBOUND (new from chat/docs, no selector/script mapping) -> BOUND (mapped + scripted). */
export type BindingStatus = "UNBOUND" | "BOUND";

/** §4.3: VERIFIED (matches spec) or ASSUMPTION_NEEDS_REVIEW (inferred, needs QA confirmation). */
export type ReviewFlag = "VERIFIED" | "ASSUMPTION_NEEDS_REVIEW";

/** §4.3 execution lifecycle. */
export type RunStatus = "PENDING" | "PASSED" | "FAILED" | "HEALED" | "SKIPPED";

/** One step of a test case (§4.2 example: step_no / action / input_data / expected_result). */
export interface CaseStep {
  step_no: number;
  action: string;
  input_data: string;
  expected_result: string;
}

/** Automation binding produced by BrowserCoderAgent (§4.2 example). */
export interface AutomationRef {
  framework: string;
  page_object: string;
  test_file: string;
  bound_elements: BoundElement[];
}

/** A UI element bound to a case step (§5, BrowserCoderAgent: role + accessible name + locator). */
export interface BoundElement {
  role: string;
  name: string;
  locator: string;
}

/** ISO 29119 test case as stored in the SOP artifact (§4.2). */
export interface TestCase {
  case_id: string;
  title: string;
  objective: string;
  /** e.g. "happy" | "negative" | "boundary" — §5 TestArchitectAgent coverage groups. */
  test_type: string;
  /** e.g. "High" | "Medium" | "Low". */
  priority: string;
  binding_status: BindingStatus;
  review_flag: ReviewFlag;
  preconditions: string[];
  test_data: Record<string, unknown>;
  steps: CaseStep[];
  postconditions: string[];
  automation_ref?: AutomationRef;
  /** Set from execution_runs history / test.progress (§10.1). */
  last_run_status?: RunStatus;
}

export interface Scenario {
  scenario_id: string;
  title: string;
  test_cases: TestCase[];
}

export interface Story {
  story_id: string;
  title: string;
  scenarios: Scenario[];
}

/** The SOP artifact exchanged between agents (§4.2). */
export interface SopArtifact {
  sop_version: string;
  project_id: string;
  stories: Story[];
}

/** A locator healing patch awaiting user approval (§10.1 healing.diff_ready, threshold >= 0.85). */
export interface HealingPatch {
  case_id: string;
  file_path: string;
  confidence: number;
  unified_diff: string;
}

/** A collected evidence item for a run (screenshots, snapshots, cleaned logs — §10.2 qa-runner-mcp). */
export interface EvidenceItem {
  case_id: string;
  run_id: string;
  kind: "screenshot" | "snapshot" | "log";
  path: string;
}

// ---------------------------------------------------------------------------
// §10.1 — WebSocket events from the Python orchestrator to the desktop UI.
// Exactly these 8 event names — the 7 §10.1 events plus M-015 `settings.changed`;
// anything else is ignored (F-025-BR-1).
// ---------------------------------------------------------------------------

/** §10.1 session.started modes. */
export type SessionMode = "CHAT" | "SPEC" | "SYNC_BIND" | "RUN_SUITE";

/** §10.1 agent.status states. */
export type AgentStatus =
  | "IDLE"
  | "THINKING"
  | "CALLING_TOOL"
  | "HEALING"
  | "WAITING_APPROVAL";

export interface SessionStartedPayload {
  session_id: string;
  mode: SessionMode;
}

export interface AgentStatusPayload {
  agent_name: string;
  status: AgentStatus;
  message: string;
}

export interface SopUpdatedPayload {
  current_batch: number;
  total_batches: number;
  /** Story / Scenario / TestCase created, updated or flipped UNBOUND -> BOUND (§10.1). */
  artifact?: SopArtifact;
}

export interface TestProgressPayload {
  case_id: string;
  status: "PASSED" | "FAILED" | "HEALED";
  duration_ms: number;
}

export interface SessionCompletedPayload {
  session_id: string;
}

export interface SessionErrorPayload {
  code: string;
  message: string;
}

/** M-015 resolve ladder — mirrors `LADDER` in app/settings/resolve.py:21, widest first. */
export type SettingsScope = "global" | "workspace" | "project";

/**
 * M-015 `settings.changed` — one committed write, published by
 * `SettingsStore._publish` (app/settings/store.py:279-287). `scope_id` is the
 * canonical layer id from `check_scope`: "" for global, a normalized workspace
 * path for workspace, the project id for project — always a string, never null.
 */
export interface SettingsChangedPayload {
  key: string;
  scope: SettingsScope;
  scope_id: string;
  revision: number;
}

/** The 8 recognized events, discriminated by `event` (the 8th is M-015 `settings.changed`). */
export type WsEvent =
  | { event: "session.started"; payload: SessionStartedPayload }
  | { event: "agent.status"; payload: AgentStatusPayload }
  | { event: "sop.updated"; payload: SopUpdatedPayload }
  | { event: "test.progress"; payload: TestProgressPayload }
  | { event: "healing.diff_ready"; payload: HealingPatch }
  | { event: "session.completed"; payload: SessionCompletedPayload }
  | { event: "session.error"; payload: SessionErrorPayload }
  | { event: "settings.changed"; payload: SettingsChangedPayload };

/** The closed set of §10.1 event names. */
export const WS_EVENT_NAMES = [
  "session.started",
  "agent.status",
  "sop.updated",
  "test.progress",
  "healing.diff_ready",
  "session.completed",
  "session.error",
  "settings.changed",
] as const;

export type WsEventName = (typeof WS_EVENT_NAMES)[number];

/** Payload type of one `WsEvent` member. */
export type WsEventPayload<T extends WsEventName> = Extract<
  WsEvent,
  { event: T }
>["payload"];