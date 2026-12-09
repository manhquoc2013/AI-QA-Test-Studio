"""F-030 Playwright MCP adapter -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam (design has not landed yet, so these names ARE the contract):

  app.browser.mcp_binding.PlaywrightMcpAdapter(runner, *, timeout_ms=5000, max_retries=2)
  adapter.navigate(url)            -> {"ok": bool, "payload": dict, "attempts": int}
  adapter.click(ref)               -> {"ok": bool, "payload": dict, "attempts": int}
  adapter.type(ref, text)          -> {"ok": bool, "payload": dict, "attempts": int}
  adapter.network()                -> {"ok": bool, "payload": list[dict], "attempts": int}
  adapter.snapshot(url, include_iframes=False)
                                   -> {"nodes": list[dict], "truncated": bool}  (exactly 2 keys)
  exceptions: McpCallTimeout(attempts), McpUnavailable

  runner protocol: .call(tool, arguments) and .restart(); a tool name contains the
  op keyword (navigate/click/type/snapshot/network).  TimeoutError means "this
  attempt exceeded timeout_ms"; OSError/ConnectionError means "subprocess died".

Every test carries the AC id it grades.  There is no pytest.skip/xfail: a missing
implementation seam fails the test loudly.
"""
from __future__ import annotations

import contextlib
import http.server
import importlib
import json
import re
import socket
import threading
import time
import urllib.error
import urllib.request

import pytest


# --------------------------------------------------------------------------
# seam helpers -- convert a missing implementation into a loud failure
# --------------------------------------------------------------------------
def _module(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ModuleNotFoundError as exc:  # expected before dev lands the module
        raise AssertionError(
            f"M-010 seam {dotted!r} is not implemented yet (expected-red before dev): {exc}"
        ) from exc


def _attr(dotted: str, name: str):
    mod = _module(dotted)
    if not hasattr(mod, name):
        raise AssertionError(
            f"M-010 seam {dotted}.{name} is not implemented yet (expected-red before dev)"
        )
    return getattr(mod, name)


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


# --------------------------------------------------------------------------
# deterministic local fixture server -- 20 linked pages, one HTTP 500
# --------------------------------------------------------------------------
def _html(title: str, links: list[str]) -> str:
    anchors = "".join(f'<a href="{href}">{href}</a>' for href in links)
    return f"<html><head><title>{title}</title></head><body><h1>{title}</h1>{anchors}</body></html>"


def _site_routes() -> dict[str, tuple[str, int, list[str]]]:
    routes: dict[str, tuple[str, int, list[str]]] = {}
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
    def do_GET(self):  # noqa: N802 - stdlib naming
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

    def log_message(self, *args):  # silence the fixture server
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


class _StubRunner:
    """In-process JSON-RPC stand-in: records calls, can be told to restart."""

    def __init__(self, handler):
        self._handler = handler
        self.calls: list[dict] = []
        self.restarts = 0

    def call(self, tool, arguments):
        self.calls.append({"tool": tool, "arguments": dict(arguments)})
        return self._handler(tool, dict(arguments))

    def restart(self):
        self.restarts += 1


_TITLE = re.compile(r"<title>(.*?)</title>", re.S)
_HREF = re.compile(r'href="([^"]+)"')


def _http_handler(tool, arguments):
    low = tool.lower()
    if "navigate" in low:
        url = arguments["url"]
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                body = resp.read().decode("utf-8", "replace")
                status = resp.status
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            status = exc.code
        title = _TITLE.search(body)
        return {
            "status": status,
            "url": url,
            "title": title.group(1) if title else "",
            "links": _HREF.findall(body),
        }
    if "snapshot" in low:
        return {
            "role": "RootWebArea",
            "name": "root",
            "children": [
                {"role": "textbox", "name": "Email", "value": ""},
                {"role": "button", "name": "Gửi", "value": ""},
            ],
        }
    if "click" in low or "type" in low:
        return {"ok": True}
    if "network" in low:
        return {
            "entries": [
                {
                    "method": "GET",
                    "url": "http://fixture/api/users/1",
                    "status": 200,
                    "resource_type": "fetch",
                }
            ]
        }
    raise AssertionError(f"unexpected MCP tool {tool!r}")


def _large_tree(children: int = 2500) -> dict:
    nodes = [
        {
            "role": "generic",
            "name": f"n{i}",
            "value": "",
            "outerHTML": "<div class='secret'>raw</div>",
            "rawHtml": "<html><body><div>x</div></body></html>",
        }
        for i in range(children)
    ]
    return {"role": "RootWebArea", "name": "big", "children": nodes}


def _closed_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


# --------------------------------------------------------------------------
# F-030 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f030_ac1_five_capabilities_map_to_the_mcp_runner_on_the_20_page_fixture():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    routes = _site_routes()
    with _serve(routes) as base:
        runner = _StubRunner(_http_handler)
        adapter = Adapter(runner, timeout_ms=2000, max_retries=2)

        statuses = []
        for path in routes:
            result = adapter.navigate(base + path)
            assert isinstance(result, dict), result
            assert {"ok", "payload", "attempts"} <= set(result), result
            assert isinstance(result["ok"], bool)
            assert isinstance(result["attempts"], int) and result["attempts"] >= 1
            statuses.append(result["payload"]["status"])

        assert len(statuses) == 20
        assert statuses.count(200) == 19
        assert statuses.count(500) == 1

        for call in (
            lambda: adapter.navigate(base + "/"),
            lambda: adapter.click("[e1]"),
            lambda: adapter.type("[e1]", "hello"),
            lambda: adapter.network(),
        ):
            result = call()
            assert {"ok", "payload", "attempts"} <= set(result)
            assert isinstance(result["ok"], bool)
            assert result["attempts"] >= 1

        snapshot = adapter.snapshot(base + "/", include_iframes=False)
        assert set(snapshot) == {"nodes", "truncated"}
        assert isinstance(snapshot["nodes"], list)
        assert isinstance(snapshot["truncated"], bool)

        tools = [entry["tool"].lower() for entry in runner.calls]
        for keyword in ("navigate", "click", "type", "snapshot", "network"):
            assert any(keyword in tool for tool in tools), (keyword, tools)


def test_f030_ac2_timeout_after_two_retries_raises_typed_error_with_attempts():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    McpCallTimeout = _attr("app.browser.mcp_binding", "McpCallTimeout")

    calls: list[str] = []

    def timed_out(tool, arguments):
        # A transport-level timeout is a retryable attempt failure.  Raise it
        # deterministically instead of sleeping under a short deadline: a starved
        # join() could let a 150 ms sleep finish before the 40 ms check and turn
        # the node green/flaky (code review: timing-marginal).  The adapter's own
        # wall-clock deadline is graded by tests/browser/test_mcp_binding_adapter.py.
        calls.append(tool)
        raise TimeoutError(f"{tool} attempt exceeded timeout_ms")

    runner = _StubRunner(timed_out)
    adapter = Adapter(runner, timeout_ms=40, max_retries=2)
    with pytest.raises(McpCallTimeout) as info:
        adapter.navigate("http://127.0.0.1:9/never")

    assert len(calls) == 3, f"expected 1 attempt + 2 retries, got {len(calls)}"
    assert getattr(info.value, "attempts", None) == 3
    assert runner.restarts == 0, "a timed-out attempt must not respawn the browser process"


def test_f030_ac3_snapshot_payload_is_reduced_and_never_carries_raw_html():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    tree = _large_tree(2500)
    adapter = Adapter(_StubRunner(lambda tool, arguments: tree), timeout_ms=2000)

    snapshot = adapter.snapshot("http://fixture/big")
    assert set(snapshot) == {"nodes", "truncated"}
    assert isinstance(snapshot["truncated"], bool)

    allowed = {"ref", "role", "name", "value", "depth", "parent_ref"}
    for node in snapshot["nodes"]:
        assert set(node) <= allowed, f"node leaked extra fields: {sorted(set(node) - allowed)}"
        for key in ("ref", "role", "name", "value", "depth"):
            assert key in node, (key, node)

    blob = json.dumps(snapshot["nodes"], ensure_ascii=False)
    for forbidden in ("outerHTML", "<html", "<div"):
        assert forbidden not in blob, f"raw HTML marker {forbidden!r} reached the payload"


def test_f030_ac4_dead_subprocess_restarts_once_and_recovers():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    state = {"calls": 0}

    def dies_once(tool, arguments):
        state["calls"] += 1
        if state["calls"] == 1:
            raise ConnectionResetError("subprocess died")
        return {"status": 200, "url": arguments.get("url"), "title": "ok", "links": []}

    runner = _StubRunner(dies_once)
    adapter = Adapter(runner, timeout_ms=2000, max_retries=2)
    result = adapter.navigate("http://fixture/")

    assert runner.restarts == 1, "a dead subprocess must be restarted exactly once"
    assert result["ok"] is True


def test_f030_ac4_dead_twice_raises_mcp_unavailable_without_traceback():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    McpUnavailable = _attr("app.browser.mcp_binding", "McpUnavailable")

    def always_dead(tool, arguments):
        raise ConnectionResetError("subprocess died again")

    runner = _StubRunner(always_dead)
    adapter = Adapter(runner, timeout_ms=2000, max_retries=2)
    with pytest.raises(McpUnavailable) as info:
        adapter.navigate("http://fixture/")

    assert runner.restarts == 1, "restart must be attempted once, not in a loop"
    assert "Traceback" not in str(info.value)


def test_f030_ac5_closed_port_raises_mcp_unavailable_within_budget():
    Adapter = _attr("app.browser.mcp_binding", "PlaywrightMcpAdapter")
    McpUnavailable = _attr("app.browser.mcp_binding", "McpUnavailable")
    port = _closed_port()

    def refused(tool, arguments):
        raise ConnectionRefusedError(f"127.0.0.1:{port} is closed")

    adapter = Adapter(_StubRunner(refused), timeout_ms=300, max_retries=2)
    started = time.monotonic()
    with pytest.raises(McpUnavailable):
        adapter.navigate(f"http://127.0.0.1:{port}/")
    assert time.monotonic() - started < 1.0, "a closed port must fail fast, not hang the crawl"


def test_f030_ac5_crawl_completes_when_the_adapter_is_unavailable():
    crawler = _module("app.explorer.crawler")
    CrawlConfig = getattr(crawler, "CrawlConfig")
    crawl = getattr(crawler, "crawl")
    McpUnavailable = _attr("app.browser.mcp_binding", "McpUnavailable")

    entry = "http://fixture/"
    bad = entry + "bad"

    class FlakyAdapter:
        def navigate(self, url):
            if url == bad:
                raise McpUnavailable("browser closed")
            links = [entry + "a", bad] if url == entry else []
            return {
                "ok": True,
                "payload": {"status": 200, "title": "ok", "links": links},
                "attempts": 1,
            }

    result = crawl(CrawlConfig(entry_url=entry), FlakyAdapter())
    rows = _as_list(result, "rows")
    by_url = {str(_get(row, "url")): row for row in rows}

    assert bad in by_url, f"the unreachable page must stay in the inventory: {sorted(by_url)}"
    assert _get(by_url[bad], "state") == "error"
    assert entry + "a" in by_url and _get(by_url[entry + "a"], "state") == "ok"
