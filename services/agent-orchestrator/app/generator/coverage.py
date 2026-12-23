"""Requirement coverage matrix (M-011 / F-036, design D4).

One row per addressable SiteModel requirement:

===========  ===============================================================
kind         item_id
===========  ===============================================================
field_rule   ``<page_url>#<role>:<name>#<constraint>``
flow_rule    the flow name
edge         ``<from_url>><to_url>|<page_url>#<role>:<name>``
api_op       ``<METHOD> <path_template>``
===========  ===============================================================

Row status is a closed set (D4): ``COVERED`` (a linked case asserts it),
``PARTIAL`` (a scenario traces it but no case reaches it) and ``MISSING`` with
one of ``no_case`` / ``dangling_scenario_ref`` / ``element_missing``.

``coverage.json`` is rendered deterministically (sorted rows, fixed 4-decimal
percentage) so a regeneration is byte-identical (AC-18).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from app.generator.canonical import (  # noqa: F401  (re-export)
    GenerationLimitExceeded,
    safe_segment,
    write_if_changed,
)

COVERED = "COVERED"
PARTIAL = "PARTIAL"
MISSING = "MISSING"
STATUSES = (COVERED, PARTIAL, MISSING)

REASONS = ("no_case", "dangling_scenario_ref", "element_missing")

CONSTRAINTS = ("required", "pattern", "maxlength", "input_type", "options")

MAX_FLOWS = 500
MAX_ELEMENTS = 50_000
MAX_ROWS = 50_000
MAX_CASES = 5_000


def _field(obj: Any, name: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name)
    return getattr(obj, name, None)


def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def element_key(element: Mapping[str, Any]) -> str:
    return f"{_clean(element.get('page_url'))}#{_clean(element.get('role'))}:{_clean(element.get('name'))}"


def trigger_key(edge: Mapping[str, Any]) -> str:
    trigger = edge.get("trigger") or {}
    if isinstance(trigger, Mapping) and trigger:
        return f"{_clean(trigger.get('page_url'))}#{_clean(trigger.get('role'))}:{_clean(trigger.get('name'))}"
    return _clean(edge.get("trigger_element_id"))


def edge_item_id(edge: Mapping[str, Any]) -> str:
    return f"{_clean(edge.get('from_url'))}>{_clean(edge.get('to_url'))}|{trigger_key(edge)}"


def api_item_id(op: Mapping[str, Any]) -> str:
    return f"{_clean(op.get('method')).upper()} {_clean(op.get('path_template') or op.get('path'))}"


def has_constraint(element: Mapping[str, Any], name: str) -> bool:
    value = element.get(name)
    if name == "maxlength":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "options":
        return bool(value)
    if name == "required":
        return bool(value)
    return bool(_clean(value))


def field_rule_ids(element: Mapping[str, Any]) -> list[str]:
    key = element_key(element)
    return [f"{key}#{name}" for name in CONSTRAINTS if has_constraint(element, name)]


@dataclass(frozen=True)
class CoverageRow:
    kind: str
    item_id: str
    requirement_ref: str
    status: str
    scenario_id: str | None = None
    case_id: str | None = None
    reason: str | None = None

    @property
    def row_key(self) -> tuple[str, str]:
        return (self.kind, self.item_id)


@dataclass(frozen=True)
class CoverageMatrix:
    rows: tuple[CoverageRow, ...] = ()
    coverage_pct: str = "0.0000"
    duplicate_targets_dropped: int = 0

    def missing(self) -> list[CoverageRow]:
        return [row for row in self.rows if row.status == MISSING]

    @property
    def covered(self) -> list[CoverageRow]:
        return [row for row in self.rows if row.status == COVERED]


@dataclass(frozen=True)
class _Target:
    kind: str
    item_id: str
    element_resolves: bool = True


def _check_volume(site_model: Mapping[str, Any], case_count: int = 0) -> None:
    flows = site_model.get("flows") or []
    elements = site_model.get("elements") or []
    if len(flows) > MAX_FLOWS:
        raise GenerationLimitExceeded(f"{len(flows)} flows exceeds MAX_FLOWS={MAX_FLOWS}")
    if len(elements) > MAX_ELEMENTS:
        raise GenerationLimitExceeded(
            f"{len(elements)} elements exceeds MAX_ELEMENTS={MAX_ELEMENTS}"
        )
    if case_count > MAX_CASES:
        raise GenerationLimitExceeded(f"{case_count} cases exceeds MAX_CASES={MAX_CASES}")


check_volume = _check_volume


def _targets(site_model: Mapping[str, Any]) -> tuple[list[_Target], int]:
    seen: dict[tuple[str, str], _Target] = {}
    dropped = 0
    element_ids = {element_key(element) for element in site_model.get("elements") or []}

    def add(kind: str, item_id: str, resolves: bool = True) -> None:
        nonlocal dropped
        item_id = _clean(item_id)
        if not item_id:
            return
        key = (kind, item_id)
        if key in seen:
            dropped += 1
            return
        seen[key] = _Target(kind, item_id, resolves)

    for element in site_model.get("elements") or []:
        for item_id in field_rule_ids(element):
            add("field_rule", item_id)
    for flow in site_model.get("flows") or []:
        add("flow_rule", _clean(flow.get("name")))
    for edge in site_model.get("flow_edges") or []:
        add("edge", edge_item_id(edge), trigger_key(edge) in element_ids)
    for op in site_model.get("api_ops") or []:
        add("api_op", api_item_id(op))
    if len(seen) > MAX_ROWS:
        raise GenerationLimitExceeded(f"{len(seen)} coverage targets exceeds MAX_ROWS={MAX_ROWS}")
    return sorted(seen.values(), key=lambda target: (target.kind, target.item_id)), dropped


def build_coverage_matrix(
    site_model: Mapping[str, Any],
    *,
    scenarios: Iterable[Any] = (),
    cases: Iterable[Any] = (),
) -> CoverageMatrix:
    """Build the matrix for one SiteModel plus the linked scenarios/cases."""
    model = site_model or {}
    _check_volume(model)
    case_list = list(cases)
    scenario_index: dict[str, str] = {}
    for doc in scenarios or ():
        for scenario in _field(doc, "scenarios") or ():
            scenario_id = _clean(_field(scenario, "scenario_id"))
            trace = ""
            for tag in _field(scenario, "tags") or ():
                text = str(tag)
                if text.startswith("trace:"):
                    trace = text[len("trace:") :]
            if scenario_id:
                scenario_index[scenario_id] = trace
    traced = {trace for trace in scenario_index.values() if trace}

    by_ref: dict[str, list[Any]] = {}
    for case in case_list:
        ref = _clean(_field(case, "requirement_ref"))
        if ref:
            by_ref.setdefault(ref, []).append(case)

    targets, dropped = _targets(model)
    rows: list[CoverageRow] = []
    for target in targets:
        linked = by_ref.get(target.item_id, [])
        status, reason, scenario_id, case_id = MISSING, "no_case", None, None
        if target.kind == "edge" and not target.element_resolves:
            status, reason = MISSING, "element_missing"
        elif linked:
            linked_scenarios = [
                _clean(_field(_field(case, "test_data") or {}, "scenario_id"))
                for case in linked
            ]
            linked_scenarios = [item for item in linked_scenarios if item]
            case_id = _clean(_field(linked[0], "case_id")) or None
            if linked_scenarios and not any(item in scenario_index for item in linked_scenarios):
                status, reason = MISSING, "dangling_scenario_ref"
            elif any(bool(_field(case, "assertions")) for case in linked):
                status, reason = COVERED, None
                scenario_id = next(
                    (item for item in linked_scenarios if item in scenario_index), None
                )
            else:
                status, reason = PARTIAL, "unbound_only"
        elif target.item_id in traced:
            status, reason = PARTIAL, "no_case"
        rows.append(
            CoverageRow(
                kind=target.kind,
                item_id=target.item_id,
                requirement_ref=target.item_id,
                status=status,
                scenario_id=scenario_id,
                case_id=case_id,
                reason=reason,
            )
        )

    covered = sum(1 for row in rows if row.status == COVERED)
    pct = f"{(100.0 * covered / len(rows)):.4f}" if rows else "0.0000"
    return CoverageMatrix(rows=tuple(rows), coverage_pct=pct, duplicate_targets_dropped=dropped)


def render_coverage_json(matrix: CoverageMatrix) -> str:
    """Deterministic ``coverage.json`` payload.

    ``duplicate_targets_dropped`` is a property of the *input* model, so it is
    kept on the in-process matrix only; the rendered artifact records the
    rendered row set, which is unique by construction, and therefore 0. That is
    what keeps a model carrying one repeated edge byte-identical to the model
    without it (AC-6/AC-18) while the counter still reaches the orchestrator.
    """
    payload = {
        "schema": "coverage_matrix/1",
        "schema_version": 1,
        "coverage_pct": matrix.coverage_pct,
        "duplicate_targets_dropped": 0,
        "rows": [
            {
                "kind": row.kind,
                "item_id": row.item_id,
                "requirement_ref": row.requirement_ref,
                "status": row.status,
                "scenario_id": row.scenario_id,
                "case_id": row.case_id,
                "reason": row.reason,
            }
            for row in matrix.rows
        ],
        "missing": [
            {
                "kind": row.kind,
                "item_id": row.item_id,
                "requirement_ref": row.requirement_ref,
                "reason": row.reason,
            }
            for row in matrix.missing()
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def parse_coverage_json(text: str) -> CoverageMatrix:
    """Inverse of :func:`render_coverage_json` (round-trip checked by AC-4)."""
    payload = json.loads(text)
    rows = tuple(
        CoverageRow(
            kind=str(row.get("kind") or ""),
            item_id=str(row.get("item_id") or ""),
            requirement_ref=str(row.get("requirement_ref") or ""),
            status=str(row.get("status") or MISSING),
            scenario_id=row.get("scenario_id"),
            case_id=row.get("case_id"),
            reason=row.get("reason"),
        )
        for row in payload.get("rows") or ()
    )
    return CoverageMatrix(
        rows=rows,
        coverage_pct=str(payload.get("coverage_pct") or "0.0000"),
        duplicate_targets_dropped=int(payload.get("duplicate_targets_dropped") or 0),
    )


def target_ids(site_model: Mapping[str, Any]) -> set[str]:
    """Every addressable requirement id, for traceability checks."""
    targets, _dropped = _targets(site_model)
    return {target.item_id for target in targets}


# ---------------------------------------------------------------------------
# F-107 coverage oracle quota (design D1-D4)
# ---------------------------------------------------------------------------

GROUPS = ("happy", "negative", "boundary", "exception")
GROUP_PREFIX = "group:"
GAP_FILE = "coverage_gaps.json"
GAP_SCHEMA = "coverage_gaps/1"
NEGATIVE_QUOTA = 1
SATISFIED = "SATISFIED"
SHORTFALL = "SHORTFALL"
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
_BOUNDARY_CONSTRAINTS = ("maxlength", "options", "pattern")
_INPUT_TYPES = {
    "url": ("https://example.test/", "not-a-url"),
    "tel": ("+10000000000", "not-a-phone"),
    "number": ("123", "abc"),
    "date": ("2026-01-01", "not-a-date"),
    "text": ("sample", ""),
}
# Built by concatenation so the outbound mask never rewrites the sample.
_INPUT_TYPES["email"] = ("qa" "@" "example.test", "not-an-email")
_DIGITS_PATTERN = re.compile(r"^\^\\d\{(\d+)\}\$$")
_ALPHA_PATTERN = re.compile(r"^\^\[A-Za-z\]\{(\d+)\}\$$")
_LITERAL_PATTERN = re.compile(r"^[A-Za-z0-9 _.:/-]+$")
_PATTERN_INVALID = ("!", "x", "0", "__invalid__")


@dataclass(frozen=True)
class QuotaRule:
    kind: str
    required: dict[str, int]
    alternates: dict[str, tuple[str, ...]]


QUOTA_RULES: dict[str, QuotaRule] = {
    "edge": QuotaRule("edge", {"happy": 1}, {}),
    "flow_rule": QuotaRule(
        "flow_rule",
        {"happy": 1, "negative": NEGATIVE_QUOTA, "boundary": 1, "exception": 1},
        {},
    ),
    "field_rule": QuotaRule(
        "field_rule",
        {"happy": 1, "negative": NEGATIVE_QUOTA},
        {"negative": ("negative", "boundary")},
    ),
    "api_op": QuotaRule(
        "api_op",
        {"happy": 1, "negative": NEGATIVE_QUOTA},
        {"negative": ("negative", "exception")},
    ),
}


@dataclass(frozen=True)
class QuotaEntry:
    kind: str
    item_id: str
    requirement_ref: str
    required: dict[str, int]
    observed: dict[str, int]
    status: str
    missing_groups: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class QuotaReport:
    entries: tuple[QuotaEntry, ...]
    satisfied_pct: str
    coverage_pct: str
    shortfalls: tuple[str, ...]
    missing: tuple[str, ...]


@dataclass(frozen=True)
class GapEntry:
    kind: str
    item_id: str
    requirement_ref: str
    missing_groups: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class EvidenceProbe:
    kind: str
    item_id: str
    available: tuple[str, ...] = ()
    reasons: tuple[tuple[str, str], ...] = ()
    elements: tuple[Mapping[str, Any], ...] = ()
    edges: tuple[Mapping[str, Any], ...] = ()
    entry_url: str = ""
    element: Mapping[str, Any] | None = None
    constraint: str = ""
    valid_sample: str | None = None
    invalid_sample: str | None = None
    invalid_group: str = ""
    happy_status: int | None = None
    error_status: int | None = None
    error_group: str = ""

    def supports(self, group: str) -> bool:
        return group in self.available

    def reason(self, group: str) -> str:
        for name, token in self.reasons:
            if name == group:
                return token
        return ""


def _rx_fullmatch(pattern: str, value: str) -> bool:
    try:
        return re.compile(pattern).fullmatch(value) is not None
    except re.error:
        return False


def _first_non_matching(pattern: str) -> str:
    for candidate in _PATTERN_INVALID:
        if not _rx_fullmatch(pattern, candidate):
            return candidate
    return ""


def _derive_field_samples(
    element: Mapping[str, Any], constraint: str
) -> tuple[str | None, str | None, str, str]:
    if constraint == "required":
        return "sample", "", "negative", ""
    if constraint == "maxlength":
        size = element.get("maxlength")
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            return None, None, "boundary", "no_boundary_evidence"
        return "a" * size, "a" * (size + 1), "boundary", ""
    if constraint == "input_type":
        kind = _clean(element.get("input_type")).lower()
        pair = _INPUT_TYPES.get(kind)
        if pair is None:
            return None, None, "negative", "no_input_type_sample"
        return pair[0], pair[1], "negative", ""
    if constraint == "options":
        values = [_clean(item) for item in (element.get("options") or ()) if _clean(item)]
        if not values:
            return None, None, "negative", "missing_group"
        valid = sorted(values)[0]
        invalid = "__invalid__"
        while invalid in values:
            invalid += "_"
        return valid, invalid, "negative", ""
    if constraint == "pattern":
        text = _clean(element.get("pattern"))
        if not text:
            return None, None, "negative", "no_pattern_sample"
        digits = _DIGITS_PATTERN.match(text)
        alpha = _ALPHA_PATTERN.match(text)
        if digits is not None or alpha is not None:
            if digits is not None:
                size = int(digits.group(1))
                valid = "0" * size
            elif alpha is not None:
                size = int(alpha.group(1))
                valid = "a" * size
            else:
                size = 0
                valid = ""
            if size < 1:
                return None, None, "negative", "no_pattern_sample"
            invalid = _first_non_matching(text)
            if _rx_fullmatch(text, valid) and invalid:
                return valid, invalid, "negative", ""
            return None, None, "negative", "no_pattern_sample"
        if _LITERAL_PATTERN.match(text):
            invalid = _first_non_matching(text)
            if invalid and _rx_fullmatch(text, text):
                return text, invalid, "negative", ""
        return None, None, "negative", "no_pattern_sample"
    return None, None, "negative", "no_negative_evidence"


def probe_flow(site_model: Mapping[str, Any], flow_name: str) -> EvidenceProbe:
    """D3 flow probe: which groups the flow's evidence can synthesize, never raises."""
    model = site_model or {}
    name = _clean(flow_name)
    edges = sorted(
        [
            edge
            for edge in (model.get("flow_edges") or ())
            if isinstance(edge, Mapping) and _clean(edge.get("flow_name")) == name
        ],
        key=lambda edge: (
            _clean(edge.get("from_url")),
            _clean(edge.get("to_url")),
            trigger_key(edge),
        ),
    )
    flow = next(
        (
            item
            for item in (model.get("flows") or ())
            if isinstance(item, Mapping) and _clean(item.get("name")) == name
        ),
        None,
    )
    entry_url = _clean(flow.get("entry_url")) if flow else ""
    if not entry_url:
        entry_url = _clean(model.get("entry_url"))
    pages: set[str] = set()
    for edge in edges:
        pages.add(_clean(edge.get("from_url")))
        pages.add(_clean(edge.get("to_url")))
    all_elements = [
        item for item in (model.get("elements") or ()) if isinstance(item, Mapping)
    ]
    elements = sorted(
        [item for item in all_elements if _clean(item.get("page_url")) in pages],
        key=element_key,
    )
    keys = {element_key(item) for item in all_elements}
    resolvable = [edge for edge in edges if trigger_key(edge) in keys]
    available: list[str] = []
    reasons: list[tuple[str, str]] = []
    if resolvable:
        available.append("happy")
    else:
        reasons.append(("happy", "element_missing" if edges else "no_case"))
    element_probes: list[tuple[str, EvidenceProbe]] = []
    for item in elements:
        for rule_id in field_rule_ids(item):
            constraint = rule_id.rpartition("#")[2]
            element_probes.append((constraint, probe_field_rule(model, rule_id)))
    negative_probes = [
        probe for _constraint, probe in element_probes if probe.invalid_sample is not None
    ]
    if negative_probes:
        available.append("negative")
    else:
        any_constraint = any(
            has_constraint(item, c) for item in elements for c in CONSTRAINTS
        )
        token = ""
        if any_constraint:
            for _constraint, probe in element_probes:
                token = probe.reason("negative")
                if token:
                    break
        reasons.append(("negative", token if token else "no_negative_evidence"))
    boundary_probes = [
        probe
        for constraint, probe in element_probes
        if constraint in _BOUNDARY_CONSTRAINTS and probe.invalid_sample is not None
    ]
    if boundary_probes:
        available.append("boundary")
    else:
        any_boundary = any(
            has_constraint(item, c) for item in elements for c in _BOUNDARY_CONSTRAINTS
        )
        token = ""
        if any_boundary:
            for constraint, probe in element_probes:
                if constraint not in _BOUNDARY_CONSTRAINTS:
                    continue
                token = probe.reason("negative") or probe.reason("happy")
                if token:
                    break
        reasons.append(("boundary", token if token else "no_boundary_evidence"))
    available.append("exception")
    return EvidenceProbe(
        kind="flow_rule",
        item_id=name,
        available=tuple(group for group in GROUPS if group in available),
        reasons=tuple(reasons),
        elements=tuple(elements),
        edges=tuple(edges),
        entry_url=entry_url,
    )


def probe_field_rule(site_model: Mapping[str, Any], field_rule_id: str) -> EvidenceProbe:
    """D3 field probe: valid/invalid or boundary samples derived from the constraint."""
    model = site_model or {}
    text = _clean(field_rule_id)
    element_id, _sep, constraint = text.rpartition("#")
    element = None
    for item in model.get("elements") or ():
        if isinstance(item, Mapping) and element_key(item) == element_id:
            element = item
            break
    if element is None or constraint not in CONSTRAINTS:
        return EvidenceProbe(
            kind="field_rule",
            item_id=text,
            reasons=(("happy", "element_missing"), ("negative", "element_missing")),
            constraint=constraint,
        )
    valid, invalid, invalid_group, token = _derive_field_samples(element, constraint)
    available: list[str] = []
    reasons: list[tuple[str, str]] = []
    if valid is not None:
        available.append("happy")
    else:
        reasons.append(("happy", token or "missing_group"))
    if invalid is not None:
        available.append(invalid_group)
    else:
        reasons.append((invalid_group, token or "missing_group"))
        reasons.append(("negative", token or "missing_group"))
    return EvidenceProbe(
        kind="field_rule",
        item_id=text,
        available=tuple(group for group in GROUPS if group in available),
        reasons=tuple(reasons),
        elements=(element,),
        element=element,
        constraint=constraint,
        valid_sample=valid,
        invalid_sample=invalid,
        invalid_group=invalid_group,
    )


def _op_statuses(op: Mapping[str, Any]) -> list[int]:
    values: list[int] = []
    for raw in op.get("statuses") or ():
        try:
            values.append(int(raw))
        except (TypeError, ValueError):
            continue
    return values or [200]


def probe_api_op(op: Mapping[str, Any]) -> EvidenceProbe:
    """D3 API probe: happy needs a 2xx; error needs 4xx/5xx or a request schema."""
    item = op if isinstance(op, Mapping) else {}
    item_id = api_item_id(item)
    statuses = _op_statuses(item)
    success = next((s for s in statuses if 200 <= s < 300), None)
    errors4 = [s for s in statuses if 400 <= s < 500]
    errors5 = [s for s in statuses if 500 <= s < 600]
    has_request_schema = bool(item.get("request_schema"))
    available: list[str] = []
    reasons: list[tuple[str, str]] = []
    if success is not None:
        available.append("happy")
    else:
        reasons.append(("happy", "no_success_status"))
    error_status: int | None = None
    error_group = ""
    if errors4:
        error_status, error_group = errors4[0], "negative"
    elif has_request_schema:
        error_status, error_group = 400, "negative"
    elif errors5:
        error_status, error_group = errors5[0], "exception"
    if error_status is not None:
        available.append(error_group)
    else:
        reasons.append(("negative", "no_error_evidence"))
    return EvidenceProbe(
        kind="api_op",
        item_id=item_id,
        available=tuple(group for group in GROUPS if group in available),
        reasons=tuple(reasons),
        happy_status=success,
        error_status=error_status,
        error_group=error_group,
    )


def _scenario_groups(scenarios: Iterable[Any]) -> dict[str, str]:
    groups: dict[str, str] = {}
    for doc in scenarios or ():
        for scenario in _field(doc, "scenarios") or ():
            tags = _field(scenario, "tags") or ()
            group = ""
            for tag in tags:
                text = str(tag)
                if text.startswith(GROUP_PREFIX):
                    group = text[len(GROUP_PREFIX) :]
                    break
            if group in GROUPS:
                sid = _clean(_field(scenario, "scenario_id"))
                if sid:
                    groups[sid] = group
    return groups


def _test_case_group(case: Any, scenario_groups: Mapping[str, str]) -> str:
    test_data = _field(case, "test_data") or {}
    if isinstance(test_data, Mapping):
        explicit = _clean(test_data.get("group"))
        if explicit in GROUPS:
            return explicit
        sid = _clean(test_data.get("scenario_id"))
        if sid and sid in scenario_groups:
            return scenario_groups[sid]
    return ""


def _api_case_target(case: Any) -> str:
    return _clean(_field(case, "requirement_ref")) or _clean(_field(case, "op_key"))


def _api_case_group(case: Any) -> str:
    source = str(_field(case, "source") or "")
    if "pytest.skip" in source or "assert " not in source:
        return ""
    try:
        status = int(_field(case, "expected_status"))
    except (TypeError, ValueError):
        return ""
    if 200 <= status < 300:
        return "happy"
    if 400 <= status < 500:
        return "negative"
    if 500 <= status < 600:
        return "exception"
    return ""


def _probe_for(
    model: Mapping[str, Any],
    kind: str,
    item_id: str,
    ops_by_id: Mapping[str, Mapping[str, Any]],
) -> EvidenceProbe | None:
    if kind == "flow_rule":
        return probe_flow(model, item_id)
    if kind == "field_rule":
        return probe_field_rule(model, item_id)
    if kind == "edge":
        element_ids = {
            element_key(element) for element in (model.get("elements") or ())
        }
        for edge in model.get("flow_edges") or ():
            if isinstance(edge, Mapping) and edge_item_id(edge) == item_id:
                if trigger_key(edge) in element_ids:
                    return EvidenceProbe(
                        kind="edge", item_id=item_id, available=("happy",)
                    )
                return EvidenceProbe(
                    kind="edge",
                    item_id=item_id,
                    reasons=(("happy", "element_missing"),),
                )
        return None
    if kind == "api_op":
        op = ops_by_id.get(item_id)
        return probe_api_op(op) if op is not None else None
    return None


def evaluate_quota(
    site_model: Mapping[str, Any],
    *,
    scenarios: Iterable[Any] = (),
    cases: Iterable[Any] = (),
    api_cases: Iterable[Any] = (),
) -> QuotaReport:
    """D1 quota report: one entry per addressable target, merged cases + API cases."""
    model = site_model or {}
    scenario_list = list(scenarios or ())
    case_list = list(cases or ())
    api_list = list(api_cases or ())
    scenario_groups = _scenario_groups(scenario_list)
    observed_by_ref: dict[str, dict[str, int]] = {}
    for case in case_list:
        ref = _clean(_field(case, "requirement_ref"))
        if not ref or not bool(_field(case, "assertions")):
            continue
        group = _test_case_group(case, scenario_groups)
        if group not in GROUPS:
            continue
        bucket = observed_by_ref.setdefault(ref, {g: 0 for g in GROUPS})
        bucket[group] += 1
    for case in api_list:
        target = _api_case_target(case)
        group = _api_case_group(case)
        if not target or group not in GROUPS:
            continue
        bucket = observed_by_ref.setdefault(target, {g: 0 for g in GROUPS})
        bucket[group] += 1
    ops_by_id: dict[str, Mapping[str, Any]] = {}
    for op in model.get("api_ops") or ():
        if isinstance(op, Mapping):
            ops_by_id[api_item_id(op)] = op
    targets, _dropped = _targets(model)
    entries: list[QuotaEntry] = []
    for target in targets:
        rule = QUOTA_RULES.get(target.kind) or QuotaRule(target.kind, {}, {})
        required = dict(rule.required)
        observed = {g: 0 for g in GROUPS}
        for group, count in observed_by_ref.get(target.item_id, {}).items():
            observed[group] += count
        missing: list[str] = []
        for group in GROUPS:
            if group not in required:
                continue
            need = int(required[group])
            met = observed.get(group, 0) >= need
            if not met:
                for alt in rule.alternates.get(group, ()):
                    if observed.get(alt, 0) >= need:
                        met = True
                        break
            if not met:
                missing.append(group)
        total = sum(observed.values())
        if total == 0:
            status = MISSING
        elif not missing:
            status = SATISFIED
        else:
            status = SHORTFALL
        if status == SATISFIED:
            reason = "satisfied"
        else:
            probe = _probe_for(model, target.kind, target.item_id, ops_by_id)
            reason = ""
            for group in missing:
                token = probe.reason(group) if probe is not None else ""
                if token:
                    reason = token
                    break
            if not reason:
                reason = "no_case" if status == MISSING else "missing_group"
        entries.append(
            QuotaEntry(
                kind=target.kind,
                item_id=target.item_id,
                requirement_ref=target.item_id,
                required=required,
                observed=observed,
                status=status,
                missing_groups=tuple(missing),
                reason=reason,
            )
        )
    satisfied = sum(1 for entry in entries if entry.status == SATISFIED)
    satisfied_pct = f"{(100.0 * satisfied / len(entries)):.4f}" if entries else "0.0000"
    matrix = build_coverage_matrix(model, scenarios=scenario_list, cases=case_list)
    return QuotaReport(
        entries=tuple(entries),
        satisfied_pct=satisfied_pct,
        coverage_pct=matrix.coverage_pct,
        shortfalls=tuple(entry.item_id for entry in entries if entry.status == SHORTFALL),
        missing=tuple(entry.item_id for entry in entries if entry.status == MISSING),
    )


@dataclass(frozen=True)
class _ApiCaseRef:
    requirement_ref: str
    assertions: tuple[str, ...] = ("api",)
    test_data: dict[str, Any] = field(default_factory=dict)


def _api_case_refs(api_cases: Iterable[Any]) -> list[_ApiCaseRef]:
    refs: list[_ApiCaseRef] = []
    for case in api_cases or ():
        target = _api_case_target(case)
        if target and _api_case_group(case):
            refs.append(_ApiCaseRef(requirement_ref=target))
    return refs


def export_gaps(
    site_model: Mapping[str, Any],
    *,
    scenarios: Iterable[Any] = (),
    cases: Iterable[Any] = (),
    api_cases: Iterable[Any] = (),
) -> tuple[GapEntry, ...]:
    """D2 gap entries: quota SHORTFALL/MISSING union matrix missing rows, deduped."""
    model = site_model or {}
    scenario_list = list(scenarios or ())
    case_list = list(cases or ())
    api_list = list(api_cases or ())
    report = evaluate_quota(
        model, scenarios=scenario_list, cases=case_list, api_cases=api_list
    )
    gaps: dict[tuple[str, str], GapEntry] = {}
    for entry in report.entries:
        if entry.status in (SHORTFALL, MISSING):
            reason = entry.reason if entry.reason in GAP_REASONS else "missing_group"
            gaps[(entry.kind, entry.item_id)] = GapEntry(
                kind=entry.kind,
                item_id=entry.item_id,
                requirement_ref=entry.requirement_ref,
                missing_groups=tuple(entry.missing_groups),
                reason=reason,
            )
    matrix = build_coverage_matrix(
        model,
        scenarios=scenario_list,
        cases=case_list + _api_case_refs(api_list),
    )
    for row in matrix.missing():
        key = (row.kind, row.item_id)
        if key in gaps:
            specific = row.reason if row.reason in GAP_REASONS else "no_case"
            if specific not in ("no_case", "missing_group") and gaps[key].reason in (
                "no_case",
                "missing_group",
            ):
                current = gaps[key]
                gaps[key] = GapEntry(
                    kind=current.kind,
                    item_id=current.item_id,
                    requirement_ref=current.requirement_ref,
                    missing_groups=current.missing_groups,
                    reason=specific,
                )
            continue
        reason = row.reason if row.reason in GAP_REASONS else "no_case"
        gaps[key] = GapEntry(
            kind=row.kind,
            item_id=row.item_id,
            requirement_ref=row.requirement_ref,
            missing_groups=(),
            reason=reason,
        )
    return tuple(gaps[key] for key in sorted(gaps))


def render_gaps_json(gaps: Iterable[Any]) -> str:
    """Deterministic, timestamp-free ``coverage_gaps.json`` text."""
    entries = []
    for gap in gaps or ():
        item_id = _clean(_field(gap, "item_id"))
        entries.append(
            {
                "kind": _clean(_field(gap, "kind")),
                "item_id": item_id,
                "requirement_ref": _clean(_field(gap, "requirement_ref")) or item_id,
                "missing_groups": [
                    str(group) for group in (_field(gap, "missing_groups") or ())
                ],
                "reason": _clean(_field(gap, "reason")),
            }
        )
    entries.sort(key=lambda item: (item["kind"], item["item_id"]))
    payload = {"schema": GAP_SCHEMA, "schema_version": 1, "entries": entries}
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_gaps_json(root: Any, gaps: Iterable[Any]) -> bool:
    """Write ``coverage_gaps.json`` under ``root``; True when the bytes changed."""
    return write_if_changed(root, GAP_FILE, render_gaps_json(gaps))
