"""API tests + traceability (M-011 / F-040, design D2).

Three outputs:

* :func:`generate_api_tests` — one ``httpx`` pytest file per SiteModel api_op.
  The base URL is read from ``os.environ["QA_API_BASE_URL"]`` only, never
  hardcoded, and an op without a response schema still asserts its status (and
  is listed in ``schema_unavailable`` so the gap is visible).
* :func:`build_trace_index` — every case's ``requirement_ref`` resolved against
  the SiteModel; anything that resolves nowhere is ``dangling``, never silently
  counted.
* :func:`compute_bind_report` — the D2 bind ratio (the fraction of cases with a
  skip-free, assertion-complete script) that the module release gate reads.
"""
from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from app.browser.pom_codegen import identifier
from app.generator import coverage as coverage_module
from app.generator.canonical import GenerationLimitExceeded, redact

BASE_URL_ENV = "QA_API_BASE_URL"
MAX_API_OPS = 500
BIND_THRESHOLD = 0.95

_PY_TYPE = {
    "string": "str",
    "boolean": "bool",
    "number": "(int, float)",
    "integer": "int",
    "array": "list",
    "object": "dict",
}


@dataclass(frozen=True)
class ApiTestCase:
    op_key: str
    method: str
    path: str
    expected_status: int
    has_schema: bool
    source: str


@dataclass(frozen=True)
class ApiTestSet:
    cases: tuple[ApiTestCase, ...] = ()
    schema_unavailable: tuple[str, ...] = ()


@dataclass(frozen=True)
class TraceEntry:
    case_id: str
    case_key: str
    requirement_ref: str


@dataclass(frozen=True)
class TraceIndex:
    entries: tuple[TraceEntry, ...] = ()
    dangling: tuple[TraceEntry, ...] = ()


@dataclass(frozen=True)
class BindReport:
    total_cases: int
    bound_cases: int
    ratio: str
    passes: bool
    threshold: float = BIND_THRESHOLD
    unbound: tuple[dict[str, str], ...] = ()
    dangling: tuple[dict[str, str], ...] = ()


def _field(obj: Any, name: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name)
    return getattr(obj, name, None)


def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _method(op: Mapping[str, Any]) -> str:
    return (_clean(op.get("method")) or "GET").upper()


def _path(op: Mapping[str, Any]) -> str:
    return _clean(op.get("path_template") or op.get("path")) or "/"


def _statuses(op: Mapping[str, Any]) -> list[int]:
    values: list[int] = []
    for item in op.get("statuses") or ():
        try:
            values.append(int(item))
        except (TypeError, ValueError):
            continue
    return values or [200]


def _resolve_ref(root: Any, ref: str) -> Any:
    """Resolve a local JSON pointer such as ``#/$defs/User`` against ``root``."""
    if not isinstance(ref, str) or not ref.startswith("#"):
        return None
    pointer = ref[1:]
    if pointer == "":
        return root
    if pointer.startswith("/"):
        pointer = pointer[1:]
    node = root
    for raw_token in pointer.split("/"):
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if isinstance(node, Mapping) and token in node:
            node = node[token]
        elif isinstance(node, list) and token.isdigit() and int(token) < len(node):
            node = node[int(token)]
        else:
            return None
    return node


def _follow_ref(schema: Any, root: Any, depth: int = 0) -> Any:
    """Follow a local ``$ref`` chain; stops on a cycle or the depth bound."""
    current = schema
    seen: set[str] = set()
    while isinstance(current, Mapping) and isinstance(current.get("$ref"), str):
        ref = current["$ref"].strip()
        if not ref or ref in seen or depth >= 16:
            return current
        target = _resolve_ref(root, ref)
        if target is None:
            return current
        seen.add(ref)
        current = target
        depth += 1
    return current


def _schema_asserts(
    schema: Any, target: str, *, root: Any = None, _depth: int = 0
) -> list[str]:
    if root is None:
        root = schema
    if _depth > 16:
        return []
    if isinstance(schema, bool):
        # JSON Schema boolean schema: True accepts anything, False rejects all.
        return [] if schema else [f"assert False, {target!r} + ' is forbidden by schema'"]
    if isinstance(schema, str):
        python_type = _PY_TYPE.get(_clean(schema))
        return [f"assert isinstance({target}, {python_type})"] if python_type else []
    if not isinstance(schema, Mapping):
        return []
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.strip():
        ref_text = ref.strip()
        resolved = _resolve_ref(root, ref_text)
        if resolved is None:
            return [f"assert {target} is not None  # unresolved $ref {ref_text!r}"]
        return _schema_asserts(resolved, target, root=root, _depth=_depth + 1)
    lines: list[str] = []
    kind = _clean(schema.get("type"))
    if kind == "object":
        lines.append(f"assert isinstance({target}, dict)")
        required = schema.get("required")
        if isinstance(required, str):
            required = [required]
        elif not isinstance(required, (list, tuple, set)):
            required = []
        for key in required:
            key_text = _clean(key)
            if key_text:
                lines.append(f"assert {key_text!r} in {target}")
        properties = schema.get("properties")
        if isinstance(properties, Mapping):
            for key, sub in properties.items():
                key_text = _clean(key)
                if not key_text:
                    continue
                resolved_sub = _follow_ref(sub, root, _depth + 1)
                if isinstance(resolved_sub, bool):
                    if resolved_sub is False:
                        lines.append(f"assert {key_text!r} not in {target}")
                    continue
                if isinstance(resolved_sub, str):
                    python_type = _PY_TYPE.get(_clean(resolved_sub))
                elif isinstance(resolved_sub, Mapping):
                    python_type = _PY_TYPE.get(_clean(resolved_sub.get("type")))
                else:
                    python_type = None
                if not python_type:
                    continue
                lines.append(f"if {key_text!r} in {target}:")
                lines.append(f"    assert isinstance({target}[{key_text!r}], {python_type})")
    elif kind in _PY_TYPE:
        lines.append(f"assert isinstance({target}, {_PY_TYPE[kind]})")
    return lines


def render_api_test_file(op: Mapping[str, Any], *, base_url_env: str = BASE_URL_ENV) -> str:
    """Render one pytest module for one api_op; every value is ``repr``-escaped."""
    method = _method(op)
    path = _path(op)
    statuses = _statuses(op)
    schema = op.get("response_schema")
    function_name = "test_" + identifier(f"{method}_{path}", fallback="api_op")
    header = (
        f"Generated by M-011 artifact generation for {method} {path}. "
        "Base URL comes from the environment; the case fails on a wrong status or schema."
    )
    status_tuple = "(" + ", ".join(str(item) for item in statuses) + ("," if len(statuses) == 1 else "") + ")"
    lines = [
        f"{header!r}",
        "",
        "import os",
        "",
        "import httpx",
        "",
        "",
        f"def {function_name}() -> None:",
        f'    base_url = os.environ[{base_url_env!r}]',
        "    with httpx.Client(base_url=base_url, timeout=30.0) as client:",
        f"        response = client.request({method!r}, {path!r})",
        f"    assert response.status_code in {status_tuple}",
        "    payload = response.json()",
    ]
    schema_lines = _schema_asserts(schema, "payload")
    if schema_lines:
        lines += ["    " + line for line in schema_lines]
    else:
        lines.append("    # no response schema on the SiteModel: the status assert is the whole oracle")
    source = "\n".join(lines) + "\n"
    ast.parse(source)
    return source


def generate_api_tests(
    site_model: Mapping[str, Any], *, base_url_env: str = BASE_URL_ENV
) -> ApiTestSet:
    """One API case per api_op plus the list of schema-less ops (AC-27)."""
    ops = list((site_model or {}).get("api_ops") or ())
    if len(ops) > MAX_API_OPS:
        raise GenerationLimitExceeded(f"{len(ops)} api ops exceeds MAX_API_OPS={MAX_API_OPS}")
    cases: list[ApiTestCase] = []
    unavailable: list[str] = []
    for op in sorted(ops, key=lambda item: (_method(item), _path(item))):
        op_key = coverage_module.api_item_id(op)
        has_schema = bool(op.get("response_schema"))
        if not has_schema:
            unavailable.append(op_key)
        cases.append(
            ApiTestCase(
                op_key=op_key,
                method=_method(op),
                path=_path(op),
                expected_status=_statuses(op)[0],
                has_schema=has_schema,
                source=render_api_test_file(op, base_url_env=base_url_env),
            )
        )
    return ApiTestSet(cases=tuple(cases), schema_unavailable=tuple(unavailable))


def build_trace_index(cases: Iterable[Any], site_model: Mapping[str, Any]) -> TraceIndex:
    """Resolve every case's requirement ref; unresolvable refs are ``dangling``."""
    known = coverage_module.target_ids(site_model or {})
    entries: list[TraceEntry] = []
    dangling: list[TraceEntry] = []
    for case in cases or ():
        entry = TraceEntry(
            case_id=_clean(_field(case, "case_id")),
            case_key=_clean(_field(case, "case_key")),
            requirement_ref=_clean(_field(case, "requirement_ref")),
        )
        entries.append(entry)
        if entry.requirement_ref not in known:
            dangling.append(entry)
    return TraceIndex(entries=tuple(entries), dangling=tuple(dangling))


def compute_bind_report(
    cases: Iterable[Any],
    scripts: Iterable[Any],
    api_set: ApiTestSet | None,
    site_model: Mapping[str, Any],
) -> BindReport:
    """Bind ratio = cases holding a skip-free script whose assert count covers them.

    A case is bound when a script exists for its ``case_key`` with zero
    ``pytest.skip`` calls, at least as many asserts as assertions, a non-empty
    assertion list and a requirement ref that resolves to a SiteModel item.
    """
    case_list = list(cases or ())
    index: dict[str, Any] = {}
    for script in scripts or ():
        key = _clean(_field(script, "case_key"))
        if key:
            index[key] = script
    known = coverage_module.target_ids(site_model or {})
    unbound: list[dict[str, str]] = []
    bound = 0
    for case in case_list:
        case_key = _clean(_field(case, "case_key"))
        assertions = list(_field(case, "assertions") or ())
        reason = ""
        script = index.get(case_key)
        if _clean(_field(case, "requirement_ref")) not in known:
            reason = "dangling_requirement_ref"
        elif not assertions:
            reason = "no_assertion"
        elif script is None:
            reason = "no_script"
        elif int(_field(script, "skip_count") or 0):
            reason = "unbound_skip"
        elif int(_field(script, "assert_count") or 0) < len(assertions):
            reason = "assertion_shortfall"
        if reason:
            unbound.append(
                {
                    "case_id": _clean(_field(case, "case_id")),
                    "case_key": case_key,
                    "reason": reason,
                }
            )
        else:
            bound += 1
    total = len(case_list)
    ratio = f"{(bound / total):.4f}" if total else "0.0000"
    dangling = [
        {"case_id": item.case_id, "requirement_ref": item.requirement_ref}
        for item in build_trace_index(case_list, site_model).dangling
    ]
    return BindReport(
        total_cases=total,
        bound_cases=bound,
        ratio=ratio,
        passes=bool(total) and (bound / total) >= BIND_THRESHOLD,
        threshold=BIND_THRESHOLD,
        unbound=tuple(unbound),
        dangling=tuple(dangling),
    )


def render_bind_report(report: BindReport) -> str:
    """Deterministic ``bind_report.json`` payload (secrets already masked)."""
    payload = redact(
        {
            "schema_version": 1,
            "total_cases": report.total_cases,
            "bound_cases": report.bound_cases,
            "ratio": report.ratio,
            "threshold": report.threshold,
            "passes": report.passes,
            "unbound": list(report.unbound),
            "dangling": list(report.dangling),
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
