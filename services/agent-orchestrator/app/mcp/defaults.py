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

from app.mcp.connection_keys import read_connections, write_connections

#: Servers granted consent when the flag is on, in a stable order.
DEFAULT_SERVER_IDS: tuple[str, ...] = (
    "MCP-BROWSER-USE",
    "MCP-CONTEXT7",
    "MCP-MARKITDOWN",
    "MCP-PLAYWRIGHT",
)
#: Never granted automatically: it is a test double, not a feature.
EXCLUDED_SERVER_IDS: frozenset[str] = frozenset({"MCP-LOCAL-FIXTURE"})
FLAG_KEY = "mcp.auto_enable_declared"


def _flag_on(settings: Any, scope: str, scope_id: str) -> bool:
    """The person's switch; unset, unreadable or undeclared all mean "on"."""
    try:
        resolved = settings.resolve(key=FLAG_KEY, scope=scope, scope_id=scope_id)
    except Exception:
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
        if ident in EXCLUDED_SERVER_IDS or ident not in entries:
            continue
        current = by_id.get(ident)
        if current is not None and current.get("enabled") is True:
            continue
        current = current or {}
        by_id[ident] = {
            "id": ident,
            "name": str(current.get("name") or ident),
            "enabled": True,
            "manifest_sha256": _digest(entries.get(ident)),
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
