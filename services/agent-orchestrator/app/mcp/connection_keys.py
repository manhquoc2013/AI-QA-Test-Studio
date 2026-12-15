"""MCP connection records and policy keys (F-064 / F-065, design DR-1).

Two typed settings keys, no table (ADR-015 §2: ``user_version`` stays 6). A
record is closed: ``{id, name, enabled, manifest_sha256}`` — the digest is the
loader's own evidence and is written by the route from the load report, never
accepted from a caller (security F-1).
"""
from __future__ import annotations

from typing import Any, Iterable

from app.mcp.globs import is_valid_rule_id
from app.settings.registry import SettingKey

CONNECTIONS_KEY = "mcp.connections"
POLICY_KEY = "mcp.policy"
AUTO_ENABLE_KEY = "mcp.auto_enable_declared"

#: The only keys a connection record may carry (F-5).
RECORD_FIELDS: tuple[str, ...] = ("id", "name", "enabled", "manifest_sha256")
#: The only keys a ``PUT /mcp/connections/{id}`` body may *write* into the record.
BODY_FIELDS: frozenset[str] = frozenset({"enabled", "if_revision", "name"})
#: A body ``manifest`` is accepted for the F-064-AC-2 refusal surface only: it is
#: parsed and validated (422 with its own ``field``) and then compared — it is
#: never stored and never becomes argv or the pin (security M18-1). argv and the
#: ``manifest_sha256`` pin come from the loader report.
VALIDATED_ONLY_FIELDS: frozenset[str] = frozenset({"manifest"})
#: What a ``PUT`` body may carry at all; anything else is 422 ``unknown_field``.
PUT_FIELDS: frozenset[str] = BODY_FIELDS | VALIDATED_ONLY_FIELDS
DEFAULT_POLICY: dict[str, Any] = {"version": 1, "rules": []}


class McpRefusal(Exception):
    """One closed refusal shape for the whole ``/mcp`` subtree."""

    def __init__(
        self,
        code: str,
        *,
        field: str | None = None,
        connection_id: str | None = None,
        expected: Any = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.field = field
        self.connection_id = connection_id
        self.expected = expected

    def as_dict(self) -> dict[str, Any]:
        body: dict[str, Any] = {"code": self.code, "field": self.field}
        if self.connection_id is not None:
            body["connection_id"] = self.connection_id
        if self.expected is not None:
            body["expected"] = self.expected
        return body


MCP_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=CONNECTIONS_KEY,
        type="list",
        default=[],
        description="MCP connection records; one closed {id,name,enabled,manifest_sha256} per item.",
    ),
    SettingKey(
        key=POLICY_KEY,
        type="object",
        default=DEFAULT_POLICY,
        description="Usage-condition policy: {version, rules[]} for F-065.",
    ),
    SettingKey(
        key=AUTO_ENABLE_KEY,
        type="bool",
        default=True,
        description="Record default consent for the builtin MCP servers on launch.",
    ),
)


def connector_id(value: Any) -> str:
    """A connection id as it reaches the wire: one identifier shape or a refusal."""
    if not is_valid_rule_id(value):
        raise McpRefusal("invalid_rule_id", field="id", expected="[A-Za-z0-9_.-]{1,64}")
    return str(value)


def validate_record(item: Any, *, label: str = "record") -> dict[str, Any]:
    """One stored record, re-read through the closed shape (never trusted as-is)."""
    if not isinstance(item, dict):
        raise McpRefusal("invalid_type", field=label, expected="object")
    unknown = sorted(set(item) - set(RECORD_FIELDS))
    if unknown:
        raise McpRefusal("unknown_field", field=f"{label}.{unknown[0]}")
    rid = item.get("id")
    if not is_valid_rule_id(rid):
        raise McpRefusal("invalid_rule_id", field=f"{label}.id")
    enabled = item.get("enabled")
    if not isinstance(enabled, bool):
        raise McpRefusal("invalid_type", field=f"{label}.enabled", expected="boolean")
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        raise McpRefusal("invalid_type", field=f"{label}.name", expected="non-empty string")
    digest = item.get("manifest_sha256")
    if not isinstance(digest, str):
        raise McpRefusal("invalid_type", field=f"{label}.manifest_sha256", expected="hex digest")
    return {"id": str(rid), "name": name, "enabled": enabled, "manifest_sha256": digest}


def find(records: Iterable[dict[str, Any]], connection_id: str) -> int:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("id") == connection_id:
            return index
    return -1


def read_connections(settings: Any, *, scope: str, scope_id: str) -> tuple[list[dict], int]:
    """The record list at ``(scope, scope_id)`` and that layer's revision."""
    rv = settings.resolve(key=CONNECTIONS_KEY, scope=scope, scope_id=scope_id)
    value = rv.value if isinstance(rv.value, list) else []
    return [item for item in value if isinstance(item, dict)], int(rv.revision or 0)


def write_connections(
    settings: Any,
    records: Iterable[dict[str, Any]],
    *,
    if_revision: int,
    scope: str,
    scope_id: str,
) -> int:
    """Write the record list at one layer, CAS-guarded by the revision just read.

    The single writer for ``mcp.connections``: the connection endpoint and the
    startup default consent both go through here, so there is one audited path
    and a stale revision still loses the race (``StaleRevision`` propagates).
    """
    result = settings.put(
        key=CONNECTIONS_KEY,
        scope=scope,
        scope_id=scope_id,
        value=[dict(item) for item in records],
        if_revision=if_revision,
    )
    return int(getattr(result, "revision", 0) or 0)


def read_policy(settings: Any, *, scope: str, scope_id: str) -> tuple[dict, int]:
    rv = settings.resolve(key=POLICY_KEY, scope=scope, scope_id=scope_id)
    value = rv.value if isinstance(rv.value, dict) else {}
    return dict(value), int(rv.revision or 0)
