"""Shared assertion library (M-032 / F-109, design DR-2).

One seam for both code generators: ``ASSERTION_RENDERERS[(family, kind)]`` is
the single kind matrix, ``validate_expected`` is the single value validator,
and refusals are typed (:class:`AssertionUnsupportedError` /
:class:`AssertionValueError`) so a bad kind or value rejects before a single
line of code is emitted. Generated values always go through ``repr``;
submitted expected/target text never lands unescaped in emitted source.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Mapping

MAX_REGEX_CHARS = 1024
MAX_JSON_PATH_DEPTH = 16
MAX_SCHEMA_DEPTH = 16

BROWSER_KINDS: tuple[str, ...] = (
    "visible",
    "text",
    "url",
    "equals",
    "contains",
    "regex",
    "count",
)
API_KINDS: tuple[str, ...] = (
    "status",
    "status_code",
    "equals",
    "contains",
    "regex",
    "json_path",
    "count",
    "schema",
)

_COUNT_RE = re.compile(r"[0-9]+")
_STATUS_RE = re.compile(r"[0-9]{3}")
_JSON_PATH_SEGMENT = re.compile(r"^[A-Za-z0-9_\-]+(\[[0-9]+\])*$|^\[[0-9]+\]$")

_PY_TYPE = {
    "string": "str",
    "boolean": "bool",
    "number": "(int, float)",
    "integer": "int",
    "array": "list",
    "object": "dict",
}


class AssertionUnsupportedError(ValueError):
    """The assertion kind has no renderer for the target family."""

    code = "assertion_kind_unsupported_for_target"

    def __init__(self, kind: str, family: str) -> None:
        self.kind = str(kind)
        self.family = str(family)
        self.code = "assertion_kind_unsupported_for_target"
        super().__init__("assertion kind is not supported for this target family")


class AssertionValueError(ValueError):
    """The assertion's expected value (or target path) fails kind validation."""

    code = "assertion_expected_invalid"

    def __init__(self, kind: str, family: str | None = None) -> None:
        self.kind = str(kind)
        self.family = family
        self.code = "assertion_expected_invalid"
        super().__init__("assertion expected value is invalid for this kind")


# -- value validation ---------------------------------------------------------
def _validate_json_path(kind: str, path: str, family: str | None) -> None:
    text = str(path)
    if not text or len(text) > 256:
        raise AssertionValueError(kind, family)
    segments = text.split(".")
    if len(segments) > MAX_JSON_PATH_DEPTH:
        raise AssertionValueError(kind, family)
    for segment in segments:
        if not segment or "__" in segment or not _JSON_PATH_SEGMENT.match(segment):
            raise AssertionValueError(kind, family)


def validate_expected(kind: str, expected: str, *, family: str | None = None) -> str:
    """Validate ``expected`` for ``kind``; return it unchanged when valid."""
    text = "" if expected is None else str(expected)
    if kind == "count":
        if not _COUNT_RE.fullmatch(text):
            raise AssertionValueError(kind, family)
        return text
    if kind in ("status", "status_code"):
        if not _STATUS_RE.fullmatch(text) or not 100 <= int(text) <= 599:
            raise AssertionValueError(kind, family)
        return text
    if kind == "regex":
        if not text or len(text) > MAX_REGEX_CHARS:
            raise AssertionValueError(kind, family)
        try:
            re.compile(text)
        except re.error:
            raise AssertionValueError(kind, family) from None
        return text
    if kind == "json_path":
        # The expected slot may carry either a path (tests/schema) or a value;
        # only the refusal shapes are rejected: dunder keys and over-deep paths.
        if not text or len(text) > 256:
            raise AssertionValueError(kind, family)
        segments = text.split(".")
        if len(segments) > MAX_JSON_PATH_DEPTH or any("__" in seg for seg in segments):
            raise AssertionValueError(kind, family)
        return text
    if kind == "schema":
        try:
            json.loads(text)
        except (TypeError, ValueError):
            raise AssertionValueError(kind, family) from None
        return text
    return text


# -- schema helpers (shared with app.generator.api_test) ----------------------
def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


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
        if not ref or ref in seen or depth >= MAX_SCHEMA_DEPTH:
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
    if _depth > MAX_SCHEMA_DEPTH:
        return []
    if isinstance(schema, bool):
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


# -- browser renderers --------------------------------------------------------
def _browser_visible(target: str, expected: str, locator_expr: str) -> str:
    return f"assert {locator_expr}.is_visible()"


def _browser_text(target: str, expected: str, locator_expr: str) -> str:
    return f"assert {locator_expr}.inner_text() == {expected!r}"


def _browser_url(target: str, expected: str, locator_expr: str) -> str:
    return f"assert pom.page.url == {expected!r}"


def _browser_equals(target: str, expected: str, locator_expr: str) -> str:
    return f"assert {locator_expr}.inner_text() == {expected!r}"


def _browser_contains(target: str, expected: str, locator_expr: str) -> str:
    return f"assert {expected!r} in {locator_expr}.inner_text()"


def _browser_regex(target: str, expected: str, locator_expr: str) -> str:
    return f"assert re.search({expected!r}, {locator_expr}.inner_text()) is not None"


def _browser_count(target: str, expected: str, locator_expr: str) -> str:
    return f"assert {locator_expr}.count() == {int(expected)}"


# -- API renderers ------------------------------------------------------------
def _api_status(target: str, expected: str, response_var: str) -> list[str]:
    return [f"assert {response_var}.status_code == {int(expected)}"]


def _api_status_code(target: str, expected: str, response_var: str) -> list[str]:
    return [f"assert {response_var}.status_code == {int(expected)}"]


def _api_equals(target: str, expected: str, response_var: str) -> list[str]:
    return [f"assert {response_var}.text == {expected!r}"]


def _api_contains(target: str, expected: str, response_var: str) -> list[str]:
    return [f"assert {expected!r} in {response_var}.text"]


def _api_regex(target: str, expected: str, response_var: str) -> list[str]:
    return [f"assert re.search({expected!r}, {response_var}.text) is not None"]


def _api_json_path(target: str, expected: str, response_var: str) -> list[str]:
    _validate_json_path("json_path", target, "api")
    return [f"assert _json_path(payload, {target!r}) == {expected!r}"]


def _api_count(target: str, expected: str, response_var: str) -> list[str]:
    _validate_json_path("count", target, "api")
    return [f"assert len(_json_path(payload, {target!r})) == {int(expected)}"]


def _api_schema(target: str, expected: str, response_var: str) -> list[str]:
    try:
        parsed = json.loads(expected)
    except (TypeError, ValueError):
        raise AssertionValueError("schema", "api") from None
    lines = _schema_asserts(parsed, "payload")
    return lines or ["assert payload is not None"]


ASSERTION_RENDERERS: dict[tuple[str, str], Callable[..., Any]] = {
    ("browser", "visible"): _browser_visible,
    ("browser", "text"): _browser_text,
    ("browser", "url"): _browser_url,
    ("browser", "equals"): _browser_equals,
    ("browser", "contains"): _browser_contains,
    ("browser", "regex"): _browser_regex,
    ("browser", "count"): _browser_count,
    ("api", "status"): _api_status,
    ("api", "status_code"): _api_status_code,
    ("api", "equals"): _api_equals,
    ("api", "contains"): _api_contains,
    ("api", "regex"): _api_regex,
    ("api", "json_path"): _api_json_path,
    ("api", "count"): _api_count,
    ("api", "schema"): _api_schema,
}


def _fields(assertion: Any) -> tuple[str, str, str]:
    if isinstance(assertion, Mapping):
        kind = assertion.get("kind")
        target = assertion.get("target")
        expected = assertion.get("expected")
    else:
        kind = getattr(assertion, "kind", "")
        target = getattr(assertion, "target", "")
        expected = getattr(assertion, "expected", "")
    return (
        str(kind or "").strip().lower(),
        str(target or ""),
        str(expected or ""),
    )


def render_browser_assertion(assertion: Any) -> str:
    """Render one browser assertion line; refuses before emitting any code."""
    kind, target, expected = _fields(assertion)
    renderer = ASSERTION_RENDERERS.get(("browser", kind))
    if renderer is None:
        raise AssertionUnsupportedError(kind, "browser")
    validate_expected(kind, expected, family="browser")
    locator_expr = f"pom.page.get_by_text({target!r}, exact=False)"
    return str(renderer(target, expected, locator_expr))


def render_api_assertions(assertion: Any, *, response_var: str = "response") -> list[str]:
    """Render one API assertion as one or more unindented ``assert`` lines."""
    kind, target, expected = _fields(assertion)
    renderer = ASSERTION_RENDERERS.get(("api", kind))
    if renderer is None:
        raise AssertionUnsupportedError(kind, "api")
    validate_expected(kind, expected, family="api")
    return list(renderer(target, expected, response_var))


def needs_re_import(family: str, assertion: Any) -> bool:
    """True when rendering ``assertion`` for ``family`` requires ``import re``."""
    kind, _target, _expected = _fields(assertion)
    return (family, kind) in ASSERTION_RENDERERS and kind == "regex"


def needs_json_path(assertion: Any) -> bool:
    """True when rendering the API ``assertion`` needs the ``_json_path`` helper."""
    kind, _target, _expected = _fields(assertion)
    return ("api", kind) in ASSERTION_RENDERERS and kind in ("json_path", "count")


# Pure JSON-path helper emitted into generated API modules (no eval/getattr).
JSON_PATH_HELPER: str = (
    "def _json_path(payload, path):\n"
    "    current = payload\n"
    "    for raw in str(path).replace('[', '.[').split('.'):\n"
    "        token = raw.strip()\n"
    "        if not token:\n"
    "            continue\n"
    "        if token.startswith('[') and token.endswith(']'):\n"
    "            index = token[1:-1]\n"
    "            if not index.isdigit():\n"
    "                return None\n"
    "            position = int(index)\n"
    "            if not isinstance(current, list) or position >= len(current):\n"
    "                return None\n"
    "            current = current[position]\n"
    "        else:\n"
    "            if not isinstance(current, dict) or token not in current:\n"
    "                return None\n"
    "            current = current[token]\n"
    "    return current\n"
)
