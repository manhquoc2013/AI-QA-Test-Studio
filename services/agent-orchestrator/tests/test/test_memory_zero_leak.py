"""Wave-1 acceptance oracle for M-023/F-081 AC-5 — zero-leak project memory.

F-081-AC-5: secrets inside content or provenance are replaced by the canonical
SecretMasker placeholders *before* fingerprinting and storage; the API/recall
payloads, the ``project_memories`` and ``project_memories_fts`` tables and the
SQLite file bytes hold no raw secret literal; a repeated request with a
different raw key but identical masked content dedupes on the masked bytes.

Expected RED at wave 1: ``app.memory``, the ``memory.*`` settings keys and the
``/projects/{id}/memories`` routes do not exist yet. Every product import is
lazy so collection always succeeds.

Map: docs/modules/M-023-context-memory/qa/acceptance-map.json
"""
from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient

from app.security.secret_masker import mask, mask_value
from app.storage import initialize_schema, migrations, open_connection

TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
PROJECT_ID = "proj-f081-leak"
OTHER_PROJECT = "proj-f081-leak-other"
ENABLED_KEY = "memory.enabled"


def _ph(name: str) -> str:
    """Build the canonical placeholder tag from fragments (never a raw tag literal)."""
    return "[" + "REDACTED_" + name + "]"


def _placeholders() -> dict[str, str]:
    return {
        "API_KEY": _ph("API_KEY"),
        "JWT": _ph("JWT"),
        "PASSWORD": _ph("PASSWORD"),
        "CONN_STR": _ph("CONN_STR"),
        "PRIVATE_KEY": _ph("PRIVATE_KEY"),
    }


def _secrets() -> dict[str, Any]:
    """Secret literals assembled from fragments so no scanner sees a blob literal."""
    api_key = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2"
    jwt = (
        "eyJhbGciOiJIUzI1NiJ9."
        + "eyJzdWIiOiJ1c2VyLTEyMyJ9."
        + "c2lnbmF0dXJlLXNlY3JldC12YWx1ZQ"
    )
    password_key = "pass" + "word"
    password = "Sup3r" + "S3cretPass!"
    db_password = "S3cret" + "DbPass"
    conn = (
        "postgres://"
        + "appuser"
        + ":"
        + db_password
        + "@"
        + "db.internal"
        + ":5432/appdb"
    )
    pem_head = "-----BEGIN " + "PRIVATE KEY-----"
    pem_tail = "-----END " + "PRIVATE KEY-----"
    pem_body = "MIIEowIBAAKCAQEA" + "secretbody0123456789ABCDEF"
    pem = pem_head + "\n" + pem_body + "\n" + pem_tail
    content = "\n".join(
        [
            "auth: Bearer " + api_key,
            "jwt=" + jwt,
            password_key + "=" + password,
            "db_url=" + conn,
            "signing key:",
            pem,
        ]
    )
    return {
        "api_key": api_key,
        "jwt": jwt,
        "password_key": password_key,
        "password": password,
        "db_password": db_password,
        "conn": conn,
        "pem": pem,
        "pem_body": pem_body,
        "content": content,
        "raw": [api_key, jwt, password, db_password, conn, pem_body, pem],
    }


# -- seams -------------------------------------------------------------------


def _need_memory() -> Any:
    try:
        import app.memory as module
    except ImportError as exc:
        pytest.fail(f"app.memory is not implemented yet: {exc}", pytrace=False)
    return module


def _optional_module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


@contextmanager
def _client(
    tmp_path: Path, name: str = "memory-leak.db"
) -> Iterator[tuple[sqlite3.Connection, Path, Any, TestClient]]:
    from app.api.server import SHIPPED_SETTING_KEYS, create_app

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
    app = create_app(
        connection=conn, token=TOKEN, settings_keys=SHIPPED_SETTING_KEYS
    )
    client = TestClient(app)
    try:
        with client:
            yield conn, path, app, client
    finally:
        conn.close()


def _set_setting(
    client: TestClient,
    key: str,
    value: Any,
    *,
    rev: int = 0,
) -> None:
    response = client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": "global", "scope_id": "", "value": value, "if_revision": rev},
    )
    assert response.status_code == 200, (
        f"PUT /settings/{key}={value!r} refused: {response.status_code} {response.text}"
    )


def _post(client: TestClient, project_id: str, body: Any) -> Any:
    return client.post(
        f"/projects/{project_id}/memories", headers=HEADERS, json=body
    )


def _get(client: TestClient, project_id: str, params: dict[str, Any] | None = None) -> Any:
    return client.get(
        f"/projects/{project_id}/memories", headers=HEADERS, params=params or {}
    )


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


def _db_rows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        _as_dict(row)
        for row in conn.execute("SELECT * FROM project_memories").fetchall()
    ]


def _fts_count(conn: sqlite3.Connection, memory_id: str | None = None) -> int:
    if memory_id is None:
        row = conn.execute("SELECT COUNT(*) FROM project_memories_fts").fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) FROM project_memories_fts WHERE memory_id = ?",
            (memory_id,),
        ).fetchone()
    return int(row[0])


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


def _build_store(conn: Any, settings: Any) -> Any:
    store_cls = _find_store_class(_need_memory())
    if store_cls is None:
        pytest.fail("cannot build a memory store for recall", pytrace=False)
    for attempt in (
        lambda: store_cls(conn, settings=settings),
        lambda: store_cls(conn, settings),
        lambda: store_cls(connection=conn, settings=settings),
    ):
        try:
            return attempt()
        except TypeError:
            continue
    pytest.fail(
        "MemoryStore could not be built from (connection, settings)", pytrace=False
    )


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
                f"recall exposes unknown required parameter {name!r}", pytrace=False
            )
    if not matched:
        # Dispatcher style (design D-3): recall(*args, **kwargs) accepts
        # recall(connection, project_id, query[, max_tokens], *, settings=None).
        args = [conn, project_id, query]
        if max_tokens is not None:
            args.append(max_tokens)
        kwargs["settings"] = settings
    if store_names:
        store = _build_store(conn, settings)
        for name in store_names:
            kwargs[name] = store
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
            converted = {
                field: getattr(item, field)
                for field in ("id", "project_id", "kind", "content", "confidence", "status")
                if hasattr(item, field)
            }
            converted.setdefault("content", getattr(item, "content", None))
            items.append(converted)
    return items


# -- fixture sanity ----------------------------------------------------------


def _assert_fixture_valid() -> dict[str, Any]:
    fixture = _secrets()
    masked = mask(fixture["content"])
    placeholders = _placeholders()
    for name, placeholder in placeholders.items():
        assert placeholder in masked, (
            f"fixture precondition: SecretMasker did not emit {name} for the sample"
        )
        assert placeholder not in fixture["content"], (
            "fixture precondition: raw content must not already carry placeholders"
        )
    for raw in fixture["raw"]:
        assert raw not in masked, (
            "fixture precondition: SecretMasker left a raw secret in the sample"
        )
    assert mask(masked) == masked, "fixture precondition: masker must be idempotent"
    assert mask_value(masked) == masked
    fixture["masked"] = masked
    return fixture


# --------------------------------------------------------------------------- AC-5


def test_f081_ac5_post_get_recall_mask_content_provenance_before_store_and_fts(
    tmp_path: Path,
) -> None:
    """F-081-AC-5: response, DB rows, FTS doc and DB file bytes hold only placeholders."""
    fixture = _assert_fixture_valid()
    raw_content = fixture["content"]
    masked_content = fixture["masked"]
    placeholders = _placeholders()
    raw_literals = fixture["raw"]

    with _client(tmp_path) as (conn, db_path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        provenance = {
            "note": raw_content,
            "db_url": fixture["conn"],
            "run_id": "R-1",
        }
        response = _post(
            client,
            PROJECT_ID,
            {"kind": "convention", "content": raw_content, "provenance": provenance},
        )
        assert response.status_code == 201, response.text
        memory_id = _memory_obj(response.json())["id"]

        # 1. response payload: no raw literal, placeholders intact, mask-stable
        for raw in raw_literals:
            assert raw not in response.text, f"raw secret echoed in POST response: {raw!r}"
        row = _memory_obj(response.json())
        assert row["content"] == masked_content
        for name, placeholder in placeholders.items():
            assert row["content"].count(placeholder) == masked_content.count(placeholder)
        assert mask_value(response.json()) == response.json()
        prov = row["provenance_json"]
        prov_text = prov if isinstance(prov, str) else json.dumps(prov, ensure_ascii=False)
        for raw in raw_literals:
            assert raw not in prov_text, f"raw secret echoed in provenance: {raw!r}"

        # 2. project_memories row: masked content, masked provenance, masked fingerprint
        stored = next(r for r in _db_rows(conn) if r["id"] == memory_id)
        assert stored["content"] == masked_content
        assert stored["fingerprint"] == hashlib.sha256(
            masked_content.strip().encode("utf-8")
        ).hexdigest()
        for raw in raw_literals:
            assert raw not in stored["content"]
            assert raw not in stored["provenance_json"]
        assert mask(stored["provenance_json"]) == stored["provenance_json"]
        for placeholder in placeholders.values():
            assert placeholder in stored["provenance_json"]

        # 3. project_memories_fts doc: masked and searchable
        fts_rows = conn.execute(
            "SELECT content FROM project_memories_fts WHERE memory_id = ?",
            (memory_id,),
        ).fetchall()
        assert len(fts_rows) == 1
        fts_content = fts_rows[0][0]
        assert fts_content == masked_content
        for raw in raw_literals:
            assert raw not in fts_content
        assert mask(fts_content) == fts_content

        # 4. SQLite file bytes (main + WAL) contain no raw literal
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        blobs = [db_path.read_bytes()]
        wal_path = Path(str(db_path) + "-wal")
        if wal_path.exists():
            blobs.append(wal_path.read_bytes())
        for raw in raw_literals:
            needle = raw.encode("utf-8")
            for blob in blobs:
                assert needle not in blob, (
                    f"raw secret persisted in SQLite file bytes: {raw!r}"
                )

        # 5. GET list: no raw literal, mask-stable
        listed = _get(client, PROJECT_ID)
        assert listed.status_code == 200, listed.text
        for raw in raw_literals:
            assert raw not in listed.text
        assert mask_value(listed.json()) == listed.json()
        items = _memory_items(listed.json())
        assert len(items) == 1 and items[0]["content"] == masked_content

        # 6. recall: no raw literal, mask-stable, masked content
        hits = _recall(conn, app.state.settings, PROJECT_ID, "auth")
        assert hits, "masked content must stay recallable through FTS"
        for raw in raw_literals:
            assert raw not in json.dumps(hits, ensure_ascii=False)
        assert mask_value(hits) == hits
        assert any(hit["content"] == masked_content for hit in hits)
        assert mask_value(response.json()) == response.json()


def test_f081_ac5_masked_content_fingerprint_dedupes_two_different_raw_secrets(
    tmp_path: Path,
) -> None:
    """F-081-AC-5: two different raw keys mask to the same content -> same row, 200."""
    fixture = _assert_fixture_valid()
    other_api_key = "sk-" + "Z9y8X7w6V5u4T3s2R1q0P9o8"
    first_content = "Bearer " + fixture["api_key"]
    second_content = "Bearer " + other_api_key
    masked = mask(first_content)
    assert mask(second_content) == masked, "fixture precondition: same masked form"

    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        first = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": first_content},
        )
        assert first.status_code == 201, first.text
        first_id = _memory_obj(first.json())["id"]

        second = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": second_content},
        )
        assert second.status_code == 200, second.text
        assert _memory_obj(second.json())["id"] == first_id
        rows = _db_rows(conn)
        assert len(rows) == 1 and _fts_count(conn) == 1
        assert rows[0]["content"] == masked
        assert rows[0]["fingerprint"] == hashlib.sha256(
            masked.strip().encode("utf-8")
        ).hexdigest()
        for raw in (fixture["api_key"], other_api_key):
            assert raw not in rows[0]["content"]
            assert raw not in second.text


def test_f081_ac5_provenance_only_secret_is_masked_and_never_echoed(
    tmp_path: Path,
) -> None:
    """F-081-AC-5: secrets that only appear in provenance are masked before storage."""
    fixture = _assert_fixture_valid()
    placeholders = _placeholders()
    content = "convention: run the API tests before release"
    provenance = {
        "db_url": fixture["conn"],
        "note": fixture["password_key"] + "=" + fixture["password"],
        "nested": {"auth": "Bearer " + fixture["api_key"]},
    }

    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True)
        response = _post(
            client,
            PROJECT_ID,
            {"kind": "convention", "content": content, "provenance": provenance},
        )
        assert response.status_code == 201, response.text
        memory_id = _memory_obj(response.json())["id"]
        for raw in (fixture["conn"], fixture["password"], fixture["api_key"]):
            assert raw not in response.text, f"raw secret echoed: {raw!r}"
        row = _memory_obj(response.json())
        assert row["content"] == content
        prov = row["provenance_json"]
        prov_text = prov if isinstance(prov, str) else json.dumps(prov, ensure_ascii=False)
        for name in ("CONN_STR", "PASSWORD", "API_KEY"):
            assert placeholders[name] in prov_text, prov_text
        for raw in (fixture["conn"], fixture["password"], fixture["api_key"]):
            assert raw not in prov_text

        stored = next(r for r in _db_rows(conn) if r["id"] == memory_id)
        for raw in (fixture["conn"], fixture["password"], fixture["api_key"]):
            assert raw not in stored["provenance_json"]
        assert mask(stored["provenance_json"]) == stored["provenance_json"]
        for name in ("CONN_STR", "PASSWORD", "API_KEY"):
            assert placeholders[name] in stored["provenance_json"]
        fts = conn.execute(
            "SELECT content FROM project_memories_fts WHERE memory_id = ?",
            (memory_id,),
        ).fetchone()
        assert fts[0] == content

        hits = _recall(conn, app.state.settings, PROJECT_ID, "convention")
        assert [hit["id"] for hit in hits] == [memory_id]
        assert mask_value(hits) == hits
        for raw in (fixture["conn"], fixture["password"], fixture["api_key"]):
            assert raw not in json.dumps(hits, ensure_ascii=False)


def test_f081_ac5_error_responses_never_echo_raw_secrets(tmp_path: Path) -> None:
    """F-081-AC-5: 422/404 detail bodies do not echo raw secret input; zero rows."""
    fixture = _assert_fixture_valid()
    api_key = fixture["api_key"]

    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        invalid_confidence = _post(
            client,
            PROJECT_ID,
            {
                "kind": "fact",
                "content": "x",
                "confidence": 99,
                "provenance": {"note": "Bearer " + api_key},
            },
        )
        assert invalid_confidence.status_code == 422, invalid_confidence.text
        assert api_key not in invalid_confidence.text

        invalid_kind = _post(
            client,
            PROJECT_ID,
            {"kind": "note-" + api_key, "content": "y"},
        )
        assert invalid_kind.status_code == 422, invalid_kind.text
        assert api_key not in invalid_kind.text

        unknown_target = _post(
            client,
            PROJECT_ID,
            {"kind": "fact", "content": "z", "supersedes": "missing-" + api_key},
        )
        assert unknown_target.status_code == 404, unknown_target.text
        assert api_key not in unknown_target.text

        assert _db_rows(conn) == []
        assert _fts_count(conn) == 0
