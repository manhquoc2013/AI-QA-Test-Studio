"""Three-layer resolve ladder (M-015 / F-055): global -> workspace -> project.

The ladder is one read of the three candidate layers, never a query per key
(NFR-1: at most four SELECTs for fifty keys). ``explain`` returns the same answer
the ladder computes, layer by layer, so BR-F055-6 holds by construction: the
deepest present layer is the one and only ``effective`` entry.

The module imports ``app.settings.registry`` only and opens no connection — the
caller passes one in.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from typing import Any, Iterator

from app.settings.registry import RegistryCatalog, SettingKey, mask_ref

#: The ladder, widest first: a later layer wins over an earlier one.
LADDER: tuple[str, ...] = ("global", "workspace", "project")

_SEPARATORS = re.compile(r"[\\/]+")

_LAYER_ROWS = (
    "SELECT key, scope, scope_id, value_json, revision, updated_at FROM app_settings"
    " WHERE scope = 'global' OR (scope = 'workspace' AND scope_id = ?)"
    " OR (scope = 'project' AND scope_id = ?)"
)


def normalize_workspace_id(value: Any) -> str:
    """One spelling per workspace path: forward slashes, no trailing slash, lower."""
    text = _SEPARATORS.sub("/", str(value).strip()).rstrip("/")
    return text.lower()


class ScopeError(ValueError):
    """An unknown scope, or a scope id that names nothing (422 on the wire)."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        scope: Any = None,
        scope_id: Any = None,
        expected: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.scope = scope
        self.scope_id = scope_id
        self.expected = expected

    def as_dict(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "code": self.code,
            "scope": self.scope,
            "scope_id": self.scope_id,
        }
        if self.expected is not None:
            body["expected"] = self.expected
        return body


@dataclass(frozen=True)
class ScopeContext:
    """A validated scope: canonical id plus the ids its layers are keyed by."""

    scope: str
    scope_id: str
    project_id: str | None = None
    workspace_id: str | None = None


@dataclass(frozen=True)
class ResolvedValue:
    """One key's effective value and where it came from."""

    key: str
    value: Any
    source: Any
    revision: int | None
    etag: str
    type: str
    secret: bool = False
    restart: bool = False
    is_set: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "value": self.value,
            "source": self.source,
            "revision": self.revision,
            "etag": self.etag,
            "type": self.type,
            "secret": self.secret,
            "restart": self.restart,
            "is_set": self.is_set,
        }


@dataclass(frozen=True)
class ExplainEntry:
    """One ladder layer of an ``explain`` answer (BR-F055-6)."""

    scope: str
    scope_id: str
    present: bool
    value: Any
    set_at: str | None
    effective: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "scope": self.scope,
            "scope_id": self.scope_id,
            "present": self.present,
            "value": self.value,
            "set_at": self.set_at,
            "effective": self.effective,
        }


def check_scope(conn: Any, scope: Any, scope_id: Any = "") -> ScopeContext:
    """Validate ``(scope, scope_id)`` before any statement touches the ladder."""
    if not isinstance(scope, str) or scope not in LADDER:
        raise ScopeError(
            "unknown_scope",
            f"unknown scope {scope!r}; expected one of {list(LADDER)}",
            scope=scope,
            expected=list(LADDER),
        )
    sid = "" if scope_id is None else str(scope_id)
    if scope == "global":
        if sid.strip():
            raise ScopeError(
                "invalid_scope_id",
                "scope 'global' takes an empty scope_id",
                scope=scope,
                scope_id=sid,
                expected="",
            )
        return ScopeContext(scope="global", scope_id="")
    if scope == "project":
        if not sid.strip():
            raise ScopeError(
                "invalid_scope_id",
                "scope 'project' needs a project id",
                scope=scope,
                scope_id=sid,
                expected="<project id>",
            )
        row = conn.execute(
            "SELECT id, workspace_path FROM projects WHERE id = ?", (sid,)
        ).fetchone()
        if row is None:
            raise ScopeError(
                "unknown_scope_id",
                f"no project {sid!r}",
                scope=scope,
                scope_id=sid,
                expected="<existing project id>",
            )
        workspace_id = normalize_workspace_id(row[1]) if row[1] else None
        return ScopeContext(
            scope=scope, scope_id=sid, project_id=row[0], workspace_id=workspace_id
        )
    if not sid.strip():
        raise ScopeError(
            "invalid_scope_id",
            "scope 'workspace' needs a workspace path",
            scope=scope,
            scope_id=sid,
            expected="<existing workspace path>",
        )
    needle = normalize_workspace_id(sid)
    if not needle:
        # A path such as "/" normalizes to "", which no workspace layer may use:
        # the v6 CHECK reserves scope_id = '' for the global layer, so this would
        # otherwise surface as a 500 on the first workspace-scope PUT.
        raise ScopeError(
            "invalid_scope_id",
            f"workspace {sid!r} normalizes to an empty id",
            scope=scope,
            scope_id=sid,
            expected="<existing workspace path>",
        )
    for row in conn.execute("SELECT id, workspace_path FROM projects").fetchall():
        if row[1] and normalize_workspace_id(row[1]) == needle:
            return ScopeContext(scope=scope, scope_id=needle, workspace_id=needle)
    raise ScopeError(
        "unknown_scope_id",
        f"no project uses workspace {sid!r}",
        scope=scope,
        scope_id=needle,
        expected="<existing workspace path>",
    )


def resolve_all(
    catalog: RegistryCatalog,
    conn: Any,
    scope: str,
    scope_id: Any = "",
    key: str | None = None,
) -> list[ResolvedValue]:
    """Every registered key (or ``key``) at ``(scope, scope_id)``, in registry order."""
    ctx = check_scope(conn, scope, scope_id)
    spec = catalog.get(key) if key is not None else None
    specs = [spec] if spec is not None else list(catalog)
    rows = conn.execute(_LAYER_ROWS, (ctx.workspace_id, ctx.project_id)).fetchall()
    by_place = {(row[0], row[1], row[2]): row for row in rows}
    resolved: list[ResolvedValue] = []
    for one in specs:
        chosen: tuple[str, str, Any] | None = None
        # Precedence is the reverse of the display order: project wins over
        # workspace, which wins over global (F-055-AC-1).
        for layer, layer_id in reversed(list(_layers(ctx))):
            row = by_place.get((one.key, layer, layer_id))
            if row is not None:
                chosen = (layer, layer_id, row)
                break
        resolved.append(_resolved(one, chosen))
    return resolved


def resolve(
    catalog: RegistryCatalog,
    conn: Any,
    key: str,
    scope: str,
    scope_id: Any = "",
) -> ResolvedValue:
    """The effective value of one key (``source`` is a layer or ``default``)."""
    return resolve_all(catalog, conn, scope, scope_id, key=key)[0]


def explain(
    catalog: RegistryCatalog,
    conn: Any,
    key: str,
    scope: str,
    scope_id: Any = "",
) -> tuple[list[ExplainEntry], ResolvedValue]:
    """The ladder layer by layer, plus the same summary ``resolve`` returns."""
    spec = catalog.get(key)
    ctx = check_scope(conn, scope, scope_id)
    rows = conn.execute(
        "SELECT key, scope, scope_id, value_json, revision, updated_at FROM app_settings"
        " WHERE key = ? AND (scope = 'global' OR (scope = 'workspace' AND scope_id = ?)"
        " OR (scope = 'project' AND scope_id = ?))",
        (spec.key, ctx.workspace_id, ctx.project_id),
    ).fetchall()
    by_scope = {row[1]: row for row in rows}
    entries: list[ExplainEntry] = []
    for layer, layer_id in _layers(ctx):
        row = by_scope.get(layer)
        present = row is not None and row[2] == layer_id
        value = _decode(row[3]) if present and row is not None else None
        if present and spec.secret:
            value = mask_ref(value)
        entries.append(
            ExplainEntry(
                scope=layer,
                scope_id=layer_id,
                present=present,
                value=value,
                set_at=row[5] if present and row is not None else None,
                effective=False,
            )
        )
    deepest = max((index for index, entry in enumerate(entries) if entry.present), default=None)
    entries = [replace(entry, effective=(index == deepest)) for index, entry in enumerate(entries)]
    if deepest is None:
        summary = _resolved(spec, None)
    else:
        entry = entries[deepest]
        summary = _resolved(spec, (entry.scope, entry.scope_id, by_scope[entry.scope]))
    return entries, summary


def _layers(ctx: ScopeContext) -> Iterator[tuple[str, str]]:
    """The layers ``ctx`` can see, widest first."""
    yield ("global", "")
    if ctx.scope in ("workspace", "project"):
        yield ("workspace", ctx.workspace_id or "")
    if ctx.scope == "project":
        yield ("project", ctx.project_id or "")


def _resolved(spec: SettingKey, chosen: tuple[str, str, Any] | None) -> ResolvedValue:
    if chosen is not None:
        layer, layer_id, row = chosen
        value = _decode(row[3])
        if spec.secret:
            value = mask_ref(value)
        revision = int(row[4])
        return ResolvedValue(
            key=spec.key,
            value=value,
            source={"scope": layer, "scope_id": layer_id},
            revision=revision,
            etag=f'"{revision}"',
            type=spec.type,
            secret=spec.secret,
            restart=spec.restart,
            is_set=True,
        )
    if spec.default is not None:
        return ResolvedValue(
            key=spec.key,
            value=mask_ref(spec.default) if spec.secret else spec.default,
            source="default",
            revision=None,
            etag='"0"',
            type=spec.type,
            secret=spec.secret,
            restart=spec.restart,
            is_set=True,
        )
    return ResolvedValue(
        key=spec.key,
        value=None,
        source="none",
        revision=None,
        etag='"0"',
        type=spec.type,
        secret=spec.secret,
        restart=spec.restart,
        is_set=False,
    )


def _decode(text: Any) -> Any:
    return json.loads(text)
