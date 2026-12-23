"""Constrained oracle generation (M-011 / F-107, design D3-D5).

Synthesizes happy/negative/boundary/exception scenario documents and API cases
only from evidence the SiteModel carries: a group with no evidence is left out
and reported as a gap instead of being fabricated.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.generator import api_test, coverage
from app.generator.canonical import sha256_hex
from app.generator.case import generate_cases
from app.generator.scenario import (
    DATA_PREFIX,
    GROUP_PREFIX,
    TRACE_PREFIX,
    FeatureDoc,
    OrphanStepError,
    Scenario,
    Step,
    generate_scenarios,
    scenario_group,
)

GROUPS = coverage.GROUPS
DATA_TAG = "site_model"
CONSTRAINTS = ("required", "pattern", "maxlength", "input_type", "options")
BOUNDARY_CONSTRAINTS = ("maxlength", "options", "pattern")


@dataclass(frozen=True)
class ApiGroupCase:
    op_key: str
    requirement_ref: str
    method: str
    path: str
    expected_status: int
    group: str
    has_schema: bool
    source: str


@dataclass(frozen=True)
class ConstrainedResult:
    scenarios: tuple[Any, ...]
    case_set: Any
    api_set: Any
    api_cases: tuple[ApiGroupCase, ...]
    report: coverage.QuotaReport
    gaps: tuple[coverage.GapEntry, ...]


def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _field(obj: Any, name: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name)
    return getattr(obj, name, None)


def _method(op: Mapping[str, Any]) -> str:
    return (_clean(op.get("method")) or "GET").upper()


def _path(op: Mapping[str, Any]) -> str:
    return _clean(op.get("path_template") or op.get("path")) or "/"


def scenario_id_for(target: str, group: str) -> str:
    """Stable scenario id for one (target, group) pair."""
    return "scn_" + sha256_hex(f"{target}|{group}")[:12]


def _tags(target: str, group: str) -> tuple[str, ...]:
    return (
        TRACE_PREFIX + target,
        DATA_PREFIX + DATA_TAG,
        GROUP_PREFIX + group,
    )


def _label(element: Mapping[str, Any]) -> str:
    return _clean(element.get("name")) or _clean(element.get("role")) or "phần tử"


def _first_rule(
    model: Mapping[str, Any],
    elements: Iterable[Mapping[str, Any]],
    constraints: tuple[str, ...],
):
    """First (element, rule_id, probe) whose constraint has a derivable sample."""
    for element in elements:
        for rule_id in coverage.field_rule_ids(element):
            constraint = rule_id.rpartition("#")[2]
            if constraint not in constraints:
                continue
            probe = coverage.probe_field_rule(model, rule_id)
            if probe.invalid_sample is not None:
                return element, rule_id, probe
    return None, "", None


def _then_expected(sample: str) -> str:
    """D6: ``equals:<sample>`` only for a non-empty sample; ``""`` otherwise.

    A bare ``"equals:"`` would classify to an empty ``Assertion.expected`` and
    fail validation; an empty payload keeps the legacy ``text`` branch.
    """
    return ("equals:" + sample) if sample else ""


def _flow_group_scenarios(
    model: Mapping[str, Any],
    probe: coverage.EvidenceProbe,
    name: str,
) -> list[Scenario]:
    entry = probe.entry_url or _clean(model.get("entry_url")) or "/"
    element_keys = {
        coverage.element_key(item)
        for item in (model.get("elements") or ())
        if isinstance(item, Mapping)
    }
    edges = [edge for edge in probe.edges if coverage.trigger_key(edge) in element_keys]
    out: list[Scenario] = []
    if probe.supports("happy") and edges:
        steps: list[Step] = [Step("Given", f'người dùng mở trang "{entry}"')]
        for edge in edges:
            to_url = _clean(edge.get("to_url"))
            from_url = _clean(edge.get("from_url"))
            trigger = edge.get("trigger") or {}
            label = _clean(trigger.get("name")) or _clean(trigger.get("role")) or "phần tử"
            edge_id = coverage.edge_item_id(edge)
            steps.append(Step("When", f'bấm "{label}" trên "{from_url}" (luồng chính)', edge_id))
            steps.append(Step("Then", f'hoàn tất bước tới "{to_url}"', name, "equals:" + to_url))
        out.append(
            Scenario(
                scenario_id=scenario_id_for(name, "happy"),
                title=f"{name} — đường đi chính (happy)",
                tags=_tags(name, "happy"),
                steps=tuple(steps),
            )
        )
    if probe.supports("negative"):
        element, rule_id, _probe = _first_rule(model, probe.elements, CONSTRAINTS)
        if element is not None:
            page = _clean(element.get("page_url"))
            label = _label(element)
            steps = [
                Step("Given", f'người dùng mở trang "{entry}"'),
                Step(
                    "When",
                    f'nhập dữ liệu không hợp lệ vào "{label}" trên "{page}" ({rule_id})',
                    coverage.element_key(element),
                ),
                Step(
                    "Then",
                    f'từ chối dữ liệu không hợp lệ cho "{label}"',
                    name,
                    "contains:validation_error",
                ),
            ]
            out.append(
                Scenario(
                    scenario_id=scenario_id_for(name, "negative"),
                    title=f"{name} — dữ liệu không hợp lệ",
                    tags=_tags(name, "negative"),
                    steps=tuple(steps),
                )
            )
    if probe.supports("boundary"):
        element, rule_id, _probe = _first_rule(model, probe.elements, BOUNDARY_CONSTRAINTS)
        if element is not None:
            page = _clean(element.get("page_url"))
            label = _label(element)
            steps = [
                Step("Given", f'người dùng mở trang "{entry}"'),
                Step(
                    "When",
                    f'nhập giá trị biên vào "{label}" trên "{page}" ({rule_id})',
                    coverage.element_key(element),
                ),
                Step(
                    "Then",
                    f'xử lý giá trị biên cho "{label}"',
                    name,
                    "contains:boundary_handled",
                ),
            ]
            out.append(
                Scenario(
                    scenario_id=scenario_id_for(name, "boundary"),
                    title=f"{name} — giá trị biên",
                    tags=_tags(name, "boundary"),
                    steps=tuple(steps),
                )
            )
    if probe.supports("exception"):
        anchor = coverage.edge_item_id(edges[0]) if edges else name
        steps = [
            Step("Given", f'người dùng mở trang "{entry}"'),
            Step(
                "When",
                f'xảy ra lỗi mạng khi thực hiện "{name}"',
                anchor,
            ),
            Step(
                "Then",
                f'hiển thị trạng thái lỗi thân thiện cho "{name}"',
                name,
                "contains:error_state",
            ),
        ]
        out.append(
            Scenario(
                scenario_id=scenario_id_for(name, "exception"),
                title=f"{name} — lỗi hệ thống",
                tags=_tags(name, "exception"),
                steps=tuple(steps),
            )
        )
    return out


def _field_group_scenarios(
    model: Mapping[str, Any],
    elements: Iterable[Mapping[str, Any]],
    seen_rules: set[str],
) -> list[Scenario]:
    out: list[Scenario] = []
    for element in elements:
        page = _clean(element.get("page_url"))
        label = _label(element)
        element_id = coverage.element_key(element)
        for rule_id in coverage.field_rule_ids(element):
            if rule_id in seen_rules:
                continue
            probe = coverage.probe_field_rule(model, rule_id)
            constraint = probe.constraint or rule_id.rpartition("#")[2]
            emitted = False
            if probe.supports("happy") and probe.valid_sample is not None:
                steps = (
                    Step("Given", f'người dùng mở trang "{page}"'),
                    Step(
                        "When",
                        f'nhập giá trị hợp lệ vào "{label}" theo ràng buộc {constraint}',
                        element_id,
                    ),
                    Step(
                        "Then",
                        f'chấp nhận giá trị hợp lệ cho "{label}" ({constraint})',
                        rule_id,
                        _then_expected(probe.valid_sample),
                    ),
                )
                out.append(
                    Scenario(
                        scenario_id=scenario_id_for(rule_id, "happy"),
                        title=f'{label} — {constraint} hợp lệ',
                        tags=_tags(rule_id, "happy"),
                        steps=steps,
                    )
                )
                emitted = True
            group = probe.invalid_group
            if probe.invalid_sample is not None and group in GROUPS:
                steps = (
                    Step("Given", f'người dùng mở trang "{page}"'),
                    Step(
                        "When",
                        f'nhập giá trị vi phạm vào "{label}" theo ràng buộc {constraint}',
                        element_id,
                    ),
                    Step(
                        "Then",
                        f'từ chối giá trị vi phạm cho "{label}" ({constraint})',
                        rule_id,
                        _then_expected(probe.invalid_sample),
                    ),
                )
                out.append(
                    Scenario(
                        scenario_id=scenario_id_for(rule_id, group),
                        title=f'{label} — {constraint} không hợp lệ ({group})',
                        tags=_tags(rule_id, group),
                        steps=steps,
                    )
                )
                emitted = True
            if emitted:
                seen_rules.add(rule_id)
    return out


def _grouped_doc(
    model: Mapping[str, Any],
    flow: Mapping[str, Any],
    seen_rules: set[str],
) -> FeatureDoc | None:
    name = _clean(_field(flow, "name"))
    if not name:
        return None
    probe = coverage.probe_flow(model, name)
    scenarios = _flow_group_scenarios(model, probe, name)
    scenarios.extend(_field_group_scenarios(model, probe.elements, seen_rules))
    if not scenarios:
        return None
    return FeatureDoc(
        flow_id=name,
        title=name,
        tags=(),
        background=(),
        scenarios=tuple(scenarios),
    )


def generate_group_scenarios(flow: Mapping[str, Any], site_model: Mapping[str, Any]) -> FeatureDoc | None:
    """Grouped scenarios for one flow: sorted happy/negative/boundary/exception (D4)."""
    model = site_model or {}
    return _grouped_doc(model, flow, set())


def tag_case_groups(case_set: Any, docs: Iterable[Any]) -> Any:
    """Copy each scenario's ``group:<g>`` tag onto its cases' ``test_data["group"]``."""
    groups: dict[str, str] = {}
    for doc in docs or ():
        for scenario in _field(doc, "scenarios") or ():
            group = scenario_group(_field(scenario, "tags") or ())
            sid = _clean(_field(scenario, "scenario_id"))
            if group in GROUPS and sid:
                groups[sid] = group
    tagged = []
    for case in _field(case_set, "cases") or ():
        test_data = dict(_field(case, "test_data") or {})
        group = groups.get(_clean(test_data.get("scenario_id")), "")
        if group and test_data.get("group") != group:
            test_data["group"] = group
            copier = getattr(case, "model_copy", None)
            if callable(copier):
                case = copier(update={"test_data": test_data})
        tagged.append(case)
    copier = getattr(case_set, "model_copy", None)
    if callable(copier):
        return copier(update={"cases": tagged})
    return case_set


def generate_api_cases(
    site_model: Mapping[str, Any],
    *,
    base_url_env: str = api_test.BASE_URL_ENV,
) -> tuple[ApiGroupCase, ...]:
    """Happy 2xx case per api_op plus an error case only where evidence exists (D3)."""
    model = site_model or {}
    ops = [op for op in (model.get("api_ops") or ()) if isinstance(op, Mapping)]
    out: list[ApiGroupCase] = []
    for op in sorted(ops, key=lambda item: (_method(item), _path(item))):
        target = coverage.api_item_id(op)
        probe = coverage.probe_api_op(op)
        has_schema = bool(op.get("response_schema"))
        if probe.happy_status is not None:
            happy_op = dict(op)
            happy_op["statuses"] = [int(probe.happy_status)]
            out.append(
                ApiGroupCase(
                    op_key=target,
                    requirement_ref=target,
                    method=_method(op),
                    path=_path(op),
                    expected_status=int(probe.happy_status),
                    group="happy",
                    has_schema=has_schema,
                    source=api_test.render_api_test_file(happy_op, base_url_env=base_url_env),
                )
            )
        if probe.error_status is not None and probe.error_group in GROUPS:
            error_op = dict(op)
            error_op["statuses"] = [int(probe.error_status)]
            error_op["response_schema"] = None
            error_op["assertions"] = []
            out.append(
                ApiGroupCase(
                    op_key=target,
                    requirement_ref=target,
                    method=_method(op),
                    path=_path(op),
                    expected_status=int(probe.error_status),
                    group=probe.error_group,
                    has_schema=False,
                    source=api_test.render_api_test_file(error_op, base_url_env=base_url_env),
                )
            )
    return tuple(out)


def generate_constrained(
    site_model: Mapping[str, Any],
    *,
    project_id: str = "",
    site_hash: str = "",
    artifact_root: Any = None,
    base_url_env: str = api_test.BASE_URL_ENV,
) -> ConstrainedResult:
    """Full evidence-constrained chain: scenarios, cases, API cases, quota report, gaps."""
    model = site_model or {}
    flows = sorted(
        list(model.get("flows") or ()),
        key=lambda flow: _clean(_field(flow, "name")),
    )
    docs: list[FeatureDoc] = [
        scenario_doc
        for scenario_doc in (
            _default_doc(flow, model) for flow in flows if _clean(_field(flow, "name"))
        )
        if scenario_doc is not None
    ]
    seen_rules: set[str] = set()
    for flow in flows:
        grouped = _grouped_doc(model, flow, seen_rules)
        if grouped is not None:
            docs.append(grouped)
    resolved_hash = site_hash or _clean(model.get("site_hash"))
    case_set = generate_cases(docs, model, site_hash=resolved_hash)
    case_set = tag_case_groups(case_set, docs)
    api_cases = generate_api_cases(model, base_url_env=base_url_env)
    api_set = api_test.generate_api_tests(model, base_url_env=base_url_env)
    report = coverage.evaluate_quota(
        model, scenarios=docs, cases=case_set.cases, api_cases=api_cases
    )
    gaps = coverage.export_gaps(
        model, scenarios=docs, cases=case_set.cases, api_cases=api_cases
    )
    if artifact_root is not None:
        coverage.write_gaps_json(Path(artifact_root), gaps)
    return ConstrainedResult(
        scenarios=tuple(docs),
        case_set=case_set,
        api_set=api_set,
        api_cases=api_cases,
        report=report,
        gaps=gaps,
    )


def _default_doc(flow: Mapping[str, Any], model: Mapping[str, Any]) -> FeatureDoc | None:
    try:
        return generate_scenarios(flow, model)
    except OrphanStepError:
        return _resolvable_default_doc(flow, model)


def _resolvable_default_doc(
    flow: Mapping[str, Any], model: Mapping[str, Any]
) -> FeatureDoc | None:
    """Default edge doc restricted to trigger-resolvable edges (never fabricates a step)."""
    name = _clean(_field(flow, "name"))
    if not name:
        return None
    element_keys = {
        coverage.element_key(item)
        for item in (model.get("elements") or ())
        if isinstance(item, Mapping)
    }
    edges = sorted(
        [
            edge
            for edge in (model.get("flow_edges") or ())
            if isinstance(edge, Mapping)
            and _clean(edge.get("flow_name")) == name
            and coverage.trigger_key(edge) in element_keys
        ],
        key=lambda edge: (
            _clean(edge.get("from_url")),
            _clean(edge.get("to_url")),
            coverage.trigger_key(edge),
        ),
    )
    if not edges:
        return None
    entry = _clean(_field(flow, "entry_url")) or _clean(model.get("entry_url"))
    steps: list[Step] = [Step("Given", f'người dùng mở trang "{entry}"')]
    for edge in edges:
        item = coverage.edge_item_id(edge)
        trigger = edge.get("trigger") or {}
        label = _clean(trigger.get("name")) or _clean(trigger.get("role")) or "phần tử"
        from_url = _clean(edge.get("from_url"))
        to_url = _clean(edge.get("to_url"))
        steps.append(Step("When", f'bấm "{label}" trên "{from_url}"', item, to_url))
        steps.append(Step("Then", f'điều hướng tới "{to_url}"', item, to_url))
    scenario = Scenario(
        scenario_id="scn_" + sha256_hex(name)[:12],
        title=f"{name} — đường đi chính",
        tags=(TRACE_PREFIX + name, DATA_PREFIX + DATA_TAG, GROUP_PREFIX + "happy"),
        steps=tuple(steps),
    )
    return FeatureDoc(
        flow_id=name,
        title=name,
        tags=(),
        background=(),
        scenarios=(scenario,),
    )
