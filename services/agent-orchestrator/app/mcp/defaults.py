"""Default consent for the declared MCP servers (the person chose "tự bật").

F-048 AC-2 stands: a manifest inside the repository is not consent. What makes
this consent is the person's own choice, recorded as a settings flag
(``mcp.auto_enable_declared``, default on) — with the flag off nothing is
written and every server stays ``opt_in_required``.

Only the four real, installed servers are granted. ``MCP-LOCAL-FIXTURE`` is a
test double that lives in the builtin tree; spawning it in a real app would run
code that exists to fail on purpose, so it is excluded by name, not by chance.
"""
from __future__ import annotations

from typing import Any

from app.mcp.connection_keys import AUTO_ENABLE_KEY, read_connections, write_connections
from app.settings.registry import UnknownSettingKey

_MISSING = object()

#: Servers granted consent when the flag is on, in a stable order.
DEFAULT_SERVER_IDS: tuple[str, ...] = (
    "MCP-BROWSER-USE",
    "MCP-CONTEXT7",
    "MCP-MARKITDOWN",
    "MCP-PLAYWRIGHT",
)
#: Never granted automatically: it is a test double, not a feature.
EXCLUDED_SERVER_IDS: frozenset[str] = frozenset({"MCP-LOCAL-FIXTURE"})
FLAG_KEY = AUTO_ENABLE_KEY


def _flag_on(settings: Any, scope: str, scope_id: str) -> bool:
    """The person's switch; absent means the default (on), a stored false means off."""
    try:
        resolved = settings.resolve(key=FLAG_KEY, scope=scope, scope_id=scope_id)
    except UnknownSettingKey:
        # A catalog without this key predates the switch; the documented default is on.
        return True
    if not getattr(resolved, "is_set", False):
        return True
    value = getattr(resolved, "value", None)
    return True if value is None else bool(value)


def _digest(entry: Any) -> str:
    for name in ("digest", "manifest_sha256", "sha256"):
        value = getattr(entry, name, None)
        if isinstance(value, str) and value:
            return value
    return ""


def _is_builtin(entry: Any) -> bool:
    """Only a builtin-level load entry may be auto-enabled.

    A workspace/project manifest that shadows a builtin id (or a test double in a
    QA_EXTENSIONS_ROOT) must never inherit the builtin consent. Real loader entries
    always carry ``level``; a bare double with no ``level`` attribute is treated as
    the builtin shape.
    """
    if isinstance(entry, dict):
        level = entry.get("level", _MISSING)
    else:
        level = getattr(entry, "level", _MISSING)
    return level is _MISSING or level == "builtin"


def grant_default_consent(
    settings: Any,
    loaded: Any,
    *,
    scope: str = "global",
    scope_id: str = "",
) -> list[str]:
    """Record consent for the declared real servers; returns the ids newly granted.

    One CAS write for the whole set (read the revision first), and nothing at all
    when the flag is off or every id is already enabled — so a second launch is a
    no-op and never churns the revision.
    """
    if not _flag_on(settings, scope, scope_id):
        return []
    entries = loaded if isinstance(loaded, dict) else {}
    records, revision = read_connections(settings, scope=scope, scope_id=scope_id)
    by_id: dict[str, dict[str, Any]] = {
        str(item.get("id")): dict(item) for item in records if isinstance(item, dict)
    }
    granted: list[str] = []
    for ident in DEFAULT_SERVER_IDS:
        entry = entries.get(ident)
        if ident in EXCLUDED_SERVER_IDS or entry is None or not _is_builtin(entry):
            continue
        current = by_id.get(ident)
        if current is not None and current.get("enabled") is True:
            continue
        current = current or {}
        by_id[ident] = {
            "id": ident,
            "name": str(current.get("name") or ident),
            "enabled": True,
            "manifest_sha256": _digest(entry),
        }
        granted.append(ident)
    if not granted:
        return []
    write_connections(
        settings,
        [by_id[key] for key in sorted(by_id)],
        if_revision=revision,
        scope=scope,
        scope_id=scope_id,
    )
    return granted


__all__ = [
    "DEFAULT_SERVER_IDS",
    "EXCLUDED_SERVER_IDS",
    "FLAG_KEY",
    "grant_default_consent",
]
