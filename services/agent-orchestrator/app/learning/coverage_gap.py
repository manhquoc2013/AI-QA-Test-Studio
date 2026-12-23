"""Coverage-gap case synthesis (M-035 / F-114).

Consumes ``build_coverage_matrix(...).missing()`` (M-011 / F-036), asks the
``test_architect`` role through :class:`AgentRuntime` for one draft case per
target, validates the draft against the target, persists it UNBOUND through
``persist_case_set`` and rebuilds once to report the new coverage.
"""
from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.generator.case import persist_case_set
from app.generator.coverage import build_coverage_matrix, CoverageMatrix
from app.generator.scenario import generate_scenarios
from app.learning.guidance import apply_guidance, guidance_block
from app.learning.settings import is_learning_enabled
from app.schemas.test_artifact import CaseSet, TestCaseArtifact
from app.security.secret_masker import mask_value

GAP_PRIORITY: dict[str, int] = {
    "flow_rule": 0,
    "field_rule": 1,
    "edge": 2,
    "api_op": 3,
}
MAX_ROUNDS = 1

GAP_SYSTEM_PROMPT = (
    "You close one requirement coverage gap for a QA test suite. "
    "Return JSON {\"cases\": [TestCaseArtifact, ...]} with exactly one case for "
    "the target requirement_ref, carrying at least one assertion. "
    "Never invent secret values; redact anything sensitive."
)


class GapDraftSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cases: list[TestCaseArtifact] = Field(default_factory=list)


def _payload(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("payload_json")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except Exception:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _scenarios_for(model: dict[str, Any]) -> list[Any]:
    out: list[Any] = []
    for flow in model.get("flows") or []:
        try:
            out.append(generate_scenarios(flow, model))
        except Exception:
            continue
    return out


def _scenario_ids(scenarios: list[Any]) -> set[str]:
    ids: set[str] = set()
    for doc in scenarios:
        for scenario in getattr(doc, "scenarios", None) or ():
            sid = getattr(scenario, "scenario_id", None)
            if sid:
                ids.add(str(sid))
        if isinstance(doc, dict):
            for scenario in doc.get("scenarios") or []:
                sid = scenario.get("scenario_id") if isinstance(scenario, dict) else None
                if sid:
                    ids.add(str(sid))
    return ids


def rebuild_matrix(
    connection: Any, repository: Any, project_id: str
) -> CoverageMatrix | None:
    """Rebuild the coverage matrix from the latest SiteModel + stored cases."""
    from app.explorer.store import SiteModelStore

    raw_model = SiteModelStore(connection).latest(project_id)
    if not raw_model:
        return None
    # Mask secrets on both sides of the join so a stored (redacted) case still
    # matches the requirement id derived from a SiteModel carrying a secret.
    model = mask_value(raw_model)
    scenarios = _scenarios_for(model)
    cases: list[dict[str, Any]] = []
    for row in repository.list_project_test_cases(project_id):
        payload = _payload(row)
        cases.append(
            mask_value(
                {
                    "case_id": row.get("id") or payload.get("case_id"),
                    "requirement_ref": payload.get("requirement_ref")
                    or row.get("requirement_ref"),
                    "assertions": payload.get("assertions") or [],
                    "test_data": payload.get("test_data") or {},
                }
            )
        )
    return build_coverage_matrix(model, scenarios=scenarios, cases=cases)


def _missing_counts(matrix: CoverageMatrix) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in matrix.missing():
        counts[row.kind] = counts.get(row.kind, 0) + 1
    return counts


def _empty_result(status: str, project_id: str, coverage: str = "0.0000") -> dict[str, Any]:
    return {
        "status": status,
        "project_id": project_id,
        "coverage_before": coverage,
        "coverage_after": coverage,
        "synthesized": {},
        "still_missing": {},
        "targets": [],
        "llm_calls": 0,
    }


def synthesize_coverage_gaps(
    connection: Any,
    settings: Any,
    repository: Any,
    llm_factory: Any = None,
    *,
    project_id: str,
    max_targets: int = 10,
) -> dict[str, Any]:
    """Synthesize missing coverage targets for one project (F-114)."""
    if (
        not isinstance(max_targets, int)
        or isinstance(max_targets, bool)
        or max_targets < 1
    ):
        raise ValueError("max_targets must be a positive integer")
    if not is_learning_enabled(settings, project_id=project_id):
        return mask_value(_empty_result("disabled", project_id))

    matrix_before = rebuild_matrix(connection, repository, project_id)
    if matrix_before is None:
        return mask_value(_empty_result("no_site_model", project_id))
    coverage_before = matrix_before.coverage_pct
    if not matrix_before.rows:
        return mask_value(_empty_result("no_targets", project_id, coverage_before))
    missing = sorted(
        matrix_before.missing(),
        key=lambda row: (
            GAP_PRIORITY.get(row.kind, 99),
            row.item_id,
        ),
    )
    if not missing:
        result = _empty_result("no_gaps", project_id, coverage_before)
        result["still_missing"] = _missing_counts(matrix_before)
        return mask_value(result)

    targets_in = missing[:max_targets]
    from app.explorer.store import SiteModelStore

    model = mask_value(SiteModelStore(connection).latest(project_id) or {})
    site_hash = str(model.get("site_hash") or "")
    scenarios = _scenarios_for(model)
    allowed_scenarios = _scenario_ids(scenarios)
    context_json = json.dumps(model, ensure_ascii=False, sort_keys=True, default=str)

    factory = llm_factory
    if factory is None:
        from app.llm.factory import LLMFactory

        factory = LLMFactory(settings, scope="project", scope_id=project_id)

    targets_out: list[dict[str, Any]] = []
    synthesized: dict[str, int] = {}
    llm_calls = 0
    for row in targets_in:
        kind = row.kind
        item_id = row.item_id
        entry: dict[str, Any] = {
            "kind": kind,
            "item_id": item_id,
            "status": "still_missing",
            "case_ids": [],
        }
        try:
            baseline_user = (
                f"Synthesize one regression case for coverage gap.\n"
                f"target_kind: {kind}\n"
                f"target_item_id: {item_id}\n"
                f"site_model_context: {context_json}\n"
                "Return JSON {\"cases\": [...]}."
            )
            try:
                block = guidance_block(
                    connection,
                    settings,
                    project_id=project_id,
                    query=f"{item_id} {kind}",
                )
            except Exception:
                block = ""
            user_prompt = apply_guidance(baseline_user, block)
            runtime = factory.runtime_for("test_architect", project_id=project_id)
            llm_calls += 1
            parsed = runtime.run_step(
                step_key=f"learning:gap:{project_id}:{site_hash}:{item_id}",
                system=GAP_SYSTEM_PROMPT,
                user=user_prompt,
                schema=GapDraftSet,
            )
            if isinstance(parsed, dict):
                drafts = GapDraftSet.model_validate(parsed).cases
            else:
                drafts = list(getattr(parsed, "cases", []) or [])
            accepted: list[TestCaseArtifact] = []
            for case in drafts:
                if str(mask_value(str(case.requirement_ref))) != item_id:
                    continue
                if not case.assertions:
                    continue
                test_data = case.test_data if isinstance(case.test_data, dict) else {}
                scenario_id = test_data.get("scenario_id")
                if scenario_id and str(scenario_id) not in allowed_scenarios:
                    continue
                accepted.append(case)
            if not accepted:
                entry["status"] = "error"
                entry["error"] = {
                    "code": "invalid_gap_case",
                    "message": "model returned no valid case for the target",
                }
            else:
                case_ids: list[str] = []
                for case in accepted:
                    try:
                        masked_case = TestCaseArtifact.model_validate(
                            mask_value(case.model_dump(mode="json"))
                        )
                        persist_case_set(
                            repository,
                            CaseSet(
                                project_id=project_id,
                                site_hash=site_hash,
                                cases=[masked_case],
                                per_flow_counts={},
                            ),
                        )
                    except Exception as exc:
                        entry["status"] = "error"
                        entry["error"] = {
                            "code": "persist_failed",
                            "message": str(exc),
                        }
                        break
                    case_ids.append(str(masked_case.case_id))
                    synthesized[kind] = synthesized.get(kind, 0) + 1
                else:
                    entry["case_ids"] = case_ids
                    entry["status"] = "covered"
        except Exception as exc:
            entry["status"] = "error"
            entry["error"] = {"code": "llm_error", "message": str(exc)}
        targets_out.append(entry)

    matrix_after = rebuild_matrix(connection, repository, project_id) or matrix_before
    after_rows = {(row.kind, row.item_id): row for row in matrix_after.rows}
    for entry in targets_out:
        if entry["status"] == "error":
            entry["case_ids"] = []
            continue
        after_row = after_rows.get((entry["kind"], entry["item_id"]))
        if after_row is not None and after_row.status == "COVERED":
            entry["status"] = "covered"
        else:
            entry["status"] = "still_missing"

    result = {
        "status": "ok",
        "project_id": project_id,
        "coverage_before": coverage_before,
        "coverage_after": matrix_after.coverage_pct,
        "synthesized": synthesized,
        "still_missing": _missing_counts(matrix_after),
        "targets": targets_out,
        "llm_calls": llm_calls,
    }
    return mask_value(result)


__all__ = [
    "GAP_PRIORITY",
    "GAP_SYSTEM_PROMPT",
    "GapDraftSet",
    "MAX_ROUNDS",
    "rebuild_matrix",
    "synthesize_coverage_gaps",
]
