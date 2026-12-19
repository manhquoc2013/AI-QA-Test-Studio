"""Web target adapter — wraps the existing a11y reducer (M-021 / F-074, AC-5)."""
from __future__ import annotations

from typing import Any

from app.browser import a11y_snapshot
from app.targets.envelope import (
    DEFAULT_MAX_NODES,
    build_envelope,
    make_ref,
    new_snapshot_id,
)
from app.targets.errors import TargetError


class WebTargetAdapter:
    """Snapshot-only adapter over ``a11y_snapshot.flatten_snapshot``.

    Web needs no opt-in and never spawns a tool. Action support is the browser
    runner's job, so an ``act`` on a web snapshot is ``INVALID_ARGS``.
    """

    target_kind = "web"

    def __init__(self, *, max_nodes: int = DEFAULT_MAX_NODES) -> None:
        self._max_nodes = max_nodes

    def snapshot(self, raw_tree: Any = None) -> dict[str, Any]:
        if not isinstance(raw_tree, dict):
            raise TargetError(
                "INVALID_ARGS", "web snapshot requires an accessibility tree object"
            )
        try:
            flat = a11y_snapshot.flatten_snapshot(raw_tree, max_nodes=self._max_nodes)
        except (TypeError, ValueError) as exc:
            raise TargetError("INVALID_ARGS", str(exc)) from None
        snapshot_id = new_snapshot_id()
        nodes: list[dict[str, Any]] = []
        ref_map: dict[str, str] = {}
        for node in flat.get("nodes", []):
            out = dict(node)
            raw_ref = str(node.get("ref", ""))
            out["ref"] = make_ref(snapshot_id, len(nodes) + 1)
            ref_map[raw_ref] = out["ref"]
            parent = node.get("parent_ref")
            out["parent_ref"] = ref_map.get(str(parent)) if parent is not None else None
            nodes.append(out)
        return build_envelope(
            nodes,
            snapshot_id=snapshot_id,
            target_kind="web",
            truncated=bool(flat.get("truncated", False)),
        )

    def act(self, snapshot_id: str, ref: Any, action: Any) -> dict[str, Any]:
        raise TargetError("INVALID_ARGS", "web snapshot adapter does not support act")
