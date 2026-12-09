"""M-011 artifact generation: SiteModel -> coverage, Gherkin, cases, scripts, API tests.

:func:`generate_all` is the whole LLM-free chain the ``TestArchitect`` hook calls
(design D5): it reads one SiteModel and writes every artifact through
``canonical.write_if_changed``, so a regeneration is byte-identical and nothing
escapes the artifact root. It never reaches for a model or a runtime.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from app.generator.api_test import (
    ApiTestSet,
    BindReport,
    compute_bind_report,
    generate_api_tests,
    render_bind_report,
)
from app.generator.canonical import (
    ArtifactPathError,
    GenerationLimitExceeded,
    safe_segment,
    write_if_changed,
)
from app.generator.case import CaseSet, generate_cases, persist_case_set, render_case_json
from app.generator.coverage import CoverageMatrix, build_coverage_matrix, render_coverage_json
from app.generator.scenario import generate_scenarios, render
from app.generator.script import BoundScript, write_bound_script

__all__ = [
    "ArtifactPathError",
    "GenerationLimitExceeded",
    "GenerationResult",
    "generate_all",
    "persist_case_set",
]

PAGE_CLASS = "GeneratedPage"
PAGE_MODULE = "generated_page"


@dataclass(frozen=True)
class GenerationResult:
    project_id: str
    site_hash: str
    artifact_root: Path
    coverage: CoverageMatrix
    case_set: CaseSet
    scripts: tuple[BoundScript, ...] = ()
    api_set: ApiTestSet | None = None
    bind_report: BindReport | None = None
    written: tuple[str, ...] = field(default=())


def generate_all(
    site_model: Mapping[str, Any],
    *,
    project_id: str,
    artifact_root: Any,
) -> GenerationResult:
    """Run the full generation chain into ``artifact_root`` (idempotent)."""
    model = site_model or {}
    root = Path(artifact_root)
    flows = sorted(
        list(model.get("flows") or ()), key=lambda flow: str(flow.get("name") or "")
    )
    docs = [generate_scenarios(flow, model) for flow in flows]
    case_set = generate_cases(docs, model, site_hash=str(model.get("site_hash") or ""))
    matrix = build_coverage_matrix(model, scenarios=docs, cases=case_set.cases)

    written: list[str] = []

    def _write(relative: str, text: str) -> None:
        if write_if_changed(root, relative, text):
            written.append(relative)

    _write("coverage.json", render_coverage_json(matrix))
    for doc in docs:
        _write(f"features/{safe_segment(doc.flow_id)}.feature", render(doc))
    _write("cases/case_set.json", render_case_json(case_set))

    scripts: list[BoundScript] = []
    for case in case_set.cases:
        test_data = case.test_data or {}
        flow_id = str(test_data.get("flow_id") or "flow")
        scripts.append(
            write_bound_script(
                case,
                root=root,
                flow_id=flow_id,
                page_class=PAGE_CLASS,
                page_module=PAGE_MODULE,
            )
        )

    api_set = generate_api_tests(model)
    for api_case in api_set.cases:
        _write(f"api/test_{safe_segment(api_case.op_key, max_len=48)}.py", api_case.source)

    report = compute_bind_report(case_set.cases, scripts, api_set, model)
    _write("bind_report.json", render_bind_report(report))

    return GenerationResult(
        project_id=str(project_id),
        site_hash=str(model.get("site_hash") or ""),
        artifact_root=root,
        coverage=matrix,
        case_set=case_set,
        scripts=tuple(scripts),
        api_set=api_set,
        bind_report=report,
        written=tuple(written),
    )
