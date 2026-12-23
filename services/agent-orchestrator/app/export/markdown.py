"""Markdown (UTF-8) renderer for the ISO 29119 test document (M-033 / F-110)."""
from __future__ import annotations

import re

from app.export.document import Document

_TAG_START = re.compile(r"<(?=[A-Za-z/!?])")
_LEADING = re.compile(r"^(\s*)(#{1,6}\s|>|[-+*]\s|\d+[.)]\s)")


def _md_text(value: str) -> str:
    text = _TAG_START.sub("&lt;", str(value or ""))
    return text.replace("|", "\\|")


def _md_line(value: str) -> str:
    return " ".join(_md_text(value).split())


def _md_block(value: str) -> list[str]:
    out: list[str] = []
    for raw in str(value or "").splitlines():
        line = _md_text(raw).rstrip()
        if not line.strip():
            continue
        out.append(_LEADING.sub(lambda m: m.group(1) + "\\" + m.group(2), line))
    return out


def _heading(level: int, text: str) -> str:
    return "#" * level + " " + text


def render(document: Document) -> bytes:
    lines: list[str] = []
    add = lines.append
    add(_heading(1, f"Test Document — {_md_line(document.project_id)}"))
    add("")
    add(f"- Standard: {document.standard}")
    add(f"- Project: {_md_line(document.project_id)}")
    add(f"- Project name: {_md_line(document.project_name)}")
    add(f"- Generated at: {document.generated_at}")
    add("")
    add(_heading(2, "Summary"))
    add("")
    add("| Status | Count |")
    add("| --- | --- |")
    for label, count in document.status_counts():
        add(f"| {_md_line(label)} | {count} |")
    add(f"| Total | {document.total} |")
    add("")
    add(_heading(2, "Test Case Specification"))
    add("")
    if not document.stories:
        add("No test cases in this project.")
        add("")
    for story in document.stories:
        add("")
        add(_heading(3, f"Story {_md_line(story.code)} — {_md_line(story.title)}"))
        add("")
        for line in _md_block(story.description):
            add(line)
        for scenario in story.scenarios:
            add("")
            add(
                _heading(
                    4, f"Scenario {_md_line(scenario.code)} — {_md_line(scenario.title)}"
                )
            )
            add("")
            for line in _md_block(scenario.description):
                add(line)
            for case in scenario.cases:
                add("")
                add(
                    _heading(
                        5, f"Test Case {_md_line(case.code)} — {_md_line(case.title)}"
                    )
                )
                add("")
                add(f"- Case ID: {_md_line(case.case_id)}")
                add(f"- Objective: {_md_line(case.objective)}")
                add(f"- Test type: {_md_line(case.test_type)}")
                add(f"- Priority: {_md_line(case.priority)}")
                add(f"- Status: {_md_line(case.status)}")
                add("")
                add("**Preconditions**")
                add("")
                if case.preconditions:
                    for item in case.preconditions:
                        for part in _md_block(item):
                            add(f"- {part}")
                else:
                    add("- none")
                add("")
                add("**Steps**")
                add("")
                add("| Step | Action | Expected result |")
                add("| --- | --- | --- |")
                if case.steps:
                    for step in case.steps:
                        add(
                            f"| {step.step_no} | {_md_line(step.action)} "
                            f"| {_md_line(step.expected)} |"
                        )
                else:
                    add("| — | — | — |")
                add("")
                add("**Postconditions**")
                add("")
                if case.postconditions:
                    for item in case.postconditions:
                        for part in _md_block(item):
                            add(f"- {part}")
                else:
                    add("- none")
    add("")
    add(_heading(2, "Test Execution Results"))
    add("")
    add("| Case | Status | Latest run | Run at | Evidence |")
    add("| --- | --- | --- | --- | --- |")
    if document.cases:
        for case in document.cases:
            add(
                f"| {_md_line(case.code)} | {_md_line(case.status)} "
                f"| {_md_line(case.run_id_label)} | {_md_line(case.run_at_label)} "
                f"| {_md_line(case.evidence_label)} |"
            )
    else:
        add("| — | — | — | — | — |")
    return ("\n".join(lines) + "\n").encode("utf-8")
