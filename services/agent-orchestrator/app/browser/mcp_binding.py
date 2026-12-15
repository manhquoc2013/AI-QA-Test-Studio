"""Playwright MCP adapter -- M-010 / F-030 (WO-explorer-adapter).

The Browser port the explorer consumes: navigate, click, type, snapshot, links,
network, form_attributes, close. ``PlaywrightMcpBinding`` speaks to
``@playwright/mcp`` through ``McpProviderClient`` -- a ``McpRunnerClient``
subclass that overrides only the MCP ``initialize`` payload and the standard
``isError`` / content-array result shape (``crates/qa-runner-mcp`` keeps its own
contract; ``playwright_binding.py`` stays untouched, BR-5).

Reliability contract (design plan §Method "client deadline"):

* every call runs on a worker thread with a ``join(timeout_ms)`` deadline; on
  overrun the child is killed (never ``close()``, whose RLock the worker holds)
  and the attempt is retried. ``DEFAULT_TIMEOUT_MS=5000`` + 2 retries = 3
  attempts, then ``McpCallTimeout(attempts=3)``;
* a dead child is respawned once per call, then ``McpUnavailable``;
* unparseable provider text raises ``McpToolError`` (a format drift is loud,
  never an empty result);
* any scheme but http/https is refused before a process is spawned.

Node shape (ADR-003): ``{"ref","role","name","value","depth"}`` only -- raw HTML
never crosses this seam.
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from app.browser.a11y_snapshot import DEFAULT_MAX_NODES, OPAQUE_SCOPE_ROLES
from app.browser.playwright_binding import McpRunnerClient, McpToolError, McpTransportError

DEFAULT_TIMEOUT_MS = 5000
DEFAULT_MAX_RETRIES = 2

#: Only these two schemes may reach a browser process (OD-1: no file:, data:, ...).
ALLOWED_SCHEMES = frozenset({"http", "https"})

#: Report marker for "the provider answered with something we cannot parse".
_UNSET = object()

_NODE_KEYS = ("ref", "role", "name", "value", "depth")


class McpUnavailable(RuntimeError):
    """The browser provider could not be reached (dead child after one respawn)."""


class McpCallTimeout(RuntimeError):
    """Every attempt exceeded ``timeout_ms``.

    ``attempts`` is the number of attempts made (1 + retries), so a caller can
    log the budget that was spent without re-deriving it.
    """

    def __init__(self, message: str, *, attempts: int) -> None:
        self.attempts = int(attempts)
        super().__init__(message)


class _AttemptTimeout(Exception):
    """Raised by ``_run_once`` when one attempt overran its deadline."""


class McpProviderClient(McpRunnerClient):
    """``McpRunnerClient`` tuned for ``@playwright/mcp``.

    Two overrides only: the ``initialize`` params (MCP clients must announce a
    protocol version) and ``call`` (the provider answers ``isError`` with a
    content *array*, while the M-006 client only understands an ``is_error``
    dict). ``kill`` is lock-free so a deadline overrun can stop the child while
    the worker thread still holds the framing lock.
    """

    PROTOCOL_VERSION = "2024-11-05"
    CLIENT_INFO = {"name": "ai-qa-test-studio", "version": "m-010"}

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method == "initialize":
            params = {
                "protocolVersion": self.PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": dict(self.CLIENT_INFO),
            }
        return super()._request(method, params)

    def call(self, tool: str, arguments: dict[str, Any]) -> Any:
        response = self._request("tools/call", {"name": tool, "arguments": dict(arguments)})
        error = response.get("error")
        if isinstance(error, dict):
            code = error.get("code")
            raise McpToolError(
                str(error.get("message") or "tool call failed"),
                code=int(code) if isinstance(code, int) else None,
                tool=tool,
            )
        result = response.get("result") or {}
        content = result.get("content")
        if result.get("isError") or result.get("is_error"):
            raise McpToolError(_content_text(content) or "tool reported isError", tool=tool)
        payload = _content_payload(content)
        if payload is not _UNSET:
            return payload
        structured = result.get("structuredContent")
        if structured is not None:
            return structured
        raise McpToolError(f"{tool} returned no content")

    def restart(self) -> None:
        """Drop the dead child so the next request spawns a fresh one."""
        self.close()


class PlaywrightMcpBinding:
    """The Browser port for the explorer (F-030).

    ``PlaywrightMcpBinding(binary_path)`` spawns ``@playwright/mcp``; a test can
    inject a ``runner`` (anything with ``.call(tool, arguments)`` and optionally
    ``.restart()`` / ``.kill()``) instead. ``PlaywrightMcpAdapter`` is the same
    class under the name the QA wave-1 oracle pins.
    """

    def __init__(
        self,
        binary_path: str | Path | Any | None = None,
        *,
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
        runner: Any | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> None:
        if runner is not None:
            self._runner = runner
        elif binary_path is not None and hasattr(binary_path, "call") and not isinstance(
            binary_path, (str, bytes, Path)
        ):
            self._runner = binary_path
        elif binary_path is not None:
            self._runner = McpProviderClient(str(binary_path))
        else:  # pragma: no cover - programming error
            raise ValueError("PlaywrightMcpBinding needs a provider path or a runner")
        self._timeout_ms = max(1, int(timeout_ms))
        self._max_retries = max(0, int(max_retries))

    # -- deadline / respawn -------------------------------------------------

    def _run_once(self, tool: str, arguments: dict[str, Any]) -> Any:
        box: dict[str, Any] = {}

        def worker() -> None:
            try:
                box["value"] = self._runner.call(tool, dict(arguments))
            except BaseException as exc:  # noqa: BLE001 - re-raised on the caller thread
                box["error"] = exc

        thread = threading.Thread(target=worker, name=f"mcp-{tool}", daemon=True)
        thread.start()
        thread.join(self._timeout_ms / 1000.0)
        if thread.is_alive():
            self._abort()
            raise _AttemptTimeout()
        error = box.get("error")
        if error is not None:
            raise error
        return box.get("value")

    def _invoke(self, tool: str, arguments: dict[str, Any]) -> tuple[Any, int]:
        timeouts_left = self._max_retries + 1
        respawns_left = 1
        attempts_made = 0
        while True:
            attempts_made += 1
            try:
                return self._run_once(tool, arguments), attempts_made
            except (TimeoutError, _AttemptTimeout):
                timeouts_left -= 1
                if timeouts_left <= 0:
                    raise McpCallTimeout(
                        f"{tool} exceeded {self._timeout_ms} ms on {attempts_made} attempt(s)",
                        attempts=attempts_made,
                    ) from None
            except Exception as exc:  # noqa: BLE001 - classified just below
                if not _is_transport_error(exc):
                    raise
                if respawns_left <= 0:
                    raise McpUnavailable(
                        f"{tool}: browser provider is unavailable ({exc})"
                    ) from exc
                respawns_left -= 1
                self._restart()

    def _abort(self) -> None:
        kill = getattr(self._runner, "kill", None)
        if callable(kill):
            kill()

    def _restart(self) -> None:
        restart = getattr(self._runner, "restart", None)
        if callable(restart):
            restart()

    # -- port --------------------------------------------------------------

    def navigate(self, url: str) -> dict[str, Any]:
        target = self._require_http(url)
        raw, attempts = self._invoke("browser_navigate", {"url": target})
        data = _as_mapping(raw, "browser_navigate")
        status = _as_int(data.get("status", data.get("statusCode")))
        payload = {
            "status": status,
            "url": str(data.get("url") or target),
            "title": str(data.get("title") or ""),
            "links": [str(item) for item in (data.get("links") or []) if item],
        }
        return {
            "ok": status is None or status < 400,
            "status_code": status,
            "url": payload["url"],
            "title": payload["title"],
            "payload": payload,
            "attempts": attempts,
        }

    def click(self, target: str) -> dict[str, Any]:
        raw, attempts = self._invoke("browser_click", {"target": str(target)})
        data = raw if isinstance(raw, Mapping) else {}
        return {"ok": bool(data.get("ok", True)), "payload": dict(data), "attempts": attempts}

    def type(self, target: str, text: str, submit: bool = False) -> dict[str, Any]:
        raw, attempts = self._invoke(
            "browser_type",
            {"target": str(target), "text": str(text), "submit": bool(submit)},
        )
        data = raw if isinstance(raw, Mapping) else {}
        return {"ok": bool(data.get("ok", True)), "payload": dict(data), "attempts": attempts}

    def snapshot(self, url: str, include_iframes: bool = False) -> dict[str, Any]:
        target = self._require_http(url)
        raw, _ = self._invoke(
            "browser_snapshot", {"url": target, "include_iframes": bool(include_iframes)}
        )
        return reduce_snapshot(raw, include_iframes=include_iframes)

    def links(self) -> list[dict[str, Any]]:
        raw, _ = self._invoke("browser_evaluate", {"function": _LINKS_SCRIPT, "arguments": {}})
        entries = _evaluate_entries(raw, "links")
        out: list[dict[str, Any]] = []
        for entry in entries:
            if isinstance(entry, Mapping):
                href = entry.get("href")
                if href:
                    out.append(
                        {
                            "ref": entry.get("ref"),
                            "name": str(entry.get("name") or ""),
                            "href": str(href),
                        }
                    )
            elif isinstance(entry, str) and entry:
                out.append({"ref": None, "name": entry, "href": entry})
        return out

    def network(self) -> dict[str, Any]:
        raw, attempts = self._invoke("browser_network_requests", {})
        return {"ok": True, "payload": normalize_network(raw), "attempts": attempts}

    def form_attributes(self, refs: Iterable[str]) -> dict[str, dict[str, Any]]:
        wanted = [str(ref) for ref in refs]
        if not wanted:
            return {}
        raw, _ = self._invoke(
            "browser_evaluate", {"function": _FORM_ATTRIBUTES_SCRIPT, "arguments": {"refs": wanted}}
        )
        values = _form_attribute_values(raw)
        if not values:
            # Some providers do not forward an `arguments` object to the
            # evaluated program; fall back to evaluating one ref at a time
            # through the provider's own ref parameter.
            for ref in wanted:
                entry = self._form_attributes_for_ref(ref)
                if entry is not None:
                    values[ref] = entry
        out: dict[str, dict[str, Any]] = {}
        for ref in wanted:
            entry = values.get(ref)
            if entry is None:
                continue
            if not isinstance(entry, Mapping):
                raise McpToolError(
                    f"browser_evaluate returned a non-object for form ref {ref!r}"
                )
            out[ref] = _form_attribute_entry(entry)
        return out

    def _form_attributes_for_ref(self, ref: str) -> dict[str, Any] | None:
        raw, _ = self._invoke(
            "browser_evaluate",
            {
                "function": _FORM_ATTRIBUTE_SCRIPT,
                "ref": ref,
                "element": ref,
            },
        )
        if raw is None or (isinstance(raw, str) and raw.strip() in {"", "null"}):
            return None
        data = _as_mapping(raw, "browser_evaluate")
        if "result" in data:
            result = data["result"]
            if result is None:
                return None
            data = _as_mapping(result, "browser_evaluate")
        values = data.get("values")
        if isinstance(values, Mapping):
            entry = values.get(ref)
            if entry is None:
                return None
            if not isinstance(entry, Mapping):
                raise McpToolError(
                    f"browser_evaluate returned a non-object for form ref {ref!r}"
                )
            return dict(entry)
        if any(key in data for key in _FORM_ATTRIBUTE_KEYS):
            return dict(data)
        raise McpToolError(
            f"browser_evaluate returned an unrecognised form attribute payload for {ref!r}"
        )

    def close(self) -> None:
        close = getattr(self._runner, "close", None)
        if callable(close):
            close()

    # -- guards ------------------------------------------------------------

    @staticmethod
    def _require_http(url: str) -> str:
        if not isinstance(url, str) or not url.strip():
            raise ValueError("browser target must be a non-empty url")
        candidate = url.strip()
        parts = urlsplit(candidate)
        if parts.scheme.lower() not in ALLOWED_SCHEMES or not parts.netloc:
            raise ValueError(
                f"refusing {parts.scheme or '<none>'} target {candidate!r}: only http(s) is allowed"
            )
        return candidate


#: QA wave-1 pins the name ``PlaywrightMcpAdapter``; same implementation.
PlaywrightMcpAdapter = PlaywrightMcpBinding

#: Constant ``browser_evaluate`` programs -- caller text never enters JS.
_LINKS_SCRIPT = """(refs) => Array.from(document.querySelectorAll('a[href]')).map(
  (a, i) => ({ref: '[e' + (i + 1) + ']', name: (a.textContent || '').trim(), href: a.href})
)"""

_FORM_ATTRIBUTES_SCRIPT = """(refs) => {
  const wanted = Array.isArray(refs) ? refs :
    (refs && Array.isArray(refs.refs) ? refs.refs : []);
  const values = {};
  const describe = (node) => ({
    type: node.getAttribute('type'),
    required: !!node.required,
    pattern: node.getAttribute('pattern'),
    maxlength: node.getAttribute('maxlength') === null ? null : Number(node.getAttribute('maxlength')),
    options: node.tagName === 'SELECT' ? Array.from(node.options || []).map(o => o.value) : null,
    hidden: node.type === 'hidden' || node.offsetParent === null
  });
  for (const ref of wanted) {
    const target = String(ref);
    const bare = target.replace(/^\\[|\\]$/g, '');
    let node = null;
    for (const attr of ['aria-ref', 'data-ref', 'ref']) {
      for (const el of document.querySelectorAll('[' + attr + ']')) {
        const value = el.getAttribute(attr);
        if (value === target || value === bare) { node = el; break; }
      }
      if (node) break;
    }
    if (!node) continue;
    if (node.tagName !== 'INPUT' && node.tagName !== 'SELECT' && node.tagName !== 'TEXTAREA') {
      node = node.querySelector('input,select,textarea') || node;
    }
    values[ref] = describe(node);
  }
  return {values};
}"""

_FORM_ATTRIBUTE_SCRIPT = """(element) => {
  const node = element && element.nodeType === 1 ? element : null;
  if (!node) return null;
  return {
    type: node.getAttribute('type'),
    required: !!node.required,
    pattern: node.getAttribute('pattern'),
    maxlength: node.getAttribute('maxlength') === null ? null : Number(node.getAttribute('maxlength')),
    options: node.tagName === 'SELECT' ? Array.from(node.options || []).map(o => o.value) : null,
    hidden: node.type === 'hidden' || node.offsetParent === null
  };
}"""

_FORM_ATTRIBUTE_KEYS = ("type", "required", "pattern", "maxlength", "options", "hidden")


# -- payload helpers -------------------------------------------------------


_DEAD_CHILD_MARKERS = (
    "closed its stdout",
    "is not running",
    "broken pipe",
    "cannot spawn qa-runner-mcp",
)


def _is_transport_error(exc: BaseException) -> bool:
    """True when ``exc`` means the provider child is gone (safe to respawn)."""
    if isinstance(exc, (ConnectionError, OSError, McpTransportError)):
        return True
    if isinstance(exc, McpToolError):
        message = str(exc).lower()
        return any(marker in message for marker in _DEAD_CHILD_MARKERS)
    return False


def _as_mapping(raw: Any, tool: str) -> dict[str, Any]:
    if isinstance(raw, Mapping):
        return dict(raw)
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            raise McpToolError(f"{tool} returned empty text")
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise McpToolError(f"{tool} returned non-JSON text: {exc}") from exc
        if isinstance(parsed, Mapping):
            return dict(parsed)
        raise McpToolError(f"{tool} returned JSON that is not an object")
    raise McpToolError(f"{tool} returned {type(raw).__name__}, expected an object")


def _evaluate_entries(raw: Any, key: str) -> list[Any]:
    data = _as_mapping(raw, "browser_evaluate")
    if "result" in data:
        data = _as_mapping(data["result"], "browser_evaluate")
    value = data.get(key, data.get("values", data.get("links")))
    if isinstance(value, list):
        return value
    if isinstance(value, Mapping):
        return [dict(item) for item in value.values() if isinstance(item, Mapping)]
    raise McpToolError(f"browser_evaluate returned no {key!r} list")


def _evaluate_mapping(raw: Any, key: str) -> dict[str, Any]:
    data = _as_mapping(raw, "browser_evaluate")
    if "result" in data:
        data = _as_mapping(data["result"], "browser_evaluate")
    value = data.get(key, data)
    if isinstance(value, Mapping):
        return dict(value)
    raise McpToolError(f"browser_evaluate returned no {key!r} object")


def _form_attribute_values(raw: Any) -> dict[str, Any]:
    data = _as_mapping(raw, "browser_evaluate")
    if "result" in data:
        data = _as_mapping(data["result"], "browser_evaluate")
    values = data.get("values")
    if not isinstance(values, Mapping):
        raise McpToolError("browser_evaluate returned no 'values' object for form attributes")
    return dict(values)


def _form_attribute_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    options = entry.get("options")
    return {
        "type": entry.get("type"),
        "required": _as_bool(entry.get("required")),
        "pattern": entry.get("pattern"),
        "maxlength": _as_int(entry.get("maxlength")),
        "options": list(options) if isinstance(options, list) else None,
        "hidden": _as_bool(entry.get("hidden")),
    }


def reduce_snapshot(raw: Any, *, include_iframes: bool = False) -> dict[str, Any]:
    """Project a provider snapshot to the 5-key node shape, capped and masked."""
    if isinstance(raw, Mapping) and isinstance(raw.get("nodes"), list):
        flat = [node for node in raw["nodes"] if isinstance(node, Mapping)]
        nodes = [_node_dict(node, index) for index, node in enumerate(flat[:DEFAULT_MAX_NODES])]
        return {"nodes": nodes, "truncated": bool(raw.get("truncated")) or len(flat) > DEFAULT_MAX_NODES}

    if isinstance(raw, str):
        tree = _parse_aria_text(raw, include_iframes=include_iframes)
        return tree

    if not isinstance(raw, Mapping):
        raise McpToolError(f"snapshot returned {type(raw).__name__}, expected an object")
    if isinstance(raw.get("text"), str) and not any(
        key in raw for key in ("role", "type", "children", "nodes")
    ):
        return _parse_aria_text(raw["text"], include_iframes=include_iframes)

    nodes: list[dict[str, Any]] = []
    truncated = False
    stack: list[tuple[Mapping[str, Any], int]] = [(raw, 0)]
    while stack:
        node, depth = stack.pop()
        role = str(node.get("role") or node.get("type") or "")
        if role.lower() in OPAQUE_SCOPE_ROLES and not include_iframes:
            continue
        if len(nodes) >= DEFAULT_MAX_NODES:
            truncated = True
            break
        nodes.append(_node_dict(node, len(nodes), depth=depth))
        children = node.get("children") or node.get("nodes") or []
        if isinstance(children, list):
            for child in reversed([c for c in children if isinstance(c, Mapping)]):
                stack.append((child, depth + 1))
    return {"nodes": nodes, "truncated": truncated}


def _node_dict(node: Mapping[str, Any], index: int, *, depth: int | None = None) -> dict[str, Any]:
    value = node.get("value")
    return {
        "ref": str(node.get("ref") or f"[e{index + 1}]"),
        "role": str(node.get("role") or node.get("type") or ""),
        "name": str(node.get("name") or ""),
        "value": "" if value is None else str(value),
        "depth": int(depth if depth is not None else node.get("depth") or 0),
    }


_TEXT_LINE = re.compile(
    r"^(?P<indent>[ \t]*)(?:[-*]\s*)?(?P<role>[A-Za-z][\w-]*)"
    r'(?:\s+"(?P<name>(?:\\.|[^"\\])*)")?'
    r"(?P<attrs>(?:\s*\[[^\]]*\])*)"
    r"(?:\s*:\s*(?P<value>.*))?$"
)

_ARIA_ESCAPE = re.compile(r"\\(.)")
_ARIA_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}


def _unescape_aria_name(text: str) -> str:
    if "\\" not in text:
        return text
    return _ARIA_ESCAPE.sub(
        lambda match: _ARIA_SIMPLE_ESCAPES.get(match.group(1), match.group(1)), text
    )


def _parse_aria_text(text: str, *, include_iframes: bool) -> dict[str, Any]:
    """Tolerant parser for an aria snapshot text block (``- role "name": value``)."""
    nodes: list[dict[str, Any]] = []
    truncated = False
    indent_stack: list[int] = []
    opaque_indent: int | None = None
    for line in text.splitlines():
        if not line.strip():
            continue
        stripped = line.lstrip(" \t")
        width = len(line[: len(line) - len(stripped)].expandtabs(2))
        if opaque_indent is not None:
            if width > opaque_indent:
                continue
            opaque_indent = None
        match = _TEXT_LINE.match(line)
        if match is None:
            continue
        while indent_stack and width <= indent_stack[-1]:
            indent_stack.pop()
        depth = len(indent_stack)
        indent_stack.append(width)
        role = match.group("role")
        if role.lower() in OPAQUE_SCOPE_ROLES and not include_iframes:
            opaque_indent = width
            indent_stack.pop()
            continue
        if len(nodes) >= DEFAULT_MAX_NODES:
            truncated = True
            break
        name = match.group("name")
        nodes.append(
            {
                "ref": f"[e{len(nodes) + 1}]",
                "role": role,
                "name": _unescape_aria_name(name) if name else "",
                "value": (match.group("value") or "").strip(),
                "depth": depth,
            }
        )
    if not nodes:
        raise McpToolError("snapshot text could not be parsed into a11y nodes")
    return {"nodes": nodes, "truncated": truncated}


def normalize_network(raw: Any) -> list[dict[str, Any]]:
    """Provider network list -> the 5-key entry shape (design §Seams)."""
    if isinstance(raw, Mapping):
        entries = raw.get("entries", raw.get("requests", _UNSET))
        if entries is _UNSET:
            raise McpToolError("network result has no entries list")
    elif isinstance(raw, list):
        entries = raw
    elif isinstance(raw, str):
        parsed = _as_mapping(raw, "browser_network_requests")
        entries = parsed.get("entries", parsed.get("requests", []))
    else:
        raise McpToolError(f"network returned {type(raw).__name__}, expected a list")
    out: list[dict[str, Any]] = []
    for entry in entries or []:
        if not isinstance(entry, Mapping):
            continue
        out.append(
            {
                "method": str(entry.get("method") or "GET").upper(),
                "url": str(entry.get("url") or ""),
                "status": _as_int(entry.get("status")),
                "resource_type": str(
                    entry.get("resource_type")
                    or entry.get("resourceType")
                    or entry.get("_resourceType")
                    or ""
                ).lower(),
                "started_at": str(entry.get("started_at") or entry.get("startedDateTime") or ""),
            }
        )
    return out


def _content_text(content: Any) -> str:
    if isinstance(content, Mapping):
        return str(content.get("error") or content.get("text") or "")
    if isinstance(content, list):
        return " ".join(
            str(item.get("text") or "") for item in content if isinstance(item, Mapping)
        ).strip()
    return str(content or "")


def _content_payload(content: Any) -> Any:
    """MCP content -> parsed JSON object/list, else the text, else ``_UNSET``."""
    if content is None:
        return _UNSET
    if isinstance(content, (Mapping, list)) and not _is_content_block_list(content):
        return content
    text = _content_text(content)
    if not text:
        return _UNSET
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _is_content_block_list(value: Any) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, Mapping) and "type" in item for item in value
    )


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on", "hidden"}
    return False
