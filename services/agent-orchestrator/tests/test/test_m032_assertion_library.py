"""M-032 / F-109 wave-1 acceptance oracles — shared Assertion library (AC-7..AC-12).

Two independent oracles per critical criterion: the schema/kind contract on
``Assertion``/``AssertionKind`` and the rendered bytes of both codegens (browser
``pom_codegen`` and API ``api_test``), plus an AST discovery check that both
consumers import one shared module under ``app.generator``.

Assumption (OD-4, designer-owned, recorded in the wave-1 QA report): the shared
assertion library is a module inside ``app/generator`` imported by both
codegens; API assertions ride on ``api_op["assertions"]`` as a list of
``{kind, target, expected}``; the explicit case.py hint is
``<kind>:<value>`` in the Then step's ``expected`` field.
"""
from __future__ import annotations

import ast
import copy
import importlib
import importlib.util
import typing
from enum import Enum
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

OLD_KINDS = {"visible", "text", "url", "status", "schema"}
NEW_KINDS = {"equals", "contains", "status_code", "json_path", "count", "regex"}
ALL_KINDS = OLD_KINDS | NEW_KINDS
VALID_EXPECTED = {"status": "200", "status_code": "200", "count": "3", "schema": "{}"}


def _module(name: str) -> Any:
    return importlib.import_module(name)


def _schema() -> Any:
    return _module("app.schemas.test_artifact")


def _pom() -> Any:
    return _module("app.browser.pom_codegen")


def _api() -> Any:
    return _module("app.generator.api_test")


def _api_op(assertions: list[dict[str, Any]], **overrides: Any) -> dict[str, Any]:
    op: dict[str, Any] = {
        "method": "GET",
        "path_template": "/items",
        "statuses": [200, 201],
        "response_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {"type": "integer"},
                "items": {"type": "array"},
            },
        },
        "assertions": list(assertions),
    }
    op.update(overrides)
    return op


def _assertion(kind: str, target: str, expected: str) -> Any:
    return _schema().Assertion(kind=kind, target=target, expected=expected)


def _assert_lines(source: str) -> list[str]:
    tree = ast.parse(source)
    return [
        ast.get_source_segment(source, node) or ast.unparse(node)
        for node in ast.walk(tree)
        if isinstance(node, ast.Assert)
    ]


def _kind_values(annotation: Any) -> set[str]:
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        return {str(member.value) for member in annotation}
    return {str(arg) for arg in typing.get_args(annotation)}


def _imports_from_generator(module_name: str) -> set[str]:
    module = _module(module_name)
    path = Path(module.__file__)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith("app.generator."):
                found.add(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("app.generator."):
                    found.add(alias.name)
    return found


def _shared_generator_modules() -> set[str]:
    return _imports_from_generator("app.browser.pom_codegen") & _imports_from_generator(
        "app.generator.api_test"
    )


# ---------------------------------------------------------------------------
# AC-7: AssertionKind 11 values, typed validation, legacy payload round trip
# ---------------------------------------------------------------------------
def test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips():
    schema = _schema()
    Assertion = schema.Assertion

    kinds = _kind_values(schema.AssertionKind)
    assert kinds == ALL_KINDS, f"expected {sorted(ALL_KINDS)}, got {sorted(kinds)}"
    assert set(Assertion.model_fields) == {"kind", "target", "expected"}

    for kind in sorted(ALL_KINDS):
        assertion = Assertion(
            kind=kind, target="trace:1", expected=VALID_EXPECTED.get(kind, "value")
        )
        assert assertion.kind == kind

    bad_assertions = (
        {"kind": "unknown_kind", "target": "x", "expected": "y"},
        {"kind": "visible", "target": "   ", "expected": "y"},
        {"kind": "visible", "target": "x", "expected": "   "},
    )
    for payload in bad_assertions:
        with pytest.raises(ValidationError):
            Assertion(**payload)

    legacy_assertions = [
        {"kind": "visible", "target": "flow:login", "expected": "hiện"},
        {"kind": "text", "target": "flow:login#text", "expected": "Xin chào"},
        {"kind": "url", "target": "flow:login", "expected": "https://x.test/home"},
        {"kind": "status", "target": "GET /users", "expected": "200"},
        {"kind": "schema", "target": "payload", "expected": "{}"},
    ]
    payload = {
        "case_id": "case_legacy_1",
        "title": "Legacy",
        "objective": "prove stored payload compatibility",
        "test_type": "functional",
        "priority": "High",
        "steps": [
            {"step_no": 1, "action": "mở", "input_data": "", "expected_result": "ok"}
        ],
        "requirement_ref": "flow:login",
        "assertions": legacy_assertions,
        "case_key": "b" * 64,
    }
    case = schema.TestCaseArtifact.model_validate(payload)
    assert case.case_key == "b" * 64
    dumped = case.model_dump(mode="json")
    assert dumped["assertions"] == legacy_assertions
    assert dumped["case_key"] == "b" * 64
    assert schema.TestCaseArtifact.model_validate(dumped).model_dump(mode="json") == dumped


# ---------------------------------------------------------------------------
# AC-8: one shared mapping table, typed rejection, 0 lines on refusal
# ---------------------------------------------------------------------------
def test_ac8_shared_library_is_single_seam_and_validates_expected():
    shared = _shared_generator_modules()
    assert shared, (
        "no module under app.generator is imported by both app.browser.pom_codegen"
        " and app.generator.api_test (AC-8 shared assertion library)"
    )
    pom = _pom()
    api = _api()

    bad_expected = (
        ("count", "-1"),
        ("count", "abc"),
        ("status_code", "99"),
        ("status_code", "600"),
        ("status", "not-a-code"),
        ("regex", "("),
    )
    for kind, expected in bad_expected:
        raw = {"kind": kind, "target": "x", "expected": expected}
        with pytest.raises(ValueError):
            pom.generate_test_file(
                "TC-M032-BAD",
                "Bad",
                "M032Page",
                "m032_page",
                steps=["mở trang"],
                assertions=[raw],
            )
        with pytest.raises(ValueError):
            api.render_api_test_file(_api_op([raw]))

    for kind, expected in (
        ("status", "200"),
        ("status_code", "200"),
        ("json_path", "data.id"),
        ("schema", "{}"),
    ):
        with pytest.raises(ValueError):
            pom.generate_test_file(
                "TC-M032-WRONG-TARGET",
                "Wrong target",
                "M032Page",
                "m032_page",
                steps=["mở trang"],
                assertions=[{"kind": kind, "target": "x", "expected": expected}],
            )

    for kind, expected in (("visible", "ok"), ("url", "https://x.test/")):
        with pytest.raises(ValueError):
            api.render_api_test_file(
                _api_op([{"kind": kind, "target": "x", "expected": expected}])
            )


# ---------------------------------------------------------------------------
# AC-9: browser codegen kind matrix, BOUND script, escaping and determinism
# ---------------------------------------------------------------------------
def test_ac9_browser_codegen_kind_matrix_and_bounds():
    pom = _pom()
    script = _module("app.generator.script")

    def render(assertion: Any, case_id: str = "TC-M032-B1") -> str:
        source = pom.generate_test_file(
            case_id,
            "Checkout",
            "CheckoutPage",
            "checkout_page",
            steps=["mở giỏ hàng"],
            assertions=[assertion],
        )
        assert "pytest.skip" not in source
        tree = ast.parse(source)
        pom.assert_no_injected_nodes(tree)
        return source

    visible_src = render(_assertion("visible", "Submit", "shown"))
    assert "is_visible()" in visible_src and "Submit" in visible_src

    equals_src = render(_assertion("equals", "Total", "100"))
    assert "inner_text()" in equals_src and "== '100'" in equals_src

    text_src = render(_assertion("text", "Total", "100"))
    assert "inner_text()" in text_src and "== '100'" in text_src

    contains_src = render(_assertion("contains", "Total", "100"))
    assert "'100' in " in contains_src and "inner_text()" in contains_src

    regex_src = render(_assertion("regex", "Total", r"^1\d+$"))
    assert "re.search" in regex_src and "inner_text()" in regex_src

    count_src = render(_assertion("count", "Item", "3"))
    assert ".count() == 3" in count_src

    url_src = render(_assertion("url", "page", "https://x.test/done"))
    assert "pom.page.url == 'https://x.test/done'" in url_src

    bound = pom.assertion_line({"kind": "bound_visible", "locator": "role_login"})
    assert bound == "assert pom.role_login.is_visible()"

    escaped = render(_assertion("equals", "Total", 'he said "ok"\nnext'))
    assert "\n    import os" not in escaped

    case = _schema().TestCaseArtifact(
        case_id="TC-M032-B2",
        title="Checkout",
        objective="prove bound script",
        test_type="functional",
        priority="High",
        steps=[
            {"step_no": 1, "action": "mở giỏ hàng", "input_data": "", "expected_result": "ok"}
        ],
        requirement_ref="flow:checkout",
        assertions=[_assertion("equals", "Total", "10")],
        case_key="c" * 64,
    )
    first = script.generate_test_source(
        case, page_class="CheckoutPage", page_module="checkout_page"
    )
    again = script.generate_test_source(
        case, page_class="CheckoutPage", page_module="checkout_page"
    )
    assert first == again, "same case must render identical bytes"
    assert "pytest.skip" not in first
    assert "inner_text()" in first and "== '10'" in first
    asserts = [n for n in ast.walk(ast.parse(first)) if isinstance(n, ast.Assert)]
    assert len(asserts) >= 1


# ---------------------------------------------------------------------------
# AC-10: API codegen kind matrix, base URL env, determinism
# ---------------------------------------------------------------------------
def test_ac10_api_codegen_kind_matrix_and_rejections():
    api = _api()

    def render(kind: str, target: str, expected: str, **op_overrides: Any) -> str:
        op = _api_op(
            [_assertion(kind, target, expected).model_dump(mode="json")], **op_overrides
        )
        source = api.render_api_test_file(op)
        ast.parse(source)
        return source

    status_code_src = render("status_code", "GET /items", "201")
    assert any(
        "status_code" in line and "201" in line for line in _assert_lines(status_code_src)
    ), status_code_src
    status_src = render("status", "GET /items", "201")
    assert any(
        "status_code" in line and "201" in line for line in _assert_lines(status_src)
    ), status_src

    json_path_src = render("json_path", "data.id", "42")
    assert any(
        "data.id" in line and "42" in line for line in _assert_lines(json_path_src)
    ), json_path_src

    schema_src = render("schema", "payload", "{}")
    assert any(
        "id" in line and "payload" in line for line in _assert_lines(schema_src)
    ), schema_src

    equals_src = render("equals", "body", "ok")
    assert any(
        "==" in line and "ok" in line for line in _assert_lines(equals_src)
    ), equals_src

    contains_src = render("contains", "body", "ok")
    assert any(
        " in " in line and "ok" in line for line in _assert_lines(contains_src)
    ), contains_src

    regex_src = render("regex", "body", "^ok$")
    assert any(
        "search" in line and "^ok$" in line for line in _assert_lines(regex_src)
    ), regex_src

    count_src = render("count", "items", "2")
    assert any(
        "len(" in line and "items" in line and "2" in line
        for line in _assert_lines(count_src)
    ), count_src

    for source in (status_code_src, json_path_src, equals_src):
        assert "QA_API_BASE_URL" in source and "os.environ" in source

    op = _api_op(
        [_assertion("status_code", "GET /items", "201").model_dump(mode="json")]
    )
    model = {"api_ops": [op]}
    first = api.generate_api_tests(model).cases[0].source
    second = api.generate_api_tests(model).cases[0].source
    assert first == second == api.render_api_test_file(op)


# ---------------------------------------------------------------------------
# AC-11: pure classifier keeps legacy URL and emits 7 source kinds on hints
# ---------------------------------------------------------------------------
def _flow_docs() -> tuple[dict[str, Any], list[Any]]:
    fixtures = _module("tests.test.generator_fixtures")
    scenario = _module("app.generator.scenario")
    model = fixtures.build_site_model(flows=1)
    docs = [scenario.generate_scenarios(flow, model) for flow in model["flows"]]
    return model, docs


def _single_then_doc(docs: list[Any], expected_text: str) -> Any:
    doc = copy.deepcopy(docs[0])
    scenario = doc.scenarios[0]
    thens = [step for step in scenario.steps if str(step.keyword) == "Then"]
    assert thens, "fixture doc must carry a Then step"
    kept = thens[0]
    kept.expected = expected_text
    scenario.steps = [
        step for step in scenario.steps if str(step.keyword) != "Then" or step is kept
    ]
    return doc


def _assertions_for(doc: Any, model: dict[str, Any]) -> list[Any]:
    case = _module("app.generator.case")
    case_set = case.generate_cases([doc], model)
    assertions = [a for c in case_set.cases for a in c.assertions]
    assert assertions, "a Then step must produce at least one assertion"
    return assertions


def test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds():
    model, docs = _flow_docs()
    case = _module("app.generator.case")
    legacy_cases = case.generate_cases(docs, model)
    legacy_kinds = {str(a.kind) for c in legacy_cases.cases for a in c.assertions}
    assert legacy_kinds, "legacy flow docs must still yield cases"
    assert legacy_kinds <= {"url", "text"}, f"new kind leaked into legacy flow: {legacy_kinds}"
    assert "url" in legacy_kinds, "flow edge URL must stay kind 'url'"

    hints = (
        ("equals:Welcome", "equals", "Welcome"),
        ("contains:hello", "contains", "hello"),
        ("visible:shown", "visible", None),
        ("regex:^ok$", "regex", "^ok$"),
        ("count:3", "count", "3"),
        ("status_code:200", "status_code", "200"),
    )
    for hint, expected_kind, expected_value in hints:
        doc = _single_then_doc(docs, hint)
        assertions = _assertions_for(doc, model)
        kinds = {str(a.kind) for a in assertions}
        assert kinds == {expected_kind}, f"hint {hint!r} produced {kinds}"
        if expected_value is not None:
            values = {str(a.expected) for a in assertions}
            assert values == {expected_value}, f"hint {hint!r} produced {values}"

    json_doc = _single_then_doc(docs, "json_path:data.id=42")
    json_assertions = _assertions_for(json_doc, model)
    assert {str(a.kind) for a in json_assertions} == {"json_path"}
    joined = " ".join(str(a.target) + " " + str(a.expected) for a in json_assertions)
    assert "data.id" in joined and "42" in joined, joined

    first_doc = _single_then_doc(docs, "equals:Welcome")
    first_run = _assertions_for(first_doc, model)
    second_run = _assertions_for(_single_then_doc(docs, "equals:Welcome"), model)
    assert [a.model_dump(mode="json") for a in first_run] == [
        a.model_dump(mode="json") for a in second_run
    ], "same input must produce identical assertion payloads"

    no_then = copy.deepcopy(docs[0])
    for sc in no_then.scenarios:
        sc.steps = [step for step in sc.steps if str(step.keyword) != "Then"]
    rejected = list(case.generate_cases([no_then], model).rejected)
    assert any(str(r.code) == "no_assertion" for r in rejected), rejected


# ---------------------------------------------------------------------------
# AC-12: app/generator stays pure (no network / DB imports)
# ---------------------------------------------------------------------------
def test_ac12_generator_package_stays_deterministic_no_network_or_db():
    spec = importlib.util.find_spec("app.generator")
    assert spec is not None and spec.submodule_search_locations
    root = Path(next(iter(spec.submodule_search_locations)))
    forbidden = {"socket", "sqlite3", "httpx", "requests", "urllib", "http"}
    scanned = sorted(root.rglob("*.py"))
    assert scanned
    for path in scanned:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            roots: list[str] = []
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots = [node.module.split(".")[0]]
            for root_name in roots:
                assert root_name not in forbidden, (path, root_name)
