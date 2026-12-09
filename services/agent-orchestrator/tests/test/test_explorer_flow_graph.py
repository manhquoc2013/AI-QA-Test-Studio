"""F-034 Flow Graph -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam:

  app.explorer.flow_graph.build_flow_graph(pages, elements, *, entry_url) -> FlowGraph
  FlowGraph.edges        list[dict]: from_page_id, to_page_id, to_url,
                                      trigger_element_id, external
  FlowGraph.cycles       list[list[page_id]]  (a cycle lists every page on the loop)
  FlowGraph.orphan_edges list[dict] with a non-empty "reason"
  FlowGraph.entry_rank   list[dict]: page_id, inbound, rank  (rank 1 first)

  pages    : [{"page_id", "url"}]
  elements : [{"element_id", "page_id", "role", "name", "to_url"}]
      ("to_url" empty => orphan; "to_url" absent from pages => external edge, no node)

No pytest.skip/xfail.
"""
from __future__ import annotations

import importlib

import pytest


def _module(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ModuleNotFoundError as exc:
        raise AssertionError(
            f"M-010 seam {dotted!r} is not implemented yet (expected-red before dev): {exc}"
        ) from exc


def _build(pages, elements, entry_url):
    module = _module("app.explorer.flow_graph")
    if not hasattr(module, "build_flow_graph"):
        raise AssertionError(
            "M-010 seam app.explorer.flow_graph.build_flow_graph is not implemented yet "
            "(expected-red before dev)"
        )
    return module.build_flow_graph(pages, elements, entry_url=entry_url)


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


def _pages(*urls):
    return [{"page_id": url, "url": url} for url in urls]


def _element(element_id, page_id, role, name, to_url):
    return {"element_id": element_id, "page_id": page_id, "role": role, "name": name, "to_url": to_url}


BASE_PAGES = _pages(
    "/", "/login", "/dashboard", "/search", "/results", "/cart", "/checkout", "/payment", "/receipt"
)
BASE_ELEMENTS = [
    _element("e1", "/", "link", "Đăng nhập", "/login"),
    _element("e2", "/login", "button", "Đăng nhập", "/dashboard"),
    _element("e3", "/", "link", "Tìm kiếm", "/search"),
    _element("e4", "/search", "button", "Tìm", "/results"),
    _element("e5", "/", "link", "Giỏ hàng", "/cart"),
    _element("e6", "/cart", "button", "Thanh toán", "/checkout"),
    _element("e7", "/checkout", "button", "Tiếp tục", "/payment"),
    _element("e8", "/payment", "button", "Xác nhận", "/receipt"),
]


def _triples(graph, page_set=None):
    triples = set()
    for edge in _as_list(graph, "edges"):
        source, target = _get(edge, "from_page_id"), _get(edge, "to_page_id")
        if page_set is not None and (source not in page_set or target not in page_set):
            continue
        triples.add((source, target, _get(edge, "trigger_element_id")))
    return triples


# --------------------------------------------------------------------------
# F-034 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f034_ac1_every_edge_traces_back_to_an_element_and_a_target_url():
    graph = _build(BASE_PAGES, BASE_ELEMENTS, entry_url="/")
    edges = _as_list(graph, "edges")
    element_ids = {element["element_id"] for element in BASE_ELEMENTS}

    assert len(edges) == len(BASE_ELEMENTS)
    for edge in edges:
        assert _get(edge, "trigger_element_id") in element_ids, edge
        assert _get(edge, "to_url"), edge
    assert _as_list(graph, "orphan_edges") == []


def test_f034_ac2_a_to_b_to_a_cycle_is_reported_and_the_call_terminates():
    pages = _pages("/a", "/b")
    elements = [
        _element("c1", "/a", "link", "Sang B", "/b"),
        _element("c2", "/b", "link", "Về A", "/a"),
    ]
    graph = _build(pages, elements, entry_url="/a")

    cycles = _as_list(graph, "cycles")
    assert cycles, "A->B->A must be reported as a cycle"
    on_cycle = {page for cycle in cycles for page in cycle}
    assert on_cycle == {"/a", "/b"}, cycles


def test_f034_ac3_entry_rank_puts_entry_first_then_inbound_desc_with_url_tiebreak():
    pages = _pages("/", "/a", "/b", "/w", "/x")
    elements = [
        _element("r1", "/", "link", "A", "/a"),
        _element("r2", "/b", "link", "A", "/a"),
        _element("r3", "/", "link", "B", "/b"),
        _element("r4", "/", "link", "W", "/w"),
        _element("r5", "/", "link", "X", "/x"),
    ]
    first = _as_list(_build(pages, elements, entry_url="/"), "entry_rank")
    second = _as_list(_build(pages, elements, entry_url="/"), "entry_rank")

    order = [_get(row, "page_id") for row in first]
    assert order[0] == "/"
    assert order[1:] == ["/a", "/b", "/w", "/x"], order
    assert [_get(row, "page_id") for row in second] == order


def test_f034_ac4_the_three_sample_flows_match_their_declared_edge_sets():
    graph = _build(BASE_PAGES, BASE_ELEMENTS, entry_url="/")

    login = {("/", "/login", "e1"), ("/login", "/dashboard", "e2")}
    search = {("/", "/search", "e3"), ("/search", "/results", "e4")}
    payment = {
        ("/cart", "/checkout", "e6"),
        ("/checkout", "/payment", "e7"),
        ("/payment", "/receipt", "e8"),
    }

    assert _triples(graph, {"/", "/login", "/dashboard"}) == login
    assert _triples(graph, {"/", "/search", "/results"}) == search
    assert _triples(graph, {"/cart", "/checkout", "/payment", "/receipt"}) == payment


def test_f034_ac5_out_of_scope_links_are_external_edges_without_a_fake_node():
    pages = _pages("/")
    elements = [
        _element("x1", "/", "link", "Ngoài", "https://external.example/x"),
        _element("x2", "/", "link", "404", "/missing"),
        _element("x3", "/", "link", "Rỗng", ""),
    ]
    graph = _build(pages, elements, entry_url="/")
    edges = _as_list(graph, "edges")

    external = [edge for edge in edges if _get(edge, "external") is True]
    assert len(external) == 2, edges
    for edge in external:
        assert _get(edge, "to_page_id") is None
        assert _get(edge, "to_url")

    # no fake node: every resolved target is a page that already existed
    for edge in edges:
        target = _get(edge, "to_page_id")
        assert target is None or target in {"/"}

    orphans = _as_list(graph, "orphan_edges")
    assert len(orphans) == 1, orphans
    assert _get(orphans[0], "reason")
