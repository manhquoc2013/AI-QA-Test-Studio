import { useMemo } from "react";
import type { TestCase, RunStatus } from "../../types/sop";
import { Badge, Button, StateView } from "../../ui";
import { assertionKindLabel, parseAssertionSummaries } from "./assertions";

interface IsoCaseFormProps {
  testCase: TestCase | null;
  onSave?: (testCase: TestCase) => void;
  /** `payload_json` of the selected `test_cases` row (assertions live there). */
  payloadJson?: unknown;
}

/**
 * Middle pane tab 1: ISO 29119 test case form (F-023 AC-3).
 * Read-only view of the case fields; every field is labelled so a screen
 * reader can operate it by role and name.
 */
export function IsoCaseForm({ testCase, onSave, payloadJson }: IsoCaseFormProps) {
  const assertionSummaries = useMemo(
    () => parseAssertionSummaries(payloadJson),
    [payloadJson],
  );
  if (!testCase) {
    return (
      <div className="ui-pane-scroll">
        <StateView
          state="empty"
          description="Chọn một test case trong Test Explorer để xem/sửa form ISO 29119."
        />
      </div>
    );
  }

  return (
    <form
      className="ui-pane-scroll"
      aria-label={`Test case ${testCase.case_id}`}
      onSubmit={(e) => {
        e.preventDefault();
        onSave?.(testCase);
      }}
    >
      <h2 className="ui-heading">{testCase.title}</h2>
      <dl className="ui-dl">
        <dt>Case ID</dt>
        <dd>{testCase.case_id}</dd>
        <dt>Objective</dt>
        <dd>{testCase.objective}</dd>
        <dt>Test type</dt>
        <dd>{testCase.test_type}</dd>
        <dt>Priority</dt>
        <dd>{testCase.priority}</dd>
        <dt>Binding status</dt>
        <dd>{testCase.binding_status}</dd>
        <dt>Review flag</dt>
        <dd>{testCase.review_flag}</dd>
        <dt>Preconditions</dt>
        <dd>
          <ul className="ui-list">
            {testCase.preconditions.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </dd>
        <dt>Test data</dt>
        <dd>
          <pre className="ui-code">{JSON.stringify(testCase.test_data, null, 2)}</pre>
        </dd>
        <dt>Steps</dt>
        <dd>
          <ol className="ui-list ui-list--ordered">
            {testCase.steps.map((step) => (
              <li key={step.step_no}>
                <strong>{step.action}</strong>
                <br />
                Input: {step.input_data}
                <br />
                Expected: {step.expected_result}
              </li>
            ))}
          </ol>
        </dd>
        <dt>Postconditions</dt>
        <dd>
          <ul className="ui-list">
            {testCase.postconditions.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </dd>
        {testCase.last_run_status ? (
          <>
            <dt>Last run</dt>
            <dd>{testCase.last_run_status satisfies RunStatus}</dd>
          </>
        ) : null}
      </dl>
      <div className="ui-stack">
        <strong>Assertion</strong>
        {assertionSummaries.length === 0 ? (
          <p className="ui-note">Chưa có assertion</p>
        ) : (
          <ul className="ui-row" aria-label="Assertion của test case">
            {assertionSummaries.map((summary) => (
              <li key={summary.kind}>
                <Badge size="sm" tone="neutral">
                  {assertionKindLabel(summary.kind)} ×{summary.count}
                </Badge>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="ui-actions">
        <Button type="submit" variant="primary">
          Lưu thay đổi
        </Button>
      </div>
    </form>
  );
}
