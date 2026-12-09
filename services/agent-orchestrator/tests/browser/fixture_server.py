"""In-process HTTP fixture site + a Browser port over urllib (F-030 / F-031).

``serve_pages`` starts a stdlib ``ThreadingHTTPServer`` on an ephemeral port and
yields the base URL; ``HttpBrowserAdapter`` implements the same port the MCP
binding exposes, so crawler tests exercise real HTTP without a browser.
"""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen


def default_pages() -> dict[str, dict[str, Any]]:
    """20 pages: root + 17 detail pages + one 500 + a content-duplicate pair."""
    pages: dict[str, dict[str, Any]] = {
        "/": {"title": "Trang chủ", "status": 200, "links": []},
        "/error": {"title": "Lỗi máy chủ", "status": 500, "links": []},
        "/dup-a": {"title": "Bản sao", "status": 200, "links": ["/"]},
        "/dup-b": {"title": "Bản sao", "status": 200, "links": ["/"]},
    }
    for index in range(1, 18):
        path = f"/page/{index:02d}"
        pages[path] = {"title": f"Trang {index:02d}", "status": 200, "links": ["/", "/page/16"]}
    pages["/"]["links"] = [path for path in pages if path != "/"]
    pages["/page/16"]["links"] = ["/"]
    return pages


class _Handler(BaseHTTPRequestHandler):
    pages: Mapping[str, Mapping[str, Any]] = {}
    hits: list[str] = []

    def do_GET(self) -> None:  # noqa: N802 - http.server contract
        path = urlsplit(self.path).path
        self.hits.append(path)
        page = self.pages.get(path)
        if page is None:
            body = "<html><body><h1>404</h1></body></html>"
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body.encode("utf-8"))))
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))
            return
        anchors = "".join(f'<a href="{href}">{href}</a>' for href in page["links"])
        body = (
            "<html><body>"
            f"<h1>{page['title']}</h1>"
            f"<nav>{anchors}</nav>"
            "</body></html>"
        )
        raw = body.encode("utf-8")
        self.send_response(int(page["status"]))
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - http.server contract
        return


@contextmanager
def serve_pages(pages: Mapping[str, Mapping[str, Any]] | None = None) -> Iterator[str]:
    """Yield ``http://127.0.0.1:<port>`` serving ``pages``."""
    handler = type("FixtureHandler", (_Handler,), {"pages": dict(pages or default_pages()), "hits": []})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class HttpBrowserAdapter:
    """Browser port over urllib: same keys the MCP binding returns."""

    def __init__(self) -> None:
        self.navigations: list[str] = []

    def navigate(self, url: str) -> dict[str, Any]:
        self.navigations.append(url)
        try:
            with urlopen(Request(url, headers={"User-Agent": "m010-test"}), timeout=10) as response:
                body = response.read().decode("utf-8", "replace")
                status = int(response.status)
                final_url = response.geturl()
        except HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            status = int(exc.code)
            final_url = url
        except URLError as exc:
            return {"ok": False, "status_code": None, "url": url, "title": None,
                    "error": str(exc)}
        title = _title(body)
        links = _anchors(body)
        payload = {"status": status, "url": final_url, "title": title, "links": links}
        return {
            "ok": status < 400,
            "status_code": status,
            "url": final_url,
            "title": title,
            "payload": payload,
            "attempts": 1,
        }

    def links(self) -> list[dict[str, Any]]:
        return []

    def close(self) -> None:
        return


def _title(body: str) -> str:
    import re

    match = re.search(r"<h1>(.*?)</h1>", body, re.S)
    return match.group(1).strip() if match else ""


def _anchors(body: str) -> list[str]:
    import re

    return [match.group(1) for match in re.finditer(r'<a href="([^"]+)"', body)]


def absolute_links(links: list[str], base: str) -> list[str]:
    return [urljoin(base, link) for link in links]


def as_json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)
