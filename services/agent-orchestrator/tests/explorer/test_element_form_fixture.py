"""F-032 element & form model -- slice tests (WO-explorer-element-model)."""

from __future__ import annotations

from app.explorer.element_model import INTERACTIVE_ROLES, build_element_model


def _node(ref, role, name, *, hidden=False, value="", depth=1):
    return {"ref": ref, "role": role, "name": name, "value": value, "depth": depth,
            "hidden": hidden}


LOGIN_NODES = [
    _node("e1", "textbox", "Tên đăng nhập"),
    _node("e2", "textbox", "Mật khẩu"),
    _node("e3", "button", "Đăng nhập"),
    _node("e4", "generic", "brand"),
]
LOGIN_ATTRS = {
    "e1": {"type": "text", "required": True, "maxlength": 32, "id": "username"},
    "e2": {"type": "password", "required": True},
}

REGISTER_NODES = [
    _node("r1", "textbox", "Email"),
    _node("r2", "spinbutton", "Tuổi"),
    _node("r3", "combobox", "Quốc gia"),
    _node("r4", "checkbox", "Tôi đồng ý"),
    _node("r5", "button", "Đăng ký"),
    _node("r6", "textbox", "Token ẩn", hidden=True),
    _node("r7", "textbox", "Bí mật"),
    _node("r8", "textbox", "ARIA ẩn"),
]
REGISTER_ATTRS = {
    "r1": {"type": "email", "required": True, "pattern": "^[^@]+@[^@]+$"},
    "r2": {"type": "number", "maxlength": 3},
    "r3": {"options": ["VN", "US", "JP"]},
    "r4": {"type": "checkbox", "required": True},
    "r6": {"type": "hidden"},
    "r7": {"display": "none"},
    "r8": {"aria-hidden": "true"},
}

SEARCH_NODES = [_node("s1", "searchbox", "Từ khoá"), _node("s2", "button", "Tìm")]


def _build(path, nodes, attributes=None, reload_nodes=None):
    return build_element_model(
        "http://fixture" + path, nodes, attributes, reload_nodes=reload_nodes
    )


def _visible(nodes, attributes):
    out = []
    for node in nodes:
        if node["hidden"] or node["role"] not in INTERACTIVE_ROLES:
            continue
        attrs = (attributes or {}).get(node["ref"], {})
        if attrs.get("type") == "hidden" or attrs.get("display") == "none":
            continue
        if str(attrs.get("aria-hidden", "")).lower() == "true":
            continue
        out.append(node)
    return out


def test_f032_ac1_every_visible_input_has_role_name_and_one_stable_locator():
    for path, nodes, attributes in (
        ("/login", LOGIN_NODES, LOGIN_ATTRS),
        ("/register", REGISTER_NODES, REGISTER_ATTRS),
        ("/search", SEARCH_NODES, None),
    ):
        model = _build(path, nodes, attributes)
        expected = _visible(nodes, attributes)
        assert len(model.elements) == len(expected), path
        for element in model.elements:
            assert element["role"] and element["name"], element
            assert any(locator["stable"] for locator in element["locators"]), element["name"]
            assert element["locators"][0]["strategy"] == "role"
            assert element["name"] in element["locators"][0]["value"]
            assert element["stable"] is True
            assert element["ambiguous"] is False
            assert element["review_flag"] is False


def test_f032_ac2_constraints_are_extracted_per_field():
    model = _build("/register", REGISTER_NODES, REGISTER_ATTRS)
    by_name = {element["name"]: element for element in model.elements}

    email = by_name["Email"]
    assert email["required"] is True
    assert email["pattern"] == "^[^@]+@[^@]+$"
    assert email["maxlength"] is None
    assert email["input_type"] == "email"

    age = by_name["Tuổi"]
    assert age["required"] is False
    assert age["pattern"] is None
    assert age["maxlength"] == 3
    assert age["input_type"] == "number"

    country = by_name["Quốc gia"]
    assert country["options"] == ["VN", "US", "JP"]
    assert country["required"] is False

    consent = by_name["Tôi đồng ý"]
    assert consent["required"] is True
    assert consent["input_type"] == "checkbox"


def test_f032_ac3_shared_role_and_name_flags_both_and_picks_neither():
    nodes = [_node("m1", "textbox", "Mã"), _node("m2", "textbox", "Mã"),
             _node("m3", "button", "Gửi")]
    model = build_element_model("http://fixture/otp", nodes)
    assert len(model.elements) == 3
    ambiguous = [element for element in model.elements if element["name"] == "Mã"]
    assert len(ambiguous) == 2
    for element in ambiguous:
        assert element["ambiguous"] is True
        assert element["review_flag"] is True
        assert not any(locator["stable"] for locator in element["locators"])
    assert model.elements[2]["ambiguous"] is False


def test_f032_ac4_a_reload_snapshot_keeps_the_same_resolution():
    first = _build("/login", LOGIN_NODES, LOGIN_ATTRS)
    same = _build(
        "/login",
        [_node("e1", "textbox", "Tên đăng nhập", value="alice"),
         _node("e2", "textbox", "Mật khẩu")],
        reload_nodes=[_node("n1", "textbox", "Tên đăng nhập", value="alice"),
                      _node("n2", "textbox", "Mật khẩu")],
    )
    before = {element["name"]: element for element in first.elements}
    after = {element["name"]: element for element in same.elements}
    assert after["Tên đăng nhập"]["stable"] is True
    assert after["Tên đăng nhập"]["locators"][0]["value"] == before["Tên đăng nhập"]["locators"][0]["value"]

    renamed = _build(
        "/login",
        LOGIN_NODES,
        LOGIN_ATTRS,
        reload_nodes=[_node("n1", "textbox", "Tên khác"), _node("n2", "textbox", "Mật khẩu")],
    )
    changed = {element["name"]: element for element in renamed.elements}["Tên đăng nhập"]
    assert changed["stable"] is False
    assert changed["review_flag"] is True


def test_f032_ac5_hidden_fields_are_absent_and_an_empty_page_is_an_empty_model():
    model = _build("/register", REGISTER_NODES, REGISTER_ATTRS)
    names = {element["name"] for element in model.elements}
    assert "Token ẩn" not in names
    assert "Bí mật" not in names
    assert "ARIA ẩn" not in names
    assert model.elements and all(element["input_type"] != "hidden" for element in model.elements)

    empty = build_element_model("http://fixture/blank", {"nodes": []})
    assert empty.elements == []
