import { useState } from "react";
import { Button, Select, StateView } from "../../ui";
import type { TestCaseRow } from "../../api/runs";
import type { SuiteRow } from "../../api/suites";

export interface SuiteTreeProps {
  /** Project the suites belong to; named in the empty state. */
  projectId: string;
  /** `null` until a load finishes; the Bộ test node never renders blank. */
  suites: SuiteRow[] | null;
  suitesLoading: boolean;
  suitesError: string | null;
  onRetrySuites: () => void;
  /** Project cases offered by the keyboard "Thêm vào bộ test" control. */
  cases?: TestCaseRow[] | null;
  selectedSuiteId?: string | null;
  onSelectSuite?: (suiteId: string) => void;
  /** Opens a member case in the workspace when activated (keyboard path). */
  onSelectCase?: (caseId: string) => void;
  /** POST the membership, then reload from the server on 2xx. */
  onAddCaseToSuite?: (suiteId: string, caseId: string) => Promise<void>;
  /** POST the run; App opens run_ids[0] in Runs. */
  onRunSuite?: (suiteId: string) => Promise<unknown>;
}

type LastAction =
  | { kind: "add"; suiteId: string; caseId: string }
  | { kind: "run"; suiteId: string };

function messageOf(cause: unknown, fallback: string): string {
  if (cause instanceof Error && cause.message) return cause.message;
  return fallback;
}

/**
 * F-121 "Bộ test" node inside the Workbench Test Explorer (AC-26..AC-28).
 *
 * Lists each suite with its case count and its member cases in server
 * `order_no` order, accepts a dragged case (or the keyboard picker) through
 * `onAddCaseToSuite`, and runs a non-empty suite through `onRunSuite`. A
 * rejected add never inserts locally: it shows an alert with "Thử lại" wired to
 * the same call.
 */
export function SuiteTree({
  projectId,
  suites,
  suitesLoading,
  suitesError,
  onRetrySuites,
  cases,
  selectedSuiteId = null,
  onSelectSuite,
  onSelectCase,
  onAddCaseToSuite,
  onRunSuite,
}: SuiteTreeProps) {
  const [expandedSuiteId, setExpandedSuiteId] = useState<string | null>(selectedSuiteId);
  const [runningSuiteId, setRunningSuiteId] = useState<string | null>(null);
  const [addingKey, setAddingKey] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [lastAction, setLastAction] = useState<LastAction | null>(null);
  const [draggingCaseId, setDraggingCaseId] = useState<string | null>(null);
  const [pickedSuiteId, setPickedSuiteId] = useState("");
  const [pickedCaseId, setPickedCaseId] = useState("");

  const addCase = async (suiteId: string, caseId: string) => {
    if (!suiteId || !caseId || !onAddCaseToSuite || addingKey !== null) return;
    setActionError(null);
    setLastAction({ kind: "add", suiteId, caseId });
    setAddingKey(`${suiteId}:${caseId}`);
    try {
      await onAddCaseToSuite(suiteId, caseId);
    } catch (cause) {
      setActionError(messageOf(cause, "Không thêm được test case vào bộ test."));
    } finally {
      setAddingKey(null);
    }
  };

  const runOne = async (suiteId: string) => {
    if (!onRunSuite || runningSuiteId !== null) return;
    setActionError(null);
    setLastAction({ kind: "run", suiteId });
    setRunningSuiteId(suiteId);
    try {
      await onRunSuite(suiteId);
    } catch (cause) {
      setActionError(messageOf(cause, "Không chạy được bộ test."));
    } finally {
      setRunningSuiteId(null);
    }
  };

  const retryLastAction = () => {
    if (!lastAction) return;
    if (lastAction.kind === "add") void addCase(lastAction.suiteId, lastAction.caseId);
    else void runOne(lastAction.suiteId);
  };

  return (
    <nav aria-label="Bộ test" className="ui-panel">
      <div className="ui-panel__head">
        <strong className="ui-panel__title">Bộ test</strong>
        {suites ? <span className="ui-row__meta">{suites.length} bộ test</span> : null}
      </div>
      <div className="ui-panel__body">
        {suitesLoading ? (
          <StateView
            state="loading"
            title="Đang tải bộ test"
            description="Đang đọc bộ test của dự án đang chọn."
          />
        ) : suitesError ? (
          <StateView
            state="error"
            title="Không tải được bộ test"
            description={suitesError}
            action={
              <Button size="sm" onClick={onRetrySuites}>
                Thử lại
              </Button>
            }
          />
        ) : !suites || suites.length === 0 ? (
          <StateView
            state="empty"
            description={`Dự án ${projectId} chưa có bộ test nào — kéo một test case vào đây hoặc dùng nút Thêm vào bộ test.`}
          />
        ) : (
          <ul className="ui-list" aria-busy={addingKey !== null ? true : undefined}>
            {suites.map((suite) => {
              const expanded = expandedSuiteId === suite.id;
              const suiteCaseCount = suite.cases.length;
              const suiteEmpty = suiteCaseCount === 0;
              const active = selectedSuiteId === suite.id;
              return (
                <li
                  key={suite.id}
                  className="ui-stack"
                  onDragOver={(event) => {
                    event.preventDefault();
                    if (addingKey !== null) event.dataTransfer.dropEffect = "none";
                  }}
                  onDrop={(event) => {
                    event.preventDefault();
                    if (addingKey !== null) return;
                    const dragged = event.dataTransfer.getData("text/plain") || draggingCaseId;
                    if (dragged) void addCase(suite.id, dragged);
                  }}
                >
                  <div className="ui-row">
                    <Button
                      size="sm"
                      variant="ghost"
                      aria-expanded={expanded}
                      aria-label={`Bộ test ${suite.name} — ${suiteCaseCount} case`}
                      aria-current={active ? "true" : undefined}
                      onClick={() => {
                        setExpandedSuiteId(expanded ? null : suite.id);
                        onSelectSuite?.(suite.id);
                      }}
                    >
                      {suite.name}
                    </Button>
                    <span className="ui-row__meta">{suiteCaseCount} case</span>
                    <Button
                      size="sm"
                      disabled={runningSuiteId !== null || suiteEmpty}
                      onClick={() => void runOne(suite.id)}
                    >
                      {runningSuiteId === suite.id ? "Đang chạy…" : "Run Suite"}
                    </Button>
                  </div>
                  {suiteEmpty ? (
                    <p className="ui-note">Bộ test rỗng — thêm case trước khi chạy.</p>
                  ) : null}
                  {expanded ? (
                    <ul className="ui-list" aria-label={`Case trong ${suite.name}`}>
                      {suite.cases.map((member) => (
                        <li key={`${member.suite_id}:${member.case_id}`}>
                          <Button
                            size="sm"
                            variant="ghost"
                            className="ui-list__item ui-mono"
                            draggable
                            onClick={() => onSelectCase?.(member.case_id)}
                            onDragStart={(event) => {
                              event.dataTransfer.setData("text/plain", member.case_id);
                              setDraggingCaseId(member.case_id);
                            }}
                            onDragEnd={() => setDraggingCaseId(null)}
                            aria-label={`Mở case ${member.case_id} (kéo để thêm sang bộ test khác)`}
                          >
                            {member.case_id}
                          </Button>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </li>
              );
            })}
          </ul>
        )}

        {actionError ? (
          <div role="alert" className="ui-stack">
            <p className="ui-note ui-note--danger">{actionError}</p>
            <Button size="sm" variant="ghost" onClick={retryLastAction}>
              Thử lại
            </Button>
          </div>
        ) : null}

        <fieldset
          className="ui-stack"
          aria-label="Thêm test case vào bộ test bằng bàn phím"
        >
          <Select
            selectSize="sm"
            aria-label="Chọn bộ test"
            value={pickedSuiteId}
            onChange={(event) => setPickedSuiteId(event.target.value)}
          >
            <option value="">— chọn bộ test —</option>
            {(suites ?? []).map((suite) => (
              <option key={suite.id} value={suite.id}>
                {suite.name}
              </option>
            ))}
          </Select>
          <Select
            selectSize="sm"
            aria-label="Chọn test case"
            value={pickedCaseId}
            onChange={(event) => setPickedCaseId(event.target.value)}
          >
            <option value="">— chọn test case —</option>
            {(cases ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.code} — {row.title}
              </option>
            ))}
          </Select>
          <Button
            size="sm"
            disabled={!pickedSuiteId || !pickedCaseId || addingKey !== null || runningSuiteId !== null}
            onClick={() => void addCase(pickedSuiteId, pickedCaseId)}
          >
            {addingKey !== null ? "Đang thêm…" : "Thêm vào bộ test"}
          </Button>
        </fieldset>
      </div>
    </nav>
  );
}
