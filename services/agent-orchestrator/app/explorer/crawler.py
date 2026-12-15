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

import hashlib
import heapq
import json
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
