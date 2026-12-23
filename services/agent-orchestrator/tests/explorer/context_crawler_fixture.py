"""Scripted Browser-port fixture for the F-105 context-aware crawler oracle.

The port mirrors the ``PlaywrightMcpBinding`` reply shapes the explorer already
consumes (``navigate``/``snapshot``/``form_attributes``/``type``/``click``/
``network``) over an in-memory site so the context-aware crawler can be driven
deterministically: no browser process, no network, every interaction recorded.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Mapping

ORIGIN = "https://fixture.test"
_ROLE_LOCATOR = re.compile(
    r"^(?P<role>[A-Za-z]+)\[name=['\"](?P<name>[^'\"]+)['\"]\]$"
)


def url(path: str, origin: str = ORIGIN) -> str:
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return origin + (path if path.startswith("/") else "/" + path)


def _path_of(full: str) -> str:
    for prefix in ("https://", "http://"):
        if full.startswith(prefix):
            rest = full[len(prefix):]
            slash = rest.find("/")
            return "/" if slash < 0 else rest[slash:]
    return full


def _net(
    method: str, path: str, status: int, resource_type: str, started_at: str
) -> dict[str, Any]:
    return {
        "method": method,
        "url": url(path),
        "status": status,
        "resource_type": resource_type,
        "started_at": started_at,
    }


def _node(
    ref: str | None,
    role: str,
    name: str,
    *,
    value: str = "",
    depth: int = 0,
    href: str | None = None,
    action: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    node: dict[str, Any] = {
        "ref": ref,
        "role": role,
        "name": name,
        "value": value,
        "depth": depth,
    }
    if href is not None:
        node["_href"] = href
    if action is not None:
        node["_action"] = dict(action)
    return node


ORDER_NETWORK: list[dict[str, Any]] = [
    _net("GET", "/api/orders/1", 200, "xhr", "act-1"),
    _net("GET", "/api/orders/2", 200, "xhr", "act-2"),
    _net("GET", "/api/orders/3", 200, "xhr", "act-3"),
    _net("POST", "/api/orders", 400, "fetch", "act-4"),
    _net("POST", "/api/orders", 500, "fetch", "act-5"),
    _net("GET", "/img/banner.png", 200, "image", "act-6"),
    _net("GET", "/css/theme.css", 200, "stylesheet", "act-7"),
    _net("GET", "/fonts/inter.woff2", 200, "font", "act-8"),
    _net("GET", "/form", 200, "document", "act-9"),
]


def base_site() -> dict[str, dict[str, Any]]:
    """A small multi-behaviour site covering every F-105 acceptance branch."""
    return copy.deepcopy(
        {
            "/": {
                "title": "Trang chủ",
                "status": 200,
                "content": "home-v1",
                "links": [
                    "/form",
                    "/login",
                    "/captcha",
                    "/stay",
                    "/spa",
                    "/ambig",
                    "/invalid",
                    "/out",
                ],
                "nodes": [
                    _node("[e1]", "link", "Mở form", href="/form", action={"to": "/form"}),
                    _node("[e2]", "link", "Ở lại", href="/stay", action={"to": "/stay"}),
                ],
                "attributes": {
                    "[e1]": {"label": "Mở form", "id": "open-form"},
                    "[e2]": {"label": "Ở lại", "id": "stay-link"},
                },
                "on_load_network": [_net("GET", "/", 200, "document", "load-home-1")],
            },
            "/form": {
                "title": "Đăng ký",
                "status": 200,
                "content": "form-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "textbox", "Mã đơn"),
                    _node("[e2]", "textbox", "Email"),
                    _node("[e3]", "spinbutton", "Tuổi"),
                    _node("[e4]", "combobox", "Quốc gia"),
                    _node("[e5]", "textbox", "Ghi chú"),
                    _node("[e6]", "textbox", "Token ẩn"),
                    _node(
                        "[e7]",
                        "button",
                        "Gửi đơn",
                        action={"to": "/done", "network": ORDER_NETWORK},
                    ),
                    _node(
                        "[e8]",
                        "button",
                        "Gửi lỗi",
                        action={"to": "/server-error", "status": 500},
                    ),
                ],
                "attributes": {
                    "[e1]": {
                        "type": "text",
                        "required": True,
                        "pattern": r"^[A-Z]{2}-\d{4}$",
                        "maxlength": 7,
                        "label": "Mã đơn",
                        "id": "order-code",
                    },
                    "[e2]": {
                        "type": "email",
                        "required": True,
                        "maxlength": 40,
                        "label": "Email",
                        "id": "email",
                    },
                    "[e3]": {
                        "type": "number",
                        "maxlength": 3,
                        "label": "Tuổi",
                        "id": "age",
                    },
                    "[e4]": {
                        "options": ["VN", "US", "JP"],
                        "label": "Quốc gia",
                        "id": "country",
                    },
                    "[e6]": {"type": "hidden", "label": "Token ẩn", "id": "csrf-token"},
                    "[e7]": {"label": "Gửi đơn", "id": "submit-order"},
                    "[e8]": {"label": "Gửi lỗi", "id": "submit-fail"},
                },
                "on_load_network": [
                    _net("GET", "/form", 200, "document", "load-form-1"),
                    _net("GET", "/css/app.css", 200, "stylesheet", "load-form-2"),
                    _net("GET", "/img/logo.png", 200, "image", "load-form-3"),
                    _net("GET", "/fonts/a.woff2", 200, "font", "load-form-4"),
                ],
            },
            "/login": {
                "title": "Đăng nhập",
                "status": 200,
                "content": "login-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "textbox", "Tên đăng nhập"),
                    _node("[e2]", "textbox", "Mật khẩu"),
                    _node("[e3]", "button", "Đăng nhập", action={"to": "/session"}),
                ],
                "attributes": {
                    "[e1]": {
                        "type": "text",
                        "required": True,
                        "label": "Tên đăng nhập",
                        "id": "username",
                    },
                    "[e2]": {
                        "type": "password",
                        "required": True,
                        "label": "Mật khẩu",
                        "id": "password",
                    },
                    "[e3]": {"label": "Đăng nhập", "id": "login-submit"},
                },
                "on_load_network": [],
            },
            "/session": {
                "title": "Phiên",
                "status": 200,
                "content": "session-v1",
                "links": [],
                "nodes": [],
                "attributes": {},
                "on_load_network": [],
            },
            "/captcha": {
                "title": "Xác minh",
                "status": 200,
                "content": "captcha-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "button", "Xác minh captcha", action={"to": "/done"}),
                ],
                "attributes": {"[e1]": {"label": "Xác minh captcha", "id": "verify"}},
                "on_load_network": [],
            },
            "/done": {
                "title": "Hoàn tất",
                "status": 200,
                "content": "done-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "link", "Trang chủ", href="/", action={"to": "/"}),
                ],
                "attributes": {"[e1]": {"label": "Trang chủ", "id": "home-link"}},
                "on_load_network": [],
            },
            "/stay": {
                "title": "Ở lại",
                "status": 200,
                "content": "stay-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "button", "Lọc", action={"to": None}),
                    _node("[e2]", "button", "Liên kết hỏng", action={"to": "/missing", "status": 404}),
                    _node("[e3]", "link", "Về nhà", href="/", action={"to": "/"}),
                ],
                "attributes": {
                    "[e1]": {"label": "Lọc", "id": "filter"},
                    "[e2]": {"label": "Liên kết hỏng", "id": "broken"},
                    "[e3]": {"label": "Về nhà", "id": "home-link-stay"},
                },
                "on_load_network": [],
            },
            "/missing": {
                "title": "Không tìm thấy",
                "status": 404,
                "content": "",
                "links": [],
                "nodes": [],
                "attributes": {},
                "on_load_network": [],
            },
            "/spa": {
                "title": "SPA",
                "status": 200,
                "content": "spa-v1",
                "links": [],
                "nodes": [
                    _node(
                        "[e1]",
                        "button",
                        "Sang bước 2",
                        action={"to": "/spa/step2", "spa": True},
                    ),
                ],
                "attributes": {"[e1]": {"label": "Sang bước 2", "id": "next-step"}},
                "on_load_network": [],
            },
            "/spa/step2": {
                "title": "Bước 2",
                "status": 200,
                "content": "spa-step2-v1",
                "links": [],
                "nodes": [],
                "attributes": {},
                "on_load_network": [],
            },
            "/ambig": {
                "title": "Mã giảm",
                "status": 200,
                "content": "ambig-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "textbox", "Mã giảm giá"),
                    _node("[e2]", "textbox", "Mã giảm giá"),
                ],
                "attributes": {
                    "[e1]": {
                        "type": "text",
                        "required": True,
                        "label": "Mã giảm giá",
                        "id": "coupon-a",
                    },
                    "[e2]": {
                        "type": "text",
                        "required": True,
                        "label": "Mã giảm giá",
                        "id": "coupon-b",
                    },
                },
                "on_load_network": [],
            },
            "/invalid": {
                "title": "Mẫu lạ",
                "status": 200,
                "content": "invalid-v1",
                "links": [],
                "nodes": [
                    _node("[e1]", "textbox", "Mã lạ"),
                    _node("[e2]", "button", "Xác nhận", action={"to": None}),
                ],
                "attributes": {
                    "[e1]": {
                        "type": "text",
                        "required": True,
                        "pattern": "^[A-Z]{5}$",
                        "maxlength": 2,
                        "label": "Mã lạ",
                        "id": "weird-code",
                    },
                    "[e2]": {"label": "Xác nhận", "id": "confirm"},
                },
                "on_load_network": [],
            },
            "/out": {
                "title": "Ra ngoài",
                "status": 200,
                "content": "out-v1",
                "links": [],
                "nodes": [
                    _node(
                        "[e1]",
                        "button",
                        "Ra ngoài",
                        action={"to": "https://external.example/away"},
                    ),
                ],
                "attributes": {"[e1]": {"label": "Ra ngoài", "id": "out"}},
                "on_load_network": [],
            },
            "/server-error": {
                "title": "Lỗi máy chủ",
                "status": 500,
                "content": "",
                "links": [],
                "nodes": [],
                "attributes": {},
                "on_load_network": [],
            },
        }
    )


class FakeContextPort:
    """In-memory Browser port with deterministic replies and interaction logs."""

    def __init__(
        self,
        pages: Mapping[str, Mapping[str, Any]] | None = None,
        *,
        origin: str = ORIGIN,
        raise_on: Mapping[tuple[str, str], BaseException] | None = None,
        network_raises: bool = False,
    ) -> None:
        self.origin = origin
        source = pages if pages is not None else base_site()
        self.pages: dict[str, dict[str, Any]] = {
            str(path): copy.deepcopy(dict(page)) for path, page in source.items()
        }
        self.raise_on = dict(raise_on or {})
        self.network_raises = network_raises

        self.typed: list[dict[str, Any]] = []
        self.clicked: list[dict[str, Any]] = []
        self.navigations: list[str] = []
        self.snapshot_calls: list[str] = []
        self.form_attribute_calls: list[list[str]] = []
        self.network_calls = 0
        self.trace: list[tuple[str, Any]] = []

        self._path = "/"
        self._network_log: list[dict[str, Any]] = []

    # -- helpers ----------------------------------------------------------

    def _full(self, target: str) -> str:
        return target if target.startswith(("http://", "https://")) else url(target, self.origin)

    def _same_origin(self, full: str) -> bool:
        return full.startswith(self.origin + "/") or full == self.origin

    def _page(self, path: str | None = None) -> dict[str, Any]:
        key = self._path if path is None else path
        return self.pages.get(key) or {
            "title": "",
            "status": 404,
            "content": "",
            "links": [],
            "nodes": [],
            "attributes": {},
            "on_load_network": [],
        }

    def current_url(self) -> str:
        return url(self._path, self.origin)

    def _resolve(self, target: Any) -> dict[str, Any]:
        path = self._path
        page = self._page()
        text = str(target if target is not None else "").strip()
        bare = text[1:-1] if text.startswith("[") and text.endswith("]") else text
        nodes = page.get("nodes") or []
        for node in nodes:
            ref = node.get("ref")
            if ref is None:
                continue
            ref_text = str(ref)
            ref_bare = (
                ref_text[1:-1]
                if ref_text.startswith("[") and ref_text.endswith("]")
                else ref_text
            )
            if text == ref_text or bare == ref_bare:
                return node
        for node in nodes:
            if str(node.get("name") or "") == text:
                return node
        match = _ROLE_LOCATOR.match(text)
        if match:
            role = match.group("role").lower()
            name = match.group("name")
            for node in nodes:
                if str(node.get("role") or "").lower() == role and str(
                    node.get("name") or ""
                ) == name:
                    return node
        attributes = page.get("attributes") or {}
        for node in nodes:
            attrs = attributes.get(str(node.get("ref") or "")) or {}
            if text in {str(v) for v in attrs.values() if isinstance(v, str)}:
                return node
        raise LookupError(f"target {target!r} not found on {path!r}")

    def _event(self, target: Any, node: Mapping[str, Any]) -> dict[str, Any]:
        full = url(self._path, self.origin)
        return {
            "page": full,
            "target": target,
            "ref": node.get("ref"),
            "role": node.get("role"),
            "name": node.get("name"),
            "key": f"{full}#{node.get('role')}:{node.get('name')}",
        }

    def _maybe_raise(self, kind: str, node: Mapping[str, Any]) -> None:
        for key in (
            (kind, str(node.get("name") or "")),
            (kind, str(node.get("ref") or "")),
            (kind, node.get("name")),
            (kind, node.get("ref")),
        ):
            exc = self.raise_on.get(key)  # type: ignore[arg-type]
            if exc is not None:
                raise exc

    def _public_nodes(self) -> list[dict[str, Any]]:
        public: list[dict[str, Any]] = []
        for node in self._page().get("nodes") or []:
            if node.get("ref") is None:
                continue
            public.append(
                {
                    "ref": node.get("ref"),
                    "role": node.get("role"),
                    "name": node.get("name"),
                    "value": node.get("value") or "",
                    "depth": node.get("depth") or 0,
                }
            )
        return public

    # -- Browser port -----------------------------------------------------

    def navigate(self, target: str) -> dict[str, Any]:
        full = self._full(str(target))
        self.navigations.append(full)
        self.trace.append(("navigate", full))
        path = _path_of(full)
        if not self._same_origin(full) or path not in self.pages:
            payload = {
                "status": 404,
                "status_code": 404,
                "url": full,
                "title": "",
                "links": [],
                "content": "",
            }
            return {
                "ok": False,
                "status_code": 404,
                "url": full,
                "title": "",
                "payload": payload,
                "attempts": 1,
            }
        self._path = path
        page = self.pages[path]
        for entry in page.get("on_load_network") or []:
            if entry not in self._network_log:
                self._network_log.append(dict(entry))
        body = page.get("content") or ""
        status = int(page.get("status") or 200)
        links = [url(link, self.origin) for link in page.get("links") or []]
        payload = {
            "status": status,
            "status_code": status,
            "url": full,
            "title": page.get("title") or "",
            "links": links,
            "content": body,
        }
        return {
            "ok": status < 400,
            "status_code": status,
            "url": full,
            "title": page.get("title") or "",
            "payload": payload,
            "attempts": 1,
        }

    def snapshot(self, target: str, include_iframes: bool = False) -> dict[str, Any]:
        full = self._full(str(target))
        self.snapshot_calls.append(full)
        self.trace.append(("snapshot", full))
        path = _path_of(full)
        if self._same_origin(full) and path in self.pages:
            self._path = path
        return {"nodes": self._public_nodes(), "truncated": False}

    def form_attributes(self, refs: Any) -> dict[str, dict[str, Any]]:
        wanted = [str(ref) for ref in refs]
        self.form_attribute_calls.append(wanted)
        attrs = self._page().get("attributes") or {}
        return {ref: dict(attrs[ref]) for ref in wanted if ref in attrs}

    def type(self, target: str, text: str, submit: bool = False) -> dict[str, Any]:
        node = self._resolve(target)
        self._maybe_raise("type", node)
        event = self._event(target, node)
        event["text"] = str(text)
        event["submit"] = bool(submit)
        self.typed.append(event)
        self.trace.append(("type", event["key"]))
        current = self.current_url()
        status = int(self._page().get("status") or 200)
        payload = {
            "ok": True,
            "url": current,
            "page_url": current,
            "status": status,
            "navigated": False,
        }
        return {"ok": True, "payload": payload, "attempts": 1}

    def click(self, target: str) -> dict[str, Any]:
        node = self._resolve(target)
        self._maybe_raise("click", node)
        event = self._event(target, node)
        self.clicked.append(event)
        self.trace.append(("click", event["key"]))

        action = node.get("_action")
        if action is None and node.get("_href"):
            action = {"to": node.get("_href")}
        action = dict(action or {})
        dest = action.get("to")
        current = self.current_url()
        if dest is None:
            dest_full = current
            status = int(action.get("status") or self._page().get("status") or 200)
            navigated = False
        else:
            dest_full = self._full(str(dest))
            same_origin = self._same_origin(dest_full)
            dest_path = _path_of(dest_full)
            status = action.get("status")
            if status is None:
                page = self.pages.get(dest_path) if same_origin else None
                status = int((page or {}).get("status") or 200)
            status = int(status)
            navigated = dest_full != current
            if same_origin and dest_path in self.pages:
                self._path = dest_path
        for entry in action.get("network") or []:
            self._network_log.append(dict(entry))
        payload = {
            "ok": True,
            "url": dest_full,
            "page_url": dest_full,
            "status": status,
            "navigated": navigated,
            "spa": bool(action.get("spa")),
        }
        return {"ok": True, "payload": payload, "attempts": 1}

    def network(self) -> dict[str, Any]:
        self.network_calls += 1
        if self.network_raises:
            raise RuntimeError("browser_network_requests failed")
        return {"ok": True, "payload": [dict(e) for e in self._network_log], "attempts": 1}

    def links(self) -> list[dict[str, Any]]:
        return [
            {"ref": None, "name": "", "href": url(link, self.origin)}
            for link in self._page().get("links") or []
        ]

    def close(self) -> None:
        return None
