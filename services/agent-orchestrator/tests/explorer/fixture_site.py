"""Real stdlib HTTP fixture site for the crawler tests (F-031).

20 pages served by ``ThreadingHTTPServer`` on an ephemeral port: the root, 17
detail pages, one 500 and a byte-identical duplicate pair. ``HttpSiteAdapter``
implements the Browser port over urllib so the crawler is exercised end to end
without a browser process.
"""

from __future__ import annotations

import re
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DETAIL_PAGES = [f"/page/{index:02d}" for index in range(1, 17)]


def site20() -> dict[str, dict[str, Any]]:
    """The 20-page inventory used by F-031 AC-1 (root + 3 special + 16 detail)."""
    pages: dict[str, dict[str, Any]] = {
        "/": {"title": "Trang chủ", "status": 200, "links": []},
        "/error": {"title": "Lỗi máy chủ", "status": 500, "links": []},
        "/dup-a": {"title": "Bản sao", "status": 200, "links": ["/"]},
        "/dup-b": {"title": "Bản sao", "status": 200, "links": ["/"]},
    }
    for path in DETAIL_PAGES:
        pages[path] = {"title": f"Trang {path.rsplit('/', 1)[-1]}", "status": 200,
                       "links": ["/", "/page/16"]}
    pages["/"]["links"] = [path for path in pages if path != "/"]
    return pages


class _Handler(BaseHTTPRequestHandler):
    routes: Mapping[str, Mapping[str, Any]] = {}

    def do_GET(self) -> None:  # noqa: N802 - http.server contract
        path = urlsplit(self.path).path
        page = self.routes.get(path)
        if page is None:
            body = "<html><body><h1>404</h1></body></html>"
            self.send_response(404)
        else:
            anchors = "".join(f'<a href="{href}">{href}</a>' for href in page["links"])
            body = (
                "<html><body><h1>{title}</h1><nav>{anchors}</nav></body></html>".format(
                    title=page["title"], anchors=anchors
                )
            )
            self.send_response(int(page["status"]))
        raw = body.encode("utf-8")
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - contract
        return


@contextmanager
def serve_site(pages: Mapping[str, Mapping[str, Any]] | None = None) -> Iterator[str]:
    handler = type("FixtureSiteHandler", (_Handler,), {"routes": dict(pages or site20())})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class HttpSiteAdapter:
    """Browser port over urllib: the same keys the MCP binding returns."""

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
        return {
            "ok": status < 400,
            "status_code": status,
            "url": final_url,
            "title": title,
            "payload": {"status": status, "url": final_url, "title": title, "links": links},
            "attempts": 1,
        }

    def links(self) -> list[dict[str, Any]]:
        return []

    def close(self) -> None:
        return


def _title(body: str) -> str:
    match = re.search(r"<h1>(.*?)</h1>", body, re.S)
    return match.group(1).strip() if match else ""


def _anchors(body: str) -> list[str]:
    return [match.group(1) for match in re.finditer(r'<a href="([^"]+)"', body)]
