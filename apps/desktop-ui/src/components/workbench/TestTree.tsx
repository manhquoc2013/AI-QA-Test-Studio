import { useMemo, useState } from "react";
import type { BindingStatus, RunStatus } from "../../types/sop";
import type { TestCaseRow } from "../../api/runs";
import type { SuiteRow } from "../../api/suites";
import { SuiteTree } from "./SuiteTree";
import { Badge, Button, StateView, TextInput } from "../../ui";
import type { BadgeTone } from "../../ui";

export interface WorkbenchTestTreeProps {
  /** Project the rows were read for; the empty state names it. */
  projectId: string;
  /** `null` while no load has finished — the pane never renders blank. */
  rows: TestCaseRow[] | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  /** Case currently open in the workspace; marks the active row. */
  selectedCaseId?: string | null;
  /** Opens the clicked/keyboard-activated row in the workspace (H-14). */
  onSelectCase?: (row: TestCaseRow) => void;
  /** F-121: suites of the selected project (`null` until loaded). */
  suites?: SuiteRow[] | null;
  suitesLoading?: boolean;
  suitesError?: string | null;
  onRetrySuites?: () => void;
  onAddCaseToSuite?: (suiteId: string, caseId: string) => Promise<void>;
  onRunSuite?: (suiteId: string) => Promise<unknown>;
  selectedSuiteId?: string | null;
  onSelectSuite?: (suiteId: string) => void;
}

const RUN_STATUS_LABEL: Record<RunStatus, string> = {
  PENDING: "PENDING",
  PASSED: "PASS",
  FAILED: "FAIL",
  HEALED: "HEALED",
  SKIPPED: "SKIP",
};

/** Last-run status → badge tone; the colour is a role pair, never a literal. */
const RUN_STATUS_TONE: Record<RunStatus, BadgeTone> = {
  PENDING: "neutral",
  PASSED: "success",
  FAILED: "danger",
  HEALED: "info",
  SKIPPED: "neutral",
};

const RUN_STATUS_VALUES: ReadonlyArray<string> = [
  "PENDING",
  "PASSED",
  "FAILED",
  "HEALED",
  "SKIPPED",
];

/** Store rows carry free strings; only a known status earns a badge tone. */
function asRunStatus(value: string | null): RunStatus | null {
  return value !== null && RUN_STATUS_VALUES.includes(value) ? (value as RunStatus) : null;
}

function asBindingStatus(value: string): BindingStatus {
  return value === "BOUND" ? "BOUND" : "UNBOUND";
}

/**
 * Left pane for the selected project (M-020/F-070, F-071): the flat case list
 * `GET /projects/{id}/test-cases` returns, with the same filter, badges and
 * states as the artifact tree. `App` owns the fetch; this pane owns only how a
 * loaded / empty / failed answer looks, so it can never render blank.
 */
export function TestTree({
  projectId,
  rows,
  loading,
  error,
  onRetry,
  selectedCaseId = null,
  onSelectCase,
  suites = null,
  suitesLoading = false,
  suitesError = null,
  onRetrySuites,
  onAddCaseToSuite,
  onRunSuite,
  selectedSuiteId = null,
  onSelectSuite,
}: WorkbenchTestTreeProps) {
  const [filter, setFilter] = useState("");

  const visible = useMemo(() => {
    if (!rows) return [];
    const q = filter.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter(
      (row) => row.title.toLowerCase().includes(q) || row.code.toLowerCase().includes(q),
    );
  }, [rows, filter]);

  const filtering = filter.trim().length > 0;

  return (
    <>
      <nav aria-label="Test Explorer" className="ui-panel ui-panel--fill">
      <div className="ui-panel__head">
        <strong className="ui-panel__title">Test Explorer</strong>
        {rows ? (
          <span className="ui-row__meta">
            {visible.length}/{rows.length}
          </span>
        ) : null}
      </div>
      <div className="ui-panel__filter">
        <TextInput
          type="search"
          inputSize="sm"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Lọc case theo tiêu đề hoặc mã..."
          aria-label="Lọc test case"
        />
      </div>
      <div className="ui-panel__body">
        {loading ? (
          <StateView
            state="loading"
            title="Đang tải test case"
            description="Đang đọc test case của dự án đang chọn."
            className="ui-list__empty"
          />
        ) : error ? (
          <StateView
            state="error"
            title="Không tải được test case"
            description={error}
            action={
              <Button size="sm" onClick={onRetry}>
                Thử lại
              </Button>
            }
            className="ui-list__empty"
          />
        ) : visible.length === 0 ? (
          <StateView
            state="empty"
            role="status"
            description={
              filtering
                ? `Không có test case nào khớp "${filter.trim()}". Xoá bộ lọc để xem toàn bộ.`
                : `Dự án ${projectId} chưa có test case nào. Nhập chat hoặc import tài liệu để TestArchitectAgent sinh case đầu tiên.`
            }
            className="ui-list__empty"
          />
        ) : (
          <ul className="ui-list">
            {visible.map((row) => {
              const status = asRunStatus(row.last_run_status);
              const selected = selectedCaseId === row.id;
              return (
                <li key={row.id}>
                  <button
                    type="button"
                    className="ui-list__item ui-list__item--stack"
                    aria-current={selected ? "true" : undefined}
                    data-selected={selected ? "true" : undefined}
                    draggable
                    onDragStart={(event) => {
                      event.dataTransfer.setData("text/plain", row.id);
                    }}
                    onClick={() => onSelectCase?.(row)}
                    onKeyDown={(event) => {
                      if (event.key !== "Enter" && event.key !== " ") return;
                      event.preventDefault();
                      onSelectCase?.(row);
                    }}
                    style={{
                      width: "100%",
                      border: 0,
                      background: selected ? "var(--theme-accent-soft)" : "transparent",
                      color: "inherit",
                      font: "inherit",
                      textAlign: "left",
                      cursor: "pointer",
                    }}
                  >
                    <div className="ui-row">
                      <span className="ui-row__main" title={row.title}>
                        {row.title}
                      </span>
                      {status ? (
                        <Badge size="sm" tone={RUN_STATUS_TONE[status]}>
                          {RUN_STATUS_LABEL[status]}
                        </Badge>
                      ) : null}
                    </div>
                    <div className="ui-row">
                      <span className="ui-row__meta ui-mono" title={row.code}>
                        {row.code}
                      </span>
                      <span className="ui-row__meta">{row.test_type}</span>
                      <span className="ui-row__meta">{row.priority}</span>
                      <Badge
                        size="sm"
                        tone={asBindingStatus(row.binding_status) === "BOUND" ? "success" : "warning"}
                      >
                        {asBindingStatus(row.binding_status)}
                      </Badge>
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
        </div>
      </nav>
      <SuiteTree
        projectId={projectId}
        suites={suites}
        suitesLoading={suitesLoading}
        suitesError={suitesError}
        onRetrySuites={onRetrySuites ?? (() => {})}
        cases={rows}
        selectedSuiteId={selectedSuiteId}
        onSelectSuite={onSelectSuite}
        onSelectCase={(caseId) => {
          const row = rows?.find((candidate) => candidate.id === caseId);
          if (row) onSelectCase?.(row);
        }}
        onAddCaseToSuite={onAddCaseToSuite}
        onRunSuite={onRunSuite}
      />
    </>
  );
}
