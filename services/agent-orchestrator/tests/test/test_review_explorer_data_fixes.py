"""Regression tests for the explorer/generator/data review findings (TRI-1797320297711-d3e5).

Covers M-22 (project-scoped SiteModel reads), M-27 (crawler content hash,
OpenAPI method extensions, api_test schema assertions) and M-26 (dataset
identity on first provision, atomic teardown).
"""
from __future__ import annotations

import ast
import threading
import time

import pytest

from app.data.datasets import DatasetService
from app.data.providers.base import Dataset
from app.explorer.api_capture import capture
from app.explorer.crawler import CrawlConfig, crawl
from app.explorer.store import SiteModelStore
from app.generator.api_test import render_api_test_file
from app.repository.repository import Repository
from app.schemas.test_data import validate_data_contract
from app.storage import initialize_schema, open_connection
from app.storage import migrations


# ---------------------------------------------------------------------------
# M-22 -- SiteModelStore.load/latest are scoped by project_id
# ---------------------------------------------------------------------------
def _site_model(project_id: str, entry_url: str, created_at: str) -> dict:
    return {
        "project_id": project_id,
        "entry_url": entry_url,
        "schema_version": 2,
        "site_hash": "shared-hash",
        "created_at": created_at,
        "pages": [
            {
                "url": "/",
                "title": "Home",
                "state": "ok",
                "status_code": 200,
                "content_hash": "h0",
                "depth": 0,
                "duplicate_of": None,
            }
        ],
        "elements": [],
        "flows": [],
        "flow_edges": [],
        "api_ops": [],
    }


def test_site_model_load_and_latest_are_project_scoped(tmp_path):
    conn = open_connection(tmp_path / "m22.sqlite3")
    initialize_schema(conn)
    migrations.migrate(conn)
    for project_id in ("proj-1", "proj-2"):
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (project_id, project_id, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
    conn.commit()

    store = SiteModelStore(conn)
    store.save(_site_model("proj-1", "http://one/", "2026-01-01T00:00:00.000000Z"))
    store.save(_site_model("proj-2", "http://two/", "2026-02-01T00:00:00.000000Z"))

    one = store.load("shared-hash", project_id="proj-1")
    two = store.load("shared-hash", project_id="proj-2")
    assert one["project_id"] == "proj-1" and one["entry_url"] == "http://one/"
    assert two["project_id"] == "proj-2" and two["entry_url"] == "http://two/"

    # proj-2 was saved later; latest("proj-1") must still return proj-1's model.
    latest_one = store.latest("proj-1")
    latest_two = store.latest("proj-2")
    assert latest_one is not None and latest_one["project_id"] == "proj-1"
    assert latest_two is not None and latest_two["project_id"] == "proj-2"

    with pytest.raises(KeyError):
        store.load("shared-hash", project_id="proj-absent")


# ---------------------------------------------------------------------------
# M-27 -- crawler content_hash includes page content
# ---------------------------------------------------------------------------
class _ContentAdapter:
    def __init__(self, pages: dict[str, dict]) -> None:
        self._pages = pages

    def navigate(self, url: str) -> dict:
        page = self._pages[url]
        return {"ok": True, "payload": page, "attempts": 1}


def test_crawler_content_hash_includes_page_content():
    base = "http://review.test/"
    pages = {
        base: {"status": 200, "title": "Root", "links": ["/a", "/b", "/c"]},
        base + "a": {"status": 200, "title": "Same", "links": [], "content": "alpha body"},
        base + "b": {"status": 200, "title": "Same", "links": [], "content": "beta body"},
        base + "c": {"status": 200, "title": "Same", "links": [], "text": "alpha body"},
    }
    result = crawl(CrawlConfig(entry_url=base), _ContentAdapter(pages))
    rows = {row.url: row for row in result.rows}

    a, b, c = rows[base + "a"], rows[base + "b"], rows[base + "c"]
    assert a.state == "ok" and b.state == "ok", "distinct content must not be marked duplicate"
    assert a.duplicate_of is None and b.duplicate_of is None
    assert a.content_hash != b.content_hash

    # Same content (whether supplied as content or text) is still a duplicate.
    assert c.state == "duplicate"
    assert c.duplicate_of == base + "a"
    assert c.content_hash == a.content_hash


# ---------------------------------------------------------------------------
# M-27 -- OpenAPI capture ignores non-HTTP method extensions
# ---------------------------------------------------------------------------
def test_openapi_capture_ignores_non_http_method_extensions():
    openapi = {
        "openapi": "3.0.0",
        "paths": {
            "x-path-extension": {"wat": {"type": "object"}},
            "/api/orders": {
                "parameters": [{"name": "q", "in": "query"}],
                "x-internal": {"owner": "team"},
                "get": {
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {"schema": {"type": "object"}}
                            }
                        }
                    }
                },
                "x-vendor": {"nested": True},
            },
        },
    }
    result = capture([], openapi=openapi)
    assert {(op["method"], op["path_template"]) for op in result.ops} == {
        ("GET", "/api/orders")
    }


# ---------------------------------------------------------------------------
# M-27 -- generator/api_test._schema_asserts handles bool/string/$ref safely
# ---------------------------------------------------------------------------
def _api_op(response_schema):
    return {
        "method": "GET",
        "path_template": "/api/item",
        "statuses": [200],
        "call_count": 1,
        "request_schema": None,
        "response_schema": response_schema,
        "source": "har",
        "truncated": False,
    }


def test_schema_asserts_handles_boolean_and_string_schemas():
    op = _api_op(
        {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {"type": "integer"},
                "active": True,
                "forbidden": False,
                "name": "string",
                "weird": 123,
            },
        }
    )
    source = render_api_test_file(op)
    ast.parse(source)
    assert "assert isinstance(payload, dict)" in source
    assert "assert 'id' in payload" in source
    assert "isinstance(payload['id'], int)" in source
    assert "isinstance(payload['name'], str)" in source
    assert "assert 'forbidden' not in payload" in source
    assert "payload['active']" not in source
    assert "payload['weird']" not in source

    for schema in (True, False, "string", 123, None):
        rendered = render_api_test_file(_api_op(schema))
        ast.parse(rendered)
    assert "assert False" in render_api_test_file(_api_op(False))
    assert "isinstance(payload, str)" in render_api_test_file(_api_op("string"))


def test_schema_asserts_resolves_refs_and_keeps_an_assertion():
    schema = {
        "$ref": "#/$defs/User",
        "$defs": {
            "User": {
                "type": "object",
                "required": ["id"],
                "properties": {
                    "id": {"type": "integer"},
                    "name": {"$ref": "#/$defs/Name"},
                },
            },
            "Name": {"type": "string"},
        },
    }
    source = render_api_test_file(_api_op(schema))
    ast.parse(source)
    assert "assert isinstance(payload, dict)" in source
    assert "assert 'id' in payload" in source
    assert "isinstance(payload['id'], int)" in source
    assert "isinstance(payload['name'], str)" in source

    unresolved = render_api_test_file(_api_op({"$ref": "#/$defs/Missing"}))
    ast.parse(unresolved)
    assert "assert payload is not None" in unresolved


# ---------------------------------------------------------------------------
# M-26 -- dataset identity + atomic teardown
# ---------------------------------------------------------------------------
def _open_db(tmp_path):
    conn = open_connection(tmp_path / "m26.sqlite3")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn, Repository(conn)


def _contract():
    return validate_data_contract(
        {
            "persona_ref": "qa_buyer",
            "provider": "generated",
            "dataset_kind": "cart",
            "seed_key": "a" * 64,
            "status": "BOUND",
        }
    )


def test_first_provision_preserves_identity_fields(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        service = DatasetService(repository)
        dataset = service.provision(_contract(), environment="dev")

        assert dataset.reused is False
        assert dataset.provider == "generated"
        assert dataset.dataset_kind == "cart"
        assert dataset.seed_key == "a" * 64

        row = conn.execute(
            "SELECT provider, dataset_kind, seed_key FROM datasets WHERE dataset_key=?",
            (dataset.dataset_key,),
        ).fetchone()
        assert tuple(row) == ("generated", "cart", "a" * 64)
    finally:
        repository.close()
        conn.close()


class _SlowTeardownProvider:
    name = "generated"

    def __init__(self) -> None:
        self.teardown_calls = 0
        self._lock = threading.Lock()

    def capability(self, **_kwargs):
        return {"environments": ["dev", "staging", "prod"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        return Dataset(rows=[{"id": 1}], secret_refs=[], reused=False)

    def teardown(self, dataset, **_kwargs):
        with self._lock:
            self.teardown_calls += 1
        time.sleep(0.15)
        return {"dataset_key": dataset.dataset_key, "cleaned": True}


def test_concurrent_teardown_cleans_once_and_is_atomic(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        provider = _SlowTeardownProvider()
        service = DatasetService(repository, {"generated": provider})
        dataset = service.provision(_contract(), environment="dev")

        barrier = threading.Barrier(2)
        receipts = []
        errors = []
        lock = threading.Lock()

        def worker() -> None:
            try:
                barrier.wait(timeout=5)
                receipt = service.teardown(dataset)
                with lock:
                    receipts.append(receipt)
            except Exception as exc:  # noqa: BLE001 - surfaced in the assertion
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        assert not errors, errors
        assert provider.teardown_calls == 1, "concurrent teardown cleaned twice"
        assert sorted(str(item.status) for item in receipts) == [
            "already_cleaned",
            "cleaned",
        ]
        status = conn.execute(
            "SELECT status FROM datasets WHERE dataset_key=?", (dataset.dataset_key,)
        ).fetchone()[0]
        assert status == "TORN_DOWN"
    finally:
        repository.close()
        conn.close()
