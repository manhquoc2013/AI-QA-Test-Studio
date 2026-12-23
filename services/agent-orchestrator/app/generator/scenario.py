"""Gherkin-subset scenario generator and parser (M-011 / F-037, design D4b).

The generated document is a *closed* Gherkin subset: feature tag lines, one
``Feature:`` title, an optional ``Background:`` block and ``Scenario:`` blocks
whose steps start with Given/When/Then/And/But. Every scenario carries a
``@trace:`` requirement ref and a ``@data:`` dataset tag; both are mandatory and
:func:`render` refuses a document that lost one (AC-8).

Round-trip is exact: ``parse_feature(render(doc)) == doc`` and
``render(parse_feature(text)) == text`` (AC-10). Step annotations are rendered
only when the step carries a SiteModel ref (``@ref=<item> @expect=<value>``).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from app.generator.canonical import sha256_hex

KEYWORDS = ("Given", "When", "Then", "And", "But")
TRACE_PREFIX = "trace:"
DATA_PREFIX = "data:"
GROUP_PREFIX = "group:"
FLOW_PREFIX = "flow:"
ID_PREFIX = "id:"

_STEP_LINE = re.compile(r"^(?P<keyword>Given|When|Then|And|But)\s+(?P<body>.*)$")
_WHITESPACE = re.compile(r"\s+")
_DATA_SLUG = re.compile(r"^[a-z0-9_.\-]+$")
_UNESCAPE = re.compile(r"\\(.)")

REF_MARKER = " @ref="
EXPECT_MARKER = " @expect="

# The closed lint vocabulary of D4b/F-037. Nothing outside this set is emitted.
LINT_CODES = ("missing_trace", "bad_data_tag", "orphan_step", "empty_then", "syntax")


class ScenarioRejected(ValueError):
    """A scenario document cannot be rendered (missing trace/data tag)."""

    def __init__(self, message: str, *, code: str = "rejected", scenario_id: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.scenario_id = scenario_id


class GherkinSyntaxError(ValueError):
    """A text block is not in the closed Gherkin subset."""

    def __init__(self, message: str, *, line: int = 1) -> None:
        super().__init__(f"line {line}: {message}")
        self.line = line


class OrphanStepError(ValueError):
    """An edge's trigger resolves to no element on its page (AC-9)."""


@dataclass
class Step:
    keyword: str
    text: str
    element_id: str | None = None
    expected: str | None = None


@dataclass
class Scenario:
    scenario_id: str
    title: str
    tags: tuple[str, ...] = ()
    steps: tuple[Step, ...] = ()


@dataclass
class FeatureDoc:
    flow_id: str
    title: str
    tags: tuple[str, ...] = ()
    background: tuple[Step, ...] = ()
    scenarios: tuple[Scenario, ...] = ()


@dataclass
class LintIssue:
    code: str
    scenario_id: str = ""
    line: int = 1
    detail: str = ""


def _clean(value: Any) -> str:
    """Collapse whitespace so a value always survives one Gherkin line."""
    return _WHITESPACE.sub(" ", str(value if value is not None else "")).strip()


def _tag_value(tags: Iterable[str], prefix: str) -> str:
    for tag in tags:
        text = str(tag)
        if text.startswith(prefix):
            return text[len(prefix) :]
    return ""


def scenario_group(tags: Iterable[str]) -> str:
    """The ``group:<g>`` scenario tag value, or ``""`` when the scenario is unlabeled."""
    return _tag_value(tags, GROUP_PREFIX)


def _element_key(element: Mapping[str, Any]) -> str:
    return f"{_clean(element.get('page_url'))}#{_clean(element.get('role'))}:{_clean(element.get('name'))}"


def _trigger_key(edge: Mapping[str, Any]) -> str:
    trigger = edge.get("trigger") or {}
    if isinstance(trigger, Mapping) and trigger:
        return f"{_clean(trigger.get('page_url'))}#{_clean(trigger.get('role'))}:{_clean(trigger.get('name'))}"
    return _clean(edge.get("trigger_element_id"))


def _edge_item_id(edge: Mapping[str, Any]) -> str:
    return f"{_clean(edge.get('from_url'))}>{_clean(edge.get('to_url'))}|{_trigger_key(edge)}"


def _edge_order(edge: Mapping[str, Any]) -> tuple[str, str, str]:
    return (
        _clean(edge.get("from_url")),
        _clean(edge.get("to_url")),
        _trigger_key(edge),
    )


def generate_scenarios(flow: Mapping[str, Any], site_model: Mapping[str, Any]) -> FeatureDoc:
    """One scenario per flow: a Given, then one When/Then pair per edge (AC-7)."""
    if not isinstance(flow, Mapping):
        raise ScenarioRejected("flow must be a mapping with a name")
    name = _clean(flow.get("name"))
    if not name:
        raise ScenarioRejected("flow has no name")
    model = site_model or {}
    elements = {_element_key(element) for element in model.get("elements") or []}
    edges = [
        edge
        for edge in model.get("flow_edges") or []
        if _clean(edge.get("flow_name")) == name
    ]
    edges.sort(key=_edge_order)
    entry = _clean(flow.get("entry_url")) or _clean(model.get("entry_url"))
    steps: list[Step] = [Step("Given", f'người dùng mở trang "{entry}"')]
    for edge in edges:
        key = _trigger_key(edge)
        if key not in elements:
            raise OrphanStepError(
                f"flow {name!r} step from {_clean(edge.get('from_url'))!r} has no element {key!r}"
            )
        item = _edge_item_id(edge)
        trigger = edge.get("trigger") or {}
        label = _clean(trigger.get("name")) or _clean(trigger.get("role")) or "phần tử"
        from_url = _clean(edge.get("from_url"))
        to_url = _clean(edge.get("to_url"))
        steps.append(Step("When", f'bấm "{label}" trên "{from_url}"', item, to_url))
        steps.append(Step("Then", f'điều hướng tới "{to_url}"', item, to_url))
    scenario = Scenario(
        scenario_id="scn_" + sha256_hex(name)[:12],
        title=f"{name} — đường đi chính",
        tags=(TRACE_PREFIX + name, DATA_PREFIX + "site_model", GROUP_PREFIX + "happy"),
        steps=tuple(steps),
    )
    return FeatureDoc(
        flow_id=name,
        title=name,
        tags=(),
        background=(),
        scenarios=(scenario,),
    )


def _render_tags(tags: Iterable[str]) -> list[str]:
    return [f"@{_clean(tag)}" for tag in tags]


def _escape(value: Any) -> str:
    """Escape the annotation marker so free text can never forge a step ref.

    Every ``@`` in the text becomes ``\\@`` and every backslash doubles; the
    annotation the renderer appends is therefore the only unescaped marker on
    the line (AC-10 round-trip for arbitrary crawled text).
    """
    return _clean(value).replace("\\", "\\\\").replace("@", "\\@")


def _unescape(value: str) -> str:
    return _UNESCAPE.sub(r"\1", value)


def _render_step(step: Step, indent: str) -> str:
    text = _escape(step.text)
    annotation = ""
    if step.element_id is not None:
        annotation = REF_MARKER + _escape(step.element_id)
        if step.expected is not None:
            annotation += EXPECT_MARKER + _escape(step.expected)
    return f"{indent}{step.keyword} {text}{annotation}"


def render(doc: FeatureDoc) -> str:
    """Render a :class:`FeatureDoc` to the closed Gherkin subset."""
    issues = [issue for issue in lint(doc) if issue.code in BLOCKING_CODES]
    if issues:
        raise ScenarioRejected(
            f"scenario {issues[0].scenario_id!r}: {issues[0].code}",
            code=issues[0].code,
            scenario_id=issues[0].scenario_id,
        )
    lines: list[str] = [f"@{FLOW_PREFIX}{_clean(doc.flow_id)}"] + _render_tags(doc.tags)
    lines.append(f"Feature: {_clean(doc.title)}")
    if doc.background:
        lines.append("")
        lines.append("  Background:")
        for step in doc.background:
            lines.append(_render_step(step, "    "))
    for scenario in doc.scenarios:
        lines.append("")
        lines.append(f"  @{ID_PREFIX}{_clean(scenario.scenario_id)}")
        lines.extend("  " + tag for tag in _render_tags(scenario.tags))
        lines.append(f"  Scenario: {_clean(scenario.title)}")
        for step in scenario.steps:
            lines.append(_render_step(step, "    "))
    return "\n".join(lines) + "\n"


def _split_annotation(body: str) -> tuple[str, str | None, str | None]:
    marker = body.find(REF_MARKER)
    if marker < 0:
        return _unescape(body.strip()), None, None
    text = _unescape(body[:marker].strip())
    rest = body[marker + len(REF_MARKER) :]
    expect_at = rest.find(EXPECT_MARKER)
    if expect_at < 0:
        return text, _unescape(rest.strip()), None
    return (
        text,
        _unescape(rest[:expect_at].strip()),
        _unescape(rest[expect_at + len(EXPECT_MARKER) :]),
    )


def parse_feature(text: str) -> FeatureDoc:
    """Parse the closed Gherkin subset back into a :class:`FeatureDoc`."""
    doc_tags: list[str] = []
    flow_id = ""
    title = ""
    background: list[Step] = []
    scenarios: list[Scenario] = []
    pending: list[str] = []
    current: Scenario | None = None
    in_background = False
    seen_feature = False
    for lineno, raw in enumerate(str(text).splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("@"):
            pending.append(line[1:])
            continue
        if line.startswith("Feature:"):
            if seen_feature:
                raise GherkinSyntaxError("duplicate Feature line", line=lineno)
            seen_feature = True
            title = line[len("Feature:") :].strip()
            for tag in pending:
                if tag.startswith(FLOW_PREFIX):
                    flow_id = tag[len(FLOW_PREFIX) :]
                else:
                    doc_tags.append(tag)
            pending = []
            continue
        if line.startswith("Background:"):
            in_background = True
            continue
        if line.startswith("Scenario:"):
            scenario_tags: list[str] = []
            scenario_id = ""
            for tag in pending:
                if tag.startswith(ID_PREFIX):
                    scenario_id = tag[len(ID_PREFIX) :]
                else:
                    scenario_tags.append(tag)
            pending = []
            current = Scenario(
                scenario_id=scenario_id,
                title=line[len("Scenario:") :].strip(),
                tags=tuple(scenario_tags),
                steps=(),
            )
            scenarios.append(current)
            in_background = False
            continue
        match = _STEP_LINE.match(line)
        if not match:
            raise GherkinSyntaxError(f"unexpected line {line[:40]!r}", line=lineno)
        body, element_id, expected = _split_annotation(match.group("body"))
        step = Step(match.group("keyword"), body, element_id, expected)
        if in_background:
            background.append(step)
        elif current is not None:
            current.steps = current.steps + (step,)
        else:
            raise GherkinSyntaxError("step outside a Background or Scenario", line=lineno)
    if not seen_feature:
        raise GherkinSyntaxError("no Feature: line", line=1)
    return FeatureDoc(
        flow_id=flow_id,
        title=title,
        tags=tuple(doc_tags),
        background=tuple(background),
        scenarios=tuple(scenarios),
    )


BLOCKING_CODES = ("missing_trace", "bad_data_tag", "empty_then", "syntax")


def lint(doc: FeatureDoc) -> list[LintIssue]:
    """Structural issues in a document, exactly the :data:`LINT_CODES` set.

    ``orphan_step`` (a Then/When that resolves to no SiteModel element) is
    reported here before generation raises :class:`OrphanStepError` (AC-9);
    ``render`` refuses only :data:`BLOCKING_CODES`.
    """
    issues: list[LintIssue] = []
    line = 2 + len(doc.tags)
    if doc.background:
        line += 2 + len(doc.background)
    if not _clean(doc.title) or not _clean(doc.flow_id):
        issues.append(LintIssue("syntax", "", 1, "feature title/flow id is empty"))
    for scenario in doc.scenarios:
        line += 1
        scenario_line = line
        line += 1 + len(scenario.tags) + len(scenario.steps)
        trace = _tag_value(scenario.tags, TRACE_PREFIX)
        data = _tag_value(scenario.tags, DATA_PREFIX)
        has_data_tag = any(str(tag).startswith(DATA_PREFIX) for tag in scenario.tags)
        if not _clean(scenario.scenario_id) or not _clean(scenario.title):
            issues.append(
                LintIssue("syntax", scenario.scenario_id, scenario_line, "scenario header incomplete")
            )
        if not trace.strip():
            issues.append(LintIssue("missing_trace", scenario.scenario_id, scenario_line))
        if not has_data_tag or not _DATA_SLUG.match(data.strip()):
            issues.append(LintIssue("bad_data_tag", scenario.scenario_id, scenario_line))
        for offset, step in enumerate(scenario.steps):
            step_line = scenario_line + 1 + len(scenario.tags) + offset
            if step.keyword in ("Then", "When") and not _clean(step.element_id):
                issues.append(
                    LintIssue(
                        "orphan_step",
                        scenario.scenario_id,
                        step_line,
                        f"{step.keyword} step binds to no SiteModel element",
                    )
                )
            if step.keyword == "Then" and not (_clean(step.text) or _clean(step.expected)):
                issues.append(
                    LintIssue("empty_then", scenario.scenario_id, step_line, "Then asserts nothing")
                )
    return issues
