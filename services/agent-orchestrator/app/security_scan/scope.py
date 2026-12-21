"""Origin normalisation and path-glob scope filter (M-024 / F-082, D-3/D-4)."""
from __future__ import annotations

import fnmatch
from typing import Any, Iterable
from urllib.parse import urlsplit

from .errors import ScanError

_ALLOWED_SCHEMES = ("http", "https")
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _origin_from_parts(parts: Any) -> str:
    scheme = (parts.scheme or "").lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    if port is not None and port == _DEFAULT_PORTS.get(scheme):
        port = None
    display = f"[{host}]" if ":" in host else host
    return f"{scheme}://{display}" + (f":{port}" if port is not None else "")


def normalize_origin(raw: Any) -> str:
    """Canonical ``scheme://host[:port]``; reject everything else (D-4)."""
    if not isinstance(raw, str):
        raise ScanError("INVALID_ARGS", "origin must be a string")
    text = raw.strip()
    if not text or any(char.isspace() for char in text):
        raise ScanError("INVALID_ARGS", "origin must be a URL without whitespace")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ScanError("INVALID_ARGS", "origin is not a valid URL") from None
    scheme = parts.scheme.lower()
    if scheme not in _ALLOWED_SCHEMES:
        raise ScanError("INVALID_ARGS", "origin scheme must be http or https")
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise ScanError("INVALID_ARGS", "origin must not carry userinfo")
    if parts.path not in ("", "/"):
        raise ScanError("INVALID_ARGS", "origin must not carry a path")
    if parts.query or parts.fragment:
        raise ScanError("INVALID_ARGS", "origin must not carry a query or fragment")
    try:
        port = parts.port
    except ValueError:
        raise ScanError("INVALID_ARGS", "origin has an invalid port") from None
    if port is not None and not 1 <= port <= 65535:
        raise ScanError("INVALID_ARGS", "origin has an invalid port")
    host = (parts.hostname or "").lower()
    if not host:
        raise ScanError("INVALID_ARGS", "origin must name a host")
    return _origin_from_parts(parts)


def _check_patterns(patterns: Iterable[Any], label: str) -> tuple[str, ...]:
    checked: list[str] = []
    for item in patterns or ():
        if not isinstance(item, str) or not item.startswith("/"):
            raise ScanError(
                "INVALID_ARGS", f"{label} patterns must be strings starting with '/'"
            )
        checked.append(item)
    return tuple(checked)


class ScopeFilter:
    """Match candidate URLs against one scope origin plus include/exclude globs."""

    def __init__(
        self,
        origin: str,
        include: Iterable[str] = (),
        exclude: Iterable[str] = (),
    ) -> None:
        self.origin = normalize_origin(origin)
        self.include = _check_patterns(include, "include")
        self.exclude = _check_patterns(exclude, "exclude")

    @classmethod
    def build(
        cls,
        origin: str,
        include: Iterable[str] = (),
        exclude: Iterable[str] = (),
    ) -> "ScopeFilter":
        return cls(origin, include, exclude)

    def matches_url(self, url: Any) -> bool:
        if not isinstance(url, str) or not url:
            return False
        try:
            parts = urlsplit(url)
            if parts.scheme.lower() not in _ALLOWED_SCHEMES or not parts.hostname:
                return False
            if _origin_from_parts(parts) != self.origin:
                return False
        except ValueError:
            return False
        path = parts.path or "/"
        if self.include and not any(
            fnmatch.fnmatchcase(path, pattern) for pattern in self.include
        ):
            return False
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in self.exclude):
            return False
        return True

    def allows(self, url: Any) -> bool:
        return self.matches_url(url)


def candidate_in_scope(
    url: Any,
    origin: str,
    include: Iterable[str] = (),
    exclude: Iterable[str] = (),
) -> bool:
    """One-shot helper over :class:`ScopeFilter` for a single candidate URL."""
    return ScopeFilter(origin, include, exclude).matches_url(url)
