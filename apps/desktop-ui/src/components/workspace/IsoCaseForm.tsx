import type { TestCase, RunStatus } from "../../types/sop";

interface IsoCaseFormProps {
  testCase: TestCase | null;
  onSave?: (testCase: TestCase) => void;
}

/**
 * Middle pane tab 1: ISO 29119 test case form (F-023 AC-3).
 * Read-only view of the case fields; every field is labelled so a screen
 * reader can operate it by role and name.
 */
export function IsoCaseForm({ testCase, onSave }: IsoCaseFormProps) {
  if (!testCase) {
    return (
      <div style={panelStyle}>
        <p role="status" style={{ color: "#666" }}>
          Chọn một test case trong Test Explorer để xem/sửa form ISO 29119.
        </p>
      </div>
    );
  }

  return (
    <form
      style={panelStyle}
      aria-label={`Test case ${testCase.case_id}`}
      onSubmit={(e) => {
        e.preventDefault();
        onSave?.(testCase);
      }}
    >
      <h2 style={{ fontSize: 16, margin: "0 0 8px" }}>{testCase.title}</h2>
      <dl style={{ fontSize: 13, lineHeight: 1.5 }}>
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
          <ul style={listStyle}>
            {testCase.preconditions.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </dd>
        <dt>Test data</dt>
        <dd>
          <pre style={preStyle}>{JSON.stringify(testCase.test_data, null, 2)}</pre>
        </dd>
        <dt>Steps</dt>
        <dd>
          <ol style={listStyle}>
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
          <ul style={listStyle}>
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
      <button type="submit" style={{ padding: "6px 14px" }}>
        Lưu thay đổi
      </button>
    </form>
  );
}

const panelStyle: React.CSSProperties = {
  padding: 16,
  overflowY: "auto",
  height: "100%",
  boxSizing: "border-box",
};

const listStyle: React.CSSProperties = { margin: "4px 0", paddingLeft: 18 };

const preStyle: React.CSSProperties = {
  background: "#f5f5f5",
  padding: 8,
  overflowX: "auto",
  fontSize: 12,
};