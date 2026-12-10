import { useMemo, useState } from "react";
import type { SopArtifact, TestCase, RunStatus, BindingStatus } from "../../types/sop";
import { Badge, StateView, TextInput } from "../../ui";
import type { BadgeTone } from "../../ui";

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

/** Last-run status → badge tone; the colour is a role pair, never a literal. */
const RUN_STATUS_TONE: Record<RunStatus, BadgeTone> = {
  PENDING: "neutral",
  PASSED: "success",
  FAILED: "danger",
  HEALED: "info",
  SKIPPED: "neutral",
};

function CaseBadge({ status }: { status: BindingStatus }) {
  return (
    <Badge size="sm" tone={status === "BOUND" ? "success" : "warning"}>
      {status === "BOUND" ? "BOUND" : "UNBOUND"}
    </Badge>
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
    <nav aria-label="Test Explorer" className="ui-panel ui-panel--fill">
      <div className="ui-panel__head">
        <strong className="ui-panel__title">Test Explorer</strong>
      </div>
      <div className="ui-panel__filter">
        <TextInput
          type="search"
          inputSize="sm"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Lọc case theo tiêu đề hoặc case_id..."
          aria-label="Lọc test case"
        />
      </div>
      <div className="ui-panel__body">
        {isEmpty ? (
          <StateView
            state="empty"
            role="status"
            description="Chưa có Story/Scenario/Test Case nào. Nhập chat hoặc import tài liệu để TestArchitectAgent sinh case đầu tiên."
            className="ui-list__empty"
          />
        ) : (
          visibleStories.map((story) => (
            <details key={story.story_id} open>
              <summary className="ui-tree__group">
                {story.story_id} — {story.title}
              </summary>
              {story.scenarios.map((scenario) => (
                <details key={scenario.scenario_id}>
                  <summary className="ui-tree__group ui-tree__group--nested">
                    {scenario.scenario_id} — {scenario.title}
                  </summary>
                  <ul className="ui-list">
                    {scenario.test_cases.map((tc) => (
                      <li key={tc.case_id} className="ui-tree__item">
                        <button
                          type="button"
                          onClick={() => onSelectCase?.(tc)}
                          className="ui-tree__case"
                        >
                          <CaseBadge status={tc.binding_status} />
                          <span className="ui-tree__case-title">{tc.title}</span>
                          {tc.last_run_status ? (
                            <Badge size="sm" tone={RUN_STATUS_TONE[tc.last_run_status]}>
                              {RUN_STATUS_LABEL[tc.last_run_status]}
                            </Badge>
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
