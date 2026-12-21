"""Wave-1 acceptance oracle for M-023/F-081 — Project Memory.

Every test names the F-081 acceptance criterion it grades (F-081-AC-1, AC-2,
AC-3, AC-4, AC-6, AC-7, AC-8, AC-9, AC-11). At wave 1 the product feature is
not built yet: ``app.memory`` does not exist, the three settings keys are not
registered, and the ``/projects/{id}/memories`` / ``/memories/{mid}`` routes are
not mounted, so these tests are expected to fail red until
engineering-backend-developer-wave-1 lands the work order. Product imports are
lazy inside helpers so collection always succeeds and each absence is a clean
red assertion rather than a collection error.

Map: docs/modules/M-023-context-memory/qa/acceptance-map.json
Design seam: docs/modules/M-023-context-memory/design/00-design-plan.md
"""
from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import secrets
import sqlite3
import tomllib
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient

from app.storage import initialize_schema, migrations, open_connection

TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
PROJECT_ID = "proj-f081"
OTHER_PROJECT = "proj-f081-other"
KINDS = ("fact", "convention", "flaky", "timing", "selector", "decision")
ENABLED_KEY = "memory.enabled"
TOP_K_KEY = "memory.recall_top_k"
MAX_TOKENS_KEY = "memory.recall_max_tokens"
FUTURE = "2099-01-01T00:00:00Z"
PAST = "2020-01-01T00:00:00Z"


# -- seams -------------------------------------------------------------------


def _need_memory() -> Any:
    try:
        import app.memory as module
    except ImportError as exc:
        pytest.fail(f"app.memory is not implemented yet: {exc}", pytrace=False)
    return module


def _memory_setting_keys() -> tuple[Any, ...]:
    mem = _need_memory()
    for module in (
        mem,
        _optional_module("app.memory.settings"),
        _optional_module("app.memory.keys"),
    ):
        if module is None:
            continue
        keys = getattr(module, "MEMORY_SETTING_KEYS", None)
        if keys is not None:
            return tuple(keys)
    pytest.fail(
        "app.memory must expose MEMORY_SETTING_KEYS (tuple of three setting specs)",
        pytrace=False,
    )


def _optional_module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


@contextmanager
def _client(
    tmp_path: Path, keys: Any = "shipped", name: str = "memory.db"
) -> Iterator[tuple[sqlite3.Connection, Path, Any, TestClient]]:
    from app.api.server import SHIPPED_SETTING_KEYS, create_app

    conn, path = _fresh_db(tmp_path, name)
    selected = SHIPPED_SETTING_KEYS if keys == "shipped" else keys
    app = create_app(connection=conn, token=TOKEN, settings_keys=selected)
    client = TestClient(app)
    try:
        with client:
            yield conn, path, app, client
    finally:
        conn.close()


def _fresh_db(tmp_path: Path, name: str = "memory.db") -> tuple[sqlite3.Connection, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / name
    conn = open_connection(path)
    initialize_schema(conn)
    migrations.migrate(conn)
    for project_id in (PROJECT_ID, OTHER_PROJECT):
        conn.execute(
            "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
            " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
            (project_id, project_id),
        )
    conn.commit()
    return conn, path


def _put_setting(
    client: TestClient,
    key: str,
    value: Any,
    *,
    rev: int = 0,
    scope: str = "global",
    scope_id: str = "",
) -> Any:
    return client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": scope, "scope_id": scope_id, "value": value, "if_revision": rev},
    )


def _set_setting(
    client: TestClient,
    key: str,
    value: Any,
    *,
    rev: int = 0,
    scope: str = "global",
    scope_id: str = "",
) -> None:
    response = _put_setting(client, key, value, rev=rev, scope=scope, scope_id=scope_id)
    assert response.status_code == 200, (
        f"PUT /settings/{key}={value!r} refused: {response.status_code} {response.text}"
    )


def _post(
    client: TestClient, project_id: str, body: Any, headers: dict[str, str] = HEADERS
) -> Any:
    return client.post(f"/projects/{project_id}/memories", headers=headers, json=body)


def _get(
    client: TestClient,
    project_id: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] = HEADERS,
) -> Any:
    return client.get(
        f"/projects/{project_id}/memories", headers=headers, params=params or {}
    )


def _code(response: Any) -> str | None:
    try:
        body = response.json()
    except Exception:
        return None
    if isinstance(body, dict):
        detail = body.get("detail")
        if isinstance(detail, dict) and isinstance(detail.get("code"), str):
            return detail["code"]
        if isinstance(body.get("code"), str):
            return body["code"]
    return None


def _memory_obj(body: Any) -> dict[str, Any]:
    if isinstance(body, dict):
        if "id" in body and "project_id" in body:
            return body
        for key in ("memory", "item", "row"):
            value = body.get(key)
            if isinstance(value, dict) and "id" in value:
                return value
        for value in body.values():
            if isinstance(value, dict) and "id" in value and "content" in value:
                return value
    pytest.fail(f"response contains no memory row: {body!r}", pytrace=False)


def _memory_items(body: Any) -> list[dict[str, Any]]:
    if isinstance(body, list):
        return [item for item in body if isinstance(item, dict)]
    if isinstance(body, dict):
        for key in ("items", "memories", "rows"):
            value = body.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    pytest.fail(f"response contains no memory list: {body!r}", pytrace=False)


def _as_dict(row: Any) -> dict[str, Any]:
    if isinstance(row, dict):
        return dict(row)
    if hasattr(row, "keys"):
        return {str(key): row[key] for key in row.keys()}
    return dict(row)


def _db_rows(
    conn: sqlite3.Connection, project_id: str | None = None
) -> list[dict[str, Any]]:
    if project_id is None:
        rows = conn.execute("SELECT * FROM project_memories").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM project_memories WHERE project_id = ?", (project_id,)
        ).fetchall()
    return [_as_dict(row) for row in rows]


def _fts_count(conn: sqlite3.Connection, memory_id: str | None = None) -> int:
    if memory_id is None:
        row = conn.execute("SELECT COUNT(*) FROM project_memories_fts").fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) FROM project_memories_fts WHERE memory_id = ?", (memory_id,)
        ).fetchone()
    return int(row[0])


class _NoReadConnection:
    """Fails the test if recall touches the database while memory is disabled."""

    def execute(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("recall must not read the database when memory is disabled")

    def cursor(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("recall must not read the database when memory is disabled")

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(
            f"recall touched the connection ({name}) while memory is disabled"
        )


_RECALL_ALIASES = {
    "project_id": "project_id",
    "project": "project_id",
    "query": "query",
    "q": "query",
    "text": "query",
    "max_tokens": "max_tokens",
    "token_budget": "max_tokens",
    "connection": "connection",
    "conn": "connection",
    "db": "connection",
    "database": "connection",
    "settings": "settings",
    "settings_store": "settings",
    "resolver": "settings",
}
_STORE_NAMES = ("store", "memory_store", "repository", "repo")


def _find_store_class(mem: Any) -> Any:
    store_cls = getattr(mem, "MemoryStore", None)
    if store_cls is not None:
        return store_cls
    for mod_name in ("app.memory.store", "app.memory.recall", "app.memory.service"):
        module = _optional_module(mod_name)
        if module is not None:
            store_cls = getattr(module, "MemoryStore", None)
            if store_cls is not None:
                return store_cls
    return None


def _build_store(conn: Any, settings: Any, *, required: bool = True) -> Any:
    mem = _need_memory()
    store_cls = _find_store_class(mem)
    if store_cls is None:
        if required:
            pytest.fail("cannot build a memory store for recall", pytrace=False)
        return None
    for attempt in (
        lambda: store_cls(conn, settings=settings),
        lambda: store_cls(conn, settings),
        lambda: store_cls(connection=conn, settings=settings),
    ):
        try:
            return attempt()
        except TypeError:
            continue
    if required:
        pytest.fail(
            "MemoryStore could not be built from (connection, settings)", pytrace=False
        )
    return None


def _call_arguments(
    fn: Any,
    conn: Any,
    settings: Any,
    project_id: str | None,
    query: str | None,
    max_tokens: int | None,
) -> tuple[list[Any], dict[str, Any]]:
    values = {
        "project_id": project_id,
        "query": query,
        "max_tokens": max_tokens,
        "connection": conn,
        "settings": settings,
    }
    sig = inspect.signature(fn)
    args: list[Any] = []
    kwargs: dict[str, Any] = {}
    store_names: list[str] = []
    matched = False
    for name, param in sig.parameters.items():
        if param.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        if name in _STORE_NAMES:
            store_names.append(name)
            matched = True
            continue
        target = _RECALL_ALIASES.get(name, name)
        if target in values:
            value = values[target]
            if param.kind == inspect.Parameter.POSITIONAL_ONLY:
                args.append(value)
            else:
                kwargs[name] = value
            matched = True
        elif param.default is inspect.Parameter.empty:
            pytest.fail(
                f"callable exposes unknown required parameter {name!r}", pytrace=False
            )
    if not matched:
        # Dispatcher style (design D-3): recall(*args, **kwargs) accepts
        # recall(connection, project_id, query[, max_tokens], *, settings=None).
        if query is None:
            kwargs["connection"] = conn
            if project_id is not None:
                kwargs["project_id"] = project_id
        else:
            args = [conn, project_id, query]
            if max_tokens is not None:
                args.append(max_tokens)
        if settings is not None:
            kwargs["settings"] = settings
    if store_names:
        store = _build_store(conn, settings)
        for name in store_names:
            kwargs[name] = store
    return args, kwargs


def _recall(
    conn: Any,
    settings: Any,
    project_id: str,
    query: str,
    max_tokens: int | None = None,
) -> list[dict[str, Any]]:
    mem = _need_memory()
    fn = getattr(mem, "recall", None)
    if not callable(fn):
        pytest.fail(
            "app.memory must expose recall(project_id, query, max_tokens=None)",
            pytrace=False,
        )
    args, kwargs = _call_arguments(fn, conn, settings, project_id, query, max_tokens)
    result = fn(*args, **kwargs)
    if not isinstance(result, (list, tuple)):
        pytest.fail(
            f"recall must return a list, got {type(result).__name__}", pytrace=False
        )
    items: list[dict[str, Any]] = []
    for item in result:
        if isinstance(item, dict):
            items.append(item)
        else:
            converted: dict[str, Any] = {}
            for field in ("id", "project_id", "kind", "content", "confidence", "status"):
                if hasattr(item, field):
                    converted[field] = getattr(item, field)
            if "content" not in converted:
                converted["content"] = getattr(item, "content", None)
            items.append(converted)
    return items


_SWEEP_NAMES = ("sweep_expired", "sweep", "expire_due", "expire_memories")


def _sweep(conn: Any, settings: Any, project_id: str | None = PROJECT_ID) -> Any:
    mem = _need_memory()
    for holder in (mem, _optional_module("app.memory.store")):
        if holder is None:
            continue
        for name in _SWEEP_NAMES:
            fn = getattr(holder, name, None)
            if callable(fn):
                args, kwargs = _call_arguments(fn, conn, settings, project_id, None, None)
                return fn(*args, **kwargs)
    store = _build_store(conn, settings, required=False)
    if store is not None:
        for name in _SWEEP_NAMES:
            fn = getattr(store, name, None)
            if callable(fn):
                args, kwargs = _call_arguments(fn, conn, settings, project_id, None, None)
                return fn(*args, **kwargs)
    pytest.fail(
        "app.memory exposes no callable sweep (sweep/sweep_expired) to expire due rows",
        pytrace=False,
    )


# --------------------------------------------------------------------------- AC-1


def test_f081_ac1_duplicate_post_returns_same_row_200_one_active_row_and_one_fts_doc(
    tmp_path: Path,
) -> None:
    """F-081-AC-1: second identical POST is 200 with the same row; no new row/FTS doc."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        body = {"kind": "fact", "content": "Build the desktop shell with pnpm"}
        first = _post(client, PROJECT_ID, body)
        assert first.status_code == 201, first.text
        row = _memory_obj(first.json())
        assert row["status"] == "active"
        expected = hashlib.sha256(body["content"].strip().encode("utf-8")).hexdigest()
        assert row["fingerprint"] == expected and len(expected) == 64
        assert len(_db_rows(conn, PROJECT_ID)) == 1
        assert _fts_count(conn, row["id"]) == 1

        second = _post(client, PROJECT_ID, body)
        assert second.status_code == 200, second.text
        assert _memory_obj(second.json())["id"] == row["id"]
        rows = _db_rows(conn, PROJECT_ID)
        assert len(rows) == 1 and rows[0]["status"] == "active"
        assert rows[0]["fingerprint"] == expected
        assert _fts_count(conn) == 1

        padded = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "  " + body["content"] + "  "},
        )
        assert padded.status_code == 200, padded.text
        assert _memory_obj(padded.json())["id"] == row["id"]
        assert len(_db_rows(conn, PROJECT_ID)) == 1
        assert _fts_count(conn) == 1


def test_f081_ac1_same_content_in_two_projects_is_isolated(tmp_path: Path) -> None:
    """F-081-AC-1: each project keeps its own active row and never sees the other."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        content = "Flaky login test waits for the dashboard"
        p_resp = _post(client, PROJECT_ID, {"kind": "flaky", "content": content})
        q_resp = _post(client, OTHER_PROJECT, {"kind": "flaky", "content": content})
        assert p_resp.status_code == 201 and q_resp.status_code == 201, (
            p_resp.text,
            q_resp.text,
        )
        p_row = _memory_obj(p_resp.json())
        q_row = _memory_obj(q_resp.json())
        assert p_row["id"] != q_row["id"]
        assert p_row["project_id"] == PROJECT_ID
        assert q_row["project_id"] == OTHER_PROJECT
        assert len(_db_rows(conn)) == 2

        p_list = _get(client, PROJECT_ID)
        q_list = _get(client, OTHER_PROJECT)
        assert p_list.status_code == 200 and q_list.status_code == 200, (
            p_list.text,
            q_list.text,
        )
        assert [item["id"] for item in _memory_items(p_list.json())] == [p_row["id"]]
        assert [item["id"] for item in _memory_items(q_list.json())] == [q_row["id"]]

        p_hits = _recall(conn, app.state.settings, PROJECT_ID, "dashboard")
        q_hits = _recall(conn, app.state.settings, OTHER_PROJECT, "dashboard")
        assert [hit["id"] for hit in p_hits] == [p_row["id"]]
        assert [hit["id"] for hit in q_hits] == [q_row["id"]]


# --------------------------------------------------------------------------- AC-2


def test_f081_ac2_all_six_kinds_are_accepted_and_stored(tmp_path: Path) -> None:
    """F-081-AC-2: every kind in the closed six-value set is stored 201 with its kind."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        for index, kind in enumerate(KINDS):
            response = _post(
                client,
                PROJECT_ID,
                {"kind": kind, "content": f"memory content for {kind} {index}"},
            )
            assert response.status_code == 201, (kind, response.text)
            row = _memory_obj(response.json())
            assert row["kind"] == kind, row
        rows = {row["kind"]: row for row in _db_rows(conn, PROJECT_ID)}
        assert set(rows) == set(KINDS)
        assert all(rows[kind]["status"] == "active" for kind in KINDS)


@pytest.mark.parametrize(
    "bad_body",
    [
        {"content": "missing kind"},
        {"kind": "note", "content": "outside closed set"},
        {"kind": "", "content": "empty kind"},
        {"kind": None, "content": "null kind"},
    ],
)
def test_f081_ac2_missing_or_unknown_kind_is_422_invalid_args_with_zero_rows(
    tmp_path: Path, bad_body: dict[str, Any]
) -> None:
    """F-081-AC-2: missing or out-of-set kind is 422 INVALID_ARGS and writes zero rows."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        response = _post(client, PROJECT_ID, bad_body)
        assert response.status_code == 422, (bad_body, response.text)
        assert _code(response) == "INVALID_ARGS", (bad_body, response.text)
        assert _db_rows(conn) == []
        assert _fts_count(conn) == 0


# --------------------------------------------------------------------------- AC-3


def test_f081_ac3_past_expiry_becomes_expired_row_kept_and_excluded_from_recall(
    tmp_path: Path,
) -> None:
    """F-081-AC-3: sweep marks a due row expired, keeps it, and recall excludes it."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        stale = _post(
            client,
            PROJECT_ID,
            {
                "kind": "flaky",
                "content": "flaky login spinner stale note",
                "expires_at": PAST,
            },
        )
        assert stale.status_code == 201, stale.text
        stale_id = _memory_obj(stale.json())["id"]
        no_expiry = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "flaky login spinner permanent note"},
        )
        future = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "flaky login spinner future note",
                "expires_at": FUTURE,
            },
        )
        assert no_expiry.status_code == 201 and future.status_code == 201, (
            no_expiry.text,
            future.text,
        )
        no_expiry_id = _memory_obj(no_expiry.json())["id"]
        future_id = _memory_obj(future.json())["id"]

        _sweep(conn, app.state.settings, PROJECT_ID)
        rows = {row["id"]: row for row in _db_rows(conn, PROJECT_ID)}
        assert set(rows) == {stale_id, no_expiry_id, future_id}
        assert rows[stale_id]["status"] == "expired"
        assert rows[no_expiry_id]["status"] == "active"
        assert rows[future_id]["status"] == "active"

        hits = _recall(conn, app.state.settings, PROJECT_ID, "spinner")
        hit_ids = {hit["id"] for hit in hits}
        assert stale_id not in hit_ids
        assert {no_expiry_id, future_id} <= hit_ids

        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        by_id = {item["id"]: item for item in _memory_items(listed.json())}
        assert set(by_id) == {stale_id, no_expiry_id, future_id}
        assert by_id[stale_id]["status"] == "expired"


def test_f081_ac3_lazy_sweep_on_get_and_recall_marks_due_rows_expired(
    tmp_path: Path,
) -> None:
    """F-081-AC-3: GET list and recall each sweep due rows before answering."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        first = _post(
            client,
            PROJECT_ID,
            {
                "kind": "timing",
                "content": "timing wait 500ms lazy list sweep",
                "expires_at": "2021-05-05T05:05:05Z",
            },
        )
        assert first.status_code == 201, first.text
        first_id = _memory_obj(first.json())["id"]
        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        row = conn.execute(
            "SELECT status FROM project_memories WHERE id = ?", (first_id,)
        ).fetchone()
        assert row["status"] == "expired"

        second = _post(
            client,
            PROJECT_ID,
            {
                "kind": "timing",
                "content": "timing wait 700ms lazy recall sweep",
                "expires_at": "2021-05-05T05:05:05Z",
            },
        )
        assert second.status_code == 201, second.text
        second_id = _memory_obj(second.json())["id"]
        hits = _recall(conn, app.state.settings, PROJECT_ID, "timing")
        row2 = conn.execute(
            "SELECT status FROM project_memories WHERE id = ?", (second_id,)
        ).fetchone()
        assert row2["status"] == "expired"
        hit_ids = {hit["id"] for hit in hits}
        assert second_id not in hit_ids and first_id not in hit_ids


# --------------------------------------------------------------------------- AC-4


def test_f081_ac4_supersede_keeps_old_row_marks_superseded_and_recall_returns_new(
    tmp_path: Path,
) -> None:
    """F-081-AC-4: supersedes marks the old row superseded (kept) and recall returns new."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        old = _post(
            client,
            PROJECT_ID,
            {"kind": "selector", "content": "Login button selector is #old-login"},
        )
        assert old.status_code == 201, old.text
        old_id = _memory_obj(old.json())["id"]
        new = _post(
            client,
            PROJECT_ID,
            {
                "kind": "selector",
                "content": "Login button selector is #new-login",
                "supersedes": old_id,
            },
        )
        assert new.status_code == 201, new.text
        new_row = _memory_obj(new.json())
        new_id = new_row["id"]
        assert new_id != old_id and new_row["status"] == "active"

        rows = {row["id"]: row for row in _db_rows(conn, PROJECT_ID)}
        assert set(rows) == {old_id, new_id}
        assert rows[old_id]["status"] == "superseded"
        assert rows[old_id]["superseded_by"] == new_id
        assert rows[new_id]["status"] == "active"
        assert rows[new_id]["superseded_by"] is None

        hits = _recall(conn, app.state.settings, PROJECT_ID, "Login button selector")
        assert [hit["id"] for hit in hits] == [new_id]
        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        statuses = {item["id"]: item["status"] for item in _memory_items(listed.json())}
        assert statuses == {old_id: "superseded", new_id: "active"}


def test_f081_ac4_supersedes_bad_target_is_404_or_409_with_zero_row_changes(
    tmp_path: Path,
) -> None:
    """F-081-AC-4: unknown/foreign target is 404; non-active target is 409; no row changes."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        base = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "base memory for supersede"}
        )
        assert base.status_code == 201, base.text
        base_id = _memory_obj(base.json())["id"]
        baseline = _db_rows(conn)

        missing = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "candidate one", "supersedes": "missing-id"},
        )
        assert missing.status_code == 404, missing.text
        assert _code(missing) == "NOT_FOUND"
        assert _db_rows(conn) == baseline

        foreign = _post(
            client, OTHER_PROJECT, {"kind": "fact", "content": "foreign memory"}
        )
        assert foreign.status_code == 201, foreign.text
        foreign_id = _memory_obj(foreign.json())["id"]
        baseline = _db_rows(conn)
        cross = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "candidate two",
                "supersedes": foreign_id,
            },
        )
        assert cross.status_code == 404, cross.text
        assert _code(cross) == "NOT_FOUND"
        assert _db_rows(conn) == baseline

        replacement = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "replacement memory",
                "supersedes": base_id,
            },
        )
        assert replacement.status_code == 201, replacement.text
        snapshot = _db_rows(conn)
        conflict = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "second replacement",
                "supersedes": base_id,
            },
        )
        assert conflict.status_code == 409, conflict.text
        assert _code(conflict) == "CONFLICT"
        assert _db_rows(conn) == snapshot

        expired = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "expired target memory",
                "expires_at": PAST,
            },
        )
        assert expired.status_code == 201, expired.text
        expired_id = _memory_obj(expired.json())["id"]
        _sweep(conn, app.state.settings, PROJECT_ID)
        snapshot = _db_rows(conn)
        inactive = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "candidate over expired",
                "supersedes": expired_id,
            },
        )
        assert inactive.status_code == 409, inactive.text
        assert _code(inactive) == "CONFLICT"
        assert _db_rows(conn) == snapshot


def test_f081_ac4_reposting_superseded_content_creates_new_active_row(
    tmp_path: Path,
) -> None:
    """F-081-AC-4: a superseded row's fingerprint no longer blocks a new active row."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        original = {"kind": "selector", "content": "Retry button selector is #retry"}
        first = _post(client, PROJECT_ID, original)
        assert first.status_code == 201, first.text
        first_id = _memory_obj(first.json())["id"]
        replacement = _post(
            client,
            PROJECT_ID,
            {
                "kind": "selector",
                "content": "Retry button selector is #retry-v2",
                "supersedes": first_id,
            },
        )
        assert replacement.status_code == 201, replacement.text

        replay = _post(client, PROJECT_ID, original)
        assert replay.status_code == 201, replay.text
        replay_row = _memory_obj(replay.json())
        assert replay_row["id"] != first_id
        assert replay_row["status"] == "active"
        rows = _db_rows(conn, PROJECT_ID)
        active = [
            row
            for row in rows
            if row["fingerprint"] == replay_row["fingerprint"]
            and row["status"] == "active"
        ]
        assert len(active) == 1
        statuses = {row["id"]: row["status"] for row in rows}
        assert statuses[first_id] == "superseded"
        assert statuses[replay_row["id"]] == "active"
        hits = _recall(conn, app.state.settings, PROJECT_ID, "Retry")
        assert replay_row["id"] in {hit["id"] for hit in hits}


# --------------------------------------------------------------------------- AC-6


def test_f081_ac6_default_app_registers_no_memory_keys_and_routes_refuse_403(
    tmp_path: Path,
) -> None:
    """F-081-AC-6: default create_app() has no keys, all routes 403 MEMORY_DISABLED, 0 rows."""
    from app.settings.registry import DEFAULT_SETTING_KEYS

    assert DEFAULT_SETTING_KEYS == ()
    with _client(tmp_path, keys=None) as (conn, _path, app, client):
        schema = client.get("/settings/schema", headers=HEADERS)
        assert schema.status_code == 200, schema.text
        body = schema.json()
        items = body.get("items", body) if isinstance(body, dict) else body
        assert not [
            item for item in items if str(item.get("key", "")).startswith("memory.")
        ]
        posted = _post(client, PROJECT_ID, {"kind": "fact", "content": "disabled memory"})
        assert posted.status_code == 403, posted.text
        assert _code(posted) == "MEMORY_DISABLED"
        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 403, listed.text
        assert _code(listed) == "MEMORY_DISABLED"
        deleted = client.delete("/memories/m-1", headers=HEADERS)
        assert deleted.status_code == 403, deleted.text
        assert _code(deleted) == "MEMORY_DISABLED"
        feedback = client.post(
            "/memories/m-1/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert feedback.status_code == 403, feedback.text
        assert _code(feedback) == "MEMORY_DISABLED"
        assert _db_rows(conn) == []
        assert _recall(_NoReadConnection(), app.state.settings, PROJECT_ID, "disabled") == []


def test_f081_ac6_shipped_schema_declares_memory_keys_and_defaults(tmp_path: Path) -> None:
    """F-081-AC-6: shipped schema has the three memory keys with defaults and >=1 cap."""
    from app.api.server import SHIPPED_SETTING_KEYS
    from app.settings.registry import DEFAULT_SETTING_KEYS

    assert DEFAULT_SETTING_KEYS == ()
    module_keys = _memory_setting_keys()
    specs = {spec.key: spec for spec in module_keys}
    assert set(specs) == {ENABLED_KEY, TOP_K_KEY, MAX_TOKENS_KEY}
    shipped = {spec.key for spec in SHIPPED_SETTING_KEYS}
    assert {ENABLED_KEY, TOP_K_KEY, MAX_TOKENS_KEY} <= shipped, (
        "MEMORY_SETTING_KEYS must be merged into SHIPPED_SETTING_KEYS"
    )
    assert specs[ENABLED_KEY].type == "bool"
    assert specs[ENABLED_KEY].default is False
    assert specs[ENABLED_KEY].secret is False
    assert specs[TOP_K_KEY].type == "int"
    assert specs[TOP_K_KEY].default == 5
    assert specs[TOP_K_KEY].secret is False
    assert specs[MAX_TOKENS_KEY].type == "int"
    assert specs[MAX_TOKENS_KEY].default == 800
    assert specs[MAX_TOKENS_KEY].secret is False
    assert getattr(specs[MAX_TOKENS_KEY], "minimum", None) == 1

    with _client(tmp_path) as (conn, _path, _app, client):
        schema = client.get("/settings/schema", headers=HEADERS)
        assert schema.status_code == 200, schema.text
        by_key = {item["key"]: item for item in schema.json()["items"]}
        assert by_key[ENABLED_KEY]["type"] == "bool"
        assert by_key[ENABLED_KEY]["default"] is False
        assert by_key[ENABLED_KEY]["secret"] is False
        assert by_key[TOP_K_KEY]["type"] == "int"
        assert by_key[TOP_K_KEY]["default"] == 5
        assert by_key[TOP_K_KEY]["secret"] is False
        assert by_key[MAX_TOKENS_KEY]["type"] == "int"
        assert by_key[MAX_TOKENS_KEY]["default"] == 800
        assert by_key[MAX_TOKENS_KEY]["secret"] is False

        refused = _put_setting(client, MAX_TOKENS_KEY, 0)
        assert refused.status_code == 422, refused.text
        assert _db_rows(conn) == []
        accepted = _put_setting(client, MAX_TOKENS_KEY, 1)
        assert accepted.status_code == 200, accepted.text


def test_f081_ac6_off_by_default_blocks_routes_and_recall_until_enabled(
    tmp_path: Path,
) -> None:
    """F-081-AC-6: default false gates every route and recall; PUT true enables next call."""
    with _client(tmp_path) as (conn, _path, app, client):
        body = {"kind": "fact", "content": "opt-in gated memory"}
        blocked_post = _post(client, PROJECT_ID, body)
        assert blocked_post.status_code == 403, blocked_post.text
        assert _code(blocked_post) == "MEMORY_DISABLED"
        blocked_get = _get(client, PROJECT_ID)
        assert blocked_get.status_code == 403, blocked_get.text
        assert _code(blocked_get) == "MEMORY_DISABLED"
        blocked_delete = client.delete("/memories/none", headers=HEADERS)
        assert blocked_delete.status_code == 403, blocked_delete.text
        assert _code(blocked_delete) == "MEMORY_DISABLED"
        blocked_feedback = client.post(
            "/memories/none/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert blocked_feedback.status_code == 403, blocked_feedback.text
        assert _code(blocked_feedback) == "MEMORY_DISABLED"
        assert _db_rows(conn) == []
        assert _recall(_NoReadConnection(), app.state.settings, PROJECT_ID, "opt-in") == []

        _set_setting(client, ENABLED_KEY, True)
        created = _post(client, PROJECT_ID, body)
        assert created.status_code == 201, created.text
        created_id = _memory_obj(created.json())["id"]
        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        assert [item["id"] for item in _memory_items(listed.json())] == [created_id]
        hits = _recall(conn, app.state.settings, PROJECT_ID, "opt-in")
        assert [hit["id"] for hit in hits] == [created_id]

        _set_setting(client, ENABLED_KEY, False, rev=1)
        refused = _post(client, PROJECT_ID, {"kind": "fact", "content": "second hidden"})
        assert refused.status_code == 403, refused.text
        assert _code(refused) == "MEMORY_DISABLED"
        assert len(_db_rows(conn)) == 1


# --------------------------------------------------------------------------- AC-7


def test_f081_ac7_post_returns_full_row_provenance_fingerprint_and_defaults(
    tmp_path: Path,
) -> None:
    """F-081-AC-7: POST returns every row field, sha256 fingerprint and manual defaults."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        payload = {
            "kind": "selector",
            "content": "nút Login",
            "source_kind": "run",
            "source_id": "R-1",
            "provenance": {"run_id": "R-1"},
            "confidence": 7,
            "expires_at": FUTURE,
        }
        response = _post(client, PROJECT_ID, payload)
        assert response.status_code == 201, response.text
        row = _memory_obj(response.json())
        assert isinstance(row["id"], str) and row["id"]
        assert row["project_id"] == PROJECT_ID
        assert row["kind"] == "selector"
        assert row["content"] == "nút Login"
        fingerprint = hashlib.sha256("nút Login".encode("utf-8")).hexdigest()
        assert row["fingerprint"] == fingerprint and len(fingerprint) == 64
        assert row["confidence"] == 7
        assert row["source_kind"] == "run"
        assert row["source_id"] == "R-1"
        prov = row["provenance_json"]
        prov_obj = json.loads(prov) if isinstance(prov, str) else prov
        assert prov_obj == {"run_id": "R-1"}
        assert row["status"] == "active"
        assert row["created_at"] and row["updated_at"]
        assert row["expires_at"] == FUTURE
        assert row["use_count"] == 0
        assert row["last_used_at"] is None
        assert row.get("superseded_by") is None
        stored = _db_rows(conn, PROJECT_ID)[0]
        assert stored["id"] == row["id"] and stored["fingerprint"] == fingerprint

        defaulted = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "defaulted provenance"}
        )
        assert defaulted.status_code == 201, defaulted.text
        drow = _memory_obj(defaulted.json())
        assert drow["source_kind"] == "manual"
        assert drow["source_id"] is None
        dprov = drow["provenance_json"]
        assert (json.loads(dprov) if isinstance(dprov, str) else dprov) == {}
        assert drow["confidence"] == 5
        assert drow["status"] == "active"
        assert drow["expires_at"] is None
        assert drow["use_count"] == 0 and drow["last_used_at"] is None


def test_f081_ac7_get_list_filters_kind_and_q_and_keeps_statuses(tmp_path: Path) -> None:
    """F-081-AC-7: GET lists only this project's rows and filters by kind and FTS q."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        selector = _post(
            client, PROJECT_ID, {"kind": "selector", "content": "nút Login"}
        )
        convention = _post(
            client,
            PROJECT_ID,
            {"kind": "convention", "content": "Đặt tên test theo mã AC"},
        )
        fact = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "Build chạy bằng pnpm"}
        )
        foreign = _post(
            client, OTHER_PROJECT, {"kind": "selector", "content": "nút Login"}
        )
        for response in (selector, convention, fact, foreign):
            assert response.status_code == 201, response.text
        sel_id = _memory_obj(selector.json())["id"]
        conv_id = _memory_obj(convention.json())["id"]
        fact_id = _memory_obj(fact.json())["id"]

        by_kind = _get(client, PROJECT_ID, {"kind": "selector"})
        assert by_kind.status_code == 200, by_kind.text
        assert [item["id"] for item in _memory_items(by_kind.json())] == [sel_id]

        by_q = _get(client, PROJECT_ID, {"q": "Login"})
        assert by_q.status_code == 200, by_q.text
        assert [item["id"] for item in _memory_items(by_q.json())] == [sel_id]

        combined = _get(client, PROJECT_ID, {"kind": "selector", "q": "Login"})
        assert combined.status_code == 200, combined.text
        assert [item["id"] for item in _memory_items(combined.json())] == [sel_id]

        everything = _get(client, PROJECT_ID)
        assert everything.status_code == 200, everything.text
        items = _memory_items(everything.json())
        assert {item["id"] for item in items} == {sel_id, conv_id, fact_id}
        assert {item["status"] for item in items} == {"active"}

        # A malformed FTS-ish q never 500s: safe empty result or 422 INVALID_ARGS.
        for bad_q in ('"unterminated', "AND OR", "*", 'content:"'):
            response = _get(client, PROJECT_ID, {"q": bad_q})
            assert response.status_code in (200, 422), (
                bad_q,
                response.status_code,
                response.text,
            )
            if response.status_code == 422:
                assert _code(response) == "INVALID_ARGS", (bad_q, response.text)
            else:
                assert isinstance(_memory_items(response.json()), list)


def test_f081_ac7_delete_removes_row_and_fts_doc_and_second_delete_is_404(
    tmp_path: Path,
) -> None:
    """F-081-AC-7: DELETE removes the row and its FTS doc; a repeat delete is 404."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        created = _post(
            client,
            PROJECT_ID,
            {"kind": "decision", "content": "Use WAL for memory deletes"},
        )
        assert created.status_code == 201, created.text
        memory_id = _memory_obj(created.json())["id"]
        assert _fts_count(conn, memory_id) == 1

        deleted = client.delete(f"/memories/{memory_id}", headers=HEADERS)
        assert deleted.status_code in (200, 204), deleted.text
        assert _db_rows(conn, PROJECT_ID) == []
        assert _fts_count(conn, memory_id) == 0
        assert _fts_count(conn) == 0

        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        assert _memory_items(listed.json()) == []
        assert _recall(conn, app.state.settings, PROJECT_ID, "WAL") == []

        again = client.delete(f"/memories/{memory_id}", headers=HEADERS)
        assert again.status_code == 404, again.text
        assert _code(again) == "NOT_FOUND"


def test_f081_ac7_error_matrix_401_404_422_413_leaves_zero_rows_changed(
    tmp_path: Path,
) -> None:
    """F-081-AC-7: 401/404/422/413 speak the closed codes and never mutate rows."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)

        anon_post = client.post(
            f"/projects/{PROJECT_ID}/memories",
            content=b"{not-json",
            headers={"Content-Type": "application/json"},
        )
        assert anon_post.status_code == 401, anon_post.text
        anon_get = client.get(f"/projects/{PROJECT_ID}/memories")
        assert anon_get.status_code == 401, anon_get.text
        anon_delete = client.delete("/memories/m-1")
        assert anon_delete.status_code == 401, anon_delete.text
        anon_feedback = client.post(
            "/memories/m-1/feedback",
            content=b"{not-json",
            headers={"Content-Type": "application/json"},
        )
        assert anon_feedback.status_code == 401, anon_feedback.text

        unknown_post = _post(
            client, "no-such-project", {"kind": "fact", "content": "x"}
        )
        assert unknown_post.status_code == 404, unknown_post.text
        assert _code(unknown_post) == "NOT_FOUND"
        unknown_get = _get(client, "no-such-project")
        assert unknown_get.status_code == 404, unknown_get.text
        assert _code(unknown_get) == "NOT_FOUND"
        unknown_delete = client.delete("/memories/no-such-memory", headers=HEADERS)
        assert unknown_delete.status_code == 404, unknown_delete.text
        assert _code(unknown_delete) == "NOT_FOUND"
        unknown_feedback = client.post(
            "/memories/no-such-memory/feedback",
            headers=HEADERS,
            json={"helpful": True},
        )
        assert unknown_feedback.status_code == 404, unknown_feedback.text
        assert _code(unknown_feedback) == "NOT_FOUND"

        bad_bodies: list[dict[str, Any]] = [
            {"kind": "fact", "content": ""},
            {"kind": "fact", "content": "   "},
            {"kind": "fact", "content": "x", "confidence": 0},
            {"kind": "fact", "content": "x", "confidence": 11},
            {"kind": "fact", "content": "x", "confidence": "high"},
            {"kind": "fact", "content": "x", "expires_at": "not-a-date"},
            {"kind": "fact", "content": "x", "provenance": "not-an-object"},
            {"kind": "fact", "content": "x", "supersedes": 123},
        ]
        for body in bad_bodies:
            response = _post(client, PROJECT_ID, body)
            assert response.status_code == 422, (body, response.status_code, response.text)
            assert _code(response) == "INVALID_ARGS", (body, response.text)

        non_object = client.post(
            f"/projects/{PROJECT_ID}/memories",
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"[1, 2, 3]",
        )
        assert non_object.status_code == 422, non_object.text
        assert _code(non_object) == "INVALID_ARGS"
        broken_json = client.post(
            f"/projects/{PROJECT_ID}/memories",
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"{not-json",
        )
        assert broken_json.status_code == 422, broken_json.text
        assert _code(broken_json) == "INVALID_ARGS"

        oversized = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "x" * (2 * 1024 * 1024)},
        )
        assert oversized.status_code == 413, oversized.text
        assert _code(oversized) == "PAYLOAD_TOO_LARGE"
        assert _db_rows(conn) == [] and _fts_count(conn) == 0


# --------------------------------------------------------------------------- AC-8


def test_f081_ac8_recall_top_k_returns_at_most_k_full_items(tmp_path: Path) -> None:
    """F-081-AC-8: recall returns at most memory.recall_top_k whole items for this project."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        _set_setting(client, TOP_K_KEY, 2)
        _set_setting(client, MAX_TOKENS_KEY, 10_000)
        confidences = (5, 9, 7, 9, 5, 7)
        for index, confidence in enumerate(confidences):
            content = f"flaky marker {index:02d} " + ("q" * 300)
            response = _post(
                client,
                PROJECT_ID,
                {"kind": "flaky", "content": content, "confidence": confidence},
            )
            assert response.status_code == 201, response.text
        hits = _recall(conn, app.state.settings, PROJECT_ID, "flaky marker")
        assert len(hits) == 2, hits
        assert {hit["confidence"] for hit in hits} == {9}
        assert all(hit["project_id"] == PROJECT_ID for hit in hits)


def test_f081_ac8_recall_token_ceiling_drops_whole_items_and_respects_max_tokens_arg(
    tmp_path: Path,
) -> None:
    """F-081-AC-8: effective token ceiling min(max_tokens, setting) drops whole items."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        _set_setting(client, TOP_K_KEY, 5)
        _set_setting(client, MAX_TOKENS_KEY, 340)
        contents: list[str] = []
        for index in range(4):
            content = f"flaky wait {index} " + ("z" * (800 - len(f"flaky wait {index} ")))
            assert len(content) == 800
            response = _post(
                client, PROJECT_ID, {"kind": "timing", "content": content}
            )
            assert response.status_code == 201, response.text
            contents.append(content)

        hits = _recall(conn, app.state.settings, PROJECT_ID, "flaky wait")
        assert len(hits) == 1, hits
        assert hits[0]["content"] in contents, "recall must return a whole item, not a slice"

        none_fit = _recall(
            conn, app.state.settings, PROJECT_ID, "flaky wait", max_tokens=50
        )
        assert none_fit == []

        capped_by_setting = _recall(
            conn, app.state.settings, PROJECT_ID, "flaky wait", max_tokens=10_000
        )
        assert len(capped_by_setting) == 1, capped_by_setting

        _set_setting(client, MAX_TOKENS_KEY, 10_000, rev=1)
        by_arg = _recall(
            conn, app.state.settings, PROJECT_ID, "flaky wait", max_tokens=560
        )
        assert len(by_arg) == 2, by_arg
        for hit in by_arg:
            assert hit["content"] in contents


def test_f081_ac8_equal_relevance_orders_by_confidence_then_updated_at_desc(
    tmp_path: Path,
) -> None:
    """F-081-AC-8: equal relevance ranks confidence DESC then updated_at DESC."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        _set_setting(client, MAX_TOKENS_KEY, 10_000)
        ids: list[str] = []
        for index, confidence in enumerate((5, 7, 9)):
            content = f"timing marker {chr(97 + index)} " + ("w" * 380)
            response = _post(
                client,
                PROJECT_ID,
                {"kind": "timing", "content": content, "confidence": confidence},
            )
            assert response.status_code == 201, response.text
            ids.append(_memory_obj(response.json())["id"])

        first = _recall(conn, app.state.settings, PROJECT_ID, "timing marker")
        assert [hit["confidence"] for hit in first] == [9, 7, 5], first

        conn.execute("UPDATE project_memories SET confidence = 6")
        conn.execute(
            "UPDATE project_memories SET updated_at = '2026-01-01T00:00:00Z' WHERE id = ?",
            (ids[0],),
        )
        conn.execute(
            "UPDATE project_memories SET updated_at = '2026-06-01T00:00:00Z' WHERE id = ?",
            (ids[1],),
        )
        conn.execute(
            "UPDATE project_memories SET updated_at = '2026-03-01T00:00:00Z' WHERE id = ?",
            (ids[2],),
        )
        conn.commit()
        second = _recall(conn, app.state.settings, PROJECT_ID, "timing marker")
        assert [hit["id"] for hit in second] == [ids[1], ids[2], ids[0]]


def test_f081_ac8_no_match_empty_store_and_recall_does_not_write(tmp_path: Path) -> None:
    """F-081-AC-8: no match/empty store returns []; recall never mutates usage columns."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        assert _recall(conn, app.state.settings, PROJECT_ID, "anything") == []
        created = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "recall should never mutate usage counters"},
        )
        assert created.status_code == 201, created.text
        memory_id = _memory_obj(created.json())["id"]
        assert _recall(conn, app.state.settings, PROJECT_ID, "nomatchterm") == []
        hits = _recall(conn, app.state.settings, PROJECT_ID, "mutate")
        assert [hit["id"] for hit in hits] == [memory_id]
        row = conn.execute(
            "SELECT use_count, last_used_at FROM project_memories WHERE id = ?",
            (memory_id,),
        ).fetchone()
        assert row["use_count"] == 0
        assert row["last_used_at"] is None


# --------------------------------------------------------------------------- AC-9


def test_f081_ac9_feedback_helpful_raises_confidence_use_count_and_last_used(
    tmp_path: Path,
) -> None:
    """F-081-AC-9: helpful increments confidence (<=10), use_count and last_used_at."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        created = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "feedback target memory", "confidence": 9},
        )
        assert created.status_code == 201, created.text
        memory_id = _memory_obj(created.json())["id"]

        first = client.post(
            f"/memories/{memory_id}/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert first.status_code == 200, first.text
        row = _memory_obj(first.json())
        assert row["confidence"] == 10
        assert row["use_count"] == 1
        assert row["last_used_at"] is not None

        second = client.post(
            f"/memories/{memory_id}/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert second.status_code == 200, second.text
        row = _memory_obj(second.json())
        assert row["confidence"] == 10, "confidence must clamp at 10"
        assert row["use_count"] == 2


def test_f081_ac9_feedback_unhelpful_lowers_confidence_clamped_and_keeps_use_count(
    tmp_path: Path,
) -> None:
    """F-081-AC-9: unhelpful decrements confidence (>=1) and leaves use_count unchanged."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        created = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "unhelpful feedback memory", "confidence": 1},
        )
        assert created.status_code == 201, created.text
        memory_id = _memory_obj(created.json())["id"]
        response = client.post(
            f"/memories/{memory_id}/feedback", headers=HEADERS, json={"helpful": False}
        )
        assert response.status_code == 200, response.text
        row = _memory_obj(response.json())
        assert row["confidence"] == 1, "confidence must clamp at 1"
        assert row["use_count"] == 0

        mid_conf = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "middle confidence memory", "confidence": 5},
        )
        mid_id = _memory_obj(mid_conf.json())["id"]
        lowered = client.post(
            f"/memories/{mid_id}/feedback", headers=HEADERS, json={"helpful": False}
        )
        assert lowered.status_code == 200, lowered.text
        lrow = _memory_obj(lowered.json())
        assert lrow["confidence"] == 4
        assert lrow["use_count"] == 0


def test_f081_ac9_higher_confidence_ranks_first_in_recall_when_relevance_equal(
    tmp_path: Path,
) -> None:
    """F-081-AC-9: with equal relevance, the higher confidence row is recalled first."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        low = _post(
            client,
            PROJECT_ID,
            {"kind": "flaky", "content": "flaky marker aaaa", "confidence": 4},
        )
        high = _post(
            client,
            PROJECT_ID,
            {"kind": "flaky", "content": "flaky marker bbbb", "confidence": 9},
        )
        assert low.status_code == 201 and high.status_code == 201, (low.text, high.text)
        low_id = _memory_obj(low.json())["id"]
        high_id = _memory_obj(high.json())["id"]
        hits = _recall(conn, app.state.settings, PROJECT_ID, "flaky marker")
        assert [hit["id"] for hit in hits] == [high_id, low_id]


def test_f081_ac9_feedback_errors_404_422_403_zero_row_changes(tmp_path: Path) -> None:
    """F-081-AC-9: unknown mid 404, bad payload 422, disabled 403; rows never change."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        created = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "error matrix memory"}
        )
        assert created.status_code == 201, created.text
        memory_id = _memory_obj(created.json())["id"]

        unknown = client.post(
            "/memories/no-such-memory/feedback",
            headers=HEADERS,
            json={"helpful": True},
        )
        assert unknown.status_code == 404, unknown.text
        assert _code(unknown) == "NOT_FOUND"

        snapshot = _db_rows(conn)
        for payload in ({}, {"helpful": "yes"}, {"helpful": 1}, {"helpful": None}):
            response = client.post(
                f"/memories/{memory_id}/feedback", headers=HEADERS, json=payload
            )
            assert response.status_code == 422, (payload, response.text)
            assert _code(response) == "INVALID_ARGS", (payload, response.text)
        assert _db_rows(conn) == snapshot

        _set_setting(client, ENABLED_KEY, False, rev=1)
        disabled = client.post(
            f"/memories/{memory_id}/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert disabled.status_code == 403, disabled.text
        assert _code(disabled) == "MEMORY_DISABLED"
        assert _db_rows(conn) == snapshot


# --------------------------------------------------------------------------- AC-11


def test_f081_ac11_f080_defaults_shipped_composition_and_no_ml_dependencies(
    tmp_path: Path,
) -> None:
    """F-081-AC-11: F-080 default off, both key tuples shipped, bare app boots, no ML/vector."""
    from app.agents.context_compression import CONTEXT_COMPRESSION_SETTING_KEYS
    from app.api.server import SHIPPED_SETTING_KEYS, create_app
    from app.settings.registry import DEFAULT_SETTING_KEYS

    memory_keys = _memory_setting_keys()
    assert DEFAULT_SETTING_KEYS == ()
    shipped_keys = [spec.key for spec in SHIPPED_SETTING_KEYS]
    assert len(shipped_keys) == len(set(shipped_keys)), "duplicate shipped keys"
    for spec in (*CONTEXT_COMPRESSION_SETTING_KEYS, *memory_keys):
        assert spec.key in shipped_keys, f"{spec.key} missing from SHIPPED_SETTING_KEYS"
    compression = next(
        spec for spec in SHIPPED_SETTING_KEYS if spec.key == "context_compression.mode"
    )
    assert compression.default == "off"

    conn, _path = _fresh_db(tmp_path, "bare.db")
    try:
        bare_app = create_app(connection=conn, token=TOKEN)
        with TestClient(bare_app) as bare_client:
            health = bare_client.get("/healthz")
            assert health.status_code == 200, health.text
    finally:
        conn.close()

    with _client(tmp_path, name="shipped.db") as (conn, _path, _app, client):
        schema = client.get("/settings/schema", headers=HEADERS)
        assert schema.status_code == 200, schema.text
        by_key = {item["key"]: item for item in schema.json()["items"]}
        assert by_key["context_compression.mode"]["default"] == "off"
        assert ENABLED_KEY in by_key

    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    deps = [str(dep) for dep in data.get("project", {}).get("dependencies", [])]
    names = {
        dep.split(">=", 1)[0].split("==", 1)[0].split("<", 1)[0].split("[", 1)[0]
        .strip()
        .lower()
        for dep in deps
    }
    assert names == {"pydantic", "fastapi", "uvicorn"}, (
        f"runtime dependencies must stay stdlib-only beyond the base stack: {deps}"
    )

    conn2, _path2 = _fresh_db(tmp_path, "schema.db")
    try:
        objects = [
            str(row[0]).lower()
            for row in conn2.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table','index')"
            )
        ]
    finally:
        conn2.close()
    assert not [
        name for name in objects if "vector" in name or "embedding" in name
    ], objects
