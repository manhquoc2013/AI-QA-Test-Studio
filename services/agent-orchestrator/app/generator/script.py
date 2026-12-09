"""Bound script codegen: case assertions -> a runnable Playwright test (M-011 / F-039).

The script leaves through :func:`app.generator.canonical.write_if_changed`, so
containment is re-checked on every write and an identical regeneration leaves the
file (and its mtime) untouched. A case that would emit ``pytest.skip`` is
refused — BOUND means zero skips (AC-24).

The source itself comes from the shared M-006 emitter
(:func:`app.browser.pom_codegen.generate_test_file`) with the ``assertions``
branch appended by this module's work order, so escaping and the
injected-node check live in exactly one place (D6).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.browser.pom_codegen import SourceInjectionError, generate_test_file
from app.generator.canonical import ArtifactPathError, safe_segment, write_if_changed

__all__ = [
    "BoundScript",
    "SourceInjectionError",
    "UnboundCaseError",
    "generate_test_source",
    "write_bound_script",
]


class UnboundCaseError(ValueError):
    """A BOUND case produced a skeleton with ``pytest.skip`` (AC-24)."""


@dataclass(frozen=True)
class BoundScript:
    path: Path
    source: str
    skip_count: int
    assert_count: int
    case_key: str


def _field(obj: Any, name: str) -> Any:
    if isinstance(obj, dict):
        return obj.get(name)
    return getattr(obj, name, None)


def generate_test_source(case: Any, *, page_class: str, page_module: str) -> str:
    """Render the test module for one case without touching the filesystem."""
    steps = [str(_field(step, "action") or "") for step in _field(case, "steps") or ()]
    return generate_test_file(
        str(_field(case, "case_id") or "case"),
        str(_field(case, "title") or ""),
        page_class,
        page_module,
        steps,
        assertions=list(_field(case, "assertions") or ()),
    )


def write_bound_script(
    case: Any,
    *,
    root: Any,
    flow_id: str,
    page_class: str,
    page_module: str,
) -> BoundScript:
    """Write one bound script under ``root`` and report what it carries."""
    source = generate_test_source(case, page_class=page_class, page_module=page_module)
    skip_count = source.count("pytest.skip(")
    assert_count = source.count("    assert ")
    if skip_count:
        raise UnboundCaseError(
            f"case {_field(case, 'case_id')!r} emitted {skip_count} pytest.skip call(s)"
        )
    case_key = str(_field(case, "case_key") or _field(case, "case_id") or "case")
    relative = (
        f"tests/generated/{safe_segment(flow_id)}/test_{safe_segment(case_key, max_len=48)}.py"
    )
    write_if_changed(root, relative, source)
    path = (Path(root).resolve() / relative).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ArtifactPathError(f"bound script {relative!r} escapes {str(root)!r}")
    return BoundScript(
        path=path,
        source=source,
        skip_count=skip_count,
        assert_count=assert_count,
        case_key=case_key,
    )
