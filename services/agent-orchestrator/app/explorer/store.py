"""SiteModel store -- M-010 / F-035 (WO-explorer-site-model-store).

Persists the analyser payload (design plan §Payload) into the six tables that
migration 2 creates, and loads it back field for field. Ids are ``uuid5`` over
the business key, so saving the same site twice is a no-op: same hash, same id,
no row growth (AC-3).

``SITE_MODEL_SCHEMA_VERSION`` gates both directions: a payload above it is
refused before any SQL runs, and a read asking for a newer version raises
``SchemaVersionError`` instead of returning a partially understood model.

``SiteModelStore`` is importable as ``app.explorer.store`` (design name) and
``app.explorer.site_model_store`` (QA wave-1 pinned name; thin alias module).
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

SITE_MODEL_SCHEMA_VERSION = 2

#: Fixed namespace: page/element/flow ids derive from business keys only.
_ID_NAMESPACE = uuid.UUID("5f0f6a8e-2f4a-5c1e-9c69-0d5c1b7a2e10")

_TABLES = ("site_models", "pages", "elements", "flows", "flow_edges", "api_ops")


class SchemaVersionError(RuntimeError):
    """The payload or the stored row does not match ``SITE_MODEL_SCHEMA_VERSION``."""


class SiteModelStore:
    """Save/load/latest for one project's analysed site models."""

    def __init__(self, conn: sqlite3.Connection, queue: Any = None) -> None:
        self._conn = conn
        self._queue = queue

    # -- write -------------------------------------------------------------

    def save(self, model: Mapping[str, Any], *, replace: bool = False) -> str:
        if not isinstance(model, Mapping):
            raise TypeError("site model payload must be a mapping")
        if "schema_version" in model:
            version = _parse_schema_version(model.get("schema_version"))
        else:
            version = SITE_MODEL_SCHEMA_VERSION
        if version != SITE_MODEL_SCHEMA_VERSION:
            raise SchemaVersionError(
                f"site model schema_version {version} is not supported by this build "
                f"(v{SITE_MODEL_SCHEMA_VERSION})"
            )
        payload = _normalize(model)
        if not payload["project_id"]:
            raise ValueError("site model payload needs a project_id")

        site_hash = str(model.get("site_hash") or "").strip() or _digest(payload)
        site_model_id = _uuid("site_model", payload["project_id"], site_hash)
        created_at = str(model.get("created_at") or _utcnow())

        try:
            if replace:
                self._replace_model(site_model_id, payload, site_hash, created_at)
            else:
                inserted = self._insert_model(site_model_id, payload, site_hash, created_at)
                if not inserted:
                    self._conn.commit()  # release the no-op INSERT transaction
                    return site_hash  # same (project, hash): one row, no child growth
                self._insert_children(site_model_id, payload)
        except Exception:
            self._conn.rollback()
            raise
        self._conn.commit()
        return site_hash

    def _replace_model(
        self,
        site_model_id: str,
        payload: Mapping[str, Any],
        site_hash: str,
        created_at: str,
    ) -> None:
        """F-105 enrichment: replace children in FK order, keep row identity."""
        existing = self._conn.execute(
            "SELECT id FROM site_models WHERE project_id = ? AND site_hash = ?",
            (payload["project_id"], site_hash),
        ).fetchone()
        if existing is None:
            self._insert_model(site_model_id, payload, site_hash, created_at)
            self._insert_children(site_model_id, payload)
            return
        existing_id = str(existing[0])
        for table in ("api_ops", "flow_edges", "flows", "elements", "pages"):
            self._conn.execute(f"DELETE FROM {table} WHERE site_model_id = ?", (existing_id,))
        self._conn.execute(
            "UPDATE site_models SET entry_url = ? WHERE id = ?",
            (payload["entry_url"], existing_id),
        )
        self._insert_children(existing_id, payload)

    def _insert_model(
        self,
        site_model_id: str,
        payload: Mapping[str, Any],
        site_hash: str,
        created_at: str,
    ) -> bool:
        cursor = self._conn.execute(
            "INSERT INTO site_models"
            " (id, project_id, site_hash, entry_url, schema_version, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(project_id, site_hash) DO NOTHING",
            (
                site_model_id,
                payload["project_id"],
                site_hash,
                payload["entry_url"],
                SITE_MODEL_SCHEMA_VERSION,
                created_at,
            ),
        )
        return cursor.rowcount != 0

    def _insert_children(self, site_model_id: str, payload: Mapping[str, Any]) -> None:
        page_ids: dict[str, str] = {}
        for page in payload["pages"]:
            page_ids[page["url"]] = _uuid("page", site_model_id, page["url"])

        for page in payload["pages"]:
            duplicate_of = page.get("duplicate_of")
            self._conn.execute(
                "INSERT INTO pages"
                " (id, site_model_id, url, canonical_url, title, depth, state, status_code,"
                " content_hash, duplicate_of, parent_url, l0_abstract, l1_overview,"
                " truncated_reason)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    page_ids[page["url"]],
                    site_model_id,
                    page["url"],
                    page.get("canonical_url") or page["url"],
                    page.get("title"),
                    page.get("depth") or 0,
                    page.get("state") or "ok",
                    page.get("status_code"),
                    page.get("content_hash"),
                    page_ids.get(duplicate_of) if duplicate_of else None,
                    page.get("parent_url"),
                    page.get("l0_abstract"),
                    page.get("l1_overview"),
                    page.get("truncated_reason"),
                ),
            )

        element_ids: dict[tuple[str, str, str], str] = {}
        ambiguous_element_keys: set[tuple[str, str, str]] = set()
        for ordinal, element in enumerate(payload["elements"]):
            page_url = element.get("page_url") or ""
            page_id = page_ids.get(page_url)
            if page_id is None:
                raise ValueError(f"element references an unknown page: {page_url!r}")
            element_ordinal = _as_int(element.get("ordinal"))
            if element_ordinal is None:
                element_ordinal = ordinal
            element_id = _uuid(
                "element", page_id, str(element_ordinal), element["role"], element["name"]
            )
            element_key = (page_url, element["role"], element["name"])
            if element_key in element_ids:
                ambiguous_element_keys.add(element_key)
            else:
                element_ids[element_key] = element_id
            self._conn.execute(
                "INSERT INTO elements"
                " (id, site_model_id, page_id, ref, ordinal, role, name, name_source,"
                " locators, stable, ambiguous, review_flag, required, pattern, maxlength,"
                " input_type, options)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    element_id,
                    site_model_id,
                    page_id,
                    element.get("ref"),
                    element_ordinal,
                    element["role"],
                    element["name"],
                    element.get("name_source"),
                    _json(element.get("locators") or []),
                    1 if element.get("stable") else 0,
                    1 if element.get("ambiguous") else 0,
                    1 if element.get("review_flag") else 0,
                    1 if element.get("required") else 0,
                    element.get("pattern"),
                    _as_int(element.get("maxlength")),
                    element.get("input_type"),
                    _json(element["options"]) if element.get("options") is not None else None,
                ),
            )

        # A role+name key shared by two elements on one page cannot identify a
        # trigger unambiguously: do not bind it silently to whichever came last.
        for key in ambiguous_element_keys:
            element_ids.pop(key, None)

        flow_ids: dict[str, str] = {}
        for flow in payload["flows"]:
            flow_id = _uuid("flow", site_model_id, flow["name"])
            flow_ids[flow["name"]] = flow_id
            self._conn.execute(
                "INSERT INTO flows (id, site_model_id, name, entry_page_id)"
                " VALUES (?, ?, ?, ?)",
                (
                    flow_id,
                    site_model_id,
                    flow["name"],
                    page_ids.get(flow.get("entry_url") or ""),
                ),
            )

        for edge in payload["flow_edges"]:
            flow_name = edge.get("flow_name") or ""
            flow_id = flow_ids.get(flow_name)
            from_url = edge.get("from_url") or ""
            to_url = edge.get("to_url") or ""
            from_page_id = page_ids.get(from_url)
            if flow_id is None or from_page_id is None or not to_url:
                raise ValueError(f"flow edge is not resolvable: {edge!r}")
            trigger = edge.get("trigger") or {}
            trigger_id = None
            if isinstance(trigger, Mapping):
                trigger_id = element_ids.get(
                    (
                        trigger.get("page_url") or "",
                        trigger.get("role") or "",
                        trigger.get("name") or "",
                    )
                )
            self._conn.execute(
                "INSERT INTO flow_edges"
                " (id, site_model_id, flow_id, from_page_id, to_page_id, to_url,"
                " trigger_element_id, external)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    _uuid("flow_edge", flow_id, from_page_id, trigger_id or "", to_url),
                    site_model_id,
                    flow_id,
                    from_page_id,
                    page_ids.get(to_url),
                    to_url,
                    trigger_id,
                    0 if page_ids.get(to_url) else 1,
                ),
            )

        for op in payload["api_ops"]:
            self._conn.execute(
                "INSERT INTO api_ops"
                " (id, site_model_id, method, path_template, statuses, call_count,"
                " request_schema, response_schema, source, truncated)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    _uuid("api_op", site_model_id, op["method"], op["path_template"]),
                    site_model_id,
                    op["method"],
                    op["path_template"],
                    _json(op.get("statuses") or []),
                    _as_int(op.get("call_count")) or 0,
                    _json(op["request_schema"]) if op.get("request_schema") is not None else None,
                    _json(op["response_schema"]) if op.get("response_schema") is not None else None,
                    op.get("source") or "har",
                    1 if op.get("truncated") else 0,
                ),
            )

    # -- read --------------------------------------------------------------

    def load(
        self,
        site_hash: str,
        *,
        schema_version: int | None = None,
        project_id: str | None = None,
    ) -> dict[str, Any]:
        sql = (
            "SELECT id, project_id, entry_url, schema_version, site_hash, created_at"
            " FROM site_models WHERE site_hash = ?"
        )
        params: list[Any] = [str(site_hash)]
        if project_id is not None:
            # Scope the lookup so two projects sharing one site_hash can never
            # return each other's model.
            sql += " AND project_id = ?"
            params.append(str(project_id))
        sql += " ORDER BY created_at DESC, rowid DESC LIMIT 1"
        row = self._conn.execute(sql, tuple(params)).fetchone()
        if row is None:
            raise KeyError(f"site model {site_hash!r} is not stored")
        stored_version = _parse_schema_version(row[3])
        if schema_version is not None:
            requested = _parse_schema_version(schema_version)
            if requested != stored_version:
                raise SchemaVersionError(
                    f"stored site model is v{stored_version}, caller asked for v{requested}"
                )
        if stored_version != SITE_MODEL_SCHEMA_VERSION:
            raise SchemaVersionError(
                f"stored site model v{stored_version} is not supported by this build "
                f"(v{SITE_MODEL_SCHEMA_VERSION})"
            )
        site_model_id = str(row[0])
        return {
            "id": site_model_id,
            "project_id": row[1],
            "entry_url": row[2],
            "schema_version": stored_version,
            "site_hash": row[4],
            "created_at": row[5],
            "pages": self._load_pages(site_model_id),
            "elements": self._load_elements(site_model_id),
            "flows": self._load_flows(site_model_id),
            "flow_edges": self._load_flow_edges(site_model_id),
            "api_ops": self._load_api_ops(site_model_id),
        }

    def latest(self, project_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT site_hash FROM site_models WHERE project_id = ?"
            " ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (str(project_id),),
        ).fetchone()
        return self.load(row[0], project_id=project_id) if row is not None else None

    def _page_urls(self, site_model_id: str) -> dict[str, str]:
        rows = self._conn.execute(
            "SELECT id, url FROM pages WHERE site_model_id = ?", (site_model_id,)
        ).fetchall()
        return {str(row[0]): row[1] for row in rows}

    def _load_pages(self, site_model_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, url, canonical_url, title, depth, state, status_code, content_hash,"
            " duplicate_of, parent_url, l0_abstract, l1_overview, truncated_reason"
            " FROM pages WHERE site_model_id = ? ORDER BY depth, url",
            (site_model_id,),
        ).fetchall()
        url_by_id = {str(row[0]): row[1] for row in rows}
        return [
            {
                "url": row[1],
                "canonical_url": row[2],
                "title": row[3],
                "depth": row[4],
                "state": row[5],
                "status_code": row[6],
                "content_hash": row[7],
                "duplicate_of": url_by_id.get(str(row[8])) if row[8] else None,
                "parent_url": row[9],
                "l0_abstract": row[10],
                "l1_overview": row[11],
                "truncated_reason": row[12],
            }
            for row in rows
        ]

    def _load_elements(self, site_model_id: str) -> list[dict[str, Any]]:
        page_urls = self._page_urls(site_model_id)
        rows = self._conn.execute(
            "SELECT id, page_id, ref, ordinal, role, name, name_source, locators, stable,"
            " ambiguous, review_flag, required, pattern, maxlength, input_type, options"
            " FROM elements WHERE site_model_id = ? ORDER BY page_id, ordinal",
            (site_model_id,),
        ).fetchall()
        return [
            {
                "page_url": page_urls.get(str(row[1])),
                "ref": row[2],
                "ordinal": row[3],
                "role": row[4],
                "name": row[5],
                "name_source": row[6],
                "locators": _loads(row[7]) or [],
                "stable": bool(row[8]),
                "ambiguous": bool(row[9]),
                "review_flag": bool(row[10]),
                "required": bool(row[11]),
                "pattern": row[12],
                "maxlength": row[13],
                "input_type": row[14],
                "options": _loads(row[15]),
            }
            for row in rows
        ]

    def _load_flows(self, site_model_id: str) -> list[dict[str, Any]]:
        page_urls = self._page_urls(site_model_id)
        rows = self._conn.execute(
            "SELECT id, name, entry_page_id FROM flows WHERE site_model_id = ? ORDER BY name",
            (site_model_id,),
        ).fetchall()
        return [
            {
                "name": row[1],
                "entry_url": page_urls.get(str(row[2])) if row[2] else None,
            }
            for row in rows
        ]

    def _load_flow_edges(self, site_model_id: str) -> list[dict[str, Any]]:
        page_urls = self._page_urls(site_model_id)
        elements = {
            str(row[0]): {
                "page_url": page_urls.get(str(row[1])),
                "role": row[2],
                "name": row[3],
            }
            for row in self._conn.execute(
                "SELECT id, page_id, role, name FROM elements WHERE site_model_id = ?",
                (site_model_id,),
            ).fetchall()
        }
        flows = {
            str(row[0]): row[1]
            for row in self._conn.execute(
                "SELECT id, name FROM flows WHERE site_model_id = ?", (site_model_id,)
            ).fetchall()
        }
        rows = self._conn.execute(
            "SELECT flow_id, from_page_id, to_page_id, to_url, trigger_element_id, external"
            " FROM flow_edges WHERE site_model_id = ? ORDER BY flow_id, from_page_id, to_url",
            (site_model_id,),
        ).fetchall()
        return [
            {
                "flow_name": flows.get(str(row[0])),
                "from_url": page_urls.get(str(row[1])),
                "to_url": row[3],
                "trigger_element_id": row[4],
                "trigger": elements.get(str(row[4])) if row[4] else None,
                "external": bool(row[5]),
            }
            for row in rows
        ]

    def _load_api_ops(self, site_model_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT method, path_template, statuses, call_count, request_schema,"
            " response_schema, source, truncated"
            " FROM api_ops WHERE site_model_id = ? ORDER BY path_template, method",
            (site_model_id,),
        ).fetchall()
        return [
            {
                "method": row[0],
                "path_template": row[1],
                "path": row[1],
                "statuses": _loads(row[2]) or [],
                "call_count": row[3],
                "request_schema": _loads(row[4]),
                "response_schema": _loads(row[5]),
                "source": row[6],
                "truncated": bool(row[7]),
            }
            for row in rows
        ]


# -- payload normalization -------------------------------------------------


def _normalize(model: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "project_id": str(model.get("project_id") or ""),
        "entry_url": str(model.get("entry_url") or ""),
        "pages": [
            {
                "url": str(page.get("url") or ""),
                "canonical_url": str(page.get("canonical_url") or page.get("url") or ""),
                "title": page.get("title"),
                "depth": _as_int(page.get("depth")) or 0,
                "state": page.get("state") or "ok",
                "status_code": _as_int(page.get("status_code")),
                "content_hash": page.get("content_hash"),
                "duplicate_of": page.get("duplicate_of"),
                "parent_url": page.get("parent_url"),
                "l0_abstract": page.get("l0_abstract"),
                "l1_overview": page.get("l1_overview"),
                "truncated_reason": page.get("truncated_reason"),
            }
            for page in model.get("pages") or []
        ],
        "elements": [
            {
                "page_url": element.get("page_url"),
                "ref": element.get("ref"),
                "ordinal": _as_int(element.get("ordinal")),
                "role": str(element.get("role") or ""),
                "name": str(element.get("name") or ""),
                "name_source": element.get("name_source"),
                "locators": list(element.get("locators") or []),
                "stable": bool(element.get("stable")),
                "ambiguous": bool(element.get("ambiguous")),
                "review_flag": bool(element.get("review_flag")),
                "required": bool(element.get("required")),
                "pattern": element.get("pattern"),
                "maxlength": _as_int(element.get("maxlength")),
                "input_type": element.get("input_type"),
                "options": list(element["options"]) if element.get("options") is not None else None,
            }
            for element in model.get("elements") or []
        ],
        "flows": [
            {"name": str(flow.get("name") or ""), "entry_url": flow.get("entry_url")}
            for flow in model.get("flows") or []
        ],
        "flow_edges": [
            {
                "flow_name": str(edge.get("flow_name") or ""),
                "from_url": edge.get("from_url"),
                "to_url": edge.get("to_url"),
                "trigger": dict(edge["trigger"]) if isinstance(edge.get("trigger"), Mapping) else None,
            }
            for edge in model.get("flow_edges") or []
        ],
        "api_ops": [
            {
                "method": str(op.get("method") or "GET").upper(),
                "path_template": str(op.get("path_template") or op.get("path") or ""),
                "statuses": [_as_int(status) for status in op.get("statuses") or []],
                "call_count": _as_int(op.get("call_count")) or 0,
                "request_schema": op.get("request_schema"),
                "response_schema": op.get("response_schema"),
                "source": op.get("source") or "har",
                "truncated": bool(op.get("truncated")),
            }
            for op in model.get("api_ops") or []
        ],
    }


def _digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _uuid(*parts: Any) -> str:
    return str(uuid.uuid5(_ID_NAMESPACE, "|".join(str(part) for part in parts)))


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _loads(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return None


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


_INT_RE = re.compile(r"^[+-]?\d+$")


def _parse_schema_version(value: Any) -> int:
    if isinstance(value, bool):
        raise SchemaVersionError(f"invalid site model schema_version {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and _INT_RE.match(value.strip()):
        return int(value.strip())
    raise SchemaVersionError(f"invalid site model schema_version {value!r}")


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
