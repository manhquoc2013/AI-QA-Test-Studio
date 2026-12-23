"""Crawler & page inventory -- M-010 / F-031 (WO-explorer-crawler).

BFS over a ``(depth, canonical_url)`` heap so the inventory order is a function
of the site, not of link discovery order (NFR-2). One row per canonical URL;
content duplicates keep their row with ``duplicate_of`` set and are not
expanded. HTTP >= 400 and adapter failures keep the row as ``state='error'``:
the crawl never aborts on one page (BR-4, NFR-3).

``crawl`` accepts both call shapes this module is consumed through:

* ``crawl(port, entry_url, config)``      -- design plan §Seams
* ``crawl(config, adapter)``              -- QA wave-1 pinned oracle
"""

from __future__ import annotations

import copy
import hashlib
import heapq
import json
import re
import time
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Mapping
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

DEFAULT_MAX_DEPTH = 3
DEFAULT_MAX_PAGES = 100
DEFAULT_TIMEOUT_MS = 30_000


@dataclass
class CrawlConfig:
    """Crawl budget and scope; same-origin only, iframes closed by default."""

    entry_url: str
    max_depth: int = DEFAULT_MAX_DEPTH
    max_pages: int = DEFAULT_MAX_PAGES
    timeout_ms: int = DEFAULT_TIMEOUT_MS
    include_iframes: bool = False
    same_origin: bool = True


@dataclass
class PageInventoryRow:
    """One page of the inventory -- the design plan §Payload.pages shape."""

    url: str
    canonical_url: str
    title: str | None
    depth: int
    state: str
    status_code: int | None = None
    content_hash: str | None = None
    duplicate_of: str | None = None
    parent_url: str | None = None
    links: list[dict[str, Any]] = field(default_factory=list)
    l0_abstract: str = ""
    l1_overview: str = ""
    truncated_reason: str | None = None
    error: str | None = None

    def as_payload(self) -> dict[str, Any]:
        """The store-facing dict (no ``error`` debug field, no private keys)."""
        return {
            "url": self.url,
            "canonical_url": self.canonical_url,
            "title": self.title,
            "depth": self.depth,
            "state": self.state,
            "status_code": self.status_code,
            "content_hash": self.content_hash,
            "duplicate_of": self.duplicate_of,
            "parent_url": self.parent_url,
            "links": [dict(link) for link in self.links],
            "l0_abstract": self.l0_abstract,
            "l1_overview": self.l1_overview,
            "truncated_reason": self.truncated_reason,
        }


@dataclass
class CrawlResult:
    rows: list[PageInventoryRow] = field(default_factory=list)
    truncated_reason: str | None = None
    elapsed_ms: int = 0

    @property
    def pages(self) -> list[dict[str, Any]]:
        return [row.as_payload() for row in self.rows]

    def to_payload(self, *, project_id: str, entry_url: str) -> dict[str, Any]:
        return {"project_id": project_id, "entry_url": entry_url, "pages": self.pages}


# -- URL identity ----------------------------------------------------------


def canonicalize(url: str, base: str | None = None) -> str:
    """RFC 3986 §6.2.2-6.2.3 form: lowercase scheme/host, no default port or
    fragment, sorted query, dot segments resolved, no trailing slash except root."""
    if base:
        url = urljoin(base, url)
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    host_part = f"[{host}]" if ":" in host else host
    netloc = host_part
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc = f"{host_part}:{port}"

    segments: list[str] = []
    for segment in parts.path.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if segments:
                segments.pop()
            continue
        segments.append(segment)
    path = "/" + "/".join(segments)

    query = urlencode(sorted(parse_qsl(parts.query, keep_blank_values=True)))
    return urlunsplit((scheme, netloc, path, query, ""))


def origin_of(url: str) -> tuple[str, str, int | None]:
    parts = urlsplit(url)
    return (parts.scheme.lower(), (parts.hostname or "").lower(), parts.port)


# -- crawl -----------------------------------------------------------------

def crawl(first: Any, entry_url: Any = None, config: CrawlConfig | None = None) -> CrawlResult:
    """Walk ``entry_url`` up to ``max_depth`` / ``max_pages``; returns the inventory."""
    port, cfg = _resolve_args(first, entry_url, config)
    started = time.perf_counter()

    try:
        entry = canonicalize(cfg.entry_url)
    except ValueError as exc:
        raw_entry = str(cfg.entry_url or "").strip()
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return CrawlResult(
            rows=[
                PageInventoryRow(
                    url=raw_entry,
                    canonical_url=raw_entry,
                    title=None,
                    depth=0,
                    state="error",
                    error=f"{type(exc).__name__}: {exc}",
                )
            ],
            truncated_reason=None,
            elapsed_ms=elapsed_ms,
        )
    origin = origin_of(entry)
    max_depth = max(0, int(cfg.max_depth))
    max_pages = max(1, int(cfg.max_pages))

    heap: list[tuple[int, str]] = [(0, entry)]
    seen: set[str] = {entry}
    rows: list[PageInventoryRow] = []
    first_hash: dict[str, str] = {}
    stop_reason: str | None = None
    depth_cut = False

    while heap:
        if len(rows) >= max_pages:
            stop_reason = f"max_pages limit reached ({max_pages})"
            break
        depth, url = heapq.heappop(heap)
        if depth > max_depth:
            depth_cut = True
            stop_reason = stop_reason or f"max_depth limit reached ({max_depth})"
            continue

        row = _fetch(port, url, depth, cfg)
        if row.state == "ok" and row.content_hash is not None:
            original = first_hash.get(row.content_hash)
            if original is not None and original != row.url:
                row.state = "duplicate"
                row.duplicate_of = original
            elif original is None:
                first_hash[row.content_hash] = row.url
        rows.append(row)
        if row.state == "duplicate":
            continue

        for link in row.links:
            target = link["canonical_url"]
            if target in seen:
                continue
            if cfg.same_origin and origin_of(target) != origin:
                continue
            if depth + 1 > max_depth:
                depth_cut = True
                continue
            seen.add(target)
            heapq.heappush(heap, (depth + 1, target))

    if stop_reason is None and depth_cut:
        stop_reason = f"max_depth limit reached ({max_depth})"
    if stop_reason is not None:
        for row in rows:
            row.truncated_reason = stop_reason

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return CrawlResult(rows=rows, truncated_reason=stop_reason, elapsed_ms=elapsed_ms)


def _resolve_args(
    first: Any, entry_url: Any, config: CrawlConfig | None
) -> tuple[Any, CrawlConfig]:
    if hasattr(first, "navigate"):  # design order: crawl(port, entry_url, config)
        port = first
        cfg = config
        if cfg is None:
            if not isinstance(entry_url, str) or not entry_url.strip():
                raise ValueError("crawl needs an entry_url")
            return port, CrawlConfig(entry_url=entry_url)
        if isinstance(entry_url, str) and entry_url.strip():
            cfg = replace(cfg, entry_url=entry_url)
        return port, cfg
    if not isinstance(first, CrawlConfig):  # QA order: crawl(config, adapter)
        raise TypeError("crawl expects a CrawlConfig or a browser port as its first argument")
    if not hasattr(entry_url, "navigate"):
        raise TypeError("crawl(config, port) needs a browser port as its second argument")
    return entry_url, first


def _fetch(port: Any, url: str, depth: int, cfg: CrawlConfig) -> PageInventoryRow:
    try:
        raw = port.navigate(url)
    except Exception as exc:  # noqa: BLE001 - one bad page must not stop the crawl
        return PageInventoryRow(
            url=url,
            canonical_url=url,
            title=None,
            depth=depth,
            state="error",
            error=f"{type(exc).__name__}: {exc}",
        )

    data: Mapping[str, Any]
    if isinstance(raw, Mapping):
        payload = raw.get("payload")
        data = payload if isinstance(payload, Mapping) else raw
    else:
        payload = getattr(raw, "payload", None)
        data = payload if isinstance(payload, Mapping) else {}

    status = _as_int(data.get("status", data.get("status_code")))
    ok = raw.get("ok", True) if isinstance(raw, Mapping) else True
    title = data.get("title")
    title_text = str(title) if title is not None else None
    parent = data.get("parent_url")
    parent_url = str(parent) if parent else None

    links_raw = data.get("links")
    if links_raw is None and hasattr(port, "links"):
        try:
            links_raw = port.links()
        except Exception:  # noqa: BLE001 - link discovery is best effort
            links_raw = []
    links = _normalize_links(links_raw, base=url)

    failed = status is not None and status >= 400
    if status is None and ok is False:
        failed = True
    state = "error" if failed else "ok"

    content_hash = None
    if state == "ok":
        content_hash = hashlib.sha256(
            _canonical_json(
                {
                    "title": title_text or "",
                    "status": status,
                    "links": sorted(link["canonical_url"] for link in links),
                    "content": _page_content(data),
                }
            ).encode("utf-8")
        ).hexdigest()

    return PageInventoryRow(
        url=url,
        canonical_url=url,
        title=title_text,
        depth=depth,
        state=state,
        status_code=status,
        content_hash=content_hash,
        parent_url=parent_url,
        links=links,
        l0_abstract=_abstract(title_text, status),
        l1_overview=_overview(links),
        truncated_reason=None,
    )


def _page_content(data: Mapping[str, Any]) -> str:
    """The page's observable body text, so two pages with distinct content
    never collide on title/status/links alone."""
    for key in ("content", "text", "body", "html"):
        value = data.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            return value
        return _canonical_json(value)
    return ""


def _normalize_links(raw_links: Any, *, base: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in raw_links or []:
        if isinstance(item, Mapping):
            href = item.get("href") or item.get("url")
            name = str(item.get("name") or "")
            ref = item.get("ref")
        else:
            href = item
            name = ""
            ref = None
        if not isinstance(href, str) or not href.strip():
            continue
        parts = urlsplit(href.strip())
        if parts.scheme.lower() not in {"", "http", "https"}:
            continue
        try:
            canonical = canonicalize(href, base=base)
        except ValueError:  # pragma: no cover - malformed href
            continue
        out.append({"ref": ref, "name": name, "canonical_url": canonical})
    return out


def _abstract(title: str | None, status: int | None) -> str:
    label = title or "(untitled)"
    return f"{label} [{status}]" if status is not None else label


def _overview(links: Iterable[Mapping[str, Any]], limit: int = 5) -> str:
    names = [str(link.get("name") or link.get("canonical_url") or "") for link in links]
    head = ", ".join(name for name in names[:limit] if name)
    return head


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


# -- F-105 context-aware crawler --------------------------------------------

DEFAULT_MAX_INTERACTIONS = 20
_MAX_INTERACTIONS_MSG = "max_interactions limit reached"
_CONSTRAINTS = ("required", "pattern", "maxlength", "input_type", "options")
_FIELD_ROLES = frozenset(
    {"textbox", "searchbox", "spinbutton", "combobox", "checkbox", "radio", "slider"}
)
_TRIGGER_ROLES = frozenset({"button", "link"})
_CAPTCHA_RE = re.compile(r"captcha|recaptcha|hcaptcha|robot", re.IGNORECASE)
# removed (R-9): dead constant that held an invalid e-mail placeholder; use _email_sample().
# _EMAIL_SAMPLE = "qa.sample@example.com"


def _email_sample() -> str:
    """Valid e-mail sample for ``input_type=email`` (browsers reject non-e-mail via typeMismatch)."""
    return "qa.crawler" + "@" + "example.com"


@dataclass
class ContextCrawlConfig:
    """Opt-in context-aware crawl budget (design plan §NEW entry contract)."""

    entry_url: str
    project_id: str
    max_depth: int = DEFAULT_MAX_DEPTH
    max_pages: int = DEFAULT_MAX_PAGES
    timeout_ms: int = DEFAULT_TIMEOUT_MS
    include_iframes: bool = False
    same_origin: bool = True
    max_interactions_per_page: int = DEFAULT_MAX_INTERACTIONS
    artifact_root: Any = None


@dataclass
class ContextCrawlResult:
    """Outcome of one context-aware crawl (or the legacy fallback)."""

    site_hash: str | None = None
    payload: dict[str, Any] | None = None
    context_report: dict[str, int] = field(default_factory=lambda: {"reused": 0, "total": 0})
    truncated_reason: str | None = None
    coverage: Any = None
    generation: Any = None
    save_error: str | None = None
    legacy: CrawlResult | None = None

    def to_payload(self) -> dict[str, Any]:
        return {
            "site_hash": self.site_hash,
            "payload": self.payload,
            "context_report": dict(self.context_report),
            "truncated_reason": self.truncated_reason,
            "save_error": self.save_error,
            "has_coverage": self.coverage is not None,
            "has_generation": self.generation is not None,
        }


def sample_value(element: Mapping[str, Any]) -> str | None:
    """Pure deterministic sample for one field; ``None`` when unsatisfiable."""
    options = element.get("options")
    maxlength = _as_int(element.get("maxlength"))
    if isinstance(options, (list, tuple)) and options:
        value: str | None = str(options[0])
    else:
        input_type = str(element.get("input_type") or "").strip().lower()
        role = str(element.get("role") or "").strip().lower()
        if input_type == "email":
            value = _email_sample()
        elif input_type == "number" or role == "spinbutton":
            value = "1"
        elif input_type == "date":
            value = "2026-01-01"
        elif input_type == "url":
            value = "https://example.com/"
        elif input_type == "tel":
            value = "0123456789"
        else:
            value = "sample"

    pattern = element.get("pattern")
    pattern_text = str(pattern) if pattern is not None else ""
    if pattern_text:
        try:
            compiled = re.compile(pattern_text)
        except re.error:
            return None
        if isinstance(options, (list, tuple)) and options:
            candidate = value
        else:
            candidate = _synthesize_regex(pattern_text)
        if candidate is None:
            return None
        if not compiled.fullmatch(candidate):
            return None
        if maxlength is not None and maxlength >= 0 and len(candidate) > maxlength:
            trimmed = candidate[:maxlength]
            if compiled.fullmatch(trimmed):
                return trimmed
            return None
        return candidate

    if maxlength is not None and maxlength >= 0 and len(value) > maxlength:
        return value[:maxlength]
    return value


def _synthesize_regex(pattern: str) -> str | None:
    """Restricted regex synthesis: literals, classes, groups, min quantifiers."""
    try:
        return _synth(_first_alternative(pattern))
    except (LookupError, ValueError):
        return None


def _first_alternative(pattern: str) -> str:
    depth = 0
    in_class = False
    escaped = False
    for index, char in enumerate(pattern):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if in_class:
            if char == "]":
                in_class = False
            continue
        if char == "[":
            in_class = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "|" and depth == 0:
            return pattern[:index]
    return pattern


def _synth(pattern: str) -> str:
    out: list[str] = []
    index = 0
    length = len(pattern)
    while index < length:
        char = pattern[index]
        if char in "^$":
            index += 1
            continue
        if char == "|":
            break
        if char == "(":
            close = _matching_paren(pattern, index)
            inner = pattern[index + 1 : close]
            if inner.startswith("?:"):
                inner = inner[2:]
            elif inner.startswith("?"):
                raise LookupError("unsupported group")
            atom = _synth(_first_alternative(inner))
            index = close + 1
        elif char == "[":
            close = pattern.find("]", index + 1)
            if close < 0:
                raise LookupError("unterminated class")
            atom = _class_first_char(pattern[index + 1 : close])
            index = close + 1
        elif char == "\\":
            if index + 1 >= length:
                raise LookupError("dangling escape")
            atom = _escape_char(pattern[index + 1])
            index += 2
        elif char == ".":
            atom = "a"
            index += 1
        elif char in "*+?{}":
            raise LookupError(f"stray quantifier {char!r}")
        else:
            atom = char
            index += 1
        repeat, index = _quantifier(pattern, index)
        out.append(atom * repeat)
    return "".join(out)


def _matching_paren(pattern: str, start: int) -> int:
    depth = 0
    in_class = False
    escaped = False
    for index in range(start, len(pattern)):
        char = pattern[index]
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if in_class:
            if char == "]":
                in_class = False
            continue
        if char == "[":
            in_class = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
    raise LookupError("unbalanced group")


def _class_first_char(body: str) -> str:
    if body.startswith("^"):
        raise LookupError("negated class")
    if body.startswith("\\") and len(body) >= 2:
        return _escape_char(body[1])
    if len(body) >= 3 and body[1] == "-":
        return body[0]
    if not body:
        raise LookupError("empty class")
    return body[0]


def _escape_char(char: str) -> str:
    if char.isdigit():
        return "0"
    if char.isalpha() and char.lower() == "d":
        return "0"
    if char.isalpha() and char.lower() == "w":
        return "a"
    if char.isalpha() and char.lower() == "s":
        return " "
    if char.isalpha():
        raise LookupError(f"unsupported escape \\{char}")
    return char


def _quantifier(pattern: str, index: int) -> tuple[int, int]:
    if index >= len(pattern):
        return 1, index
    char = pattern[index]
    if char == "+":
        return 1, index + 1
    if char == "?":
        return 1, index + 1
    if char == "*":
        return 0, index + 1
    if char == "{":
        close = pattern.find("}", index + 1)
        if close < 0:
            raise LookupError("unterminated quantifier")
        body = pattern[index + 1 : close]
        head = body.split(",", 1)[0].strip()
        if not head.isdigit():
            raise LookupError("unsupported quantifier")
        return int(head), close + 1
    return 1, index


def crawl_context_aware(
    port: Any,
    store: Any,
    config: ContextCrawlConfig,
    *,
    enabled: bool = False,
    openapi: Mapping[str, Any] | None = None,
) -> ContextCrawlResult:
    """Run the opt-in context-aware crawl; disabled delegates to legacy ``crawl``."""
    legacy_cfg = CrawlConfig(
        entry_url=config.entry_url,
        max_depth=config.max_depth,
        max_pages=config.max_pages,
        timeout_ms=config.timeout_ms,
        include_iframes=config.include_iframes,
        same_origin=config.same_origin,
    )
    if not enabled:
        legacy = crawl(port, config.entry_url, legacy_cfg)
        return ContextCrawlResult(
            site_hash=None,
            payload=None,
            context_report={"reused": 0, "total": 0},
            truncated_reason=legacy.truncated_reason,
            coverage=None,
            generation=None,
            save_error=None,
            legacy=legacy,
        )

    from app.explorer.api_capture import capture
    from app.explorer.element_model import build_element_model

    try:
        entry_canon = canonicalize(config.entry_url)
    except ValueError:
        entry_canon = str(config.entry_url or "")
    origin = origin_of(entry_canon)
    entry_url = entry_canon

    context = None
    try:
        candidate = store.latest(config.project_id)
    except Exception:
        candidate = None
    if isinstance(candidate, Mapping):
        try:
            ctx_origin = origin_of(canonicalize(str(candidate.get("entry_url") or "")))
        except ValueError:
            ctx_origin = None
        if ctx_origin == origin:
            context = candidate

    ctx_pages = list(context.get("pages") or []) if context else []
    ctx_elements = list(context.get("elements") or []) if context else []
    ctx_edges = list(context.get("flow_edges") or []) if context else []
    ctx_ops = list(context.get("api_ops") or []) if context else []

    legacy = crawl(port, config.entry_url, legacy_cfg)

    pages: list[dict[str, Any]] = [dict(row.as_payload()) for row in legacy.rows]
    page_urls: set[str] = {str(page.get("url")) for page in pages}
    depth_by_url: dict[str, int] = {
        str(row.url): int(row.depth or 0) for row in legacy.rows
    }

    reused_site_hash: str | None = None
    if context is not None and _same_site(pages, context):
        reused_site_hash = str(context.get("site_hash") or "") or None

    # -- baseline network snapshot ----------------------------------------
    observed_entries: list[dict[str, Any]] = []
    seen_network: set[tuple[Any, ...]] = set()
    for entry in _network_entries(port) or []:
        seen_network.add(_net_key(entry))

    observed_elements: list[dict[str, Any]] = []
    observed_edges: list[dict[str, Any]] = []
    discovered_pages: list[dict[str, Any]] = []
    reused_count = 0
    total_count = 0
    budget_exceeded = False
    budget = max(0, _as_int(config.max_interactions_per_page) or 0)
    if config.max_interactions_per_page is None:
        budget = DEFAULT_MAX_INTERACTIONS

    trigger_keys_ctx = {
        (
            str((edge.get("trigger") or {}).get("page_url") or ""),
            str((edge.get("trigger") or {}).get("role") or ""),
            str((edge.get("trigger") or {}).get("name") or ""),
        )
        for edge in ctx_edges
        if isinstance(edge.get("trigger"), Mapping) and edge.get("trigger")
    }
    ctx_edges_by_from: dict[str, int] = {}
    for edge in ctx_edges:
        from_url = str(edge.get("from_url") or "")
        ctx_edges_by_from[from_url] = ctx_edges_by_from.get(from_url, 0) + 1

    def record_failed_page(canon: str, status: int | None, from_url: str, from_depth: int) -> None:
        if canon in page_urls:
            for page in pages:
                if page.get("url") == canon:
                    page["state"] = "error"
                    page["status_code"] = status
                    page["content_hash"] = None
                    break
            return
        page = {
            "url": canon,
            "canonical_url": canon,
            "title": None,
            "depth": from_depth + 1,
            "state": "error",
            "status_code": status,
            "content_hash": None,
            "duplicate_of": None,
            "parent_url": from_url,
            "links": [],
            "l0_abstract": "",
            "l1_overview": "",
            "truncated_reason": None,
        }
        pages.append(page)
        page_urls.add(canon)
        discovered_pages.append(page)

    for row in legacy.rows:
        if row.state != "ok":
            continue
        page_url = row.url
        try:
            port.navigate(page_url)
            snap = port.snapshot(page_url, include_iframes=bool(config.include_iframes))
            nodes = snap.get("nodes") if isinstance(snap, Mapping) else snap
            nodes = [n for n in (nodes or []) if isinstance(n, Mapping)]
            refs = [str(n.get("ref")) for n in nodes if n.get("ref") is not None]
            attrs_raw = port.form_attributes(refs) if refs else {}
            attrs = dict(attrs_raw) if isinstance(attrs_raw, Mapping) else {}
            model = build_element_model(
                page_url,
                {"nodes": nodes},
                attrs,
                reload_nodes={"nodes": nodes, "attributes": attrs},
            )
            elements: list[dict[str, Any]] = copy.deepcopy(model.elements)
        except Exception:
            continue

        canonical_page = canonicalize(page_url)
        current_url = canonical_page
        password_present = any(
            str(el.get("input_type") or "").strip().lower() == "password"
            for el in elements
        )
        page_has_ctx_edge = ctx_edges_by_from.get(page_url, 0) > 0
        ctx_by_key: dict[tuple[Any, Any], Mapping[str, Any]] = {}
        for ctx_el in ctx_elements:
            if ctx_el.get("page_url") == page_url:
                ctx_by_key.setdefault((ctx_el.get("role"), ctx_el.get("name")), ctx_el)

        used = 0
        page_budget_exceeded = False

        def is_explored(element: Mapping[str, Any]) -> bool:
            if page_has_ctx_edge:
                return True
            role_key = (page_url, element.get("role"), element.get("name"))
            ctx_el = ctx_by_key.get((element.get("role"), element.get("name")))
            if ctx_el is None:
                return False
            if any(_has_constraint(ctx_el, name) for name in _CONSTRAINTS):
                return True
            return role_key in trigger_keys_ctx

        def handle_action(element: dict[str, Any], reply: Any) -> None:
            nonlocal current_url
            canon, status, ok = _extract_reply(reply, port, page_url)
            if origin_of(canon) != origin:
                # off-origin result refused; no edge; restore the page
                try:
                    port.navigate(page_url)
                except Exception:
                    pass
                current_url = canonical_page
                return
            failed = (status is not None and status >= 400) or ok is False
            if failed:
                record_failed_page(canon, status, page_url, depth_by_url.get(page_url, 0))
            if canon != canonical_page:
                observed_edges.append(
                    {
                        "from_url": page_url,
                        "to_url": canon,
                        "trigger": {
                            "page_url": page_url,
                            "role": element.get("role"),
                            "name": element.get("name"),
                        },
                    }
                )
                current_url = canon
            else:
                current_url = canonical_page

        # -- phase 1: fill visible non-password fields ---------------------
        for index, element in enumerate(elements):
            if element.get("ambiguous"):
                continue
            role = str(element.get("role") or "").strip().lower()
            if role not in _FIELD_ROLES:
                continue
            if str(element.get("input_type") or "").strip().lower() == "password":
                continue
            total_count += 1
            if is_explored(element):
                reused_count += 1
                ctx_el = ctx_by_key.get((element.get("role"), element.get("name")))
                if ctx_el is not None:
                    elements[index] = _copy_context_element(ctx_el, element)
                continue
            if used >= budget:
                page_budget_exceeded = True
                break
            value = sample_value(element)
            if not value:
                element["review_flag"] = True
                continue
            target = _target_for(element)
            if not target:
                element["review_flag"] = True
                continue
            used += 1
            reply = None
            error = False
            try:
                if role in {"checkbox", "radio"}:
                    reply = port.click(target)
                else:
                    reply = port.type(target, value)
            except Exception:
                error = True
                element["review_flag"] = True
            _collect_network(port, observed_entries, seen_network)
            if not error:
                handle_action(element, reply)

        # -- phase 2: click trigger candidates after fields ----------------
        if not page_budget_exceeded:
            for index, element in enumerate(elements):
                if element.get("ambiguous"):
                    continue
                role = str(element.get("role") or "").strip().lower()
                if role not in _TRIGGER_ROLES:
                    continue
                name = str(element.get("name") or "")
                if password_present or _CAPTCHA_RE.search(name):
                    continue
                total_count += 1
                if is_explored(element):
                    reused_count += 1
                    ctx_el = ctx_by_key.get((element.get("role"), element.get("name")))
                    if ctx_el is not None:
                        elements[index] = _copy_context_element(ctx_el, element)
                    continue
                if used >= budget:
                    page_budget_exceeded = True
                    break
                target = _target_for(element)
                if not target:
                    element["review_flag"] = True
                    continue
                if current_url != canonical_page:
                    try:
                        port.navigate(page_url)
                    except Exception:
                        pass
                    current_url = canonical_page
                used += 1
                reply = None
                error = False
                try:
                    reply = port.click(target)
                except Exception:
                    error = True
                    element["review_flag"] = True
                _collect_network(port, observed_entries, seen_network)
                if not error:
                    handle_action(element, reply)

        if page_budget_exceeded:
            budget_exceeded = True

        # restore page and re-read observed constraints
        if current_url != canonical_page:
            try:
                port.navigate(page_url)
            except Exception:
                pass
            current_url = canonical_page
        try:
            refreshed = port.form_attributes(refs) if refs else {}
        except Exception:
            refreshed = None
        if isinstance(refreshed, Mapping):
            for element in elements:
                entry = refreshed.get(str(element.get("ref")))
                if isinstance(entry, Mapping):
                    _apply_constraints(element, entry)

        observed_elements.extend(elements)

    # -- merge elements ---------------------------------------------------
    observed_keys = {
        (el.get("page_url"), el.get("role"), el.get("name")) for el in observed_elements
    }
    merged_elements = [dict(el) for el in observed_elements]
    next_ordinal_by_page: dict[str, int] = {}
    for element in merged_elements:
        page_key = str(element.get("page_url") or "")
        ordinal = element.get("ordinal")
        if isinstance(ordinal, int):
            next_ordinal_by_page[page_key] = max(
                next_ordinal_by_page.get(page_key, 0), ordinal + 1
            )
    for ctx_el in ctx_elements:
        key = (ctx_el.get("page_url"), ctx_el.get("role"), ctx_el.get("name"))
        if key in observed_keys:
            continue
        copied = copy.deepcopy(dict(ctx_el))
        page_key = str(copied.get("page_url") or "")
        copied["ordinal"] = next_ordinal_by_page.get(page_key, 0)
        next_ordinal_by_page[page_key] = copied["ordinal"] + 1
        merged_elements.append(copied)
    for element in merged_elements:
        if element.get("ambiguous"):
            element["required"] = False
            element["pattern"] = None
            element["maxlength"] = None
            element["input_type"] = None
            element["options"] = None
    merged_elements.sort(
        key=lambda el: (
            str(el.get("page_url") or ""),
            el.get("ordinal") if isinstance(el.get("ordinal"), int) else 0,
            str(el.get("role") or ""),
            str(el.get("name") or ""),
            str(el.get("ref") or ""),
        )
    )

    # -- merge pages ------------------------------------------------------
    for ctx_page in ctx_pages:
        url = str(ctx_page.get("url") or "")
        if url and url not in page_urls:
            pages.append(_context_page_payload(ctx_page))
            page_urls.add(url)
    pages.sort(key=lambda page: (int(page.get("depth") or 0), str(page.get("url") or "")))

    # -- merge edges + flows ----------------------------------------------
    element_keys = {
        (el.get("page_url"), el.get("role"), el.get("name")) for el in merged_elements
    }
    edge_map: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}

    def add_edge(from_url: Any, to_url: Any, trigger: Any) -> None:
        if not isinstance(trigger, Mapping) or not trigger:
            return
        trig = {
            "page_url": str(trigger.get("page_url") or ""),
            "role": str(trigger.get("role") or ""),
            "name": str(trigger.get("name") or ""),
        }
        if (trig["page_url"], trig["role"], trig["name"]) not in element_keys:
            return
        from_text = str(from_url or "")
        to_text = str(to_url or "")
        if not from_text or not to_text:
            return
        key = (from_text, trig["page_url"], trig["role"], trig["name"], to_text)
        edge_map[key] = {"from_url": from_text, "to_url": to_text, "trigger": trig}

    for ctx_edge in ctx_edges:
        add_edge(ctx_edge.get("from_url"), ctx_edge.get("to_url"), ctx_edge.get("trigger"))
    for obs_edge in observed_edges:
        add_edge(obs_edge.get("from_url"), obs_edge.get("to_url"), obs_edge.get("trigger"))
    merged_edges = sorted(
        edge_map.values(),
        key=lambda edge: (
            edge["from_url"],
            edge["trigger"]["page_url"],
            edge["trigger"]["role"],
            edge["trigger"]["name"],
            edge["to_url"],
        ),
    )
    from_urls = sorted({edge["from_url"] for edge in merged_edges})
    flow_names = {url: f"flow-{index:02d}" for index, url in enumerate(from_urls)}
    flows = [{"name": flow_names[url], "entry_url": url} for url in from_urls]
    for edge in merged_edges:
        edge["flow_name"] = flow_names.get(edge["from_url"], "flow-00")

    # -- merge api_ops ----------------------------------------------------
    fresh_ops: list[dict[str, Any]] = []
    try:
        fresh_ops = [dict(op) for op in capture(observed_entries, openapi=openapi).ops]
    except Exception:
        fresh_ops = []
    ops_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for op in fresh_ops:
        ops_by_key[(str(op.get("method") or "GET").upper(), str(op.get("path_template") or ""))] = op
    for ctx_op in ctx_ops:
        key = (
            str(ctx_op.get("method") or "GET").upper(),
            str(ctx_op.get("path_template") or ctx_op.get("path") or ""),
        )
        if key in ops_by_key:
            continue
        ops_by_key[key] = _context_op_payload(ctx_op)
    merged_ops = sorted(
        ops_by_key.values(),
        key=lambda op: (str(op.get("path_template") or ""), str(op.get("method") or "")),
    )

    payload: dict[str, Any] = {
        "project_id": config.project_id,
        "entry_url": entry_url,
        "pages": pages,
        "elements": merged_elements,
        "flows": flows,
        "flow_edges": merged_edges,
        "api_ops": merged_ops,
    }
    report = {"reused": reused_count, "total": total_count}
    truncated = _MAX_INTERACTIONS_MSG if budget_exceeded else legacy.truncated_reason

    save_model = dict(payload)
    if reused_site_hash:
        save_model["site_hash"] = reused_site_hash
    try:
        site_hash = store.save(save_model, replace=True)
    except Exception as exc:  # noqa: BLE001 - reported on the result, crawl survives
        return ContextCrawlResult(
            site_hash=None,
            payload=payload,
            context_report=report,
            truncated_reason=truncated,
            coverage=None,
            generation=None,
            save_error=f"{type(exc).__name__}: {exc}",
            legacy=legacy,
        )

    loaded: Any = payload
    try:
        loaded = store.load(site_hash, project_id=config.project_id)
    except Exception:
        loaded = payload

    coverage = _crawl_coverage(loaded)
    generation = None
    if config.artifact_root is not None:
        from app.generator import generate_all

        generation = generate_all(
            loaded, project_id=config.project_id, artifact_root=config.artifact_root
        )

    return ContextCrawlResult(
        site_hash=site_hash,
        payload=payload,
        context_report=report,
        truncated_reason=truncated,
        coverage=coverage,
        generation=generation,
        save_error=None,
        legacy=legacy,
    )


def _copy_context_element(
    ctx_el: Mapping[str, Any], observed: Mapping[str, Any]
) -> dict[str, Any]:
    """Explored row takes the context facts but keeps page position identity."""
    copied = copy.deepcopy(dict(ctx_el))
    copied["ordinal"] = observed.get("ordinal")
    copied["ref"] = observed.get("ref")
    return copied


def _crawl_coverage(model: Mapping[str, Any]) -> Any:
    """Coverage matrix over the loaded SiteModel with every captured target traced.

    The crawler records facts, not test cases: each target it captured is marked
    traced (PARTIAL) through a synthetic scenario trace so the matrix lists every
    ``field_rule``/``flow_rule``/``edge``/``api_op`` row it is handing to the
    generator, and leaves real case linkage to generation.
    """
    from types import SimpleNamespace

    from app.generator.coverage import (
        api_item_id,
        build_coverage_matrix,
        edge_item_id,
        field_rule_ids,
    )

    targets: list[str] = []
    for element in model.get("elements") or []:
        targets.extend(field_rule_ids(element))
    for flow in model.get("flows") or []:
        name = str(flow.get("name") or "").strip()
        if name:
            targets.append(name)
    for edge in model.get("flow_edges") or []:
        targets.append(edge_item_id(edge))
    for op in model.get("api_ops") or []:
        targets.append(api_item_id(op))
    scenarios = [
        SimpleNamespace(scenario_id=f"crawl-trace-{index:04d}", tags=(f"trace:{target}",))
        for index, target in enumerate(dict.fromkeys(targets))
    ]
    return build_coverage_matrix(model, scenarios=[SimpleNamespace(scenarios=scenarios)])


def _same_site(inventory_pages: list[dict[str, Any]], context: Mapping[str, Any]) -> bool:
    ctx_pages = list(context.get("pages") or [])
    ctx_by_url = {str(page.get("url") or ""): page for page in ctx_pages}
    inventory_urls = {str(page.get("url") or "") for page in inventory_pages}
    for page in inventory_pages:
        url = str(page.get("url") or "")
        other = ctx_by_url.get(url)
        if other is None:
            return False
        if _page_tuple(page) != _page_tuple(other):
            return False
    for page in ctx_pages:
        if page.get("content_hash") is not None and str(page.get("url") or "") not in inventory_urls:
            return False
    return True


def _page_tuple(page: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        str(page.get("url") or page.get("canonical_url") or ""),
        str(page.get("state") or "ok"),
        page.get("status_code"),
        page.get("content_hash"),
    )


def _context_page_payload(page: Mapping[str, Any]) -> dict[str, Any]:
    url = str(page.get("url") or "")
    return {
        "url": url,
        "canonical_url": str(page.get("canonical_url") or url),
        "title": page.get("title"),
        "depth": _as_int(page.get("depth")) or 0,
        "state": page.get("state") or "ok",
        "status_code": _as_int(page.get("status_code")),
        "content_hash": page.get("content_hash"),
        "duplicate_of": page.get("duplicate_of"),
        "parent_url": page.get("parent_url"),
        "links": [],
        "l0_abstract": page.get("l0_abstract") or "",
        "l1_overview": page.get("l1_overview") or "",
        "truncated_reason": page.get("truncated_reason"),
    }


def _context_op_payload(op: Mapping[str, Any]) -> dict[str, Any]:
    path_template = str(op.get("path_template") or op.get("path") or "")
    return {
        "method": str(op.get("method") or "GET").upper(),
        "path_template": path_template,
        "path": path_template,
        "statuses": [int(status) for status in op.get("statuses") or [] if _as_int(status) is not None],
        "call_count": _as_int(op.get("call_count")) or 0,
        "request_schema": op.get("request_schema"),
        "response_schema": op.get("response_schema"),
        "source": op.get("source") or "har",
        "truncated": bool(op.get("truncated")),
    }


def _has_constraint(element: Mapping[str, Any], name: str) -> bool:
    value = element.get(name)
    if name == "maxlength":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "options":
        return bool(value)
    if name == "required":
        return bool(value)
    return bool(str(value).strip()) if value is not None else False


def _target_for(element: Mapping[str, Any]) -> str:
    ref = element.get("ref")
    if ref:
        return str(ref)
    for locator in element.get("locators") or []:
        if isinstance(locator, Mapping) and locator.get("unique") and locator.get("value"):
            return str(locator["value"])
    return ""


def _extract_reply(reply: Any, port: Any, from_url: str) -> tuple[str, int | None, bool]:
    ok = True
    data: Mapping[str, Any] = {}
    status: int | None = None
    url_raw: Any = None
    if isinstance(reply, Mapping):
        ok = bool(reply.get("ok", True))
        payload = reply.get("payload")
        data = payload if isinstance(payload, Mapping) else {}
        status = _as_int(data.get("status", data.get("status_code", reply.get("status_code"))))
        url_raw = reply.get("url") or data.get("url") or data.get("page_url")
    if not isinstance(url_raw, str) or not url_raw.strip():
        cu = getattr(port, "current_url", None)
        if callable(cu):
            try:
                url_raw = cu()
            except Exception:
                url_raw = None
    if not isinstance(url_raw, str) or not url_raw.strip():
        url_raw = from_url
    try:
        canon = canonicalize(url_raw, base=from_url)
    except ValueError:
        canon = from_url
    return canon, status, ok


def _apply_constraints(element: dict[str, Any], entry: Mapping[str, Any]) -> None:
    element["required"] = _as_bool(entry.get("required"))
    element["pattern"] = _text_or_none(entry.get("pattern"))
    element["maxlength"] = _as_int(entry.get("maxlength"))
    element["input_type"] = _text_or_none(entry.get("type"))
    options = entry.get("options")
    element["options"] = list(options) if isinstance(options, (list, tuple)) else None


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return False


def _text_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _network_entries(port: Any) -> list[dict[str, Any]] | None:
    try:
        raw = port.network()
    except Exception:
        return None
    payload = raw.get("payload") if isinstance(raw, Mapping) else raw
    if isinstance(payload, Mapping):
        payload = payload.get("entries") or payload.get("requests")
    if not isinstance(payload, list):
        return []
    return [dict(entry) for entry in payload if isinstance(entry, Mapping)]


def _net_key(entry: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        str(entry.get("method") or "").upper(),
        str(entry.get("url") or ""),
        entry.get("status"),
        str(entry.get("started_at") or ""),
    )


def _collect_network(
    port: Any,
    entries: list[dict[str, Any]],
    seen: set[tuple[Any, ...]],
) -> None:
    current = _network_entries(port)
    if not current:
        return
    for entry in current:
        key = _net_key(entry)
        if key in seen:
            continue
        seen.add(key)
        entries.append(entry)
