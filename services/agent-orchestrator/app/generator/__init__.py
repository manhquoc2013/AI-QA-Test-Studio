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
from app.browser.pom_codegen import generate_page_object, identifier, page_object_class
from app.generator.canonical import (
    ArtifactPathError,
    GenerationLimitExceeded,
    safe_segment,
    write_if_changed,
)
from app.generator.case import CaseSet, generate_cases, persist_case_set, render_case_json
from app.generator.coverage import (
    CoverageMatrix,
    GAP_FILE,
    build_coverage_matrix,
    check_volume,
    export_gaps,
    render_coverage_json,
    write_gaps_json,
)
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


def page_name_for(flow_id: str) -> str:
    """The page name both the emitter and the importer derive the class from (B3)."""
    return f"{flow_id} page"


def page_module_for(flow_id: str) -> str:
    """The emitted page-object module for one flow: ``pages/<flow>_page.py``.

    ``identifier`` makes the written stem equal to what a generated script
    imports, so a flow id that folds to a leading digit or a hyphen still binds.
    """
    return identifier(f"{safe_segment(flow_id, max_len=40)}_page", fallback=PAGE_MODULE)


def page_class_for(flow_id: str) -> str:
    """The class the emitted page object declares for ``flow_id`` (B3).

    Derived with the emitter's own function over the identical page name, so the
    imported class can never drift from the declared one.
    """
    return page_object_class(page_name_for(flow_id), fallback=PAGE_CLASS)


def flow_locators(model: Mapping[str, Any], flow: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every element on the flow's pages, as ``generate_page_object`` locators."""
    flow_name = str(flow.get("name") or "")
    urls: set[str] = set()
    for edge in model.get("flow_edges") or ():
        if str(edge.get("flow_name") or "") == flow_name:
            urls.add(str(edge.get("from_url") or ""))
            urls.add(str(edge.get("to_url") or ""))
    locators: list[dict[str, Any]] = []
    seen: set[str] = set()
    for element in model.get("elements") or ():
        if urls and str(element.get("page_url") or "") not in urls:
            continue
        label = str(element.get("name") or "") or str(element.get("role") or "")
        attribute = identifier(label, fallback="element")
        if attribute in seen:
            continue
        seen.add(attribute)
        locators.append(
            {
                "locator_name": attribute,
                "role": element.get("role"),
                "name": element.get("name"),
            }
        )
    return locators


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
    extensions: Any = None,
    extensions_root: Any = None,
    extensions_audit: Any = None,
    extensions_store: Any = None,
) -> GenerationResult:
    """Run the full generation chain into ``artifact_root`` (idempotent).

    Extension seams (ACT-1/POST-RUN, every parameter defaulted so existing callers
    are unchanged): the tree is armed once per process (``extensions`` wins, else
    ``extensions_root``, else ``QA_EXTENSIONS_ROOT``/``<app-data>/extensions``,
    audited through ``extensions_audit`` or a repository this call opens), the
    ``after_generate`` gate runs over the artifacts, and the load report is filed
    as post-run provenance. With no tree the chain is byte-identical to M-011.
    """
    model = site_model or {}
    check_volume(model)  # refuse an oversized model before the O(flows x elements) expansion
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

    page_targets: dict[str, tuple[str, str]] = {}
    for flow in flows:
        flow_id = str(flow.get("name") or "flow")
        page_name = page_name_for(flow_id)
        module = page_module_for(flow_id)
        page_targets[flow_id] = (page_class_for(flow_id), module)
        _write(
            f"pages/{module}.py",
            generate_page_object(
                page_name,
                flow_locators(model, flow),
                url=str(flow.get("entry_url") or model.get("entry_url") or ""),
            ),
        )

    scripts: list[BoundScript] = []
    for case in case_set.cases:
        test_data = case.test_data or {}
        flow_id = str(test_data.get("flow_id") or "flow")
        page_class, page_module = page_targets.get(flow_id, (PAGE_CLASS, PAGE_MODULE))
        scripts.append(
            write_bound_script(
                case,
                root=root,
                flow_id=flow_id,
                page_class=page_class,
                page_module=page_module,
            )
        )

    api_set = generate_api_tests(model)
    for api_case in api_set.cases:
        _write(f"api/test_{safe_segment(api_case.op_key, max_len=48)}.py", api_case.source)

    gap_entries = export_gaps(
        model,
        scenarios=docs,
        cases=case_set.cases,
        api_cases=api_set.cases,
    )
    if write_gaps_json(root, gap_entries):
        written.append(GAP_FILE)

    report = compute_bind_report(case_set.cases, scripts, api_set, model)
    _write("bind_report.json", render_bind_report(report))

    result = GenerationResult(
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
    # M-014 / ADR-013 D9: the rule gate runs at the tail of generation, BEFORE
    # M-013 executes this result. No active extension set => no-op, so the
    # artifact tree and the return value stay byte-identical for M-011/M-013.
    from app.extensions import hooks as extension_hooks

    active = extensions
    if active is None:
        active = extension_hooks.ensure_loaded(
            root=extensions_root, audit=extensions_audit
        )
    extension_hooks.after_generate(active, result)
    extension_hooks.post_run_after_generate(active, result, extensions_store)
    return result
