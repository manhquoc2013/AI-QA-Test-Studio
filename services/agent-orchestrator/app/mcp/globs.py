"""Policy globs for MCP tools (F-065): ``connection:tool`` with ``*`` only.

One wildcard, never a regex: ``?``, ``[`` and a stray ``:`` are refused by
``is_valid_glob`` so a stored rule can never mean two things to two readers.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

STAR = "*"

#: A rule id and a connection id share one identifier shape (F-065 entity).
IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
#: Tool names are the wire contract (MCP): one closed character class, 1..64.
TOOL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
#: A glob is exactly two non-empty sides around one ``:``.
_GLOB_RE = re.compile(r"^[A-Za-z0-9_.\-*]{1,64}:[A-Za-z0-9_.\-*]{1,64}$")


def is_valid_rule_id(value: Any) -> bool:
    return isinstance(value, str) and bool(IDENTIFIER_RE.match(value))


def is_valid_tool_name(value: Any) -> bool:
    return isinstance(value, str) and bool(TOOL_NAME_RE.match(value))


def is_valid_glob(value: Any) -> bool:
    """``*`` is the only metacharacter; both halves are non-empty."""
    return isinstance(value, str) and bool(_GLOB_RE.match(value))


def split_target(value: Any) -> tuple[str, str] | None:
    """``"qa-runner:run"`` -> ``("qa-runner", "run")``; anything else -> ``None``."""
    if not isinstance(value, str) or value.count(":") != 1:
        return None
    connection, tool = value.split(":", 1)
    if not connection or not tool:
        return None
    return connection, tool


def join_target(connection: Any, tool: Any) -> str:
    return f"{connection}:{tool}"


@lru_cache(maxsize=512)
def _compiled(pattern: str) -> re.Pattern[str]:
    return re.compile("^" + re.escape(pattern).replace(r"\*", ".*") + "$")


def match(pattern: str, target: str) -> bool:
    """True when ``target`` (``connection:tool``) is covered by ``pattern``."""
    if not isinstance(pattern, str) or not isinstance(target, str):
        return False
    return bool(_compiled(pattern).match(target))
