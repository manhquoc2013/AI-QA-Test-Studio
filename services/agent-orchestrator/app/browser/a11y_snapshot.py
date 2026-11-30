"""Accessibility-tree snapshot reducer (M-006 / F-019, spec §6.1, §13).

The DOM is never sent to an LLM (ADR-003). This module turns a raw Playwright
accessibility tree into a compact, numbered list of nodes:

* every kept node gets a stable ref ``[e1]``, ``[e2]`` ... in DFS pre-order;
* nameless pass-through chains are collapsed, so one wrapper div costs no node;
* the result is capped at ``max_nodes`` (default 150, spec §13) and reports
  ``truncated`` instead of silently dropping the tail;
* Iframe / ShadowRoot subtrees are only opened when the caller targets that
  region (``include_iframes`` / ``target_roles``), per the same §13 decision.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

DEFAULT_MAX_NODES = 150

#: Roles that hide a whole subtree unless the step targets them explicitly.
OPAQUE_SCOPE_ROLES = {"iframe", "shadowroot", "shadow-root"}

#: Nameless single-child wrappers: Playwright/AX emit these for plain <div>s and
#: they carry no information for the model, so they are collapsed away.
PASS_THROUGH_ROLES = {"generic", "none", "presentation", "group"}


@dataclass(frozen=True)
class A11yNode:
    ref: str
    role: str
    name: str
    value: str
    depth: int
    parent_ref: str | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "ref": self.ref,
            "role": self.role,
            "name": self.name,
            "value": self.value,
            "depth": self.depth,
            "parent_ref": self.parent_ref,
        }


def _role(node: dict[str, Any]) -> str:
    return str(node.get("role") or node.get("type") or "").strip()


def _name(node: dict[str, Any]) -> str:
    return str(node.get("name") or node.get("title") or "").strip()


def _value(node: dict[str, Any]) -> str:
    value = node.get("value")
    return "" if value is None else str(value).strip()


def _children(node: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for key in ("children", "nodes"):
        value = node.get(key)
        if isinstance(value, list):
            return [child for child in value if isinstance(child, dict)]
    return []


def flatten_snapshot(
    raw: dict[str, Any],
    *,
    max_nodes: int = DEFAULT_MAX_NODES,
    include_iframes: bool = False,
    target_roles: Iterable[str] = (),
) -> dict[str, Any]:
    """Reduce ``raw`` into ``{"nodes": [...], "truncated": bool, "visited": n}``."""
    if not isinstance(raw, dict):
        raise TypeError("raw accessibility snapshot must be a dict")
    if max_nodes < 1:
        raise ValueError("max_nodes must be >= 1")

    targets = {role.strip().lower() for role in target_roles}
    nodes: list[A11yNode] = []
    visited = 0
    truncated = False

    # Stack items: (node, depth, parent_ref). Children are pushed in reverse so
    # the DFS order matches the visual reading order.
    stack: list[tuple[dict[str, Any], int, str | None]] = [(raw, 0, None)]
    while stack:
        node, depth, parent_ref = stack.pop()
        visited += 1

        role = _role(node)
        name = _name(node)
        value = _value(node)
        children = list(_children(node))

        scope_role = role.lower()

        # Collapse a nameless single-child wrapper: it carries no information.
        if (
            not name
            and not value
            and len(children) == 1
            and (not role or scope_role in PASS_THROUGH_ROLES)
        ):
            stack.append((children[0], depth, parent_ref))
            continue

        if scope_role in OPAQUE_SCOPE_ROLES and not include_iframes and scope_role not in targets:
            continue  # subtree intentionally not opened

        if role or name or value:
            if len(nodes) >= max_nodes:
                truncated = True
                break
            ref = f"[e{len(nodes) + 1}]"
            nodes.append(A11yNode(ref, role, name, value, depth, parent_ref))
            parent_ref = ref

        for child in reversed(children):
            stack.append((child, depth + 1, parent_ref))

    return {
        "nodes": [node.as_dict() for node in nodes],
        "truncated": truncated,
        "visited": visited,
    }


def render_compact(snapshot: dict[str, Any]) -> str:
    """Render a reduced snapshot as one line per node (LLM-facing text form)."""
    lines: list[str] = []
    for node in snapshot.get("nodes", []):
        label = f'{node["role"]} "{node["name"]}"'.strip()
        if node["value"]:
            label += f' value="{node["value"]}"'
        lines.append(f'{node["ref"]} {label}'.rstrip())
    if snapshot.get("truncated"):
        lines.append(f"[truncated at {len(snapshot.get('nodes', []))} nodes]")
    return "\n".join(lines)
