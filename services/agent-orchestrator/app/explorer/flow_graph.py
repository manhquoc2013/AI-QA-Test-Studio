"""Flow graph -- M-010 / F-034 (WO-explorer-flow-graph).

Turn inventoried pages plus their triggering elements into edges, then report
the three things a test generator needs: named flows (BFS shortest path
entry->goal with URL-ascending tie-break), cycles (iterative three-colour DFS,
CLRS 22.3), and the entry ranking (entry first, then inbound descending and URL
ascending). An element pointing off the inventory becomes ``external=1`` with
``to_page_id=None`` and no phantom node; an element with no target becomes an
``orphan_edge`` with a reason.

Call shapes: ``build_flow_graph(pages, elements, flow_specs)`` (design) and
``build_flow_graph(pages, elements, entry_url=...)`` (QA wave-1 oracle).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FlowEdge:
    from_page_id: str
    to_page_id: str | None
    to_url: str
    trigger_element_id: str | None
    external: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "from_page_id": self.from_page_id,
            "to_page_id": self.to_page_id,
            "to_url": self.to_url,
            "trigger_element_id": self.trigger_element_id,
            "external": self.external,
        }


@dataclass
class FlowGraph:
    edges: list[FlowEdge] = field(default_factory=list)
    cycles: list[list[str]] = field(default_factory=list)
    entry_rank: list[dict[str, Any]] = field(default_factory=list)
    orphan_edges: list[dict[str, Any]] = field(default_factory=list)
    flows: list[dict[str, Any]] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        """Design plan §Payload.{flows,cycles,entry_rank,orphan_edges}."""
        return {
            "flows": [dict(flow) for flow in self.flows],
            "cycles": [list(cycle) for cycle in self.cycles],
            "entry_rank": [row["page_id"] for row in self.entry_rank],
            "orphan_edges": [dict(edge) for edge in self.orphan_edges],
        }


def build_flow_graph(
    pages: Iterable[Any],
    elements: Iterable[Mapping[str, Any]],
    flow_specs: Any = None,
    *,
    entry_url: str | None = None,
) -> FlowGraph:
    """Build edges, cycles, entry ranking and (optionally) named flows."""
    if isinstance(flow_specs, str) and entry_url is None:
        entry_url = flow_specs
        flow_specs = None
    specs = [spec for spec in flow_specs or [] if isinstance(spec, Mapping)]

    page_ids = _page_ids(pages)
    if not page_ids:
        return FlowGraph()
    url_index = {page_id: page_id for page_id in page_ids}

    edges: list[FlowEdge] = []
    orphans: list[dict[str, Any]] = []
    for element in elements or []:
        edge, orphan = _edge_for(element, url_index)
        if orphan is not None:
            orphans.append(orphan)
        if edge is not None:
            edges.append(edge)

    entry = _entry_of(entry_url, specs, page_ids)
    inbound = _inbound_counts(page_ids, edges)
    adjacency = _adjacency(edges)

    return FlowGraph(
        edges=edges,
        cycles=_find_cycles(page_ids, adjacency),
        entry_rank=_rank(page_ids, inbound, entry),
        orphan_edges=orphans,
        flows=_flows(specs, edges, adjacency, entry),
    )


# -- edges -----------------------------------------------------------------


def _page_ids(pages: Iterable[Any]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for page in pages or []:
        if isinstance(page, Mapping):
            page_id = page.get("page_id") or page.get("url")
        else:
            page_id = page
        if not page_id:
            continue
        text = str(page_id)
        if text not in seen:
            seen.add(text)
            out.append(text)
    return out


def _edge_for(
    element: Mapping[str, Any], url_index: Mapping[str, str]
) -> tuple[FlowEdge | None, dict[str, Any] | None]:
    element_id = element.get("element_id") or element.get("id")
    from_page = element.get("page_id") or element.get("from_url")
    from_page_id = str(from_page) if from_page else ""
    to_url = str(element.get("to_url") or element.get("href") or "").strip()
    if not to_url:
        return None, {
            "reason": "trigger element has no target url",
            "from_url": from_page_id,
            "element_id": str(element_id) if element_id else None,
        }
    target = url_index.get(to_url)
    return (
        FlowEdge(
            from_page_id=from_page_id,
            to_page_id=target,
            to_url=to_url,
            trigger_element_id=str(element_id) if element_id else None,
            external=target is None,
        ),
        None,
    )


def _entry_of(
    entry_url: str | None, specs: list[Mapping[str, Any]], page_ids: list[str]
) -> str:
    if entry_url and entry_url in page_ids:
        return entry_url
    for spec in specs:
        candidate = spec.get("entry_url")
        if candidate and str(candidate) in page_ids:
            return str(candidate)
    return page_ids[0]


def _inbound_counts(page_ids: list[str], edges: list[FlowEdge]) -> dict[str, int]:
    inbound = {page_id: 0 for page_id in page_ids}
    for edge in edges:
        if edge.to_page_id in inbound:
            inbound[edge.to_page_id] += 1
    return inbound


def _adjacency(edges: list[FlowEdge]) -> dict[str, list[str]]:
    adjacency: dict[str, list[str]] = {}
    for edge in edges:
        if edge.to_page_id is None:
            continue
        adjacency.setdefault(edge.from_page_id, []).append(edge.to_page_id)
    for targets in adjacency.values():
        targets.sort()
    return adjacency


# -- cycles ----------------------------------------------------------------


def _find_cycles(page_ids: list[str], adjacency: Mapping[str, list[str]]) -> list[list[str]]:
    """Iterative three-colour DFS; each cycle rotated to its smallest page id."""
    white, grey, black = 0, 1, 2
    colour = {page_id: white for page_id in page_ids}
    cycles: list[list[str]] = []
    seen_cycles: set[tuple[str, ...]] = set()

    for start in page_ids:
        if colour.get(start, black) != white:
            continue
        colour[start] = grey
        path = [start]
        stack: list[tuple[str, Any]] = [(start, iter(adjacency.get(start, ())))]
        while stack:
            node, targets = stack[-1]
            advanced = False
            for target in targets:
                if colour.get(target, white) == white:
                    colour[target] = grey
                    stack.append((target, iter(adjacency.get(target, ()))))
                    path.append(target)
                    advanced = True
                    break
                if colour.get(target) == grey:
                    cycle = _rotate(path[path.index(target) :])
                    key = tuple(cycle)
                    if key not in seen_cycles:
                        seen_cycles.add(key)
                        cycles.append(cycle)
            if not advanced:
                colour[node] = black
                stack.pop()
                path.pop()
    return cycles


def _rotate(cycle: list[str]) -> list[str]:
    if not cycle:
        return cycle
    smallest = min(range(len(cycle)), key=lambda index: str(cycle[index]))
    return cycle[smallest:] + cycle[:smallest]


# -- ranking and flows -----------------------------------------------------


def _rank(page_ids: list[str], inbound: Mapping[str, int], entry: str) -> list[dict[str, Any]]:
    ordered = sorted(
        page_ids,
        key=lambda page_id: (0 if page_id == entry else 1, -inbound.get(page_id, 0), str(page_id)),
    )
    return [
        {"page_id": page_id, "inbound": inbound.get(page_id, 0), "rank": index + 1}
        for index, page_id in enumerate(ordered)
    ]


def _flows(
    specs: list[Mapping[str, Any]],
    edges: list[FlowEdge],
    adjacency: Mapping[str, list[str]],
    default_entry: str,
) -> list[dict[str, Any]]:
    flows: list[dict[str, Any]] = []
    for index, spec in enumerate(specs):
        start = str(spec.get("entry_url") or default_entry)
        goal = spec.get("goal_url") or spec.get("to_url")
        if not goal:
            continue
        path = _shortest_path(start, str(goal), adjacency)
        if not path:
            continue
        hops = set(zip(path, path[1:]))
        flow_edges = [
            edge.as_dict()
            for edge in edges
            if edge.to_page_id is not None and (edge.from_page_id, edge.to_page_id) in hops
        ]
        flows.append(
            {
                "name": str(spec.get("name") or f"flow-{index + 1}"),
                "entry_url": start,
                "edges": flow_edges,
            }
        )
    return flows


def _shortest_path(
    start: str, goal: str, adjacency: Mapping[str, list[str]]
) -> list[str]:
    if start == goal:
        return [start]
    previous: dict[str, str] = {}
    queue: deque[str] = deque([start])
    visited = {start}
    while queue:
        node = queue.popleft()
        for target in sorted(adjacency.get(node, ())):
            if target in visited:
                continue
            visited.add(target)
            previous[target] = node
            if target == goal:
                path = [goal]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return list(reversed(path))
            queue.append(target)
    return []
