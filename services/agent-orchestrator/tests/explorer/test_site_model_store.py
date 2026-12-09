"""F-035 SiteModel store -- slice tests (WO-explorer-site-model-store)."""

from __future__ import annotations

import sqlite3

import pytest

from app.explorer.store import (
    SITE_MODEL_SCHEMA_VERSION,
    SchemaVersionError,
    SiteModelStore,
)
from app.storage import initialize_schema, open_connection
from app.storage import migrations
from app.storage.migrations import SCHEMA_VERSION, current_version, migrate

TABLES = ("site_models", "pages", "elements", "flows", "flow_edges", "api_ops")


def model(schema_version=SITE_MODEL_SCHEMA_VERSION, project_id="proj-1"):
    return {
        "project_id": project_id,
        "entry_url": "http://site/",
        "schema_version": schema_version,
        "pages": [
            {"url": "/", "canonical_url": "http://site/", "title": "Home", "depth": 0,
             "state": "ok", "status_code": 200, "content_hash": "h0", "duplicate_of": None,
             "parent_url": None, "l0_abstract": "Home [200]", "l1_overview": "Đăng nhập",
             "truncated_reason": None, "links": []},
            {"url": "/login", "title": "Login", "depth": 1, "state": "ok", "status_code": 200,
             "content_hash": "h1", "duplicate_of": None, "parent_url": "/"},
            {"url": "/home", "title": "Home", "depth": 1, "state": "duplicate", "status_code": 200,
             "content_hash": "h0", "duplicate_of": "/", "parent_url": "/"},
        ],
        "elements": [
            {"page_url": "/", "ref": "[e1]", "ordinal": 0, "role": "link", "name": "Đăng nhập",
             "name_source": "aria", "stable": True, "ambiguous": False, "review_flag": False,
             "required": False, "pattern": None, "maxlength": None, "input_type": None,
             "options": None,
             "locators": [{"strategy": "role", "value": "link[name='Đăng nhập']",
                           "unique": True, "stable": True, "priority": 1}]},
            {"page_url": "/login", "ref": "[e1]", "ordinal": 0, "role": "textbox",
             "name": "Tên đăng nhập", "name_source": "label", "stable": True, "ambiguous": False,
             "review_flag": False, "required": True, "pattern": None, "maxlength": 32,
             "input_type": "text", "options": None,
             "locators": [{"strategy": "role", "value": "textbox[name='Tên đăng nhập']",
                           "unique": True, "stable": True, "priority": 1}]},
        ],
        "flows": [{"name": "login", "entry_url": "/"}],
        "flow_edges": [
            {"flow_name": "login", "from_url": "/", "to_url": "/login",
             "trigger": {"page_url": "/", "role": "link", "name": "Đăng nhập"}},
        ],
        "api_ops": [
            {"method": "GET", "path_template": "/api/users/{id}", "statuses": [200, 404],
             "call_count": 3, "request_schema": None,
             "response_schema": {"type": "object"}, "source": "merged", "truncated": False},
        ],
    }


def _fresh(tmp_path, name="store.sqlite3"):
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    assert migrate(conn) == migrations.SCHEMA_VERSION
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("proj-1", "Demo", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.commit()
    return conn


def _count(conn, table):
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def test_f035_ac1_save_and_load_round_trip_every_field(tmp_path):
    conn = _fresh(tmp_path)
    store = SiteModelStore(conn)
    site_hash = store.save(model())
    assert isinstance(site_hash, str) and len(site_hash) == 64

    loaded = store.load(site_hash)
    assert loaded["project_id"] == "proj-1"
    assert loaded["entry_url"] == "http://site/"
    assert loaded["schema_version"] == SITE_MODEL_SCHEMA_VERSION

    source = model()
    pages = {page["url"]: page for page in loaded["pages"]}
    for page in source["pages"]:
        stored = pages[page["url"]]
        for field in ("title", "depth", "state", "status_code", "content_hash", "duplicate_of"):
            assert stored[field] == page[field], (page["url"], field)
    assert pages["/home"]["duplicate_of"] == "/"

    elements = {(e["page_url"], e["role"], e["name"]): e for e in loaded["elements"]}
    for element in source["elements"]:
        stored = elements[(element["page_url"], element["role"], element["name"])]
        for field in ("required", "pattern", "maxlength", "input_type", "stable",
                      "ambiguous", "review_flag"):
            assert stored[field] == element[field], field
        assert stored["locators"][0]["value"] == element["locators"][0]["value"]

    assert [flow["name"] for flow in loaded["flows"]] == ["login"]
    assert loaded["flows"][0]["entry_url"] == "/"

    assert len(loaded["flow_edges"]) == 1
    edge = loaded["flow_edges"][0]
    assert (edge["from_url"], edge["to_url"]) == ("/", "/login")
    assert edge["trigger_element_id"] is not None
    assert edge["trigger"]["name"] == "Đăng nhập"

    op = loaded["api_ops"][0]
    assert (op["method"], op["path_template"]) == ("GET", "/api/users/{id}")
    assert op["statuses"] == [200, 404]
    assert op["call_count"] == 3
    assert op["response_schema"] == {"type": "object"}


def test_f035_ac2_a_newer_schema_version_is_refused_in_both_directions(tmp_path):
    conn = _fresh(tmp_path)
    store = SiteModelStore(conn)
    site_hash = store.save(model())

    with pytest.raises(SchemaVersionError):
        store.load(site_hash, schema_version=3)
    with pytest.raises(SchemaVersionError):
        store.save(model(schema_version=3))
    assert _count(conn, "site_models") == 1


def test_f035_ac3_saving_the_same_hash_twice_keeps_one_row_and_no_growth(tmp_path):
    conn = _fresh(tmp_path)
    store = SiteModelStore(conn)

    first = store.save(model())
    first_id = conn.execute("SELECT id FROM site_models WHERE site_hash = ?", (first,)).fetchone()[0]
    counts = {table: _count(conn, table) for table in TABLES}

    second = store.save(model())
    second_id = conn.execute("SELECT id FROM site_models WHERE site_hash = ?", (second,)).fetchone()[0]

    assert first == second
    assert first_id == second_id
    assert {table: _count(conn, table) for table in TABLES} == counts


def test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips(tmp_path):
    assert SCHEMA_VERSION == migrations.SCHEMA_VERSION

    v0 = open_connection(tmp_path / "v0.sqlite3")
    assert migrate(v0) == migrations.SCHEMA_VERSION
    assert current_version(v0) == migrations.SCHEMA_VERSION
    v0_tables = {row[0] for row in v0.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(TABLES) <= v0_tables

    v1 = open_connection(tmp_path / "v1.sqlite3")
    initialize_schema(v1)
    v1.execute("PRAGMA user_version = 1")
    v1.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("proj-v1", "V1", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    v1.commit()
    assert migrate(v1) == migrations.SCHEMA_VERSION
    assert _count(v1, "projects") == 1
    v1_tables = {row[0] for row in v1.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(TABLES) <= v1_tables

    squatter = open_connection(tmp_path / "squatter.sqlite3")
    squatter.execute("CREATE TABLE site_models (bogus TEXT)")
    squatter.execute("PRAGMA user_version = 0")
    squatter.commit()
    with pytest.raises(sqlite3.OperationalError):
        migrate(squatter)


def test_f035_ac5_foreign_keys_reject_orphans_and_latest_returns_the_newest(tmp_path):
    conn = _fresh(tmp_path)
    store = SiteModelStore(conn)
    site_hash = store.save(model())
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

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
    conn.rollback()

    assert _count(conn, "pages") == 3
    assert _count(conn, "elements") == 2
    latest = store.latest("proj-1")
    assert latest is not None and latest["site_hash"] == site_hash
    assert store.latest("proj-absent") is None
