"""F-033 API Capture -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam:

  app.explorer.api_capture.capture(entries, *, har=None, openapi=None) -> CaptureResult
  CaptureResult.ops            list[dict]: method, path_template, statuses, call_count,
                                            request_schema, response_schema, source, truncated
  CaptureResult.ignored_count  int
  CaptureResult.har_drift      list[(method, path_template)] operations seen in the HAR
                               but missing from the captured set

  NetworkEntry: {method, url, status, resource_type, request_body?, response_body?}
  Only resource_type in {xhr, fetch} becomes an api_op.
  URL template: numeric segment -> {id}; query params are compared by name.

The HAR is a static recorded fixture built in this file -- no network.
No pytest.skip/xfail.
"""
from __future__ import annotations

import importlib

import pytest


def _module(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ModuleNotFoundError as exc:
        raise AssertionError(
            f"M-010 seam {dotted!r} is not implemented yet (expected-red before dev): {exc}"
        ) from exc


def _capture():
    module = _module("app.explorer.api_capture")
    return getattr(module, "capture")


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


def _entry(method, url, status, resource_type="xhr", request=None, response=None):
    return {
        "method": method,
        "url": url,
        "status": status,
        "resource_type": resource_type,
        "request_body": request,
        "response_body": response,
    }


def _har(entries):
    return {
        "log": {
            "version": "1.2",
            "entries": [
                {
                    "request": {"method": e["method"], "url": e["url"]},
                    "response": {"status": e["status"]},
                    "_resourceType": e["resource_type"],
                }
                for e in entries
            ],
        }
    }


ENTRIES = [
    _entry("GET", "http://site/api/users/1", 200, "xhr"),
    _entry("GET", "http://site/api/users/2", 200, "fetch"),
    _entry("GET", "http://site/api/users/3", 404, "xhr"),
    _entry("POST", "http://site/api/orders", 500, "fetch", request={"qty": 1}, response={"error": "boom"}),
    _entry("GET", "http://site/api/orders?source=web&page=1", 200, "xhr"),
]

EXPECTED = {
    ("GET", "/api/users/{id}"): {200, 404},
    ("POST", "/api/orders"): {500},
    ("GET", "/api/orders"): {200},
}

OPENAPI = {
    "openapi": "3.0.0",
    "paths": {
        "/api/users/{id}": {
            "get": {
                "operationId": "getUser",
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {"id": {"type": "integer"}},
                                }
                            }
                        }
                    }
                },
            }
        },
        "/api/orders": {
            "post": {
                "operationId": "createOrder",
                "responses": {
                    "201": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {"id": {"type": "string"}},
                                }
                            }
                        }
                    }
                },
            },
            "get": {
                "operationId": "listOrders",
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "array",
                                    "items": {"type": "object"},
                                }
                            }
                        }
                    }
                },
            },
        },
    },
}


def _op_key(op):
    path = _get(op, "path_template", _get(op, "path"))
    return (_get(op, "method"), path)


def _statuses(op):
    value = _get(op, "statuses")
    if value is None:
        value = [_get(op, "status")]
    return {int(status) for status in value if status is not None}


def _openapi_schema(method, path, status):
    node = OPENAPI["paths"][path][method.lower()]["responses"][str(status)]
    return node["content"]["application/json"]["schema"]


# --------------------------------------------------------------------------
# F-033 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f033_ac1_captured_operations_equal_the_har_operation_set():
    capture = _capture()
    result = capture(ENTRIES, har=_har(ENTRIES))
    ops = _as_list(result, "ops")

    captured = {_op_key(op): _statuses(op) for op in ops}
    assert set(captured) == set(EXPECTED), (set(captured), set(EXPECTED))
    for key, statuses in EXPECTED.items():
        assert captured[key] == statuses, (key, captured[key], statuses)
    assert _as_list(result, "har_drift") == []


def test_f033_ac1_missing_operation_is_reported_as_har_drift():
    capture = _capture()
    without_post = [e for e in ENTRIES if not (e["method"] == "POST" and "/orders" in e["url"])]
    result = capture(without_post, har=_har(ENTRIES))

    drift = {(_get(item, "method"), _get(item, "path_template") if isinstance(item, dict) else tuple(item))
             for item in _as_list(result, "har_drift")}
    # tolerate either dict or tuple drift entries
    flat = set()
    for item in _as_list(result, "har_drift"):
        if isinstance(item, dict):
            flat.add((_get(item, "method"), _get(item, "path_template")))
        else:
            flat.add(tuple(item))
    assert ("POST", "/api/orders") in flat, (flat, drift)


def test_f033_ac2_openapi_endpoints_merge_into_one_api_op_each():
    capture = _capture()
    result = capture(ENTRIES, har=_har(ENTRIES), openapi=OPENAPI)
    ops = _as_list(result, "ops")

    keys = [_op_key(op) for op in ops]
    for key in EXPECTED:
        assert keys.count(key) == 1, f"{key} produced {keys.count(key)} rows"

    by_key = {_op_key(op): op for op in ops}
    user = by_key[("GET", "/api/users/{id}")]
    create = by_key[("POST", "/api/orders")]
    listing = by_key[("GET", "/api/orders")]

    for op in (user, create, listing):
        assert _get(op, "source") == "merged", op

    assert _get(user, "response_schema") == _openapi_schema("get", "/api/users/{id}", 200)
    assert _get(create, "response_schema") == _openapi_schema("post", "/api/orders", 201)
    assert _get(listing, "response_schema") == _openapi_schema("get", "/api/orders", 200)


def test_f033_ac3_five_calls_to_one_endpoint_collapse_to_call_count_five():
    capture = _capture()
    entries = [
        _entry("GET", f"http://site/api/users/{i}", 200, "xhr") for i in range(10, 15)
    ]
    result = capture(entries)
    ops = _as_list(result, "ops")

    assert len(ops) == 1, ops
    op = ops[0]
    assert (_get(op, "method"), _get(op, "path_template")) == ("GET", "/api/users/{id}")
    assert _get(op, "call_count") == 5


def test_f033_ac4_static_resources_never_become_api_ops():
    capture = _capture()
    static = [
        _entry("GET", "http://site/", 200, "document"),
        _entry("GET", "http://site/app.css", 200, "stylesheet"),
        _entry("GET", "http://site/logo.png", 200, "image"),
        _entry("GET", "http://site/font.woff2", 200, "font"),
    ]
    result = capture(static)

    assert _as_list(result, "ops") == []
    assert _get(result, "ignored_count", 0) >= 4


def test_f033_ac5_endpoint_returning_500_is_kept_with_status_500():
    capture = _capture()
    entries = [_entry("POST", "http://site/api/orders", 500, "fetch", response={"error": "boom"})]
    result = capture(entries)
    ops = _as_list(result, "ops")

    assert len(ops) == 1
    assert (_get(ops[0], "method"), _get(ops[0], "path_template")) == ("POST", "/api/orders")
    assert 500 in _statuses(ops[0])
