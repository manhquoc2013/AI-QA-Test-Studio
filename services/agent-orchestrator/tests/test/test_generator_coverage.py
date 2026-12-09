"""M-011 acceptance oracle (QA wave 1): coverage matrix — ``app.generator.coverage`` (F-036).

Covers AC-1..AC-6 with the negative controls the feature brief names. The 10-flow SiteModel is
the developer-owned ``tests.test.generator_fixtures.build_site_model(flows=10)`` (the exact
``SiteModelStore.load()`` dict shape); every target count below is re-derived independently from
that dict by the reference resolver in this module, so the oracle never trusts the generator's own
bookkeeping.

Contract pinned here (design D4/D4b, verified against ``app/explorer/store.py`` at HEAD 900b17b9e):
the loaded model carries no element id and no flow id — an element is identified by
``(page_url, role, name)`` and an edge resolves its element through the ``trigger`` projection
``{page_url, role, name}`` (``store.py:356-361,378-388``). See ``qa/07-qa-report-w1.md`` §contract
pins.
"""
from __future__ import annotations

import importlib
import json

import pytest


# ---------------------------------------------------------------------------
# seam access: a missing implementation is a failing node, never a skip
# ---------------------------------------------------------------------------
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


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


# ---------------------------------------------------------------------------
# reference resolver — independent re-derivation of the D4b item ids from the model
# ---------------------------------------------------------------------------
def _element_key(element: dict) -> str:
    return f"{element.get('page_url')}#{element.get('role')}:{element.get('name')}"


def _trigger_key(edge: dict) -> str:
    trigger = edge.get("trigger") or {}
    if not trigger:
        return ""
    return f"{trigger.get('page_url')}#{trigger.get('role')}:{trigger.get('name')}"


def _edge_item_id(edge: dict) -> str:
    return f"{edge.get('from_url')}>{edge.get('to_url')}|{_trigger_key(edge)}"


def _api_item_id(op: dict) -> str:
    path = op.get("path_template") or op.get("path") or ""
    return f"{str(op.get('method') or '').upper()} {path}"


def _constraints(element: dict) -> list[str]:
    names = []
    if element.get("required"):
        names.append("required")
    if element.get("pattern"):
        names.append("pattern")
    if isinstance(element.get("maxlength"), int):
        names.append("maxlength")
    if element.get("input_type"):
        names.append("input_type")
    if element.get("options"):
        names.append("options")
    return names


def _expected_ids(model: dict) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = {"edge": [], "field_rule": [], "flow_rule": [], "api_op": []}
    for element in model["elements"]:
        element_key = _element_key(element)
        for constraint in _constraints(element):
            ids["field_rule"].append(f"{element_key}#{constraint}")
    for flow in model["flows"]:
        ids["flow_rule"].append(str(flow.get("name") or ""))
    for edge in model["flow_edges"]:
        ids["edge"].append(_edge_item_id(edge))
    for op in model["api_ops"]:
        ids["api_op"].append(_api_item_id(op))
    return ids


def _status_name(row) -> str:
    status = getattr(row, "status")
    return getattr(status, "name", str(status))


def _field(obj, name: str):
    """Read ``name`` from a dataclass-like object or a plain mapping (parser output may be either)."""
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


def _row_kind(row) -> str:
    return str(getattr(row, "kind"))


def _matrix(model, **kwargs):
    coverage = _module("app.generator.coverage")
    return _attr(coverage, "build_coverage_matrix")(model, **kwargs)


def _deep_copy(model: dict) -> dict:
    return json.loads(json.dumps(model))


# ---------------------------------------------------------------------------
# AC-1
# ---------------------------------------------------------------------------
def test_every_edge_field_rule_and_api_op_gets_exactly_one_row():
    model = _site_model(flows=10)
    expected = _expected_ids(model)
    matrix = _matrix(model)

    rows = list(matrix.rows)
    expected_keys = {
        (kind, item_id)
        for kind, ids in expected.items()
        for item_id in set(ids)
    }
    actual_keys = [(str(getattr(r, "kind")), str(getattr(r, "item_id"))) for r in rows]

    assert len(actual_keys) == len(set(actual_keys)), "row_key must be UNIQUE inside one matrix"
    assert set(actual_keys) == expected_keys, (
        "row set must be exactly one row per SiteModel target; "
        f"missing={sorted(expected_keys - set(actual_keys))[:5]} "
        f"extra={sorted(set(actual_keys) - expected_keys)[:5]}"
    )
    for row in rows:
        assert getattr(row, "requirement_ref") == getattr(row, "item_id"), row
        assert (getattr(row, "kind"), getattr(row, "item_id")) == tuple(getattr(row, "row_key"))
        assert _status_name(row) in {"COVERED", "PARTIAL", "MISSING"}


# ---------------------------------------------------------------------------
# AC-2 — negative control
# ---------------------------------------------------------------------------
def test_edge_with_missing_element_still_yields_a_missing_row():
    model = _site_model(flows=10)
    baseline = _matrix(model)
    before = {(str(r.kind), str(r.item_id)): _status_name(r) for r in baseline.rows}

    broken = _deep_copy(model)
    assert broken["flow_edges"], "fixture must carry flow edges"
    target = broken["flow_edges"][0]
    target["trigger"] = {
        "page_url": target.get("from_url"),
        "role": "button",
        "name": "khong-ton-tai-trong-elements",
    }

    matrix = _matrix(broken)
    rows = {(str(r.kind), str(r.item_id)): r for r in matrix.rows}
    broken_id = _edge_item_id(target)
    assert ("edge", broken_id) in rows, "an unresolvable edge must still own its row"
    assert _status_name(rows[("edge", broken_id)]) == "MISSING"
    assert str(getattr(rows[("edge", broken_id)], "reason")) == "element_missing"
    assert len(rows) == len(before), "dropping an element must not drop the target row"


# ---------------------------------------------------------------------------
# AC-3
# ---------------------------------------------------------------------------
def test_coverage_percentage_matches_rows_and_empty_set_is_zero():
    model = _site_model(flows=10)
    matrix = _matrix(model)
    rows = list(matrix.rows)
    covered = sum(1 for r in rows if _status_name(r) == "COVERED")
    assert float(matrix.coverage_pct) == pytest.approx(round(100.0 * covered / len(rows), 2))
    assert 0.0 <= float(matrix.coverage_pct) <= 100.0

    empty = {
        "id": "sm-empty",
        "project_id": "project-1",
        "entry_url": "https://example.test/",
        "schema_version": 2,
        "site_hash": "hash-empty",
        "created_at": "2026-12-09T00:00:00Z",
        "pages": [],
        "elements": [],
        "flows": [],
        "flow_edges": [],
        "api_ops": [],
    }
    empty_matrix = _matrix(empty)
    assert list(empty_matrix.rows) == []
    assert float(empty_matrix.coverage_pct) == 0.0, "no target must never read as 100%"
    assert list(empty_matrix.missing()) == []

    # turning one COVERED/PARTIAL row into MISSING lowers the percentage, never keeps it
    broken = _deep_copy(model)
    broken["flow_edges"][0]["trigger"] = None
    lowered = _matrix(broken)
    assert float(lowered.coverage_pct) <= float(matrix.coverage_pct)


# ---------------------------------------------------------------------------
# AC-4
# ---------------------------------------------------------------------------
def test_missing_rows_are_listable_and_json_serialisable():
    coverage = _module("app.generator.coverage")
    model = _site_model(flows=10)
    matrix = _matrix(model, cases=[])

    missing = list(matrix.missing())
    assert missing, "the fixture with no cases must report missing rows"
    for row in missing:
        assert _status_name(row) == "MISSING"
        assert str(getattr(row, "reason")) in {
            "element_missing",
            "dangling_scenario_ref",
            "no_case",
            "unbound_only",
        }
        assert getattr(row, "kind") and getattr(row, "item_id") and getattr(row, "requirement_ref")

    rendered = _attr(coverage, "render_coverage_json")(matrix)
    payload = json.loads(rendered)
    assert payload["schema"] == "coverage_matrix/1"
    assert [m["item_id"] for m in payload["missing"]] == [str(r.item_id) for r in missing]
    for entry in payload["missing"]:
        assert set(entry) >= {"kind", "item_id", "requirement_ref", "reason"}
    assert len(payload["rows"]) == len(list(matrix.rows))
    assert float(payload["coverage_pct"]) == float(matrix.coverage_pct)
    assert payload["duplicate_targets_dropped"] == matrix.duplicate_targets_dropped

    reparsed = _attr(coverage, "parse_coverage_json")(rendered)
    assert [str(r.item_id) for r in reparsed.missing()] == [str(r.item_id) for r in missing]
    assert float(reparsed.coverage_pct) == float(matrix.coverage_pct)


# ---------------------------------------------------------------------------
# AC-5 — negative control
# ---------------------------------------------------------------------------
def test_dangling_scenario_ref_demotes_a_row_to_missing():
    scenario = _module("app.generator.scenario")
    schema = _module("app.schemas.test_artifact")
    sop = _module("app.schemas.sop_models")

    model = _site_model(flows=10)
    flow = model["flows"][0]
    doc = _attr(scenario, "generate_scenarios")(flow, model)
    scenarios = list(_field(doc, "scenarios"))
    assert scenarios, "generate_scenarios must emit at least one scenario"
    first = scenarios[0]
    trace = next(
        (
            str(tag).split(":", 1)[1]
            for tag in _field(first, "tags")
            if str(tag).startswith("trace:")
        ),
        None,
    )
    assert trace, (
        f"scenario {_field(first, 'scenario_id')} carries no @trace tag: "
        f"{_field(first, 'tags')!r}"
    )
    scenario_id = str(_field(first, "scenario_id"))

    def _case():
        return _attr(schema, "TestCaseArtifact")(
            case_id="case_dangling",
            title="dangling control",
            objective="prove a dangling scenario ref demotes the row",
            test_type="functional",
            priority="High",
            binding_status="BOUND",
            steps=[sop.TestStep(step_no=1, action="open", input_data="", expected_result="ok")],
            requirement_ref=trace,
            assertions=[
                _attr(schema, "Assertion")(kind="url", target=trace, expected="https://x.test/")
            ],
            case_key="k" * 64,
            test_data={"scenario_id": scenario_id},
        )

    covered = _matrix(model, scenarios=[doc], cases=[_case()])
    covered_row = next(r for r in covered.rows if str(r.requirement_ref) == trace)
    assert _status_name(covered_row) == "COVERED", "a linked, BOUND case covers its row"

    dangling = _matrix(model, scenarios=[], cases=[_case()])
    wanted = (str(covered_row.kind), str(covered_row.item_id))
    dangling_row = next(
        r for r in dangling.rows if (str(r.kind), str(r.item_id)) == wanted
    )
    assert _status_name(dangling_row) == "MISSING"
    assert str(getattr(dangling_row, "reason")) == "dangling_scenario_ref"
    assert float(dangling.coverage_pct) <= float(covered.coverage_pct)


# ---------------------------------------------------------------------------
# AC-6
# ---------------------------------------------------------------------------
def test_two_runs_are_byte_identical_and_duplicate_edges_collapse():
    coverage = _module("app.generator.coverage")
    model = _site_model(flows=10)
    render = _attr(coverage, "render_coverage_json")

    first = _matrix(model)
    second = _matrix(model)
    assert render(first) == render(second)
    assert [str(r.row_key) for r in first.rows] == [str(r.row_key) for r in second.rows]
    assert [(str(r.kind), str(r.item_id)) for r in first.rows] == sorted(
        (str(r.kind), str(r.item_id)) for r in first.rows
    ), "rows must be sorted by (kind, item_id)"

    duplicated = _deep_copy(model)
    duplicate = duplicated["flow_edges"][0]
    duplicated["flow_edges"].append(dict(duplicate))
    deduped = _matrix(duplicated)
    assert deduped.duplicate_targets_dropped == first.duplicate_targets_dropped + 1
    assert len(list(deduped.rows)) == len(list(first.rows))
    assert render(deduped) == render(first)

    # a differently ordered input yields the same bytes
    shuffled = _deep_copy(model)
    shuffled["elements"] = list(reversed(shuffled["elements"]))
    shuffled["flow_edges"] = list(reversed(shuffled["flow_edges"]))
    assert render(_matrix(shuffled)) == render(first)
