"""M-011 acceptance oracle (QA wave 1): scenario generator — ``app.generator.scenario`` (F-037).

Covers AC-7..AC-12 with the negative controls named in the feature brief. ``generate_scenarios``
takes ``(flow, site_model)`` per design D4b (the brief's one-argument form is shorthand; the oracle
passes both — recorded as a ``note`` in ``qa/07-qa-report-w1.md``).

The flow under test is selected from the developer-owned 10-flow fixture and the selection itself
is asserted: a flow with fewer than three edges, or one whose ``trigger`` projection does not
resolve to an element, fails loudly instead of silently weakening the oracle.
"""
from __future__ import annotations

import importlib
import json


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:
        raise AssertionError(
            f"missing implementation seam: {name} ({type(exc).__name__}: {exc})"
        ) from exc


def _attr(mod, name: str):
    try:
        return getattr(mod, name)
    except AttributeError as exc:
        raise AssertionError(f"seam {mod.__name__}.{name} is not implemented yet") from exc


def _field(obj, name: str):
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


def _set_field(obj, name: str, value) -> None:
    if isinstance(obj, dict):
        obj[name] = value
    else:
        setattr(obj, name, value)


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


def _element_key(element: dict) -> str:
    return f"{element.get('page_url')}#{element.get('role')}:{element.get('name')}"


def _trigger_key(edge: dict) -> str:
    trigger = edge.get("trigger") or {}
    if not trigger:
        return ""
    return f"{trigger.get('page_url')}#{trigger.get('role')}:{trigger.get('name')}"


def _edges_by_flow(model: dict) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for edge in model["flow_edges"]:
        grouped.setdefault(str(edge.get("flow_name")), []).append(edge)
    return grouped


def _flow_with_resolvable_edges(model: dict, minimum: int = 3) -> tuple[dict, list[dict]]:
    element_keys = {_element_key(element) for element in model["elements"]}
    grouped = _edges_by_flow(model)
    for flow in model["flows"]:
        edges = grouped.get(str(flow.get("name")), [])
        if len(edges) >= minimum and all(_trigger_key(e) in element_keys for e in edges):
            return flow, edges
    raise AssertionError(
        "fixture deficiency: need a flow with >= "
        f"{minimum} edges whose trigger projection resolves to an element"
    )


def _scenario_module():
    return _module("app.generator.scenario")


def _then_steps(scenario) -> list:
    return [s for s in _field(scenario, "steps") if str(_field(s, "keyword")) == "Then"]


def _tags_of(scenario) -> list[str]:
    return [str(tag) for tag in _field(scenario, "tags")]


# ---------------------------------------------------------------------------
# AC-7
# ---------------------------------------------------------------------------
def test_generated_feature_parses_with_trace_and_data_tags():
    scenario = _scenario_module()
    model = _site_model(flows=10)
    flow, edges = _flow_with_resolvable_edges(model, minimum=3)

    doc = _attr(scenario, "generate_scenarios")(flow, model)
    text = _attr(scenario, "render")(doc)
    reparsed = _attr(scenario, "parse_feature")(text)

    scenarios = list(_field(reparsed, "scenarios"))
    assert len(scenarios) >= 1, "a flow must yield at least one scenario"
    for item in scenarios:
        tags = _tags_of(item)
        traces = [t.split(":", 1)[1] for t in tags if t.startswith("trace:")]
        data_tags = [t.split(":", 1)[1] for t in tags if t.startswith("data:")]
        assert traces and traces[0].strip(), f"scenario {_field(item, 'scenario_id')} has no @trace"
        assert data_tags and data_tags[0].strip(), (
            f"scenario {_field(item, 'scenario_id')} has no @data"
        )
    then_count = sum(len(_then_steps(item)) for item in scenarios)
    assert then_count == len(edges), (
        "every observable edge must become exactly one Then step: "
        f"then={then_count} edges={len(edges)}"
    )


# ---------------------------------------------------------------------------
# AC-8 — negative control
# ---------------------------------------------------------------------------
def test_scenario_without_trace_fails_lint_and_writes_nothing(tmp_path):
    scenario = _scenario_module()
    canonical = _module("app.generator.canonical")
    model = _site_model(flows=10)
    flow, _edges = _flow_with_resolvable_edges(model)

    doc = _attr(scenario, "generate_scenarios")(flow, model)
    first = list(_field(doc, "scenarios"))[0]
    stripped = [tag for tag in _field(first, "tags") if not str(tag).startswith("trace:")]
    _set_field(first, "tags", stripped)

    issues = list(_attr(scenario, "lint")(doc))
    missing = [i for i in issues if str(_field(i, "code")) == "missing_trace"]
    assert missing, f"lint must report missing_trace, got {[_field(i, 'code') for i in issues]}"
    assert str(_field(missing[0], "scenario_id")) == str(_field(first, "scenario_id"))
    assert int(_field(missing[0], "line")) >= 1

    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    try:
        _attr(scenario, "render")(doc)
    except Exception as exc:
        assert type(exc).__name__ == "ScenarioRejected", (
            f"render must refuse an untraced scenario with ScenarioRejected, got {type(exc).__name__}"
        )
    else:
        raise AssertionError("render must refuse a scenario without @trace (ScenarioRejected)")
    assert list(root.rglob("*.feature")) == []
    assert list(tmp_path.rglob("*.feature")) == []


# ---------------------------------------------------------------------------
# AC-9 — negative control
# ---------------------------------------------------------------------------
def test_orphan_step_is_refused_and_no_file_is_written(tmp_path):
    scenario = _scenario_module()
    canonical = _module("app.generator.canonical")
    model = _site_model(flows=10)
    flow, edges = _flow_with_resolvable_edges(model)

    broken = json.loads(json.dumps(model))
    grouped = _edges_by_flow(broken)
    target = next(
        edge for edge in grouped[str(flow.get("name"))]
        if str(edge.get("from_url")) == str(edges[0].get("from_url"))
        and str(edge.get("to_url")) == str(edges[0].get("to_url"))
    )
    target["trigger"] = {"page_url": target.get("from_url"), "role": "link", "name": "orphan"}

    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    try:
        _attr(scenario, "generate_scenarios")(flow, broken)
    except Exception as exc:
        assert type(exc).__name__ == "OrphanStepError", (
            "an edge whose trigger no longer resolves must raise OrphanStepError, "
            f"got {type(exc).__name__}: {exc}"
        )
    else:
        raise AssertionError("an unresolvable edge must raise OrphanStepError, not be emitted")
    assert list(root.rglob("*.feature")) == []
    assert list(tmp_path.rglob("*.feature")) == []


# ---------------------------------------------------------------------------
# AC-10
# ---------------------------------------------------------------------------
def test_parse_render_roundtrip_is_byte_identical_and_syntax_error_has_line():
    scenario = _scenario_module()
    model = _site_model(flows=10)
    flow, _edges = _flow_with_resolvable_edges(model)

    doc = _attr(scenario, "generate_scenarios")(flow, model)
    text = _attr(scenario, "render")(doc)
    assert _attr(scenario, "parse_feature")(text) == doc
    assert _attr(scenario, "render")(_attr(scenario, "parse_feature")(text)) == text

    # AC-10 marker class (QA wave-2 regression for defect D1): a literal "@ref="/"@expect="
    # in free text, or in a real SiteModel element name, must be escaped so re-parsing cannot
    # mistake it for the step annotation (which would forge element_id/expected).
    Step = _attr(scenario, "Step")
    Scenario = _attr(scenario, "Scenario")
    FeatureDoc = _attr(scenario, "FeatureDoc")
    marker_doc = FeatureDoc(
        flow_id="flow-marker",
        title="Marker",
        tags=(),
        background=(),
        scenarios=(
            Scenario(
                scenario_id="scn_marker",
                title="marker",
                tags=("trace:item-1", "data:site_model"),
                steps=(
                    Step("Given", "mở trang", None, None),
                    Step(
                        "When",
                        'bấm "X @ref=INJECT @expect=FORGED" trên "https://example.test/a"',
                        "ITEM-REAL",
                        "TO-REAL",
                    ),
                    Step("Then", "điều hướng", "ITEM-REAL", "TO-REAL"),
                ),
            ),
        ),
    )
    marker_rendered = _attr(scenario, "render")(marker_doc)
    marker_parsed = _attr(scenario, "parse_feature")(marker_rendered)
    parsed_when = next(
        step
        for step in _field(list(_field(marker_parsed, "scenarios"))[0], "steps")
        if str(_field(step, "keyword")) == "When"
    )
    assert marker_parsed == marker_doc, (
        "a marker literal in free text must round-trip, not be parsed as the @ref/@expect "
        f"annotation: ref={_field(parsed_when, 'element_id')!r} "
        f"expected={_field(parsed_when, 'expected')!r}"
    )
    assert _attr(scenario, "render")(marker_parsed) == marker_rendered

    # the same marker arriving through a real SiteModel element name
    marked = json.loads(json.dumps(model))
    marked_flow = next(
        item for item in marked["flows"] if item.get("name") == flow.get("name")
    )
    edge = _edges_by_flow(marked)[str(marked_flow.get("name"))][0]
    trigger = edge.get("trigger") or {}
    old_key = (trigger.get("page_url"), trigger.get("role"), trigger.get("name"))
    hostile = "Bước @ref=evil @expect=hacked"
    for element in marked["elements"]:
        if (element.get("page_url"), element.get("role"), element.get("name")) == old_key:
            element["name"] = hostile
    for candidate in marked["flow_edges"]:
        item = candidate.get("trigger") or {}
        if (item.get("page_url"), item.get("role"), item.get("name")) == old_key:
            item["name"] = hostile
    marked_doc = _attr(scenario, "generate_scenarios")(marked_flow, marked)
    marked_rendered = _attr(scenario, "render")(marked_doc)
    assert _attr(scenario, "parse_feature")(marked_rendered) == marked_doc, (
        "an element name carrying '@ref=' must round-trip, not forge the trace annotation"
    )

    with_line = [i for i in _attr(scenario, "lint")(
        _attr(scenario, "parse_feature")(text)
    ) if str(_field(i, "code")) == "syntax"]
    assert with_line == [], "a generated feature must lint clean"

    broken = text.replace("Feature:", "Featur:", 1)
    try:
        _attr(scenario, "parse_feature")(broken)
    except Exception as exc:
        assert type(exc).__name__ == "GherkinSyntaxError", type(exc).__name__
        assert int(getattr(exc, "line")) >= 1, "GherkinSyntaxError must carry the offending line"
    else:
        raise AssertionError("a feature without a Feature: header must raise GherkinSyntaxError")


# ---------------------------------------------------------------------------
# AC-11
# ---------------------------------------------------------------------------
def test_data_tag_is_none_when_absent_and_must_be_a_slug():
    scenario = _scenario_module()
    model = _site_model(flows=10)
    flow, _edges = _flow_with_resolvable_edges(model)

    doc = _attr(scenario, "generate_scenarios")(flow, model)
    first = list(_field(doc, "scenarios"))[0]
    base_tags = [str(t) for t in _field(first, "tags") if not str(t).startswith("data:")]

    _set_field(first, "tags", base_tags + ["data:none"])
    ok_issues = [i for i in _attr(scenario, "lint")(doc) if str(_field(i, "code")) == "bad_data_tag"]
    assert ok_issues == [], "data:none is the legal no-data spelling"

    _set_field(first, "tags", base_tags)
    absent = [i for i in _attr(scenario, "lint")(doc) if str(_field(i, "code")) == "bad_data_tag"]
    assert absent, "a missing @data tag must be reported as bad_data_tag"

    _set_field(first, "tags", base_tags + ["data:Hai lan sai!"])
    bad = [i for i in _attr(scenario, "lint")(doc) if str(_field(i, "code")) == "bad_data_tag"]
    assert bad, "spaces/punctuation in @data must be rejected as bad_data_tag"
    assert str(_field(bad[0], "scenario_id")) == str(_field(first, "scenario_id"))


# ---------------------------------------------------------------------------
# AC-12
# ---------------------------------------------------------------------------
def test_two_renders_are_byte_identical_regardless_of_source_order():
    scenario = _scenario_module()
    model = _site_model(flows=10)
    flow, _edges = _flow_with_resolvable_edges(model)

    reordered = json.loads(json.dumps(model))
    reordered["elements"] = list(reversed(reordered["elements"]))
    reordered["flow_edges"] = list(reversed(reordered["flow_edges"]))
    reordered["flows"] = list(reversed(reordered["flows"]))
    reordered_flow = next(f for f in reordered["flows"] if f.get("name") == flow.get("name"))

    first = _attr(scenario, "render")(_attr(scenario, "generate_scenarios")(flow, model))
    second = _attr(scenario, "render")(
        _attr(scenario, "generate_scenarios")(reordered_flow, reordered)
    )
    assert first == second, "step order must be normalised, never inherited from the input order"
