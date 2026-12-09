"""F-035 SiteModel Store -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam:

  app.storage.migrations.SCHEMA_VERSION == 2
  app.storage.migrations.migrate(conn) -> int       (v0 -> 2, v1 -> 2)
  app.explorer.site_model_store.SiteModelStore(conn)
      store.save(model) -> site_hash : str          (sha256 hex, computed if absent)
      store.load(site_hash, *, schema_version=None) -> dict
      app.explorer.site_model_store.SchemaVersionError

  Tables created by migration 2: site_models, pages, elements, flows, flow_edges,
  api_ops.  The migration-2 step must not use CREATE TABLE IF NOT EXISTS.

  SiteModel dict (business keys, no DB ids):
    project_id, entry_url, schema_version,
    pages[]        {url, title, state, status_code, content_hash, depth, duplicate_of}
    elements[]     {page_url, role, name, required, pattern, maxlength, input_type,
                    stable, ambiguous, locators}
    flows[]        {name, entry_url}
    flow_edges[]   {flow_name, from_url, to_url, trigger{page_url, role, name}}
    api_ops[]      {method, path_template, statuses, call_count, request_schema,
                    response_schema, source, truncated}

Uses tmp_path databases only -- no shared state, no network.  No pytest.skip/xfail.
"""
from __future__ import annotations

import importlib
import sqlite3

import pytest

from app.storage import migrations


TABLES = ("site_models", "pages", "elements", "flows", "flow_edges", "api_ops")


def _module(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ModuleNotFoundError as exc:
        raise AssertionError(
            f"M-010 seam {dotted!r} is not implemented yet (expected-red before dev): {exc}"
        ) from exc


def _attr(dotted: str, name: str):
    module = _module(dotted)
    if not hasattr(module, name):
        raise AssertionError(
            f"M-010 seam {dotted}.{name} is not implemented yet (expected-red before dev)"
        )
    return getattr(module, name)


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


def _open():
    return _attr("app.storage", "open_connection")


def _init():
    return _attr("app.storage", "initialize_schema")


def _migrate():
    return _attr("app.storage.migrations", "migrate")


def _schema_version():
    return _attr("app.storage.migrations", "SCHEMA_VERSION")


def _store(conn):
    Store = _attr("app.explorer.site_model_store", "SiteModelStore")
    return Store(conn)


def _insert_project(conn, project_id="proj-1"):
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, "Demo", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.commit()


def _count(conn, table):
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _model(project_id="proj-1", entry_url="http://site/", schema_version=2):
    return {
        "project_id": project_id,
        "entry_url": entry_url,
        "schema_version": schema_version,
        "pages": [
            {
                "url": "/",
                "title": "Home",
                "state": "ok",
                "status_code": 200,
                "content_hash": "h0",
                "depth": 0,
                "duplicate_of": None,
            },
            {
                "url": "/login",
                "title": "Login",
                "state": "ok",
                "status_code": 200,
                "content_hash": "h1",
                "depth": 1,
                "duplicate_of": None,
            },
        ],
        "elements": [
            {
                "page_url": "/",
                "role": "link",
                "name": "Đăng nhập",
                "required": False,
                "pattern": None,
                "maxlength": None,
                "input_type": None,
                "stable": True,
                "ambiguous": False,
                "locators": [
                    {"strategy": "role", "value": "link[name='Đăng nhập']", "unique": True, "stable": True}
                ],
            },
            {
                "page_url": "/login",
                "role": "textbox",
                "name": "Tên đăng nhập",
                "required": True,
                "pattern": None,
                "maxlength": 32,
                "input_type": "text",
                "stable": True,
                "ambiguous": False,
                "locators": [
                    {
                        "strategy": "role",
                        "value": "textbox[name='Tên đăng nhập']",
                        "unique": True,
                        "stable": True,
                    }
                ],
            },
        ],
        "flows": [{"name": "login", "entry_url": "/"}],
        "flow_edges": [
            {
                "flow_name": "login",
                "from_url": "/",
                "to_url": "/login",
                "trigger": {"page_url": "/", "role": "link", "name": "Đăng nhập"},
            }
        ],
        "api_ops": [
            {
                "method": "GET",
                "path_template": "/api/users/{id}",
                "statuses": [200],
                "call_count": 2,
                "request_schema": {},
                "response_schema": {"type": "object"},
                "source": "har",
                "truncated": False,
            }
        ],
    }


def _fresh(tmp_path, name="m010.sqlite3"):
    conn = _open()(tmp_path / name)
    _init()(conn)
    _migrate()(conn)
    return conn


# --------------------------------------------------------------------------
# F-035 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f035_ac1_full_site_model_round_trips_field_by_field(tmp_path):
    conn = _fresh(tmp_path)
    _insert_project(conn)
    store = _store(conn)
    model = _model()

    site_hash = store.save(model)
    assert isinstance(site_hash, str) and len(site_hash) == 64, site_hash

    loaded = store.load(site_hash)
    assert _get(loaded, "project_id") == model["project_id"]
    assert _get(loaded, "entry_url") == model["entry_url"]
    assert _get(loaded, "schema_version") == 2

    pages = {_get(page, "url"): page for page in _as_list(loaded, "pages")}
    for page in model["pages"]:
        stored = pages[page["url"]]
        for field in ("title", "state", "status_code", "content_hash", "depth", "duplicate_of"):
            assert _get(stored, field) == page[field], (page["url"], field)
    page_urls = set(pages)

    elements = {
        (_get(element, "page_url"), _get(element, "role"), _get(element, "name")): element
        for element in _as_list(loaded, "elements")
    }
    for element in model["elements"]:
        key = (element["page_url"], element["role"], element["name"])
        stored = elements[key]
        for field in ("required", "pattern", "maxlength", "input_type", "stable", "ambiguous"):
            assert _get(stored, field) == element[field], (key, field)
        assert _get(stored, "page_url") in page_urls

    flows = {_get(flow, "name"): flow for flow in _as_list(loaded, "flows")}
    assert set(flows) == {"login"}
    assert _get(flows["login"], "entry_url") == "/"

    edges = {
        (_get(edge, "flow_name"), _get(edge, "from_url"), _get(edge, "to_url")): edge
        for edge in _as_list(loaded, "flow_edges")
    }
    assert set(edges) == {("login", "/", "/login")}
    assert _get(edges[("login", "/", "/login")], "trigger_element_id") is not None
    for (_, from_url, to_url) in edges:
        assert from_url in page_urls and to_url in page_urls

    ops = {
        (_get(op, "method"), _get(op, "path_template")): op
        for op in _as_list(loaded, "api_ops")
    }
    probe = ops[("GET", "/api/users/{id}")]
    assert _get(probe, "call_count") == 2
    assert set(_get(probe, "statuses")) == {200}
    assert _get(probe, "source") == "har"


def test_f035_ac2_schema_version_round_trips_and_a_newer_read_is_refused(tmp_path):
    conn = _fresh(tmp_path)
    _insert_project(conn)
    store = _store(conn)
    SchemaVersionError = _attr("app.explorer.site_model_store", "SchemaVersionError")

    site_hash = store.save(_model())
    loaded = store.load(site_hash)
    assert _get(loaded, "schema_version") == 2

    with pytest.raises(SchemaVersionError):
        store.load(site_hash, schema_version=3)

    with pytest.raises(SchemaVersionError):
        store.save(_model(schema_version=3))
    assert _count(conn, "site_models") == 1, "a refused write must not leave a partial row"


def test_f035_ac3_saving_the_same_site_hash_twice_keeps_one_row_and_one_child_set(tmp_path):
    conn = _fresh(tmp_path)
    _insert_project(conn)
    store = _store(conn)

    first_hash = store.save(_model())
    first_id = conn.execute(
        "SELECT id FROM site_models WHERE site_hash = ?", (first_hash,)
    ).fetchone()[0]
    counts = {table: _count(conn, table) for table in TABLES}

    second_hash = store.save(_model())
    second_id = conn.execute(
        "SELECT id FROM site_models WHERE site_hash = ?", (second_hash,)
    ).fetchone()[0]

    assert first_hash == second_hash
    assert first_id == second_id
    assert _count(conn, "site_models") == 1
    assert {table: _count(conn, table) for table in TABLES} == counts


def test_f035_ac4_ladder_reaches_two_from_v0_and_v1_and_v2_step_is_not_if_not_exists(tmp_path):
    assert _schema_version() == migrations.SCHEMA_VERSION

    # v0 -> 2
    v0 = _open()(tmp_path / "v0.sqlite3")
    assert _migrate()(v0) == migrations.SCHEMA_VERSION
    assert v0.execute("PRAGMA user_version").fetchone()[0] == migrations.SCHEMA_VERSION
    names = {row[0] for row in v0.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(TABLES) <= names

    # v1 (M-002 data) -> 2, data intact
    v1 = _open()(tmp_path / "v1.sqlite3")
    _init()(v1)
    v1.execute("PRAGMA user_version = 1")
    _insert_project(v1, project_id="proj-v1")
    assert _migrate()(v1) == migrations.SCHEMA_VERSION
    assert v1.execute("PRAGMA user_version").fetchone()[0] == migrations.SCHEMA_VERSION
    assert _count(v1, "projects") == 1
    v1_names = {row[0] for row in v1.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(TABLES) <= v1_names

    # a pre-existing wrong-shaped table must make migration 2 fail, proving the
    # step is a plain CREATE TABLE rather than a silently-skipping IF NOT EXISTS
    squatter = _open()(tmp_path / "squatter.sqlite3")
    squatter.execute("CREATE TABLE site_models (bogus TEXT)")
    squatter.execute("PRAGMA user_version = 0")
    squatter.commit()
    with pytest.raises(sqlite3.OperationalError):
        _migrate()(squatter)


def test_f035_ac5_foreign_keys_reject_orphan_rows_and_write_nothing(tmp_path):
    conn = _fresh(tmp_path)
    _insert_project(conn)
    store = _store(conn)
    store.save(_model())
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    pages_before, elements_before = _count(conn, "pages"), _count(conn, "elements")

    page_cols = [
        row[1]
        for row in conn.execute("PRAGMA table_info(pages)")
        if row[1] not in ("id", "site_model_id")
    ]
    with pytest.raises(sqlite3.IntegrityError) as page_error:
        conn.execute(
            "INSERT INTO pages (site_model_id, {cols}) SELECT 999, {cols} FROM pages LIMIT 1".format(
                cols=", ".join(page_cols)
            )
        )
    assert "FOREIGN KEY" in str(page_error.value).upper()

    element_cols = [
        row[1]
        for row in conn.execute("PRAGMA table_info(elements)")
        if row[1] not in ("id", "page_id")
    ]
    with pytest.raises(sqlite3.IntegrityError) as element_error:
        conn.execute(
            "INSERT INTO elements (page_id, {cols}) SELECT 999, {cols} FROM elements LIMIT 1".format(
                cols=", ".join(element_cols)
            )
        )
    assert "FOREIGN KEY" in str(element_error.value).upper()

    assert _count(conn, "pages") == pages_before
    assert _count(conn, "elements") == elements_before
