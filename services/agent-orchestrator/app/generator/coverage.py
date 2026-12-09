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
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from app.generator.canonical import GenerationLimitExceeded, safe_segment  # noqa: F401  (re-export)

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
