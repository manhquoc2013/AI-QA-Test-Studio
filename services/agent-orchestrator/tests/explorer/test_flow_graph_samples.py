"""F-034 flow graph -- slice tests over three sample sites (fixtures inline)."""

from __future__ import annotations

from app.explorer.flow_graph import build_flow_graph

LOGIN_PAGES = [{"page_id": "/", "url": "/"}, {"page_id": "/login", "url": "/login"},
               {"page_id": "/dashboard", "url": "/dashboard"}]
LOGIN_ELEMENTS = [
    {"element_id": "e1", "page_id": "/", "role": "link", "name": "Đăng nhập", "to_url": "/login"},
    {"element_id": "e2", "page_id": "/login", "role": "button", "name": "Vào", "to_url": "/dashboard"},
]

SEARCH_PAGES = [{"page_id": "/", "url": "/"}, {"page_id": "/search", "url": "/search"},
                {"page_id": "/result", "url": "/result"}]
SEARCH_ELEMENTS = [
    {"element_id": "s1", "page_id": "/", "role": "link", "name": "Tìm", "to_url": "/search"},
    {"element_id": "s2", "page_id": "/search", "role": "button", "name": "Tra", "to_url": "/result"},
]

CHECKOUT_PAGES = [{"page_id": "/", "url": "/"}, {"page_id": "/cart", "url": "/cart"},
                  {"page_id": "/checkout", "url": "/checkout"}, {"page_id": "/done", "url": "/done"}]
CHECKOUT_ELEMENTS = [
    {"element_id": "c1", "page_id": "/", "role": "link", "name": "Giỏ", "to_url": "/cart"},
    {"element_id": "c2", "page_id": "/cart", "role": "link", "name": "Thanh toán", "to_url": "/checkout"},
    {"element_id": "c3", "page_id": "/checkout", "role": "button", "name": "Đặt", "to_url": "/done"},
]


def _keys(graph):
    return {
        (edge.from_page_id, edge.to_page_id, edge.trigger_element_id, edge.to_url)
        for edge in graph.edges
    }


def test_f034_ac1_every_edge_has_a_resolvable_trigger_and_a_target():
    for pages, elements in (
        (LOGIN_PAGES, LOGIN_ELEMENTS),
        (SEARCH_PAGES, SEARCH_ELEMENTS),
        (CHECKOUT_PAGES, CHECKOUT_ELEMENTS),
    ):
        graph = build_flow_graph(pages, elements, entry_url=pages[0]["page_id"])
        element_ids = {element["element_id"] for element in elements}
        page_ids = {page["page_id"] for page in pages}
        assert len(graph.edges) == len(elements)
        assert graph.orphan_edges == []
        for edge in graph.edges:
            assert edge.trigger_element_id in element_ids
            assert edge.to_url
            assert edge.to_page_id in page_ids
            assert edge.external is False


def test_f034_ac2_a_cycle_is_reported_in_full_and_the_walk_terminates():
    pages = [{"page_id": "/a", "url": "/a"}, {"page_id": "/b", "url": "/b"}]
    elements = [
        {"element_id": "a1", "page_id": "/a", "role": "link", "name": "B", "to_url": "/b"},
        {"element_id": "b1", "page_id": "/b", "role": "link", "name": "A", "to_url": "/a"},
    ]
    graph = build_flow_graph(pages, elements, entry_url="/a")
    assert len(graph.cycles) == 1
    assert set(graph.cycles[0]) == {"/a", "/b"}
    assert graph.flows == []


def test_f034_ac3_entry_is_rank_one_then_inbound_desc_then_url():
    pages = [{"page_id": url, "url": url} for url in ("/", "/a", "/b", "/w", "/x")]
    elements = [
        {"element_id": "1", "page_id": "/", "role": "link", "name": "a", "to_url": "/a"},
        {"element_id": "2", "page_id": "/b", "role": "link", "name": "a2", "to_url": "/a"},
        {"element_id": "3", "page_id": "/", "role": "link", "name": "b", "to_url": "/b"},
        {"element_id": "4", "page_id": "/", "role": "link", "name": "w", "to_url": "/w"},
        {"element_id": "5", "page_id": "/", "role": "link", "name": "x", "to_url": "/x"},
    ]
    graph = build_flow_graph(pages, elements, entry_url="/")
    assert [row["page_id"] for row in graph.entry_rank] == ["/", "/a", "/b", "/w", "/x"]
    assert [row["rank"] for row in graph.entry_rank] == [1, 2, 3, 4, 5]
    assert graph.entry_rank[1]["inbound"] == 2


def test_f034_ac4_named_flows_match_their_sample_edge_sets():
    specs = [
        {"name": "login", "entry_url": "/", "goal_url": "/dashboard"},
        {"name": "search", "entry_url": "/", "goal_url": "/result"},
        {"name": "checkout", "entry_url": "/", "goal_url": "/done"},
    ]
    for pages, elements, spec, expected in (
        (LOGIN_PAGES, LOGIN_ELEMENTS, specs[0], {("/", "/login"), ("/login", "/dashboard")}),
        (SEARCH_PAGES, SEARCH_ELEMENTS, specs[1], {("/", "/search"), ("/search", "/result")}),
        (CHECKOUT_PAGES, CHECKOUT_ELEMENTS, specs[2],
         {("/", "/cart"), ("/cart", "/checkout"), ("/checkout", "/done")}),
    ):
        graph = build_flow_graph(pages, elements, [spec], entry_url="/")
        assert len(graph.flows) == 1
        flow = graph.flows[0]
        assert flow["name"] == spec["name"]
        assert {(edge["from_page_id"], edge["to_page_id"]) for edge in flow["edges"]} == expected


def test_f034_ac5_off_inventory_targets_are_external_and_empty_targets_orphaned():
    pages = [{"page_id": "/", "url": "/"}]
    elements = [
        {"element_id": "o1", "page_id": "/", "role": "link", "name": "Ngoài", "to_url": "https://external.example/x"},
        {"element_id": "o2", "page_id": "/", "role": "link", "name": "Mất", "to_url": "/missing"},
        {"element_id": "o3", "page_id": "/", "role": "button", "name": "Không đích", "to_url": ""},
    ]
    graph = build_flow_graph(pages, elements, entry_url="/")
    external = [edge for edge in graph.edges if edge.external]
    assert len(external) == 2
    assert all(edge.to_page_id is None for edge in external)
    assert {edge.to_url for edge in external} == {"https://external.example/x", "/missing"}
    assert len(graph.orphan_edges) == 1
    assert graph.orphan_edges[0]["element_id"] == "o3"
    assert {row["page_id"] for row in graph.entry_rank} == {"/"}
    payload = graph.to_payload()
    assert payload["entry_rank"] == ["/"]
    assert payload["orphan_edges"][0]["reason"]
