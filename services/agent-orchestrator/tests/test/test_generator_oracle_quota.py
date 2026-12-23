"""M-011 / F-107 acceptance oracle (QA wave 1): coverage oracle constrained generation.

One node per acceptance criterion AC-31..AC-37 against the landed design seams
(``design/00-design-plan.md`` D1-D5):

* ``app.generator.coverage`` - ``GROUPS``, ``QUOTA_RULES``, ``evaluate_quota``,
  ``export_gaps``, ``render_gaps_json``, ``write_gaps_json``, evidence probes;
* ``app.generator.oracle_gen`` - ``generate_constrained``, ``generate_api_cases``;
* ``app.generator.scenario`` - the additive ``group:<g>`` scenario tag;
* ``app.generator`` - ``generate_all`` writes ``coverage_gaps.json`` beside ``coverage.json``.

Every seam is reached through ``_module`` / ``_attr`` so a missing implementation is a failing
node with a readable reason (expected red before development), never a collection error or a
skip. The target set is re-derived independently from the SiteModel mapping (never trusted
from the generator's own bookkeeping), matching ``test_generator_coverage.py``.
"""
from __future__ import annotations

import importlib
import inspect
import json
import pkgutil

GROUPS = ("happy", "negative", "boundary", "exception")
STATUSES = ("SATISFIED", "SHORTFALL", "MISSING")
GAP_REASONS = (
    "no_case",
    "dangling_scenario_ref",
    "element_missing",
    "no_boundary_evidence",
    "no_negative_evidence",
    "no_error_evidence",
    "no_pattern_sample",
    "no_input_type_sample",
    "no_success_status",
    "missing_group",
)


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


def _field(obj, name: str):
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


def _opt(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


def _coverage():
    return _module("app.generator.coverage")


def _oracle_gen():
    return _module("app.generator.oracle_gen")


def _scenario():
    return _module("app.generator.scenario")


def _entry(report, item_id: str):
    matches = [
        entry for entry in _field(report, "entries") if str(_field(entry, "item_id")) == item_id
    ]
    assert len(matches) == 1, f"expected exactly one quota entry for {item_id}, got {len(matches)}"
    return matches[0]


def _empty_model() -> dict:
    return {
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


# ---------------------------------------------------------------------------
# reference resolver - independent re-derivation of the target ids from the model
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


def _targets(model: dict) -> dict[str, set[str]]:
    ids: dict[str, set[str]] = {"edge": set(), "field_rule": set(), "flow_rule": set(), "api_op": set()}
    for element in model.get("elements") or []:
        key = _element_key(element)
        constraints = (
            ("required", bool(element.get("required"))),
            ("pattern", bool(str(element.get("pattern") or "").strip())),
            (
                "maxlength",
                isinstance(element.get("maxlength"), int)
                and not isinstance(element.get("maxlength"), bool),
            ),
            ("input_type", bool(str(element.get("input_type") or "").strip())),
            ("options", bool(element.get("options"))),
        )
        for name, present in constraints:
            if present:
                ids["field_rule"].add(f"{key}#{name}")
    for flow in model.get("flows") or []:
        name = str(flow.get("name") or "").strip()
        if name:
            ids["flow_rule"].add(name)
    for edge in model.get("flow_edges") or []:
        item_id = _edge_item_id(edge)
        if item_id:
            ids["edge"].add(item_id)
    for op in model.get("api_ops") or []:
        item_id = _api_item_id(op)
        if item_id.strip():
            ids["api_op"].add(item_id)
    return ids


# ---------------------------------------------------------------------------
# custom SiteModel builders (minimal, evidence-controlled)
# ---------------------------------------------------------------------------
def _custom_model(*, flows, elements, edges, api_ops) -> dict:
    start = "https://example.test/start"
    next_url = "https://example.test/done"
    return {
        "id": "sm-f107",
        "project_id": "project-1",
        "entry_url": start,
        "schema_version": 2,
        "site_hash": "hash-f107",
        "created_at": "2026-12-23T00:00:00Z",
        "pages": [{"url": start}, {"url": next_url}],
        "elements": list(elements),
        "flows": list(flows),
        "flow_edges": list(edges),
        "api_ops": list(api_ops),
    }


def _element(page_url: str, name: str, **constraints) -> dict:
    element = {
        "page_url": page_url,
        "ref": "e0",
        "ordinal": 0,
        "role": "textbox",
        "name": name,
        "name_source": "aria",
        "locators": [],
        "stable": True,
        "ambiguous": False,
        "review_flag": False,
        "required": False,
        "pattern": None,
        "maxlength": None,
        "input_type": None,
        "options": None,
    }
    element.update(constraints)
    return element


def _single_flow_model(constraints: dict, *, api_ops=()) -> dict:
    start = "https://example.test/start"
    next_url = "https://example.test/done"
    element = _element(start, "Email", **constraints)
    edge = {
        "flow_name": "checkout",
        "from_url": start,
        "to_url": next_url,
        "trigger_element_id": None,
        "trigger": {"page_url": start, "role": "textbox", "name": "Email"},
        "external": False,
    }
    return _custom_model(
        flows=[{"name": "checkout", "entry_url": start}],
        elements=[element],
        edges=[edge],
        api_ops=list(api_ops),
    )


def _api_op(path: str = "/api/checkout", *, statuses=(200, 400), request_schema=None) -> dict:
    return {
        "method": "POST",
        "path_template": path,
        "path": path,
        "statuses": list(statuses),
        "call_count": 1,
        "request_schema": request_schema,
        "response_schema": {
            "type": "object",
            "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"],
        },
        "source": "har",
        "truncated": False,
    }


# ---------------------------------------------------------------------------
# case/scenario inspection helpers
# ---------------------------------------------------------------------------
def _case_group(case) -> str:
    test_data = _field(case, "test_data") or {}
    return str(dict(test_data).get("group") or "")


def _case_dump(case) -> str:
    dump = getattr(case, "model_dump", None)
    data = dump(mode="json") if callable(dump) else case
    return json.dumps(data, ensure_ascii=False, sort_keys=True, default=str)


def _case_payload(case) -> str:
    dump = getattr(case, "model_dump", None)
    data = dump(mode="json") if callable(dump) else case
    if isinstance(data, dict):
        data = dict(data)
        data.pop("case_id", None)
        data.pop("case_key", None)
        test_data = dict(data.get("test_data") or {})
        test_data.pop("group", None)
        data["test_data"] = test_data
    return json.dumps(data, ensure_ascii=False, sort_keys=True, default=str)


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _walk_strings(item)


def _case_strings(cases) -> list[str]:
    out: list[str] = []
    for case in cases:
        dump = getattr(case, "model_dump", None)
        data = dump(mode="json") if callable(dump) else case
        out.extend(_walk_strings(data))
    return out


def _scenario_trace(scenario) -> str:
    for tag in _field(scenario, "tags") or ():
        text = str(tag)
        if text.startswith("trace:"):
            return text[len("trace:") :]
    return ""


def _scenario_group(scenario) -> str:
    for tag in _field(scenario, "tags") or ():
        text = str(tag)
        if text.startswith("group:"):
            return text[len("group:") :]
    return ""


def _report_fingerprint(report) -> list[tuple]:
    out = []
    for entry in _field(report, "entries"):
        out.append(
            (
                str(_field(entry, "kind")),
                str(_field(entry, "item_id")),
                str(_field(entry, "status")),
                tuple(str(group) for group in _field(entry, "missing_groups")),
                tuple(
                    sorted((str(k), int(v)) for k, v in dict(_field(entry, "observed")).items())
                ),
                str(_field(entry, "reason")),
            )
        )
    return out


# ---------------------------------------------------------------------------
# AC-31 — QuotaReport shape, one entry per target, status decision table
# ---------------------------------------------------------------------------
def test_ac31_quota_report_has_one_entry_per_target_with_thresholds_and_statuses():
    coverage = _coverage()
    model = _site_model(flows=10)
    evaluate = _attr(coverage, "evaluate_quota")

    assert tuple(str(group) for group in _attr(coverage, "GROUPS")) == GROUPS
    assert int(_attr(coverage, "NEGATIVE_QUOTA")) == 1

    expected_required = {
        "edge": {"happy": 1},
        "flow_rule": {"happy": 1, "negative": 1, "boundary": 1, "exception": 1},
        "field_rule": {"happy": 1, "negative": 1},
        "api_op": {"happy": 1, "negative": 1},
    }
    rules = _attr(coverage, "QUOTA_RULES")
    for kind, required in expected_required.items():
        declared = dict(_field(rules[kind], "required"))
        assert declared == required, (kind, declared)

    report = evaluate(model)
    entries = list(_field(report, "entries"))
    expected = _targets(model)
    target_ids = set(_attr(coverage, "target_ids")(model))
    independent_ids = set().union(*expected.values())
    assert target_ids == independent_ids, "independent resolver must agree with target_ids"

    actual_keys = [(str(_field(entry, "kind")), str(_field(entry, "item_id"))) for entry in entries]
    assert len(actual_keys) == len(set(actual_keys)), "exactly one entry per target, no duplicates"
    assert actual_keys == sorted(actual_keys), "entries must be sorted by (kind, item_id)"
    assert {item_id for _kind, item_id in actual_keys} == target_ids
    for kind, ids in expected.items():
        assert {item for k, item in actual_keys if k == kind} == ids, f"kind {kind} set mismatch"

    for entry in entries:
        kind = str(_field(entry, "kind"))
        item_id = str(_field(entry, "item_id"))
        assert item_id in target_ids
        assert str(_field(entry, "requirement_ref")) == item_id
        assert dict(_field(entry, "required")) == expected_required[kind]
        observed = dict(_field(entry, "observed"))
        assert set(observed) == set(GROUPS), observed
        assert all(int(value) == 0 for value in observed.values())
        assert str(_field(entry, "status")) == "MISSING"
        missing_groups = {str(group) for group in _field(entry, "missing_groups")}
        assert missing_groups == set(expected_required[kind]), (kind, missing_groups)
        assert str(_field(entry, "reason")).strip()
    assert str(_field(report, "satisfied_pct")) == "0.0000"
    assert tuple(_field(report, "shortfalls")) == ()
    assert "flow_00_checkout" in tuple(str(item) for item in _field(report, "missing"))

    schema_mod = _module("app.schemas.test_artifact")
    sop = _module("app.schemas.sop_models")
    TestCaseArtifact = _attr(schema_mod, "TestCaseArtifact")
    Assertion = _attr(schema_mod, "Assertion")
    TestStep = _attr(sop, "TestStep")
    flow_name = str(model["flows"][0]["name"])

    def _case(group, suffix, *, scenario_id="scn_case", ref=flow_name):
        test_data = {"scenario_id": scenario_id, "flow_id": flow_name, "step_no": 1}
        if group is not None:
            test_data["group"] = group
        return TestCaseArtifact(
            case_id=f"case_{suffix}",
            title=f"flow case {suffix}",
            objective="prove the quota status decision table",
            test_type="functional",
            priority="High",
            binding_status="BOUND",
            steps=[TestStep(step_no=1, action="open", input_data="", expected_result="ok")],
            requirement_ref=ref,
            assertions=[Assertion(kind="text", target=ref, expected="ok")],
            case_key=f"f107-key-{suffix}",
            test_data=test_data,
        )

    four = [_case(group, group) for group in GROUPS]
    report_ok = evaluate(model, cases=four, scenarios=[])
    ok_entry = _entry(report_ok, flow_name)
    assert str(_field(ok_entry, "status")) == "SATISFIED"
    assert tuple(str(group) for group in _field(ok_entry, "missing_groups")) == ()
    assert dict(_field(ok_entry, "observed")) == {group: 1 for group in GROUPS}
    assert str(_field(report_ok, "satisfied_pct")) == f"{100.0 / len(entries):.4f}"
    matrix = _attr(coverage, "build_coverage_matrix")(model, scenarios=[], cases=four)
    assert str(_field(report_ok, "coverage_pct")) == str(_field(matrix, "coverage_pct"))

    without_boundary = [case for case in four if case.test_data["group"] != "boundary"]
    report_short = evaluate(model, cases=without_boundary, scenarios=[])
    short_entry = _entry(report_short, flow_name)
    assert str(_field(short_entry, "status")) == "SHORTFALL"
    assert tuple(str(group) for group in _field(short_entry, "missing_groups")) == ("boundary",)
    observed_short = dict(_field(short_entry, "observed"))
    assert observed_short["boundary"] == 0
    assert observed_short["happy"] == 1
    assert str(_field(short_entry, "reason")).strip()
    assert flow_name in tuple(str(item) for item in _field(report_short, "shortfalls"))
    assert flow_name not in tuple(str(item) for item in _field(report_short, "missing"))

    report_one = evaluate(model, cases=[_case("happy", "only-happy")], scenarios=[])
    one_entry = _entry(report_one, flow_name)
    assert str(_field(one_entry, "status")) == "SHORTFALL"
    assert {str(group) for group in _field(one_entry, "missing_groups")} == {
        "negative",
        "boundary",
        "exception",
    }

    edge_id = sorted(expected["edge"])[0]
    report_edge = evaluate(model, cases=[_case("happy", "edge", ref=edge_id)], scenarios=[])
    edge_entry = _entry(report_edge, edge_id)
    assert str(_field(edge_entry, "status")) == "SATISFIED"
    assert tuple(_field(edge_entry, "missing_groups")) == ()
    assert str(_field(_entry(report_edge, flow_name), "status")) == "MISSING"

    # D1 classification fallback: test_data has no group, the tagged scenario supplies it
    scenario_mod = _scenario()
    FeatureDoc = _attr(scenario_mod, "FeatureDoc")
    Scenario = _attr(scenario_mod, "Scenario")
    Step = _attr(scenario_mod, "Step")
    tagged = Scenario(
        scenario_id="scn_tagged_boundary",
        title="boundary carried by the scenario tag",
        tags=(f"trace:{flow_name}", "data:site_model", "group:boundary"),
        steps=(
            Step("Given", "mở trang", None, None),
            Step("Then", "kiểm tra biên", flow_name, "https://example.test/done"),
        ),
    )
    doc = FeatureDoc(
        flow_id=flow_name,
        title=flow_name,
        tags=(),
        background=(),
        scenarios=(tagged,),
    )
    tagged_case = _case(None, "tagged-boundary", scenario_id="scn_tagged_boundary")
    report_tagged = evaluate(model, scenarios=[doc], cases=without_boundary + [tagged_case])
    assert str(_field(_entry(report_tagged, flow_name), "status")) == "SATISFIED", (
        "a case referencing a scenario tagged group:boundary must count for boundary"
    )

    # BR-3: an unlabeled case is counted for no group (never guessed)
    unlabeled_case = _case(None, "unlabeled", scenario_id="scn-unknown")
    report_unlabeled = evaluate(model, scenarios=[], cases=[unlabeled_case])
    unlabeled_entry = _entry(report_unlabeled, flow_name)
    assert str(_field(unlabeled_entry, "status")) == "MISSING"
    assert all(int(value) == 0 for value in dict(_field(unlabeled_entry, "observed")).values())


# ---------------------------------------------------------------------------
# AC-32 — flow_rule four groups, lint-clean, requirement_ref == flow name, 0-byte rerun
# ---------------------------------------------------------------------------
def test_ac32_flow_rule_generates_all_groups_lint_clean_and_deterministic():
    scenario_mod = _scenario()
    oracle_gen = _oracle_gen()
    model = _site_model(flows=10)
    generate_constrained = _attr(oracle_gen, "generate_constrained")

    first = generate_constrained(model, project_id="project-1", site_hash=str(model["site_hash"]))
    docs = list(_field(first, "scenarios"))
    assert docs, "constrained generation must emit scenario documents"

    lint_issues = []
    for doc in docs:
        lint_issues.extend(_attr(scenario_mod, "lint")(doc))
    assert lint_issues == [], f"generated scenarios must lint clean: {lint_issues[:3]}"

    cases = list(_field(_field(first, "case_set"), "cases"))
    edges_by_flow: dict[str, list[dict]] = {}
    for edge in model["flow_edges"]:
        edges_by_flow.setdefault(str(edge.get("flow_name")), []).append(edge)

    for flow in model["flows"]:
        flow_name = str(flow["name"])
        flow_scenarios = [
            scenario
            for doc in docs
            for scenario in _field(doc, "scenarios")
            if _scenario_trace(scenario) == flow_name
        ]
        scenario_groups = {_scenario_group(scenario) for scenario in flow_scenarios}
        assert set(GROUPS) <= scenario_groups, (
            f"flow_rule {flow_name} must have scenarios in all four groups, got {sorted(scenario_groups)}"
        )
        edge_count = len(edges_by_flow[flow_name])
        happy_thens = [
            len([step for step in _field(sc, "steps") if str(_field(step, "keyword")) == "Then"])
            for sc in flow_scenarios
            if _scenario_group(sc) == "happy"
        ]
        assert edge_count in happy_thens, (
            f"happy scenario for {flow_name} must walk all {edge_count} edges, got {happy_thens}"
        )

        flow_cases = [case for case in cases if str(_field(case, "requirement_ref")) == flow_name]
        case_groups: dict[str, list] = {}
        for case in flow_cases:
            group = _case_group(case)
            assert group in GROUPS, f"case {_field(case, 'case_id')} carries group {group!r}"
            assert list(_field(case, "assertions")), f"case {_field(case, 'case_id')} has no assertion"
            assert "pytest.skip" not in _case_dump(case)
            case_groups.setdefault(group, []).append(case)
        assert set(case_groups) == set(GROUPS), (
            f"flow_rule {flow_name} must have cases in all four groups, got {sorted(case_groups)}"
        )
        for group, group_cases in case_groups.items():
            assert group_cases, (flow_name, group)

    second = generate_constrained(model, project_id="project-1", site_hash=str(model["site_hash"]))
    render = _attr(scenario_mod, "render")
    assert [render(doc) for doc in docs] == [render(doc) for doc in _field(second, "scenarios")]
    case_mod = _module("app.generator.case")
    render_case_json = _attr(case_mod, "render_case_json")
    assert render_case_json(_field(first, "case_set")) == render_case_json(
        _field(second, "case_set")
    )
    coverage = _coverage()
    render_gaps_json = _attr(coverage, "render_gaps_json")
    assert render_gaps_json(_field(first, "gaps")) == render_gaps_json(_field(second, "gaps"))
    assert _report_fingerprint(_field(first, "report")) == _report_fingerprint(
        _field(second, "report")
    )


# ---------------------------------------------------------------------------
# AC-33 — field_rule >= 2 cases (valid + invalid/boundary), assertion, no skip
# ---------------------------------------------------------------------------
def test_ac33_field_rule_gets_valid_and_invalid_or_boundary_cases():
    oracle_gen = _oracle_gen()
    generate_constrained = _attr(oracle_gen, "generate_constrained")

    spec = {
        "required": True,
        "pattern": r"^\d{3}$",
        "maxlength": 13,
        "options": ["beta", "alpha"],
    }
    for constraint, value in spec.items():
        model = _single_flow_model({constraint: value})
        element = model["elements"][0]
        field_rule_id = f"{_element_key(element)}#{constraint}"
        result = generate_constrained(
            model, project_id="project-1", site_hash=str(model["site_hash"])
        )
        cases = [
            case
            for case in _field(_field(result, "case_set"), "cases")
            if str(_field(case, "requirement_ref")) == field_rule_id
        ]
        assert len(cases) >= 2, (
            f"{constraint}: expected >=2 cases for {field_rule_id}, got {len(cases)}"
        )
        groups: dict[str, list] = {}
        for case in cases:
            group = _case_group(case)
            assert group in GROUPS, f"{constraint}: case {_field(case, 'case_id')} group {group!r}"
            assert list(_field(case, "assertions")), f"{constraint}: case without assertion"
            assert "pytest.skip" not in _case_dump(case), f"{constraint}: case carries pytest.skip"
            groups.setdefault(group, []).append(case)
        assert "happy" in groups, f"{constraint}: no valid (happy) case"
        non_happy = [case for group in ("negative", "boundary") for case in groups.get(group, [])]
        assert non_happy, f"{constraint}: no invalid or boundary (negative|boundary) case"
        happy_payloads = {_case_payload(case) for case in groups["happy"]}
        for case in non_happy:
            assert _case_payload(case) not in happy_payloads, (
                f"{constraint}: non-happy case {_field(case, 'case_id')} repeats the valid payload"
            )
        if constraint == "maxlength":
            happy_strings = _case_strings(groups["happy"])
            invalid_strings = _case_strings(non_happy)
            assert any(len(s) == 13 and " " not in s for s in happy_strings), (
                "maxlength: valid value of length 13 (maxlength) not found in happy case: "
                f"{sorted({len(s) for s in happy_strings})}"
            )
            assert any(len(s) in (13, 14) and " " not in s for s in invalid_strings), (
                "maxlength: boundary value of length maxlength/maxlength+1 not found: "
                f"{sorted({len(s) for s in invalid_strings})}"
            )
        if constraint == "options":
            happy_blob = " ".join(_case_strings(groups["happy"]))
            assert "alpha" in happy_blob or "beta" in happy_blob, (
                "options: the valid case must carry one of the declared options"
            )


# ---------------------------------------------------------------------------
# AC-34 — api_op happy (2xx) + error (4xx/5xx/validation); F-040 default unchanged
# ---------------------------------------------------------------------------
def test_ac34_api_op_gets_happy_and_error_cases_and_default_api_test_stays_one_per_op():
    api = _module("app.generator.api_test")
    oracle_gen = _oracle_gen()
    generate_api_cases = _attr(oracle_gen, "generate_api_cases")
    coverage = _coverage()

    schema = {"type": "object", "properties": {"email": {"type": "string"}}}
    op = _api_op("/api/checkout", statuses=(200, 400), request_schema=schema)
    model = _custom_model(flows=[], elements=[], edges=[], api_ops=[op])
    target = _api_item_id(op)

    cases = list(generate_api_cases(model))
    assert cases, "an api_op with 2xx and 4xx evidence must yield api cases"
    for case in cases:
        assert str(_opt(case, "requirement_ref")) == target
        assert str(_opt(case, "op_key")) == target
        source = str(_opt(case, "source"))
        assert "assert " in source, f"api case for {target} carries no assertion"
        assert "pytest.skip" not in source, f"api case for {target} carries pytest.skip"
        assert str(_opt(case, "group")) in GROUPS

    happy = [case for case in cases if str(_opt(case, "group")) == "happy"]
    errors = [case for case in cases if str(_opt(case, "group")) in ("negative", "exception")]
    assert happy, "api_op with a 2xx status needs a happy case"
    assert errors, "api_op with a 4xx status needs an error case"
    assert any(200 <= int(_opt(case, "expected_status")) < 300 for case in happy)
    assert any(400 <= int(_opt(case, "expected_status")) < 600 for case in errors), [
        _opt(case, "expected_status") for case in errors
    ]

    report = _attr(coverage, "evaluate_quota")(model, api_cases=cases)
    entry = _entry(report, target)
    assert str(_field(entry, "status")) == "SATISFIED", (
        f"api_op with happy + error cases must be SATISFIED, got "
        f"{_field(entry, 'status')} {tuple(_field(entry, 'missing_groups'))}"
    )

    validation_op = _api_op("/api/validate", statuses=(201,), request_schema=schema)
    validation_model = _custom_model(
        flows=[], elements=[], edges=[], api_ops=[validation_op]
    )
    validation_cases = list(generate_api_cases(validation_model))
    validation_errors = [
        case
        for case in validation_cases
        if str(_opt(case, "group")) in ("negative", "exception")
    ]
    assert validation_errors, "a non-null request_schema must yield a validation-error case"
    assert any(
        not (200 <= int(_opt(case, "expected_status")) < 300) for case in validation_errors
    ), [_opt(case, "expected_status") for case in validation_errors]

    model10 = _site_model(flows=10)
    api_set = _attr(api, "generate_api_tests")(model10)
    api_cases = list(_field(api_set, "cases"))
    assert len(api_cases) == len(model10["api_ops"]) == 10
    assert [str(_field(case, "op_key")) for case in api_cases] == sorted(
        _api_item_id(item) for item in model10["api_ops"]
    )
    for case in api_cases:
        functions = [
            line
            for line in str(_field(case, "source")).splitlines()
            if line.startswith("def test_")
        ]
        assert len(functions) == 1, f"{_field(case, 'op_key')} rendered {len(functions)} tests"

    raw_report = _attr(coverage, "evaluate_quota")(model10, api_cases=api_cases)
    for item in model10["api_ops"]:
        raw_entry = _entry(raw_report, _api_item_id(item))
        assert int(dict(_field(raw_entry, "observed"))["happy"]) >= 1
        assert str(_field(raw_entry, "status")) in ("SHORTFALL", "SATISFIED")


# ---------------------------------------------------------------------------
# AC-35 — after-batch gap export, negative control, deterministic JSON, matrix intact
# ---------------------------------------------------------------------------
def test_ac35_gap_export_is_deterministic_negative_control_and_matrix_intact(tmp_path):
    coverage = _coverage()
    oracle_gen = _oracle_gen()
    scenario_mod = _scenario()
    evaluate = _attr(coverage, "evaluate_quota")
    export_gaps = _attr(coverage, "export_gaps")
    render_gaps_json = _attr(coverage, "render_gaps_json")
    write_gaps_json = _attr(coverage, "write_gaps_json")
    generate_constrained = _attr(oracle_gen, "generate_constrained")

    assert str(_attr(coverage, "GAP_FILE")) == "coverage_gaps.json"
    assert str(_attr(coverage, "GAP_SCHEMA")) == "coverage_gaps/1"

    schema = {"type": "object", "properties": {"email": {"type": "string"}}}
    model = _single_flow_model(
        {"required": True, "maxlength": 8},
        api_ops=[_api_op("/api/checkout", statuses=(200, 400), request_schema=schema)],
    )
    result = generate_constrained(
        model,
        project_id="project-1",
        site_hash=str(model["site_hash"]),
        artifact_root=tmp_path,
    )
    entries = list(_field(_field(result, "report"), "entries"))
    expected_ids = set().union(*_targets(model).values())
    assert {str(_field(entry, "item_id")) for entry in entries} == expected_ids
    assert all(str(_field(entry, "status")) == "SATISFIED" for entry in entries), [
        (
            str(_field(entry, "item_id")),
            str(_field(entry, "status")),
            tuple(_field(entry, "missing_groups")),
            str(_field(entry, "reason")),
        )
        for entry in entries
        if str(_field(entry, "status")) != "SATISFIED"
    ]
    gaps = tuple(_field(result, "gaps"))
    assert gaps == (), f"a satisfied run must export no gap, got {gaps}"
    scenarios = list(_field(result, "scenarios"))
    all_cases = list(_field(_field(result, "case_set"), "cases"))
    api_cases = list(_field(result, "api_cases"))
    assert tuple(export_gaps(model, scenarios=scenarios, cases=all_cases, api_cases=api_cases)) == ()

    assert (tmp_path / "coverage_gaps.json").is_file(), (
        "generate_constrained(..., artifact_root=...) must write coverage_gaps.json"
    )
    assert (tmp_path / "coverage_gaps.json").read_text(encoding="utf-8") == render_gaps_json(())
    empty_payload = json.loads(render_gaps_json(gaps))
    assert sorted(empty_payload) == ["entries", "schema", "schema_version"]
    assert empty_payload["schema"] == "coverage_gaps/1"
    assert empty_payload["schema_version"] == 1
    assert empty_payload["entries"] == []

    root = tmp_path / "gaps_root"
    root.mkdir()
    assert write_gaps_json(root, gaps) is True
    gap_path = root / "coverage_gaps.json"
    assert gap_path.is_file(), "write_gaps_json must write coverage_gaps.json"
    assert gap_path.read_text(encoding="utf-8") == render_gaps_json(gaps)
    assert write_gaps_json(root, gaps) is False, "a second identical write must be a no-op"

    # negative control: drop every boundary case of the flow requirement
    kept = [
        case
        for case in all_cases
        if not (str(_field(case, "requirement_ref")) == "checkout" and _case_group(case) == "boundary")
    ]
    assert len(kept) < len(all_cases), "negative control needs a boundary case on the flow"
    short_report = evaluate(model, scenarios=scenarios, cases=kept, api_cases=api_cases)
    short_entry = _entry(short_report, "checkout")
    assert str(_field(short_entry, "status")) == "SHORTFALL"
    assert tuple(str(group) for group in _field(short_entry, "missing_groups")) == ("boundary",)

    dropped_gaps = tuple(
        export_gaps(model, scenarios=scenarios, cases=kept, api_cases=api_cases)
    )
    assert len(dropped_gaps) == 1, (
        f"negative control must list exactly the dropped requirement, got {dropped_gaps}"
    )
    gap = dropped_gaps[0]
    assert str(_field(gap, "kind")) == "flow_rule"
    assert str(_field(gap, "item_id")) == "checkout"
    assert str(_field(gap, "requirement_ref")) == "checkout"
    assert tuple(str(group) for group in _field(gap, "missing_groups")) == ("boundary",)
    reason = str(_field(gap, "reason"))
    assert reason.strip() and reason in set(str(x) for x in _attr(coverage, "GAP_REASONS"))

    text_one = render_gaps_json(dropped_gaps)
    text_two = render_gaps_json(
        tuple(export_gaps(model, scenarios=scenarios, cases=kept, api_cases=api_cases))
    )
    assert text_one == text_two, "gap list must be deterministic"
    assert text_one.endswith("\n")
    assert '\n  "entries": [' in text_one, "gap JSON must be indent=2, sort_keys=True"
    lowered = text_one.lower()
    for token in ("timestamp", "created_at", "generated_at", "updated_at"):
        assert token not in lowered, f"gap list must be timestamp-free, found {token!r}"
    payload = json.loads(text_one)
    assert payload["schema"] == "coverage_gaps/1"
    assert len(payload["entries"]) == 1
    entry_json = payload["entries"][0]
    assert {"kind", "item_id", "requirement_ref", "missing_groups", "reason"} <= set(entry_json)

    # coverage.json keeps coverage_matrix/1 and the F-036 round-trip; gap file sits beside it
    generator = _module("app.generator")
    out = tmp_path / "batch"
    out.mkdir()
    generated = _attr(generator, "generate_all")(
        model, project_id="project-1", artifact_root=out
    )
    coverage_path = out / "coverage.json"
    batch_gap_path = out / "coverage_gaps.json"
    assert coverage_path.is_file() and batch_gap_path.is_file(), (
        "coverage_gaps.json must sit beside coverage.json"
    )
    coverage_text = coverage_path.read_text(encoding="utf-8")
    assert json.loads(coverage_text)["schema"] == "coverage_matrix/1"
    parse_coverage_json = _attr(coverage, "parse_coverage_json")
    render_coverage_json = _attr(coverage, "render_coverage_json")
    matrix = _field(generated, "coverage")
    assert parse_coverage_json(coverage_text) == matrix
    assert render_coverage_json(parse_coverage_json(coverage_text)) == coverage_text
    assert json.loads(batch_gap_path.read_text(encoding="utf-8"))["schema"] == "coverage_gaps/1"
    docs = [
        _attr(scenario_mod, "generate_scenarios")(flow, model)
        for flow in sorted(model["flows"], key=lambda item: str(item.get("name") or ""))
    ]
    expected_gaps = export_gaps(
        model,
        scenarios=docs,
        cases=_field(generated, "case_set").cases,
        api_cases=_field(generated, "api_set").cases,
    )
    assert batch_gap_path.read_text(encoding="utf-8") == render_gaps_json(expected_gaps)


# ---------------------------------------------------------------------------
# AC-36 — released invariants hold with F-107 wired in (AC-7/12/13/16/17/18/26/29, S4)
# ---------------------------------------------------------------------------
def test_ac36_released_invariants_hold_with_f107_wired_in(tmp_path):
    generator = _module("app.generator")
    scenario_mod = _scenario()
    api = _module("app.generator.api_test")
    coverage = _coverage()
    model = _site_model(flows=10)

    edges_by_flow: dict[str, list[dict]] = {}
    for edge in model["flow_edges"]:
        edges_by_flow.setdefault(str(edge.get("flow_name")), []).append(edge)
    for flow in model["flows"]:
        docs = _attr(scenario_mod, "generate_scenarios")(flow, model)
        scenarios = list(_field(docs, "scenarios"))
        assert len(scenarios) == 1, "default generate_scenarios stays one scenario per flow"
        scenario = scenarios[0]
        thens = [step for step in _field(scenario, "steps") if str(_field(step, "keyword")) == "Then"]
        assert len(thens) == len(edges_by_flow[str(flow["name"])]), (
            "AC-7: default generate_scenarios must keep one Then per edge"
        )
        tags = [str(tag) for tag in _field(scenario, "tags")]
        group_tags = [tag[len("group:") :] for tag in tags if tag.startswith("group:")]
        assert len(group_tags) == 1 and group_tags[0] in GROUPS, (
            f"D1: default scenario needs exactly one group tag, got {tags}"
        )
        assert _attr(scenario_mod, "lint")(docs) == []

    api_set = _attr(api, "generate_api_tests")(model)
    assert len(api_set.cases) == len(model["api_ops"]) == 10
    for case in api_set.cases:
        functions = [
            line
            for line in str(_field(case, "source")).splitlines()
            if line.startswith("def test_")
        ]
        assert len(functions) == 1, "AC-26: generate_api_tests stays one test per api_op"

    first_root = tmp_path / "a"
    second_root = tmp_path / "b"
    first_root.mkdir()
    second_root.mkdir()
    first = _attr(generator, "generate_all")(
        model, project_id="project-1", artifact_root=first_root
    )
    _attr(generator, "generate_all")(
        model, project_id="project-1", artifact_root=second_root
    )

    def tree(root):
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    one, two = tree(first_root), tree(second_root)
    assert one and set(one) == set(two)
    for relative in one:
        assert one[relative] == two[relative], f"{relative} drifted on regeneration"
    assert "coverage.json" in one and "coverage_gaps.json" in one

    case_set = _field(first, "case_set")
    cases = list(_field(case_set, "cases"))
    assert len(cases) >= 50, "AC-17: 10 flows must yield >= 50 cases"
    for flow in model["flows"]:
        assert int(dict(_field(case_set, "per_flow_counts")).get(str(flow["name"]), 0)) >= 5
    known = set(_attr(coverage, "target_ids")(model))
    assert all(list(_field(case, "assertions")) for case in cases), "0 assertion-less cases"
    refs = {str(_field(case, "requirement_ref")) for case in cases}
    assert refs <= known, f"dangling requirement refs: {sorted(refs - known)[:5]}"
    trace = _attr(api, "build_trace_index")(cases, model)
    assert list(_field(trace, "dangling")) == [], "100% requirement_ref resolves"

    bind_report = _field(first, "bind_report")
    assert float(_field(bind_report, "ratio")) >= 0.95
    assert bool(_field(bind_report, "passes")) is True
    for script in _field(first, "scripts"):
        assert int(_field(script, "skip_count")) == 0
        assert int(_field(script, "assert_count")) >= 1
        assert "pytest.skip" not in str(_field(script, "source"))

    coverage_text = one["coverage.json"].decode("utf-8")
    assert json.loads(coverage_text)["schema"] == "coverage_matrix/1"
    matrix = _field(first, "coverage")
    assert _attr(coverage, "parse_coverage_json")(coverage_text) == matrix
    assert _attr(coverage, "render_coverage_json")(matrix) == coverage_text
    gap_payload = json.loads(one["coverage_gaps.json"].decode("utf-8"))
    assert gap_payload["schema"] == "coverage_gaps/1"
    assert gap_payload["entries"], (
        "the bare 10-flow fixture has no api error evidence, so gaps must be listed"
    )

    forbidden = ("app.agents", "AgentRuntime", "exec(", "eval(", "subprocess")
    pkg = _module("app.generator")
    for info in pkgutil.iter_modules(list(pkg.__path__)):
        module = _module(f"app.generator.{info.name}")
        source = inspect.getsource(module)
        for needle in forbidden:
            assert needle not in source, f"app.generator.{info.name} references {needle!r}"


# ---------------------------------------------------------------------------
# AC-37 — missing evidence => SHORTFALL/MISSING with reason; empty model => 0/0
# ---------------------------------------------------------------------------
def test_ac37_missing_evidence_reports_shortfall_or_missing_and_empty_model_is_zero():
    coverage = _coverage()
    oracle_gen = _oracle_gen()
    evaluate = _attr(coverage, "evaluate_quota")
    export_gaps = _attr(coverage, "export_gaps")
    render_gaps_json = _attr(coverage, "render_gaps_json")
    generate_constrained = _attr(oracle_gen, "generate_constrained")

    declared_reasons = {str(item) for item in _attr(coverage, "GAP_REASONS")}
    assert {"no_case", "no_boundary_evidence", "no_error_evidence"} <= declared_reasons
    assert set(GAP_REASONS) <= declared_reasons

    empty = _empty_model()
    empty_report = evaluate(empty)
    assert list(_field(empty_report, "entries")) == []
    assert str(_field(empty_report, "satisfied_pct")) == "0.0000"
    assert str(_field(empty_report, "coverage_pct")) == "0.0000"
    assert tuple(_field(empty_report, "shortfalls")) == ()
    assert tuple(_field(empty_report, "missing")) == ()
    assert tuple(export_gaps(empty)) == ()
    assert json.loads(render_gaps_json(()))["entries"] == []
    empty_result = generate_constrained(
        empty, project_id="project-1", site_hash=str(empty["site_hash"])
    )
    empty_wired_report = _field(empty_result, "report")
    assert list(_field(empty_wired_report, "entries")) == []
    assert str(_field(empty_wired_report, "coverage_pct")) == "0.0000"
    assert tuple(_field(empty_result, "gaps")) == ()

    # required-only element: negative evidence exists, boundary evidence does not
    required_only = _single_flow_model({"required": True})
    result = generate_constrained(
        required_only, project_id="project-1", site_hash=str(required_only["site_hash"])
    )
    flow_entry = _entry(_field(result, "report"), "checkout")
    assert str(_field(flow_entry, "status")) == "SHORTFALL"
    assert tuple(str(group) for group in _field(flow_entry, "missing_groups")) == ("boundary",)
    assert str(_field(flow_entry, "reason")) == "no_boundary_evidence"
    flow_groups = {
        _case_group(case)
        for case in _field(_field(result, "case_set"), "cases")
        if str(_field(case, "requirement_ref")) == "checkout"
    }
    assert "boundary" not in flow_groups, "no boundary case may be fabricated without evidence"
    assert "happy" in flow_groups
    flow_gaps = [
        gap for gap in _field(result, "gaps") if str(_field(gap, "item_id")) == "checkout"
    ]
    assert len(flow_gaps) == 1
    assert tuple(str(group) for group in _field(flow_gaps[0], "missing_groups")) == ("boundary",)
    assert str(_field(flow_gaps[0], "reason")) == "no_boundary_evidence"

    # no constraints anywhere: negative and boundary both unprovable, still a typed report
    bare_model = _single_flow_model({})
    bare_result = generate_constrained(
        bare_model, project_id="project-1", site_hash=str(bare_model["site_hash"])
    )
    bare_entry = _entry(_field(bare_result, "report"), "checkout")
    assert str(_field(bare_entry, "status")) in ("SHORTFALL", "MISSING")
    assert {"negative", "boundary"} <= {
        str(group) for group in _field(bare_entry, "missing_groups")
    }
    assert str(_field(bare_entry, "reason")).strip()
    bare_groups = {
        _case_group(case)
        for case in _field(_field(bare_result, "case_set"), "cases")
        if str(_field(case, "requirement_ref")) == "checkout"
    }
    assert "negative" not in bare_groups and "boundary" not in bare_groups

    # api_op with statuses [200] and no request schema: error evidence absent
    fixture = _site_model(flows=3)
    fixture_result = generate_constrained(
        fixture, project_id="project-1", site_hash=str(fixture["site_hash"])
    )
    op_target = _api_item_id(fixture["api_ops"][0])
    op_entry = _entry(_field(fixture_result, "report"), op_target)
    assert str(_field(op_entry, "status")) == "SHORTFALL"
    assert tuple(str(group) for group in _field(op_entry, "missing_groups")) == ("negative",)
    assert str(_field(op_entry, "reason")) == "no_error_evidence"
    api_cases = list(_field(fixture_result, "api_cases"))
    assert not [
        case
        for case in api_cases
        if str(_opt(case, "requirement_ref") or _opt(case, "op_key")) == op_target
        and int(_opt(case, "expected_status") or 0) >= 400
    ], "no error case may be fabricated when the op has no error evidence"
    assert any(
        str(_opt(case, "requirement_ref") or _opt(case, "op_key")) == op_target
        and 200 <= int(_opt(case, "expected_status") or 0) < 300
        for case in api_cases
    ), "the 200-status op still gets its happy case"

    # probes stay pure over the SiteModel and never raise an untyped error
    probe_flow = _attr(coverage, "probe_flow")
    probe_field_rule = _attr(coverage, "probe_field_rule")
    probe_api_op = _attr(coverage, "probe_api_op")
    probe_flow(bare_model, "checkout")
    probe_flow(required_only, "checkout")
    probe_field_rule(required_only, sorted(_targets(required_only)["field_rule"])[0])
    probe_api_op(fixture["api_ops"][0])
