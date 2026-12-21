"""Deterministic finding dedupe keys (M-024 / F-083, D-6).

The key ignores query string, fragment, origin case and default ports: one
``(rule_id, method, origin+path)`` triple yields one finding per scan run.
"""
from __future__ import annotations

import hashlib

from urllib.parse import urlsplit

DEDUPE_VERSION = "v1"
_SEP = "\x1f"


def canonical_target(url: str) -> str:
    """Return ``origin + path`` with default ports and case normalised."""
    text = url if isinstance(url, str) else ""
    try:
        parts = urlsplit(text)
        scheme = (parts.scheme or "").lower()
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return text.split("?", 1)[0].split("#", 1)[0]
    if not scheme or not host:
        return text.split("?", 1)[0].split("#", 1)[0]
    if port is not None and (
        (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    ):
        port = None
    display = f"[{host}]" if ":" in host else host
    origin = f"{scheme}://{display}" + (f":{port}" if port is not None else "")
    path = parts.path or "/"
    return origin + path


def dedupe_key(rule_id: str, method: str, url: str) -> str:
    """Stable 64-char hex key over rule id, HTTP method and canonical target."""
    canonical = canonical_target(url)
    raw = _SEP.join(
        (DEDUPE_VERSION, str(rule_id), str(method or "GET").upper(), canonical)
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def finding_id(scan_run_id: str, key: str) -> str:
    """Row id for one finding inside one scan run."""
    return "fnd_" + hashlib.sha256(
        f"{scan_run_id}:{key}".encode("utf-8")
    ).hexdigest()[:16]
