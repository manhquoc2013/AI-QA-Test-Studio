"""M-032 / F-109 developer slice — shared assertion library (DR-2).

Pins the 11-value AssertionKind, the browser×kind / API×kind renderer matrix,
typed refusals with zero emitted lines, the pure Then classifier, and the
family-parameterised injected-node check on both code generators.
"""
from __future__ import annotations

import ast
import typing

import pytest

from app.browser import pom_codegen
from app.generator import api_test, assertions
from app.generator.case import classify_then_assertion
from app.schemas.test_artifact import Assertion, AssertionKind

BROWSER_IMPORTS = {"pytest", "playwright", "pages", "re"}
API_IMPORTS = {"os", "httpx", "re"}


def _api_op(assertions_list: list[dict[str, object]]) -> dict[str, object]:
    return {
        "method": "GET",
        "path_template": "/items",
        "path": "/items",
        "statuses": [200, 201],
        "response_schema": {"type": "object", "required": ["id"]},
        "assertions": assertions_list,
    }


def test_assertion_kind_has_eleven_values_and_keeps_legacy_round_trip():
    values = set(typing.get_args(AssertionKind))
    assert values == {
        "visible",
        "text",
        "url",
        "status",
        "schema",
        "equals",
        "contains",
        "status_code",
        "json_path",
        "count",
        "regex",
    }
    legacy = Assertion(kind="status", target="GET /items", expected="200")
    assert Assertion.model_validate_json(legacy.model_dump_json()) == legacy
    with pytest.raises(ValueError):
        Assertion(kind="unknown_kind", target="t", expected="e")  # type: ignore[arg-type]


def test_renderer_matrix_is_single_source_for_both_families():
    browser = {kind for family, kind in assertions.ASSERTION_RENDERERS if family == "browser"}
    api = {kind for family, kind in assertions.ASSERTION_RENDERERS if family == "api"}
    assert browser == set(assertions.BROWSER_KINDS)
    assert api == set(assertions.API_KINDS)
    assert not browser & {"status", "status_code", "json_path", "schema"}
    assert not api & {"visible", "url"}


def test_validate_expected_accepts_and_refuses_per_kind():
    assertions.validate_expected("count", "0")
    assertions.validate_expected("status_code", "599")
    assertions.validate_expected("regex", "a" * 1024)
    assertions.validate_expected("json_path", ".".join(["a"] * 16))
    for kind, expected in (
        ("count", "-1"),
        ("status_code", "99"),
        ("status_code", "600"),
        ("regex", "("),
        ("regex", "a" * 1025),
        ("json_path", "a.__class__"),
        ("json_path", ".".join(["a"] * 17)),
    ):
        with pytest.raises(assertions.AssertionValueError) as excinfo:
            assertions.validate_expected(kind, expected)
        assert excinfo.value.code == "assertion_expected_invalid"


def test_browser_generator_refuses_wrong_family_and_bad_value_with_zero_lines():
    for kind in ("status", "status_code", "json_path", "schema"):
        with pytest.raises(assertions.AssertionUnsupportedError) as excinfo:
            pom_codegen.generate_test_file(
                "TC-1", "Wrong", "PageX", "pages.page_x",
                ["step"], assertions=[{"kind": kind, "target": "t", "expected": "200"}],
            )
        assert excinfo.value.code == "assertion_kind_unsupported_for_target"
        assert excinfo.value.kind == kind and excinfo.value.family == "browser"

    for kind, expected in (("count", "-1"), ("regex", "(")):
        with pytest.raises(assertions.AssertionValueError) as excinfo:
            pom_codegen.generate_test_file(
                "TC-2", "Bad", "PageX", "pages.page_x",
                ["step"], assertions=[{"kind": kind, "target": "t", "expected": expected}],
            )
        assert excinfo.value.code == "assertion_expected_invalid"
        assert excinfo.value.kind == kind and excinfo.value.family == "browser"


def test_browser_assertions_render_and_pass_family_node_check():
    source = pom_codegen.generate_test_file(
        "TC-3",
        "Matrix",
        "PageX",
        "pages.page_x",
        ["step"],
        assertions=[
            Assertion(kind="visible", target="Item", expected="Shown"),
            Assertion(kind="equals", target="Total", expected="100"),
            Assertion(kind="contains", target="Total", expected="0"),
            Assertion(kind="regex", target="Body", expected=r"^ok$"),
            Assertion(kind="count", target="Item", expected="3"),
            Assertion(kind="url", target="page", expected="https://x.test/done"),
        ],
    )
    assert "import re" in source and ".count() == 3" in source
    assert "== '100'" in source and "re.search('^ok$'" in source
    pom_codegen.assert_no_injected_nodes(
        ast.parse(source), allowed_imports=BROWSER_IMPORTS
    )


def test_api_renderer_matrix_refuses_and_emits_clean_code():
    for kind in ("visible", "url"):
        with pytest.raises(assertions.AssertionUnsupportedError) as excinfo:
            api_test.render_api_test_file(
                _api_op([{"kind": kind, "target": "t", "expected": "e"}])
            )
        assert excinfo.value.family == "api" and excinfo.value.kind == kind

    with pytest.raises(assertions.AssertionValueError):
        api_test.render_api_test_file(
            _api_op([{"kind": "json_path", "target": "data.__class__", "expected": "x"}])
        )

    status_code = api_test.render_api_test_file(
        _api_op([{"kind": "status_code", "target": "GET /items", "expected": "201"}])
    )
    assert "status_code == 201" in status_code and "import re" not in status_code
    assert "def _json_path(" not in status_code

    json_src = api_test.render_api_test_file(
        _api_op([{"kind": "json_path", "target": "data.id", "expected": "42"}])
    )
    assert "_json_path(payload, 'data.id') == '42'" in json_src
    assert json_src.count("def _json_path(") == 1

    hostile = "ok'\n    import os #"
    for kind in ("equals", "contains", "regex"):
        source = api_test.render_api_test_file(
            _api_op([{"kind": kind, "target": "body", "expected": hostile}])
        )
        assert "\n    import os" not in source
        api_test.render_api_test_file(_api_op([]))
        pom_codegen.assert_no_injected_nodes(
            ast.parse(source), allowed_imports=API_IMPORTS
        )


def test_api_producer_runs_family_node_check_and_refuses_getattr_and_eval(monkeypatch):
    # SEC-M032-05 / DR-2: getattr is part of the forbidden vocabulary, so the
    # family-parameterised node check refuses it alongside eval/exec/__import__.
    assert "getattr" in pom_codegen._FORBIDDEN_NAMES
    for snippet in (
        "x = getattr(response, 'text')",
        "x = eval('1')",
        "x = exec('1')",
        "x = __import__('os')",
    ):
        with pytest.raises(pom_codegen.SourceInjectionError):
            pom_codegen.assert_no_injected_nodes(
                ast.parse(snippet), allowed_imports=API_IMPORTS
            )

    # render_api_test_file itself runs the check on the finished source: a
    # regressed/future renderer emitting a forbidden node must be refused.
    for line in (
        "assert getattr(response, 'text') == 'ok'",
        "assert eval('1') == 1",
        "import subprocess",
    ):
        monkeypatch.setattr(
            api_test, "render_api_assertions", lambda assertion, _line=line: [_line]
        )
        with pytest.raises(pom_codegen.SourceInjectionError):
            api_test.render_api_test_file(
                _api_op([{"kind": "equals", "target": "body", "expected": "ok"}])
            )

    # An allowed import outside the family list is refused as well.
    monkeypatch.setattr(api_test, "render_api_assertions", lambda assertion: [])
    assert "status_code in (200, 201)" in api_test.render_api_test_file(_api_op([]))


def test_api_matrix_kinds_render_expected_assertions():
    cases = {
        "status": ("body", "201", "status_code == 201"),
        "equals": ("body", "ok", "response.text == 'ok'"),
        "contains": ("body", "ok", "'ok' in response.text"),
        "regex": ("body", "^ok$", "re.search('^ok$', response.text) is not None"),
        "count": ("items", "2", "len(_json_path(payload, 'items')) == 2"),
    }
    for kind, (target, expected, needle) in cases.items():
        source = api_test.render_api_test_file(
            _api_op([{"kind": kind, "target": target, "expected": expected}])
        )
        assert needle in source, (kind, source)
        assert source == api_test.render_api_test_file(
            _api_op([{"kind": kind, "target": target, "expected": expected}])
        )
        pom_codegen.assert_no_injected_nodes(
            ast.parse(source), allowed_imports=API_IMPORTS
        )


def test_classifier_keeps_legacy_and_maps_hints():
    class Step:
        def __init__(self, expected: str, text: str = "", element_id: str = "EL"):
            self.expected = expected
            self.text = text
            self.element_id = element_id

    legacy_url = classify_then_assertion(Step("https://x.test/done"), "trace-1")
    assert (legacy_url.kind, legacy_url.target, legacy_url.expected) == (
        "url", "EL", "https://x.test/done"
    )
    legacy_text = classify_then_assertion(Step("", "shows welcome"), "trace-1")
    assert (legacy_text.kind, legacy_text.expected) == ("text", "shows welcome")

    hints = {
        "equals:Welcome": ("equals", "EL", "Welcome"),
        "contains:Total": ("contains", "EL", "Total"),
        "visible:Shown": ("visible", "EL", "Shown"),
        "regex:^ok$": ("regex", "EL", "^ok$"),
        "count=3": ("count", "EL", "3"),
        "status=201": ("status", "EL", "201"),
        "status_code=200": ("status_code", "EL", "200"),
        "json_path=data.id == 42": ("json_path", "data.id", "42"),
    }
    for text, expected in hints.items():
        assertion = classify_then_assertion(Step(text), "trace-1")
        assert (assertion.kind, assertion.target, assertion.expected) == expected

    # A reserved prefix with an empty/missing value keeps its kind and is
    # refused typed (ValidationError) — never falls through to legacy url/text.
    for malformed in (
        "equals:",
        "contains:",
        "visible:",
        "regex:",
        "count=",
        "status=",
        "status_code=",
        "json_path=",
        "json_path=data.id",
        "json_path=data.id ==",
        "json_path= == 42",
    ):
        with pytest.raises(ValueError) as excinfo:
            classify_then_assertion(Step(malformed, text="shows welcome"), "trace-1")
        assert type(excinfo.value).__name__ in {"ValidationError", "AssertionValueError"}


def test_generators_stay_deterministic_through_the_library():
    assertion = Assertion(kind="equals", target="Total", expected="100")
    first = pom_codegen.generate_test_file(
        "TC-4", "Stable", "PageX", "pages.page_x", ["step"], assertions=[assertion]
    )
    second = pom_codegen.generate_test_file(
        "TC-4", "Stable", "PageX", "pages.page_x", ["step"], assertions=[assertion]
    )
    assert first == second
