"""F-031 Crawler & Page Inventory -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam:

  app.explorer.crawler.CrawlConfig(entry_url, max_depth=3, max_pages=200, timeout_ms=...)
  app.explorer.crawler.crawl(config, adapter) -> CrawlResult
      CrawlResult.rows           list[PageInventoryRow] with
          url, title, status_code, state, depth, parent_url, content_hash,
          duplicate_of, truncated_reason
      CrawlResult.truncated_reason
      CrawlResult.elapsed_ms
  adapter.navigate(url) -> {"ok": bool, "payload": {"status", "title", "links"}, "attempts": int}
      ("links" are same-origin hrefs discovered on the page)

The fixture server is a deterministic local 20-page site with one HTTP 500 page
and two byte-identical pages.  No network is used.  No pytest.skip/xfail.
"""
from __future__ import annotations

import contextlib
import http.server
import importlib
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest


def _module(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ModuleNotFoundError as exc:
        raise AssertionError(
            f"M-010 seam {dotted!r} is not implemented yet (expected-red before dev): {exc}"
        ) from exc


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


def _html(title: str, links: list[str]) -> str:
    anchors = "".join(f'<a href="{href}">{href}</a>' for href in links)
    return f"<html><head><title>{title}</title></head><body><h1>{title}</h1>{anchors}</body></html>"


def _site_routes():
    routes = {}
    root_links = [f"/page/{i:02d}" for i in range(1, 17)] + ["/error", "/dup-a", "/dup-b"]
    routes["/"] = ("Trang chủ", 200, root_links)
    for i in range(1, 17):
        routes[f"/page/{i:02d}"] = (f"Trang {i}", 200, ["/", "/page/16"])
    routes["/error"] = ("Lỗi máy chủ", 500, [])
    routes["/dup-a"] = ("Trùng A", 200, ["/"])
    routes["/dup-b"] = ("Trùng A", 200, ["/"])  # byte-identical body with /dup-a
    assert len(routes) == 20
    return routes


class _SiteHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        path = self.path.split("?")[0]
        page = self.server.routes.get(path)
        if page is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        title, status, links = page
        body = _html(title, links).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return


@contextlib.contextmanager
def _serve(routes):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SiteHandler)
    server.routes = routes
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


_TITLE = re.compile(r"<title>(.*?)</title>", re.S)
_HREF = re.compile(r'href="([^"]+)"')


class _HttpSiteAdapter:
    """Deterministic adapter: one real GET against the fixture server per page."""

    def navigate(self, url):
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                status = resp.status
                body = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            status = exc.code
            body = exc.read().decode("utf-8", "replace")
        title = _TITLE.search(body)
        links = [urllib.parse.urljoin(url, href) for href in _HREF.findall(body)]
        return {
            "ok": status < 400,
            "payload": {
                "status": status,
                "title": title.group(1) if title else "",
                "links": links,
            },
            "attempts": 1,
        }


def _crawler():
    crawler = _module("app.explorer.crawler")
    return getattr(crawler, "CrawlConfig"), getattr(crawler, "crawl")


def _paths(result):
    return [str(_get(row, "url")) for row in _as_list(result, "rows")]


def _row_for(result, suffix):
    for row in _as_list(result, "rows"):
        if str(_get(row, "url")).endswith(suffix):
            return row
    raise AssertionError(f"no inventory row ending with {suffix!r}: {_paths(result)}")


# --------------------------------------------------------------------------
# F-031 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f031_ac1_twenty_page_fixture_is_fully_inventoried_within_120s():
    CrawlConfig, crawl = _crawler()
    routes = _site_routes()
    with _serve(routes) as base:
        started = time.monotonic()
        result = crawl(CrawlConfig(entry_url=base, max_depth=3, max_pages=200), _HttpSiteAdapter())
        elapsed = time.monotonic() - started

    rows = _as_list(result, "rows")
    assert len(rows) == 20, f"expected 20 inventory rows, got {len(rows)}: {_paths(result)}"
    assert elapsed < 120.0, f"crawl exceeded the 120 s budget ({elapsed:.2f}s)"
    reported = _get(result, "elapsed_ms")
    if reported is not None:
        assert reported < 120_000

    expected_urls = {base + path for path in routes}
    assert set(_paths(result)) == expected_urls


def test_f031_ac2_two_crawls_produce_the_same_ordered_inventory():
    CrawlConfig, crawl = _crawler()
    with _serve(_site_routes()) as base:
        first = crawl(CrawlConfig(entry_url=base), _HttpSiteAdapter())
        second = crawl(CrawlConfig(entry_url=base), _HttpSiteAdapter())

    def fingerprint(result):
        return [
            (str(_get(row, "url")), _get(row, "depth"))
            for row in _as_list(result, "rows")
        ]

    assert fingerprint(first) == fingerprint(second)


def test_f031_ac3_url_and_content_hash_dedupe_keep_one_row_each():
    CrawlConfig, crawl = _crawler()
    with _serve(_site_routes()) as base:
        result = crawl(CrawlConfig(entry_url=base), _HttpSiteAdapter())

    paths = _paths(result)
    assert len(paths) == len(set(paths)), f"duplicate URL rows: {paths}"
    assert sum(1 for path in paths if path.endswith("/page/16")) == 1

    duplicate = _row_for(result, "/dup-b")
    original = str(_get(duplicate, "duplicate_of") or "")
    assert _get(duplicate, "state") == "duplicate"
    assert original.endswith("/dup-a"), f"duplicate_of must point at /dup-a, got {original!r}"


def test_f031_ac4_depth_and_page_limits_stop_the_crawl_and_record_the_reason():
    CrawlConfig, crawl = _crawler()
    with _serve(_site_routes()) as base:
        result = crawl(CrawlConfig(entry_url=base, max_depth=1, max_pages=5), _HttpSiteAdapter())

    rows = _as_list(result, "rows")
    assert len(rows) <= 5, f"max_pages=5 was exceeded: {len(rows)}"
    assert max(int(_get(row, "depth")) for row in rows) <= 1
    reason = _get(result, "truncated_reason")
    if reason is None:
        reason = _get(rows[-1], "truncated_reason")
    assert reason, "a budget-limited crawl must record why it stopped"


def test_f031_ac5_http_500_page_stays_inventory_state_error_and_crawl_survives():
    CrawlConfig, crawl = _crawler()
    routes = _site_routes()
    with _serve(routes) as base:
        result = crawl(CrawlConfig(entry_url=base), _HttpSiteAdapter())

    error = _row_for(result, "/error")
    assert _get(error, "state") == "error"
    assert _get(error, "status_code") == 500

    paths = set(_paths(result))
    others = {base + path for path in routes if path != "/error"}
    assert others <= paths, f"crawl lost reachable pages: {sorted(others - paths)}"
