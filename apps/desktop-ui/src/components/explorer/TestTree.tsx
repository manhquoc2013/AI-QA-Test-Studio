import { useMemo, useState } from "react";
import type { SopArtifact, TestCase, RunStatus, BindingStatus } from "../../types/sop";

interface TestTreeProps {
  artifact: SopArtifact | null;
  onSelectCase?: (testCase: TestCase) => void;
}

const RUN_STATUS_LABEL: Record<RunStatus, string> = {
  PENDING: "PENDING",
  PASSED: "PASS",
  FAILED: "FAIL",
  HEALED: "HEALED",
  SKIPPED: "SKIP",
};

function CaseBadge({ status }: { status: BindingStatus }) {
  return (
    <span
      style={{
        fontSize: 11,
        border: "1px solid currentColor",
        borderRadius: 4,
        padding: "0 4px",
        color: status === "BOUND" ? "#1a7f37" : "#9a6700",
      }}
    >
      {status === "BOUND" ? "BOUND" : "UNBOUND"}
    </span>
  );
}

/**
 * Left pane: hierarchical Story -> Scenario -> TestCase tree with
 * binding_status / last_run_status badges (F-023 AC-2, F-025).
 * Empty state when no stories yet (AC-7): renders a message, never crashes.
 */
export function TestTree({ artifact, onSelectCase }: TestTreeProps) {
  const [filter, setFilter] = useState("");

  const visibleStories = useMemo(() => {
    if (!artifact) return [];
    const q = filter.trim().toLowerCase();
    if (!q) return artifact.stories;
    return artifact.stories
      .map((story) => ({
        ...story,
        scenarios: story.scenarios
          .map((scenario) => ({
            ...scenario,
            test_cases: scenario.test_cases.filter(
              (tc) =>
                tc.title.toLowerCase().includes(q) ||
                tc.case_id.toLowerCase().includes(q),
            ),
          }))
          .filter((scenario) => scenario.test_cases.length > 0),
      }))
      .filter((story) => story.scenarios.length > 0);
  }, [artifact, filter]);

  const isEmpty = visibleStories.length === 0;

  return (
    <nav aria-label="Test Explorer" style={paneStyle}>
      <div style={headerStyle}>
        <strong>Test Explorer</strong>
      </div>
      <div style={{ padding: "8px 12px" }}>
        <input
          type="search"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Lọc case theo tiêu đề hoặc case_id..."
          aria-label="Lọc test case"
          style={{ width: "100%", boxSizing: "border-box", padding: 6 }}
        />
      </div>
      <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
        {isEmpty ? (
          <p role="status" style={{ padding: 12, color: "#666" }}>
            Chưa có Story/Scenario/Test Case nào. Nhập chat hoặc import tài liệu
            để TestArchitectAgent sinh case đầu tiên.
          </p>
        ) : (
          visibleStories.map((story) => (
            <details key={story.story_id} open>
              <summary style={groupStyle}>
                {story.story_id} — {story.title}
              </summary>
              {story.scenarios.map((scenario) => (
                <details key={scenario.scenario_id}>
                  <summary style={{ ...groupStyle, paddingLeft: 28 }}>
                    {scenario.scenario_id} — {scenario.title}
                  </summary>
                  <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
                    {scenario.test_cases.map((tc) => (
                      <li key={tc.case_id} style={{ paddingLeft: 44 }}>
                        <button
                          type="button"
                          onClick={() => onSelectCase?.(tc)}
                          style={{
                            all: "unset",
                            cursor: "pointer",
                            display: "flex",
                            gap: 6,
                            alignItems: "center",
                            padding: "4px 0",
                          }}
                        >
                          <CaseBadge status={tc.binding_status} />
                          <span style={{ fontSize: 13 }}>{tc.title}</span>
                          {tc.last_run_status ? (
                            <span style={{ fontSize: 11, color: "#555" }}>
                              {RUN_STATUS_LABEL[tc.last_run_status]}
                            </span>
                          ) : null}
                        </button>
                      </li>
                    ))}
                  </ul>
                </details>
              ))}
            </details>
          ))
        )}
      </div>
    </nav>
  );
}

const paneStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  height: "100%",
  minHeight: 0,
  overflow: "hidden",
};

const headerStyle: React.CSSProperties = {
  padding: "10px 12px",
  borderBottom: "1px solid #ddd",
  flexShrink: 0,
};

const groupStyle: React.CSSProperties = {
  padding: "6px 12px",
  fontSize: 13,
  cursor: "pointer",
};