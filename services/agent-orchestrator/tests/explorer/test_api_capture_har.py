"""F-033 API capture -- slice tests over a recorded HAR (written to tmp_path).

``load_har`` yields the normalized entry shape ``derive_ops`` consumes; the
other tests feed normalized entries directly, exactly as the HAR reader does.
"""

from __future__ import annotations

import json

from app.explorer.api_capture import capture, derive_ops, load_har

OPENAPI = {
    "openapi": "3.1.0",
    "paths": {
        "/api/users/{id}": {
            "get": {
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {"type": "object", "properties": {"id": {"type": "integer"}}}
                            }
                        }
                    }
                }
            }
        },
        "/api/orders": {
            "get": {
                "responses": {
                    "200": {"content": {"application/json": {"schema": {"type": "array", "items": {}}}}}
                }
            },
            "post": {
                "requestBody": {
                    "content": {"application/json": {"schema": {"type": "object"}}}
                },
                "responses": {
                    "201": {"content": {"application/json": {"schema": {"type": "object"}}}}
                },
            },
        },
    },
}


def _net(method, url, status, resource_type="xhr", *, response=None, request=None):
    """One normalized network entry, as ``load_har`` returns it."""
    return {
        "method": method,
        "url": url,
        "status": status,
        "resource_type": resource_type,
        "request_body": request,
        "response_body": response,
    }


def _har_entry(method, url, status, resource_type="xhr", *, response=None, request=None):
    entry = {
        "_resourceType": resource_type,
        "request": {"method": method, "url": url},
        "response": {"status": status, "content": {"mimeType": "application/json"}},
    }
    if response is not None:
        entry["response"]["content"]["text"] = json.dumps(response)
    if request is not None:
        entry["request"]["postData"] = {"text": json.dumps(request)}
    return entry


ENTRIES = [
    _net("GET", "http://site/api/users/1", 200, "xhr", response={"id": 1}),
    _net("GET", "http://site/api/users/2", 200, "fetch", response={"id": 2}),
    _net("GET", "http://site/api/users/3", 404, "xhr", response={"error": "missing"}),
    _net("POST", "http://site/api/orders", 500, "fetch", request={"sku": "A"}, response={"error": "boom"}),
    _net("GET", "http://site/api/orders?source=web&page=1", 200, "xhr", response=[]),
]

HAR_ENTRIES = [
    _har_entry("GET", "http://site/api/users/1", 200, "xhr", response={"id": 1}),
    _har_entry("GET", "http://site/api/users/2", 200, "fetch", response={"id": 2}),
    _har_entry("GET", "http://site/api/users/3", 404, "xhr", response={"error": "missing"}),
    _har_entry("POST", "http://site/api/orders", 500, "fetch", request={"sku": "A"}, response={"error": "boom"}),
    _har_entry("GET", "http://site/api/orders?source=web&page=1", 200, "xhr", response=[]),
    _har_entry("GET", "http://site/app.css", 200, "stylesheet"),
    _har_entry("GET", "http://site/logo.png", 200, "image"),
    _har_entry("GET", "http://site/fonts/x.woff2", 200, "font"),
    _har_entry("GET", "http://site/", 200, "document"),
]

STATIC = [
    _net("GET", "http://site/app.css", 200, "stylesheet"),
    _net("GET", "http://site/logo.png", 200, "image"),
    _net("GET", "http://site/fonts/x.woff2", 200, "font"),
    _net("GET", "http://site/", 200, "document"),
]


def _har(entries):
    return {"log": {"version": "1.2", "creator": {"name": "test"}, "entries": entries}}


def _ops(result):
    return {(op["method"], op["path_template"]): op for op in result.ops}


def test_f033_ac1_op_set_equals_the_non_static_set_with_per_op_statuses(tmp_path):
    har_path = tmp_path / "site.har"
    har_path.write_text(json.dumps(_har(HAR_ENTRIES)), encoding="utf-8")

    entries = load_har(har_path)
    assert entries[0]["method"] == "GET"
    result = derive_ops(entries)
    ops = _ops(result)

    assert set(ops) == {("GET", "/api/users/{id}"), ("POST", "/api/orders"), ("GET", "/api/orders")}
    assert ops[("GET", "/api/users/{id}")]["statuses"] == [200, 404]
    assert ops[("POST", "/api/orders")]["statuses"] == [500]
    assert result.ignored_count == 4


def test_f033_ac2_shared_endpoints_merge_and_carry_the_openapi_schema():
    result = capture(ENTRIES, har=_har(HAR_ENTRIES), openapi=OPENAPI)
    ops = _ops(result)

    users = ops[("GET", "/api/users/{id}")]
    orders_get = ops[("GET", "/api/orders")]
    orders_post = ops[("POST", "/api/orders")]
    assert (users["call_count"], orders_get["call_count"], orders_post["call_count"]) == (3, 1, 1)
    for op in (users, orders_get, orders_post):
        assert op["source"] == "merged"

    def schema(path, method, status):
        return OPENAPI["paths"][path][method]["responses"][status]["content"]["application/json"]["schema"]

    assert users["response_schema"] == schema("/api/users/{id}", "get", "200")
    assert orders_get["response_schema"] == schema("/api/orders", "get", "200")
    assert orders_post["response_schema"] == schema("/api/orders", "post", "201")
    assert result.har_drift == []


def test_f033_ac3_five_calls_to_one_resource_collapse_to_one_row():
    entries = [_net("GET", f"http://site/api/users/{n}", 200, "xhr") for n in range(10, 15)]
    result = derive_ops(entries)
    ops = _ops(result)
    assert len(result.ops) == 1
    assert ops[("GET", "/api/users/{id}")]["call_count"] == 5


def test_f033_ac4_static_resources_yield_no_ops():
    result = derive_ops(STATIC)
    assert result.ops == []
    assert result.ignored_count == len(STATIC)


def test_f033_ac5_a_500_endpoint_is_kept_and_drift_is_reported():
    without_post = [entry for entry in ENTRIES if entry["method"] != "POST"]
    result = capture(without_post, har=_har(HAR_ENTRIES))
    ops = _ops(result)
    assert ("POST", "/api/orders") not in ops
    assert {"method": "POST", "path_template": "/api/orders"} in result.har_drift

    kept = derive_ops([ENTRIES[3]])
    assert _ops(kept)[("POST", "/api/orders")]["statuses"] == [500]
