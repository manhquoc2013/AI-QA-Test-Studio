"""F-019 acceptance: accessibility snapshot reducer (spec §6.1, §13 max_nodes ≤ 150)."""

from app.browser.a11y_snapshot import DEFAULT_MAX_NODES, flatten_snapshot, render_compact

SAMPLE = {
    "role": "WebArea",
    "name": "Checkout",
    "children": [
        {
            "role": "generic",
            "children": [  # nameless single-child wrapper — must collapse
                {"role": "button", "name": "Thanh toán"},
            ],
        },
        {
            "role": "textbox",
            "name": "Mã giảm giá",
            "value": "",
        },
        {
            "role": "iframe",
            "name": "payment-frame",
            "children": [{"role": "button", "name": "Xác nhận trong iframe"}],
        },
    ],
}


def test_nodes_are_numbered_in_dfs_order():
    snapshot = flatten_snapshot(SAMPLE)
    refs = [node["ref"] for node in snapshot["nodes"]]
    assert refs == [f"[e{i}]" for i in range(1, len(refs) + 1)]
    assert snapshot["nodes"][0]["role"] == "WebArea"
    assert snapshot["nodes"][1]["role"] == "button"


def test_nameless_single_child_wrapper_is_collapsed():
    snapshot = flatten_snapshot(SAMPLE)
    roles = [node["role"] for node in snapshot["nodes"]]
    assert "generic" not in roles


def test_parent_refs_form_a_chain():
    snapshot = flatten_snapshot(SAMPLE)
    by_ref = {node["ref"]: node for node in snapshot["nodes"]}
    button = next(node for node in snapshot["nodes"] if node["role"] == "button")
    assert button["parent_ref"] == "[e1]"
    assert by_ref[button["parent_ref"]]["role"] == "WebArea"


def test_iframe_subtree_stays_closed_by_default():
    snapshot = flatten_snapshot(SAMPLE)
    names = [node["name"] for node in snapshot["nodes"]]
    assert "Xác nhận trong iframe" not in names


def test_iframe_opens_when_requested():
    snapshot = flatten_snapshot(SAMPLE, include_iframes=True)
    names = [node["name"] for node in snapshot["nodes"]]
    assert "Xác nhận trong iframe" in names
    assert "payment-frame" in names


def test_iframe_opens_for_targeted_role():
    snapshot = flatten_snapshot(SAMPLE, target_roles=["iframe"])
    names = [node["name"] for node in snapshot["nodes"]]
    assert "Xác nhận trong iframe" in names


def test_snapshot_is_capped_and_reports_truncation():
    wide = {
        "role": "WebArea",
        "name": "Big",
        "children": [{"role": "button", "name": f"btn-{i}"} for i in range(400)],
    }
    snapshot = flatten_snapshot(wide)
    assert len(snapshot["nodes"]) == DEFAULT_MAX_NODES == 150
    assert snapshot["truncated"] is True


def test_render_compact_is_one_line_per_node():
    snapshot = flatten_snapshot(SAMPLE)
    text = render_compact(snapshot)
    assert 'button "Thanh toán"' in text
    assert text.count("\n") == len(snapshot["nodes"]) - 1


def test_invalid_input_is_rejected():
    import pytest

    with pytest.raises(TypeError):
        flatten_snapshot([])  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        flatten_snapshot(SAMPLE, max_nodes=0)
