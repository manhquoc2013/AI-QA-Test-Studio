"""Canonical primitives shared by the M-011 artifact generators (design D3/D6).

Three choke points keep generation deterministic and contained:

* :func:`safe_segment` — every name that reaches the filesystem is folded to a
  lowercase ``[a-z0-9_-]`` segment, so a hostile ``project_id`` or ``flow_id``
  can never walk out of the artifact root (security T2/S2).
* :func:`write_if_changed` — the single write seam; it re-checks containment on
  the resolved path, masks secrets (ADR-006) and leaves the file untouched when
  the bytes are identical (AC-18, AC-25).
* :func:`make_case_key` — the hash that makes a regenerated case set
  byte-identical and lets duplicate cases collapse (AC-15).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Mapping

from app.security.secret_masker import API_KEY, CONN_STR, JWT, PASSWORD, PRIVATE_KEY
from app.security.secret_masker import mask, mask_value


class ArtifactPathError(ValueError):
    """A requested artifact path resolves outside the artifact root (T2/S2)."""


class GenerationLimitExceeded(RuntimeError):
    """A SiteModel exceeds a generator ceiling; nothing is written (D4)."""


def canonical_json(value: Any) -> str:
    """Stable JSON: sorted keys, no insignificant whitespace, UTF-8 preserved."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def make_case_key(
    site_hash: Any,
    flow_id: Any,
    step_signature: Any,
    expected: Any,
) -> str:
    """The natural business key of a generated case (D3).

    Two generations of the same SiteModel and the same step path produce the
    same key; a changed expectation produces a different one (AC-15).
    """
    return sha256_hex(
        canonical_json(
            {
                "expected": str(expected),
                "flow_id": str(flow_id),
                "site_hash": str(site_hash),
                "step_signature": step_signature,
            }
        )
    )


def site_signature(site_model: Mapping[str, Any]) -> str:
    """Hash of the observable SiteModel, ignoring the volatile identity columns."""
    body = {
        key: value
        for key, value in dict(site_model or {}).items()
        if key not in ("id", "created_at")
    }
    return sha256_hex(canonical_json(body))


_SEGMENT_CHARS = re.compile(r"[^a-z0-9_-]+")


def safe_segment(text: Any, *, max_len: int = 64) -> str:
    """Fold ``text`` into one lowercase, traversal-free path segment.

    ASCII-only, ``[a-z0-9_-]``; ``.`` never survives, so ``..`` cannot appear.
    A lossy fold (diacritics, separators, hostile input) appends a short hash so
    two different names never collapse onto one segment.
    """
    raw = "" if text is None else str(text)
    folded = (
        unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii").lower()
    )
    slug = _SEGMENT_CHARS.sub("_", folded).strip("_-")
    if not slug:
        return "s_" + sha256_hex(raw)[:12]
    if slug != raw.lower() or len(slug) > max_len:
        digest = sha256_hex(raw)
        hash_len = min(8, max(1, max_len - 1))
        suffix = "_" + digest[:hash_len]
        room = max_len - len(suffix)
        if room > 0:
            slug = slug[:room].rstrip("_-") + suffix
        else:
            slug = digest[:hash_len][:max_len] or "s"
    return slug


def artifact_root(workspace_path: Any, project_id: Any) -> Path:
    """``<workspace>/artifacts/<project segment>`` — the only generation root."""
    return Path(workspace_path) / "artifacts" / safe_segment(project_id, max_len=48)


def write_if_changed(root: Any, relative_path: Any, text: Any) -> bool:
    """Write ``text`` under ``root`` only when its bytes change.

    Returns ``True`` when a write happened. The resolved target must stay inside
    the resolved root, otherwise :class:`ArtifactPathError` is raised and nothing
    is written.
    """
    root_path = Path(root).resolve()
    target = (root_path / str(relative_path)).resolve()
    if not target.is_relative_to(root_path) or target == root_path:
        raise ArtifactPathError(
            f"artifact path {str(relative_path)!r} escapes the artifact root {str(root)!r}"
        )
    payload = mask(str(text))
    if target.is_file():
        try:
            if target.read_bytes() == payload.encode("utf-8"):
                return False
        except OSError:  # a concurrent removal simply falls through to a write
            pass
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="") as handle:
        handle.write(payload)
    return True


_SECRET_KEY = re.compile(
    r"(?i)(authorization|cookie|passw(or)?d|secret|token|api[-_]?key"
    r"|private[-_]?key|conn(ection)?[-_]?str|jwt)"
)


def _placeholder_for(key: str) -> str:
    lowered = key.lower()
    if "password" in lowered or "passwd" in lowered or "secret" in lowered:
        return PASSWORD
    if "private" in lowered:
        return PRIVATE_KEY
    if "conn" in lowered:
        return CONN_STR
    if "jwt" in lowered:
        return JWT
    return API_KEY


def redact(value: Any) -> Any:
    """Recursively replace credential-bearing entries and residual token shapes."""
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in value.items():
            name = str(key)
            if _SECRET_KEY.search(name):
                out[name] = _placeholder_for(name)
            else:
                out[name] = redact(item)
        return out
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return mask(value)
    return mask_value(value)
