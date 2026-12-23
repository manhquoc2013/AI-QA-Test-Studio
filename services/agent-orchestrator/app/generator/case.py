"""Case generator: Gherkin scenario -> assertable ``TestCaseArtifact`` (M-011 / F-038).

One case per observable ``Then`` step, so a flow with N edges yields N cases that
each assert exactly one edge (AC-17: 10 flows => >= 50 cases, >= 5 per flow).
Every case keeps its trace ref (the SiteModel item id) and at least one
assertion; a scenario that lost its ``Then`` steps or its ``@trace`` tag is
rejected with a typed reason instead of producing an assert-less case (AC-13,
AC-16).

``persist_case_set`` is idempotent: story/scenario ids are derived from the
project and the SiteModel hash, so persisting the same set twice updates nothing
and raises nothing (D1/AC-19).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from app.generator import coverage as coverage_module
from app.generator.canonical import canonical_json, make_case_key, redact, sha256_hex
from app.generator.scenario import FeatureDoc, Scenario
from app.schemas.sop_models import Scenario as SopScenario
from app.schemas.sop_models import SopArtifact, Story, TestStep
from app.schemas.test_artifact import (
    Assertion,
    AssertionKind,
    CaseRejection,
    CaseSet,
    TestCaseArtifact,
)

MIN_CASES_PER_FLOW = 5
MAX_CASES = coverage_module.MAX_CASES
PAYLOAD_EVIDENCE_KEY = "assertions"


class MissingRequirementRefError(ValueError):
    """A scenario carries no ``@trace`` tag at all (AC-16)."""


class CaseRejected(ValueError):
    """A single scenario is refused; the rest of the set is still generated."""

    def __init__(self, code: str, scenario_id: str, detail: str = "") -> None:
        super().__init__(f"{code}: {scenario_id} {detail}".strip())
        self.code = code
        self.scenario_id = scenario_id
        self.detail = detail


@dataclass(frozen=True)
class _Emitted:
    case: TestCaseArtifact
    flow_id: str


def _field(obj: Any, name: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name)
    return getattr(obj, name, None)


def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _normalise(scenarios: Any) -> list[FeatureDoc]:
    if isinstance(scenarios, FeatureDoc):
        return [scenarios]
    return [doc for doc in scenarios or () if doc is not None]


def _tag_value(tags: Iterable[str], prefix: str) -> str:
    for tag in tags or ():
        text = str(tag)
        if text.startswith(prefix):
            return text[len(prefix) :]
    return ""


_NAMED_HINTS: tuple[tuple[str, AssertionKind], ...] = (
    ("equals:", "equals"),
    ("contains:", "contains"),
    ("visible:", "visible"),
    ("regex:", "regex"),
)
_VALUE_HINTS: tuple[tuple[str, AssertionKind], ...] = (
    ("status_code=", "status_code"),
    ("status=", "status"),
    ("count=", "count"),
)


def classify_then_assertion(then_step: Any, trace: str) -> Assertion:
    """Pure Then-step -> ``Assertion`` classifier (M-032 / F-109, DR-2).

    A reserved hint prefix selects the kind; anything else keeps the legacy
    rule (non-empty expected -> ``url``, else ``text``) byte-for-byte.
    """
    text = _clean(getattr(then_step, "expected", "") or "")
    element = _clean(getattr(then_step, "element_id", "") or "")
    target = element or trace
    for prefix, kind in _NAMED_HINTS:
        if text.startswith(prefix):
            rest = text[len(prefix) :].strip()
            # A malformed reserved hint keeps its kind: Assertion validation or
            # the renderer refuses it typed with 0 lines; never legacy fallback.
            return Assertion(kind=kind, target=target, expected=rest)
    if text.startswith("json_path="):
        body = text[len("json_path=") :]
        path, sep, value = body.partition("==")
        path_text, value_text = path.strip(), value.strip()
        if sep and path_text and value_text:
            return Assertion(kind="json_path", target=path_text, expected=value_text)
        return Assertion(
            kind="json_path",
            target=path_text if sep else (path_text or target),
            expected=value_text if sep else "",
        )
    for prefix, kind in _VALUE_HINTS:
        if text.startswith(prefix):
            rest = text[len(prefix) :].strip()
            return Assertion(kind=kind, target=target, expected=rest)
    resolved = text or _clean(getattr(then_step, "text", "") or "")
    return Assertion(kind="url" if text else "text", target=target, expected=resolved)


def _scenario_case(
    doc: FeatureDoc,
    scenario: Scenario,
    position: int,
    *,
    site_hash: str,
    trace: str,
) -> TestCaseArtifact:
    steps = list(scenario.steps)
    then_step = steps[position]
    prefix = steps[: position + 1]
    expected = _clean(then_step.expected) or _clean(then_step.text)
    signature = canonical_json([[_clean(step.keyword), _clean(step.text)] for step in prefix])
    case_key = make_case_key(
        site_hash=site_hash,
        flow_id=doc.flow_id,
        step_signature=signature,
        expected=expected,
    )
    target = _clean(then_step.element_id) or trace
    assertion = classify_then_assertion(then_step, trace)
    return TestCaseArtifact(
        case_id="case_" + case_key[:16],
        title=f"{doc.flow_id} — bước {position + 1}",
        objective=f"chứng minh bước {position + 1} của luồng {doc.flow_id}",
        test_type="functional",
        priority="High",
        steps=[
            TestStep(
                step_no=index + 1,
                action=_clean(step.text),
                input_data="",
                expected_result=_clean(step.expected) or _clean(step.text),
            )
            for index, step in enumerate(prefix)
        ],
        test_data={
            "scenario_id": scenario.scenario_id,
            "flow_id": doc.flow_id,
            "step_no": position + 1,
        },
        requirement_ref=target,
        assertions=[assertion],
        case_key=case_key,
        data_contract=_default_contract(doc, scenario),
    )


def _default_contract(doc: FeatureDoc, scenario: Any) -> dict[str, Any]:
    """AC-1: generation never leaves a case without a data decision.

    The scenario's mandatory ``@data:`` tag names the dataset kind; the persona
    is still open, so the case enters the set as ``CONTRACT_ONLY`` and the
    binding pass (or the reviewer) closes it. ``review_flag`` stays VERIFIED, so
    M-011's released projection is unchanged.
    """
    from app.schemas.test_data import DEFAULT_PROVIDER, DataContract, contract_dict

    dataset_kind = _tag_value(getattr(scenario, "tags", ()), "data:").strip() or "fixture"
    return contract_dict(
        DataContract(provider=DEFAULT_PROVIDER, dataset_kind=dataset_kind, status="CONTRACT_ONLY")
    )


def generate_cases(
    scenarios: Any,
    site_model: Mapping[str, Any],
    *,
    site_hash: str = "",
    binding: Any = None,
) -> CaseSet:
    """Turn scenario documents into a traceable, assertion-bearing case set."""
    docs = _normalise(scenarios)
    model = site_model or {}
    known = coverage_module.target_ids(model)
    project_id = _clean(model.get("project_id"))
    hash_value = _clean(site_hash) or _clean(model.get("site_hash"))
    cases: list[TestCaseArtifact] = []
    flows: list[str] = []
    per_flow: dict[str, int] = {}
    rejected: list[CaseRejection] = []
    seen: set[str] = set()
    dropped = 0

    for doc in docs:
        flow_id = _clean(doc.flow_id)
        if flow_id not in flows:
            flows.append(flow_id)
            per_flow.setdefault(flow_id, 0)
        for scenario in doc.scenarios:
            trace = _tag_value(scenario.tags, "trace:").strip()
            if not trace:
                raise MissingRequirementRefError(
                    f"scenario {scenario.scenario_id!r} has no @trace requirement ref"
                )
            if trace not in known:
                rejected.append(
                    CaseRejection(
                        code="dangling_ref",
                        scenario_id=scenario.scenario_id,
                        detail=f"@trace {trace!r} resolves to no SiteModel item",
                    )
                )
                continue
            positions = [
                index for index, step in enumerate(scenario.steps) if step.keyword == "Then"
            ]
            if not positions:
                rejected.append(
                    CaseRejection(
                        code="no_assertion",
                        scenario_id=scenario.scenario_id,
                        detail="scenario has no Then step to assert",
                    )
                )
                continue
            for position in positions:
                case = _scenario_case(
                    doc, scenario, position, site_hash=hash_value, trace=trace
                )
                if case.case_key in seen:
                    dropped += 1
                    continue
                seen.add(case.case_key)
                cases.append(case)
                per_flow[flow_id] = per_flow.get(flow_id, 0) + 1
                if len(cases) > MAX_CASES:
                    from app.generator.canonical import GenerationLimitExceeded

                    raise GenerationLimitExceeded(
                        f"{len(cases)} cases exceeds MAX_CASES={MAX_CASES}"
                    )

    shortfalls = [
        flow
        for flow, count in sorted(per_flow.items())
        if count < MIN_CASES_PER_FLOW
    ]
    case_set = CaseSet(
        project_id=project_id,
        site_hash=hash_value,
        cases=cases,
        per_flow_counts=per_flow,
        duplicates_dropped=dropped,
        rejected=rejected,
        shortfalls=shortfalls,
    )
    from app.data.binding import bind_case_set, status_counts

    case_set.data_contract_counts = status_counts(case_set.cases)
    if binding is not None:
        case_set = bind_case_set(case_set, binding)
    return case_set


def _story_id(project_id: str, site_hash: str) -> str:
    return "story_" + sha256_hex(f"{project_id}|{site_hash}")[:16]


def _redacted(case: TestCaseArtifact) -> TestCaseArtifact:
    """The persisted shape of a case: the same artifact with secrets masked (S3)."""
    return TestCaseArtifact.model_validate(redact(case.model_dump(mode="json")))


def _scenario_artifact_id(story_id: str, scenario_id: str) -> str:
    return "scn_" + sha256_hex(f"{story_id}|{scenario_id}")[:16]


def to_sop_artifact(
    case_set: CaseSet,
    *,
    project_id: str,
    story_id: str | None = None,
    scenario_id_for: Any = None,
) -> SopArtifact:
    """Project a case set onto the SOP Story -> Scenario -> TestCase tree.

    One story per generated set; one scenario per Gherkin scenario id.
    """
    story_key = story_id or _story_id(_clean(project_id), _clean(case_set.site_hash))
    scenarios: dict[str, list[TestCaseArtifact]] = {}
    scenario_titles: dict[str, str] = {}
    for raw_case in case_set.cases:
        case = _redacted(raw_case)
        test_data = case.test_data or {}
        flow_id = _clean(test_data.get("flow_id")) or "flow"
        scenario_key = _clean(test_data.get("scenario_id")) or flow_id
        mapped_override = scenario_id_for(scenario_key) if callable(scenario_id_for) else None
        mapped = str(mapped_override or _scenario_artifact_id(story_key, scenario_key))
        scenarios.setdefault(mapped, []).append(case)
        scenario_titles.setdefault(mapped, flow_id)
    story = Story(
        story_id=story_key,
        title=f"Generated cases for {story_key}",
        description=f"SiteModel generation for project {_clean(project_id)}",
        scenarios=[
            SopScenario(
                scenario_id=key,
                title=scenario_titles[key],
                test_cases=scenarios[key],
            )
            for key in sorted(scenarios)
        ],
    )
    return SopArtifact(
        sop_version="generated-v1",
        project_id=_clean(project_id),
        stories=[story],
    )


@dataclass(frozen=True)
class PersistSummary:
    inserted: int
    updated: int
    skipped: int


def render_case_json(case_set: CaseSet) -> str:
    """Deterministic ``cases/case_set.json``: the generated set as evidence."""
    payload = {
        "schema_version": 1,
        "project_id": case_set.project_id,
        "cases": [case.model_dump(mode="json") for case in case_set.cases],
        "per_flow_counts": case_set.per_flow_counts,
        "duplicates_dropped": case_set.duplicates_dropped,
        "rejected": [item.model_dump(mode="json") for item in case_set.rejected],
        "shortfalls": case_set.shortfalls,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def persist_case_set(repository: Any, case_set: CaseSet) -> PersistSummary:
    """Persist a case set without ever duplicating or re-INSERTing a row (AC-19).

    ``Repository.save_artifact`` forces ``binding_status`` to UNBOUND (D1); ids
    are content-derived, so a second persist of the same set finds every row
    present, updates the existing rows and inserts nothing.
    """
    project_id = _clean(case_set.project_id)
    tree = repository.load_tree(project_id) if project_id else {"stories": []}
    rows: dict[str, dict[str, Any]] = {
        str(row.get("id")): row
        for story in tree.get("stories") or []
        for scenario in story.get("scenarios") or []
        for row in scenario.get("cases") or []
    }
    existing = set(rows)
    new_cases = [case for case in case_set.cases if case.case_id not in existing]
    skipped = len(case_set.cases) - len(new_cases)
    inserted = 0
    if new_cases:
        artifact = to_sop_artifact(
            CaseSet(
                project_id=project_id,
                site_hash=case_set.site_hash,
                cases=new_cases,
                per_flow_counts=case_set.per_flow_counts,
            ),
            project_id=project_id,
        )
        summary = repository.save_artifact(artifact)
        inserted = int(summary.cases)
    updated = 0
    for case in case_set.cases:
        if case.case_id in existing:
            stored = rows[case.case_id] or {}
            keep_bound = str(stored.get("binding_status") or "") == "BOUND"
            payload = redact(case.model_dump(mode="json"))
            if keep_bound:
                payload["binding_status"] = "BOUND"
                payload["script_path"] = stored.get("script_path")
            repository.update_case_binding(
                case.case_id,
                payload=payload,
                binding_status="BOUND" if keep_bound else case.binding_status,
                script_path=(
                    stored.get("script_path") if keep_bound else case.script_path
                ),
            )
            updated += 1
    return PersistSummary(inserted=inserted, updated=updated, skipped=skipped)
