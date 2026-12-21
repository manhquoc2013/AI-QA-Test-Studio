"""Target snapshot envelope ``target-snapshot/1`` (M-021 / F-074, D-1, D-3)."""
from __future__ import annotations

import re
import secrets
from typing import Any

from app.security.secret_masker import mask_value
from app.targets.errors import TargetError

SNAPSHOT_SCHEMA = "target-snapshot/1"
DEFAULT_MAX_NODES = 150

_TAG = re.compile(r"<[^>]*>?")
_REF = re.compile(r"^@([^:]+):e(\d+)$")

ENVELOPE_KEYS: tuple[str, ...] = (
    "nodes",
    "snapshot_id",
    "target_kind",
    "truncated",
    "complete",
    "app_ref",
    "device_ref",
)


def new_snapshot_id() -> str:
    """16 hex chars — opaque, unguessable enough, never a path segment."""
    return secrets.token_hex(8)


def make_ref(snapshot_id: str, index: int) -> str:
    return f"@{snapshot_id}:e{index}"


def strip_markup(text: Any) -> str:
    """Drop anything markup-shaped so no raw HTML/XML reaches an envelope."""
    if text is None:
        return ""
    cleaned = _TAG.sub("", str(text))
    return cleaned.strip()


def clean_scalar(value: Any) -> Any:
    """Mask secrets and strip markup from one user-visible node scalar."""
    if value is None:
        return None
    if isinstance(value, str):
        return mask_value(strip_markup(value))
    return mask_value(value)


def parse_ref(ref: Any) -> tuple[str, int]:
    """Validate ``@<snapshot_id>:eN``; a bare ref is ``INVALID_ARGS`` (D-3)."""
    if not isinstance(ref, str):
        raise TargetError("INVALID_ARGS", "ref must be a '@<snapshot_id>:eN' string")
    match = _REF.match(ref)
    if match is None:
        raise TargetError(
            "INVALID_ARGS", "ref must be '@<snapshot_id>:eN' (bare refs are refused)"
        )
    return match.group(1), int(match.group(2))


def sanitize_node(node: dict[str, Any]) -> dict[str, Any]:
    out = dict(node)
    out["ref"] = str(out.get("ref", ""))
    out["role"] = strip_markup(out.get("role", ""))
    out["name"] = clean_scalar(out.get("name", "")) or ""
    value = out.get("value")
    out["value"] = clean_scalar(value) if value is not None else ""
    out["depth"] = int(out.get("depth", 0))
    parent = out.get("parent_ref")
    out["parent_ref"] = str(parent) if parent is not None else None
    # SEC-R-3: every extra scalar (e.g. Android resource_id/class_name) is masked
    # and markup-stripped like the named fields — no raw device text leaves here.
    for key in list(out):
        if key in {"ref", "role", "name", "value", "depth", "parent_ref"}:
            continue
        out[key] = clean_scalar(out[key])
    return out


def build_envelope(
    nodes: list[dict[str, Any]],
    *,
    snapshot_id: str,
    target_kind: str,
    truncated: bool,
    app_ref: Any = None,
    device_ref: Any = None,
) -> dict[str, Any]:
    """Return exactly the seven ``target-snapshot/1`` keys (masked + sanitised)."""
    clean_nodes = [sanitize_node(node) for node in nodes]
    return {
        "nodes": clean_nodes,
        "snapshot_id": snapshot_id,
        "target_kind": target_kind,
        "truncated": bool(truncated),
        "complete": not bool(truncated),
        "app_ref": clean_scalar(app_ref) if app_ref is not None else None,
        "device_ref": clean_scalar(device_ref) if device_ref is not None else None,
    }
