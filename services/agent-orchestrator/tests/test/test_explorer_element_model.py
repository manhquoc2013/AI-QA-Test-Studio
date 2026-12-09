"""F-032 Element & Form Model -- QA wave-1 acceptance oracle (expected RED before dev).

Pinned seam:

  app.explorer.element_model.build_element_model(page_url, snapshot) -> ElementModel
  ElementModel.elements : list[Element]
  Element keys: role, name, name_source, required, pattern, maxlength, input_type,
                options, locators, stable, ambiguous, review_flag
  Locator keys: strategy, value, unique, stable, priority
      strategy order: role -> label -> data-testid -> id -> css

  snapshot = {"nodes": [{"ref", "role", "name", "value", "depth", "hidden",
                         "attributes": {required, pattern, maxlength, type,
                                        options, label, "data-testid", id,
                                        display, "aria-hidden"}}]}

The enriched snapshot carries constraint attributes; the LLM-facing reduced
snapshot of F-030 AC-3 is a separate projection (see the wave-1 report,
assumption A-2).  No pytest.skip/xfail.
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


def _build(page_url, snapshot):
    module = _module("app.explorer.element_model")
    if not hasattr(module, "build_element_model"):
        raise AssertionError(
            "M-010 seam app.explorer.element_model.build_element_model is not implemented "
            "yet (expected-red before dev)"
        )
    return module.build_element_model(page_url, snapshot)


def _build_with_reload(page_url, snapshot, reload_snapshot):
    """OD-2: build against a reload snapshot so ``stable`` is earned by re-resolution."""
    module = _module("app.explorer.element_model")
    if not hasattr(module, "build_element_model"):
        raise AssertionError(
            "M-010 seam app.explorer.element_model.build_element_model is not implemented "
            "yet (expected-red before dev)"
        )
    return module.build_element_model(page_url, snapshot, None, reload_snapshot)


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(obj, key):
    value = _get(obj, key)
    assert value is not None, f"result has no {key!r}: {obj!r}"
    return list(value)


def _node(ref, role, name, *, value="", depth=0, hidden=False, **attributes):
    return {
        "ref": ref,
        "role": role,
        "name": name,
        "value": value,
        "depth": depth,
        "hidden": hidden,
        "attributes": attributes,
    }


INTERACTIVE_ROLES = {
    "textbox",
    "combobox",
    "checkbox",
    "radio",
    "slider",
    "file",
    "button",
    "link",
    "searchbox",
    "spinbutton",
}

LOGIN = {
    "nodes": [
        _node("e1", "textbox", "Tên đăng nhập", required=True, type="text"),
        _node("e2", "textbox", "Mật khẩu", required=True, type="password", maxlength=64),
        _node("e3", "button", "Đăng nhập"),
    ]
}

REGISTER = {
    "nodes": [
        _node(
            "r1",
            "textbox",
            "Email",
            required=True,
            type="email",
            pattern=r"^[^@\s]+@[^@\s]+$",
        ),
        _node("r2", "spinbutton", "Tuổi", type="number", maxlength=3),
        _node("r3", "combobox", "Quốc gia", options=["VN", "US", "JP"]),
        _node("r4", "checkbox", "Tôi đồng ý", required=True, type="checkbox"),
        _node("r5", "button", "Đăng ký"),
        _node("r6", "textbox", "Token ẩn", hidden=True, type="hidden"),
        _node("r7", "textbox", "Bí mật", hidden=False, display="none"),
    ]
}

SEARCH = {
    "nodes": [
        _node("s1", "searchbox", "Tìm kiếm", type="search", placeholder="Tìm kiếm"),
        _node("s2", "button", "Tìm"),
    ]
}

FORMS = {"/login": LOGIN, "/register": REGISTER, "/search": SEARCH}


def _elements(model):
    return _as_list(model, "elements")


def _by_name(elements):
    return {_get(element, "name"): element for element in elements}


def _visible_inputs(snapshot):
    """F-032 AC-5 / BR-4: ``hidden``, ``type=hidden``, ``display:none``,
    ``visibility:hidden`` and ``aria-hidden=true`` are not visible, so they are
    not inputs of the form model. Kept in one place so AC-1's count and AC-5's
    absence assertions cannot disagree (they did: r7 counted as visible).
    """
    out = []
    for node in snapshot["nodes"]:
        if node["role"] not in INTERACTIVE_ROLES:
            continue
        attributes = node.get("attributes") or {}
        if node.get("hidden") is True:
            continue
        if str(attributes.get("type") or "").strip().lower() == "hidden":
            continue
        if str(attributes.get("display") or "").strip().lower() == "none":
            continue
        if str(attributes.get("visibility") or "").strip().lower() in {"hidden", "collapse"}:
            continue
        if str(attributes.get("aria-hidden") or "").strip().lower() in {"true", "1"}:
            continue
        out.append(node)
    return out


#: Hand-derived from the three fixtures (AC-1 + AC-5), node order preserved:
#: r6 is ``type=hidden`` and r7 is ``display:none``, so neither appears here.
EXPECTED_VISIBLE_NAMES = {
    "/login": ["Tên đăng nhập", "Mật khẩu", "Đăng nhập"],
    "/register": ["Email", "Tuổi", "Quốc gia", "Tôi đồng ý", "Đăng ký"],
    "/search": ["Tìm kiếm", "Tìm"],
}


# --------------------------------------------------------------------------
# F-032 AC-1 .. AC-5
# --------------------------------------------------------------------------
def test_f032_ac1_every_visible_input_has_role_name_and_one_stable_locator():
    for path, snapshot in FORMS.items():
        elements = _elements(_build("http://fixture" + path, snapshot))
        visible = _visible_inputs(snapshot)
        # Independent oracle beside the derived count: the visible names, by hand.
        assert [_get(element, "name") for element in elements] == EXPECTED_VISIBLE_NAMES[path], path
        assert len(elements) == len(visible), (path, len(elements), len(visible))

        for element in elements:
            assert _get(element, "role"), element
            assert _get(element, "name"), element
            locators = _as_list(element, "locators")
            assert any(_get(loc, "stable") is True for loc in locators), element


def test_f032_ac2_constraints_are_extracted_per_field_without_cross_assignment():
    elements = _by_name(_elements(_build("http://fixture/register", REGISTER)))
    email, age = elements["Email"], elements["Tuổi"]
    country, agree = elements["Quốc gia"], elements["Tôi đồng ý"]

    assert _get(email, "required") is True
    assert _get(email, "input_type") == "email"
    assert _get(email, "pattern") == r"^[^@\s]+@[^@\s]+$"
    assert _get(email, "maxlength") is None

    assert _get(age, "maxlength") == 3
    assert _get(age, "pattern") is None

    assert _get(country, "options") == ["VN", "US", "JP"]
    assert _get(agree, "required") is True
    assert _get(agree, "input_type") == "checkbox"


def test_f032_ac3_shared_role_and_name_flags_both_elements_ambiguous():
    snapshot = {
        "nodes": [
            _node("a1", "textbox", "Mã"),
            _node("a2", "textbox", "Mã"),
            _node("a3", "button", "Gửi"),
        ]
    }
    elements = _elements(_build("http://fixture/ambiguous", snapshot))
    ambiguous = [element for element in elements if _get(element, "name") == "Mã"]

    assert len(ambiguous) == 2
    for element in ambiguous:
        assert _get(element, "ambiguous") is True, element
        assert _get(element, "review_flag") is True, element
        assert not any(_get(loc, "stable") for loc in _as_list(element, "locators")), element


def test_f032_ac4_a_stable_locator_survives_a_re_render_of_the_same_field():
    rerendered = {
        "nodes": [
            _node("x9", "textbox", "Tên đăng nhập", required=True, type="text"),
            _node("x8", "textbox", "Mật khẩu", required=True, type="password", maxlength=64),
            _node("x7", "button", "Đăng nhập"),
        ]
    }
    # Build against the reload snapshot: stability must be earned by re-resolving
    # in the re-render, not granted because no reload was supplied (code review).
    first = _by_name(
        _elements(_build_with_reload("http://fixture/login", LOGIN, rerendered))
    )["Tên đăng nhập"]
    second = _by_name(_elements(_build("http://fixture/login", rerendered)))["Tên đăng nhập"]

    first_loc = next(loc for loc in _as_list(first, "locators") if _get(loc, "stable"))
    second_loc = next(loc for loc in _as_list(second, "locators") if _get(loc, "stable"))

    assert _get(first_loc, "strategy") == "role"
    assert (_get(first_loc, "strategy"), _get(first_loc, "value")) == (
        _get(second_loc, "strategy"),
        _get(second_loc, "value"),
    )
    assert _get(first_loc, "unique") is True
    assert _get(second_loc, "unique") is True
    assert "Tên đăng nhập" in _get(first_loc, "value")

    # Negative control (evidence audit C7): re-resolution must discriminate. If the
    # re-rendered page no longer carries the field, no locator may stay stable —
    # otherwise an implementation that ignores reload_nodes would pass this node.
    disappeared = {
        "nodes": [
            _node("y1", "textbox", "Tên tài khoản"),
            _node("y2", "button", "Đăng nhập"),
        ]
    }
    withdrawn = _by_name(
        _elements(_build_with_reload("http://fixture/login", LOGIN, disappeared))
    )["Tên đăng nhập"]
    assert not any(_get(loc, "stable") for loc in _as_list(withdrawn, "locators")), withdrawn


def test_f032_ac5_hidden_inputs_are_excluded_and_an_empty_page_is_an_empty_model():
    register = _by_name(_elements(_build("http://fixture/register", REGISTER)))
    assert "Token ẩn" not in register, "type=hidden must not enter the model"
    assert "Bí mật" not in register, "display:none must not enter the model"

    empty = _build("http://fixture/blank", {"nodes": []})
    assert _elements(empty) == []
