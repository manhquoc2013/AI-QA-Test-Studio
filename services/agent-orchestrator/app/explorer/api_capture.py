"""API capture -- M-010 / F-033 (WO-explorer-api-capture).

A recorded HAR (xhr/fetch only) becomes a deduplicated operation set: match an
OpenAPI path template first, else template an integer / UUID / hex(>=16) segment
to ``{id}`` (design plan §Method "path templating"). Repeated calls to one
operation collapse into one row with ``call_count`` and the union of statuses;
a 500 endpoint is kept. ``har_drift`` reports HAR operations the capture missed,
so a filter bug is visible instead of silent (BR-4).

Entry points: ``load_har(path)``, ``derive_ops(entries, openapi)`` and the
``capture(entries, har=..., openapi=...)`` wrapper the QA oracle pins.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

KEPT_RESOURCE_TYPES = frozenset({"xhr", "fetch"})

#: OpenAPI path-item methods; anything else (``x-*`` extensions, ``parameters``,
#: ``servers``, ``summary``) is not an operation.
HTTP_METHODS = frozenset(
    {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
)

#: Static asset extensions, used when a HAR entry carries no ``_resourceType``.
_EXTENSION_TYPES = {
    ".css": "stylesheet",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".gif": "image",
    ".svg": "image",
    ".webp": "image",
    ".ico": "image",
    ".woff": "font",
    ".woff2": "font",
    ".ttf": "font",
    ".otf": "font",
    ".js": "script",
    ".mjs": "script",
    ".map": "script",
}

_UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_HEX_RE = re.compile(r"^[0-9a-f]{16,}$", re.I)

_MAX_BODY_CHARS = 8192


@dataclass
class CaptureResult:
    ops: list[dict[str, Any]] = field(default_factory=list)
    ignored_count: int = 0
    har_drift: list[dict[str, Any]] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        return {"api_ops": [dict(op) for op in self.ops]}


# -- HAR loading -----------------------------------------------------------


def load_har(path: str | Path) -> list[dict[str, Any]]:
    """Read a HAR file into normalized network entries."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return har_entries(data)


def har_entries(har: Any) -> list[dict[str, Any]]:
    """Normalize an in-memory HAR document (``{"log": {"entries": [...]}}``)."""
    if not isinstance(har, Mapping):
        raise ValueError("HAR document must be an object")
    log_value = har.get("log")
    log: Mapping[str, Any] = log_value if isinstance(log_value, Mapping) else {}
    entries = log.get("entries") or []
    out: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        request_value = entry.get("request")
        request: Mapping[str, Any] = request_value if isinstance(request_value, Mapping) else {}
        response_value = entry.get("response")
        response: Mapping[str, Any] = response_value if isinstance(response_value, Mapping) else {}
        content_value = response.get("content")
        content: Mapping[str, Any] = content_value if isinstance(content_value, Mapping) else {}
        url = str(request.get("url") or "")
        resource_type = (
            entry.get("_resourceType")
            or entry.get("resourceType")
            or _type_from_mime(content.get("mimeType"), url)
        )
        post_data = request.get("postData")
        out.append(
            {
                "method": str(request.get("method") or "GET").upper(),
                "url": url,
                "status": _as_int(response.get("status")),
                "resource_type": str(resource_type or "").lower(),
                "request_body": _json_or_none(
                    post_data.get("text") if isinstance(post_data, Mapping) else None
                ),
                "response_body": _json_or_none(content.get("text")),
            }
        )
    return out


# -- capture ---------------------------------------------------------------


def capture(
    entries: Iterable[Mapping[str, Any]] | None,
    *,
    har: Any = None,
    openapi: Mapping[str, Any] | None = None,
) -> CaptureResult:
    """Capture ``entries`` (optionally auditing them against a recorded HAR)."""
    normalized = [dict(entry) for entry in entries or []]
    result = derive_ops(normalized, openapi=openapi)
    if har is not None:
        har_list = load_har(har) if isinstance(har, (str, Path)) else har_entries(har)
        templates = _openapi_templates(openapi)
        seen = {(op["method"], op["path_template"]) for op in result.ops}
        drift: list[dict[str, Any]] = []
        for entry in har_list:
            if str(entry.get("resource_type") or "").lower() not in KEPT_RESOURCE_TYPES:
                continue
            key = (entry["method"], _template_path(entry["url"], templates))
            if key not in seen and all(
                (item["method"], item["path_template"]) != key for item in drift
            ):
                drift.append({"method": key[0], "path_template": key[1]})
        result.har_drift = drift
    return result


def derive_ops(
    entries: Iterable[Mapping[str, Any]] | None,
    openapi: Mapping[str, Any] | None = None,
) -> CaptureResult:
    """Deduplicate network entries into the ``api_ops`` contract."""
    templates = _openapi_templates(openapi)
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    ignored = 0

    for entry in entries or []:
        resource_type = str(entry.get("resource_type") or "").lower()
        url = str(entry.get("url") or "")
        if not url:
            continue
        if resource_type not in KEPT_RESOURCE_TYPES:
            if resource_type or _type_from_mime(None, url):
                ignored += 1
                continue
            ignored += 1
            continue
        method = str(entry.get("method") or "GET").upper()
        key = (method, _template_path(url, templates))
        group = groups.get(key)
        if group is None:
            group = groups[key] = {
                "method": method,
                "path_template": key[1],
                "statuses": set(),
                "call_count": 0,
                "request_schema": None,
                "response_schema": None,
                "truncated": False,
            }
        group["call_count"] += 1
        status = _as_int(entry.get("status"))
        if status is not None:
            group["statuses"].add(status)
        request_body = entry.get("request_body")
        if group["request_schema"] is None and isinstance(request_body, (dict, list)):
            group["request_schema"] = request_body
        response_body = entry.get("response_body")
        if group["response_schema"] is None and isinstance(response_body, (dict, list)):
            group["response_schema"] = _trim(response_body, group)

    openapi_index = _openapi_index(openapi)
    ops: list[dict[str, Any]] = []
    for key, group in groups.items():
        spec = openapi_index.get(key)
        if spec is not None:
            group["source"] = "merged"
            schema = _response_schema(spec)
            if schema is not None:
                group["response_schema"] = schema
            request_schema = _request_schema(spec)
            if request_schema is not None:
                group["request_schema"] = request_schema
        else:
            group["source"] = "har"
        ops.append(_op_dict(group))

    for key, spec in openapi_index.items():
        if key in groups:
            continue
        ops.append(
            _op_dict(
                {
                    "method": key[0],
                    "path_template": key[1],
                    "statuses": set(),
                    "call_count": 0,
                    "request_schema": _request_schema(spec),
                    "response_schema": _response_schema(spec),
                    "truncated": False,
                    "source": "openapi",
                }
            )
        )

    ops.sort(key=lambda op: (op["path_template"], op["method"]))
    return CaptureResult(ops=ops, ignored_count=ignored, har_drift=[])


def _op_dict(group: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "method": group["method"],
        "path_template": group["path_template"],
        "path": group["path_template"],
        "statuses": sorted(int(status) for status in group["statuses"]),
        "call_count": int(group["call_count"]),
        "request_schema": group["request_schema"],
        "response_schema": group["response_schema"],
        "source": group["source"],
        "truncated": bool(group["truncated"]),
    }


# -- templating ------------------------------------------------------------


def _openapi_templates(openapi: Mapping[str, Any] | None) -> list[str]:
    if not isinstance(openapi, Mapping):
        return []
    paths = openapi.get("paths")
    if not isinstance(paths, Mapping):
        return []
    return [str(path) for path in paths if str(path).startswith("/")]


def _openapi_index(openapi: Mapping[str, Any] | None) -> dict[tuple[str, str], Mapping[str, Any]]:
    if not isinstance(openapi, Mapping):
        return {}
    paths = openapi.get("paths")
    if not isinstance(paths, Mapping):
        return {}
    index: dict[tuple[str, str], Mapping[str, Any]] = {}
    for path, operations in paths.items():
        if not isinstance(operations, Mapping):
            continue
        for method, spec in operations.items():
            method_key = str(method).lower()
            if method_key not in HTTP_METHODS:
                continue
            if isinstance(spec, Mapping):
                index[(method_key.upper(), str(path))] = spec
    return index


def _template_path(url: str, templates: Iterable[str]) -> str:
    parts = urlsplit(url)
    segments = [segment for segment in parts.path.split("/") if segment]
    best: list[str] | None = None
    best_literal = -1
    for template in templates:
        template_segments = [segment for segment in template.split("/") if segment]
        if len(template_segments) != len(segments):
            continue
        literal = 0
        matched = True
        for template_segment, segment in zip(template_segments, segments):
            if template_segment.startswith("{"):
                continue
            if template_segment != segment:
                matched = False
                break
            literal += 1
        # Prefer the most literal match so /users/me beats /users/{id} even
        # when the templated path is declared first; declaration order breaks ties.
        if matched and literal > best_literal:
            best = template_segments
            best_literal = literal
    if best is not None:
        return "/" + "/".join(best)
    rendered = [("{id}" if _is_identifier(segment) else segment) for segment in segments]
    return "/" + "/".join(rendered)


def _is_identifier(segment: str) -> bool:
    return segment.isdigit() or bool(_UUID_RE.match(segment)) or bool(_HEX_RE.match(segment))


def _response_schema(spec: Mapping[str, Any]) -> Any:
    responses = spec.get("responses")
    if not isinstance(responses, Mapping):
        return None
    keys = sorted(
        (str(key) for key in responses),
        key=lambda key: (0 if key.startswith("2") else 1, key),
    )
    for key in keys:
        node = responses.get(key)
        if not isinstance(node, Mapping):
            continue
        content = node.get("content")
        if not isinstance(content, Mapping):
            continue
        for mime in ("application/json", *content.keys()):
            media = content.get(mime)
            if isinstance(media, Mapping) and media.get("schema") is not None:
                return media["schema"]
    return None


def _request_schema(spec: Mapping[str, Any]) -> Any:
    body = spec.get("requestBody")
    if not isinstance(body, Mapping):
        return None
    content = body.get("content")
    if not isinstance(content, Mapping):
        return None
    for mime in ("application/json", *content.keys()):
        media = content.get(mime)
        if isinstance(media, Mapping) and media.get("schema") is not None:
            return media["schema"]
    return None


# -- helpers ---------------------------------------------------------------


def _type_from_mime(mime: str | None, url: str) -> str:
    mime_text = str(mime or "").lower()
    if "css" in mime_text:
        return "stylesheet"
    if "javascript" in mime_text or "ecmascript" in mime_text:
        return "script"
    if mime_text.startswith("image/"):
        return "image"
    if mime_text.startswith("font/") or "font" in mime_text:
        return "font"
    if "html" in mime_text:
        return "document"
    if "json" in mime_text:
        return "xhr"
    path = urlsplit(url).path.lower()
    for extension, resource_type in _EXTENSION_TYPES.items():
        if path.endswith(extension):
            return resource_type
    return "document" if not path or path.endswith("/") else ""


def _json_or_none(text: Any) -> Any:
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _trim(value: Any, group: dict[str, Any]) -> Any:
    encoded = json.dumps(value, ensure_ascii=False)
    if len(encoded) > _MAX_BODY_CHARS:
        group["truncated"] = True
        return None
    return value


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None
