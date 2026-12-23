"""M-032 / F-109 wave-1 acceptance oracles — shared Assertion library (AC-7..AC-12).

Aligned with design DR-2: `app/generator/assertions.py` holds one
`ASSERTION_RENDERERS[(family, kind)]` table plus `validate_expected` and typed
refusals `AssertionUnsupportedError`/`AssertionValueError`; family-parameterised
`assert_no_injected_nodes(tree, allowed_imports=...)`; pure `_json_path`; and
the `classify_then_assertion` grammar (`equals:`/`contains:`/`regex:`/
`visible:`, `count=`/`status_code=`/`status=`/`json_path=<path> == <value>`).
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
BROWSER_KINDS = {"visible", "text", "url", "equals", "contains", "regex", "count"}
API_KINDS = {
    "status",
    "status_code",
    "equals",
    "contains",
    "regex",
    "json_path",
    "count",
    "schema",
}
BROWSER_IMPORTS = {"pytest", "playwright", "pages", "re"}
API_IMPORTS = {"os", "httpx", "re"}


def _module(name: str) -> Any:
    return importlib.import_module(name)


def _schema() -> Any:
    return _module("app.schemas.test_artifact")


def _pom() -> Any:
    return _module("app.browser.pom_codegen")


def _api() -> Any:
    return _module("app.generator.api_test")


def _assertions_mod() -> Any:
    spec = importlib.util.find_spec("app.generator.assertions")
    assert spec is not None, "app/generator/assertions.py is missing (design DR-2)"
    return importlib.import_module("app.generator.assertions")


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


def _import_roots(source: str) -> set[str]:
    tree = ast.parse(source)
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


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
# AC-8: single table in app/generator/assertions.py, typed refusals, 0 lines
# ---------------------------------------------------------------------------
def test_ac8_shared_library_is_single_seam_and_validates_expected():
    assertions_mod = _assertions_mod()
    pom = _pom()
    api = _api()

    assert Path(assertions_mod.__file__).name == "assertions.py"
    table = assertions_mod.ASSERTION_RENDERERS
    browser_keys = {kind for family, kind in table if family == "browser"}
    api_keys = {kind for family, kind in table if family == "api"}
    assert BROWSER_KINDS <= browser_keys, sorted(browser_keys)
    assert API_KINDS <= api_keys, sorted(api_keys)
    assert not browser_keys & {"status", "status_code", "json_path", "schema"}
    assert not api_keys & {"visible", "url"}

    assert "app.generator.assertions" in _imports_from_generator("app.browser.pom_codegen")
    assert "app.generator.assertions" in _imports_from_generator("app.generator.api_test")

    Unsupported = assertions_mod.AssertionUnsupportedError
    ValueErrorTyped = assertions_mod.AssertionValueError
    assert issubclass(Unsupported, ValueError) and issubclass(ValueErrorTyped, ValueError)

    browser_bad_expected = (
        ("count", "-1"),
        ("count", "abc"),
        ("regex", "("),
        ("regex", "a" * 1025),
    )
    api_bad_expected = browser_bad_expected + (
        ("status_code", "99"),
        ("status_code", "600"),
        ("status", "not-a-code"),
        ("json_path", "__class__"),
        ("json_path", ".".join(["a"] * 17)),
    )
    for kind, expected in browser_bad_expected:
        raw = {"kind": kind, "target": "Total", "expected": expected}
        with pytest.raises(ValueErrorTyped) as excinfo:
            pom.generate_test_file(
                "TC-M032-BAD",
                "Bad",
                "M032Page",
                "m032_page",
                steps=["mở trang"],
                assertions=[raw],
            )
        assert getattr(excinfo.value, "code") == "assertion_expected_invalid"
        assert getattr(excinfo.value, "kind") == kind
        assert getattr(excinfo.value, "family") == "browser"
    for kind, expected in api_bad_expected:
        raw = {"kind": kind, "target": "x", "expected": expected}
        with pytest.raises(ValueErrorTyped) as excinfo:
            api.render_api_test_file(_api_op([raw]))
        assert getattr(excinfo.value, "code") == "assertion_expected_invalid"
        assert getattr(excinfo.value, "kind") == kind
        assert getattr(excinfo.value, "family") == "api"

    validate_expected = assertions_mod.validate_expected
    validate_expected("count", "0")
    validate_expected("status_code", "100")
    validate_expected("status_code", "599")
    validate_expected("regex", "a" * 1024)
    validate_expected("json_path", ".".join(["a"] * 16))
    for kind, expected in (
        ("count", "-1"),
        ("status_code", "99"),
        ("status_code", "600"),
        ("regex", "("),
        ("regex", "a" * 1025),
        ("json_path", "a.__class__"),
        ("json_path", ".".join(["a"] * 17)),
    ):
        with pytest.raises(ValueErrorTyped):
            validate_expected(kind, expected)

    for kind, expected in (
        ("status", "200"),
        ("status_code", "200"),
        ("json_path", "data.id"),
        ("schema", "{}"),
    ):
        with pytest.raises(Unsupported) as excinfo:
            pom.generate_test_file(
                "TC-M032-WRONG-TARGET",
                "Wrong target",
                "M032Page",
                "m032_page",
                steps=["mở trang"],
                assertions=[{"kind": kind, "target": "x", "expected": expected}],
            )
        assert getattr(excinfo.value, "code") == "assertion_kind_unsupported_for_target"
        assert getattr(excinfo.value, "kind") == kind
        assert getattr(excinfo.value, "family") == "browser"

    for kind, expected in (("visible", "ok"), ("url", "https://x.test/")):
        with pytest.raises(Unsupported) as excinfo:
            api.render_api_test_file(
                _api_op([{"kind": kind, "target": "x", "expected": expected}])
            )
        assert getattr(excinfo.value, "code") == "assertion_kind_unsupported_for_target"
        assert getattr(excinfo.value, "kind") == kind
        assert getattr(excinfo.value, "family") == "api"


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
        pom.assert_no_injected_nodes(tree, allowed_imports=BROWSER_IMPORTS)
        assert _import_roots(source) <= BROWSER_IMPORTS, _import_roots(source)
        return source

    visible_src = render(_assertion("visible", "Submit", "shown"))
    assert "is_visible()" in visible_src and "Submit" in visible_src

    equals_src = render(_assertion("equals", "Total", "100"))
    assert "inner_text()" in equals_src and "== '100'" in equals_src

    text_src = render(_assertion("text", "Total", "100"))
    assert "inner_text()" in text_src and "== '100'" in text_src
    assert "import re" not in text_src

    contains_src = render(_assertion("contains", "Total", "100"))
    assert "'100' in " in contains_src and "inner_text()" in contains_src

    regex_src = render(_assertion("regex", "Total", r"^1\d+$"))
    assert "import re" in regex_src
    assert "re.search(" in regex_src and "is not None" in regex_src
    assert "inner_text()" in regex_src

    count_src = render(_assertion("count", "Item", "3"))
    assert ".count() == 3" in count_src

    url_src = render(_assertion("url", "page", "https://x.test/done"))
    assert "pom.page.url == 'https://x.test/done'" in url_src

    bound = pom.assertion_line({"kind": "bound_visible", "locator": "role_login"})
    assert bound == "assert pom.role_login.is_visible()"

    hostile_expected = 'he said "ok"\n    import os'
    for kind, target in (
        ("equals", "Total"),
        ("contains", "Total"),
        ("regex", "Total"),
        ("url", "page"),
    ):
        source = render(_assertion(kind, target, hostile_expected))
        tree = ast.parse(source)
        assert not any(
            isinstance(node, ast.Name) and node.id == "os" for node in ast.walk(tree)
        )
        assert "\n    import os" not in source
    hostile_target = "x' + __import__('os').system('x') #"
    for kind in ("equals", "visible", "count"):
        expected = "3" if kind == "count" else "ok"
        source = render(_assertion(kind, hostile_target, expected))
        tree = ast.parse(source)
        assert not any(
            isinstance(node, ast.Name) and node.id == "os" for node in ast.walk(tree)
        )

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
# AC-10: API codegen kind matrix, pure _json_path, node check, determinism
# ---------------------------------------------------------------------------
def test_ac10_api_codegen_kind_matrix_and_rejections():
    api = _api()
    pom = _pom()
    assertions_mod = _assertions_mod()
    ValueErrorTyped = assertions_mod.AssertionValueError

    def render(kind: str, target: str, expected: str, **op_overrides: Any) -> str:
        op = _api_op(
            [_assertion(kind, target, expected).model_dump(mode="json")], **op_overrides
        )
        source = api.render_api_test_file(op)
        tree = ast.parse(source)
        pom.assert_no_injected_nodes(tree, allowed_imports=API_IMPORTS)
        assert _import_roots(source) <= API_IMPORTS, _import_roots(source)
        for forbidden in ("eval(", "exec(", "getattr(", "__import__("):
            assert forbidden not in source, (forbidden, source)
        return source

    status_code_src = render("status_code", "GET /items", "201")
    assert "status_code == 201" in status_code_src
    assert "import re" not in status_code_src
    assert "def _json_path(" not in status_code_src
    status_src = render("status", "GET /items", "201")
    assert "status_code == 201" in status_src

    json_path_src = render("json_path", "data.id", "42")
    assert "_json_path(payload, 'data.id') == '42'" in json_path_src
    assert json_path_src.count("def _json_path(") == 1
    assert not any(
        isinstance(node, ast.Name) and node.id in {"eval", "exec", "getattr", "__import__"}
        for node in ast.walk(ast.parse(json_path_src))
    )

    schema_expected = '{"type": "object", "required": ["id"]}'
    schema_src = render("schema", "payload", schema_expected)
    assert any(
        "id" in line and "payload" in line for line in _assert_lines(schema_src)
    ), schema_src

    equals_src = render("equals", "body", "ok")
    assert any(
        "response.text == 'ok'" in line for line in _assert_lines(equals_src)
    ), equals_src

    contains_src = render("contains", "body", "ok")
    assert any(
        "'ok' in response.text" in line for line in _assert_lines(contains_src)
    ), contains_src

    regex_src = render("regex", "body", "^ok$")
    assert "import re" in regex_src
    assert any(
        "re.search(" in line and "response.text" in line and "is not None" in line
        for line in _assert_lines(regex_src)
    ), regex_src

    count_src = render("count", "items", "2")
    assert "len(_json_path(payload, 'items')) == 2" in count_src
    assert count_src.count("def _json_path(") == 1

    for source in (status_code_src, json_path_src, equals_src):
        assert "QA_API_BASE_URL" in source and "os.environ" in source

    hostile_expected = 'ok\'\n    import os #'
    for kind in ("equals", "contains", "regex"):
        source = render(kind, "body", hostile_expected)
        assert "\n    import os" not in source
    with pytest.raises(ValueErrorTyped):
        api.render_api_test_file(
            _api_op(
                [
                    {
                        "kind": "json_path",
                        "target": "data.__class__",
                        "expected": "x",
                    }
                ]
            )
        )

    op = _api_op(
        [_assertion("status_code", "GET /items", "201").model_dump(mode="json")]
    )
    model = {"api_ops": [op]}
    first = api.generate_api_tests(model).cases[0].source
    second = api.generate_api_tests(model).cases[0].source
    assert first == second == api.render_api_test_file(op)


# ---------------------------------------------------------------------------
# AC-11: pure classifier keeps legacy URL and emits new kinds on DR-2 hints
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
    assert hasattr(case, "classify_then_assertion"), (
        "AC-11/DR-2 pins the pure classifier classify_then_assertion(then_step, trace)"
    )
    legacy_cases = case.generate_cases(docs, model)
    legacy_kinds = {str(a.kind) for c in legacy_cases.cases for a in c.assertions}
    assert legacy_kinds, "legacy flow docs must still yield cases"
    assert legacy_kinds <= {"url", "text"}, f"new kind leaked into legacy flow: {legacy_kinds}"
    assert "url" in legacy_kinds, "flow edge URL must stay kind 'url'"

    hints = (
        ("equals:Welcome", "equals", "Welcome"),
        ("contains:hello", "contains", "hello"),
        ("visible:Shown", "visible", None),
        ("regex:^ok$", "regex", "^ok$"),
        ("count=3", "count", "3"),
        ("status_code=200", "status_code", "200"),
        ("status=201", "status", "201"),
    )
    for hint, expected_kind, expected_value in hints:
        doc = _single_then_doc(docs, hint)
        assertions = _assertions_for(doc, model)
        kinds = {str(a.kind) for a in assertions}
        assert kinds == {expected_kind}, f"hint {hint!r} produced {kinds}"
        if expected_value is not None:
            values = {str(a.expected) for a in assertions}
            assert values == {expected_value}, f"hint {hint!r} produced {values}"

    json_doc = _single_then_doc(docs, "json_path=data.id == 42")
    json_assertions = _assertions_for(json_doc, model)
    assert {str(a.kind) for a in json_assertions} == {"json_path"}
    assert {str(a.target) for a in json_assertions} == {"data.id"}
    assert {str(a.expected) for a in json_assertions} == {"42"}

    malformed_doc = _single_then_doc(docs, "count=abc")
    try:
        malformed = _assertions_for(malformed_doc, model)
    except ValidationError:
        pass  # typed schema refusal also keeps 0 lines/code
    else:
        assert {str(a.kind) for a in malformed} == {"count"}, (
            "malformed reserved hint must keep its kind for typed render refusal"
        )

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
# AC-12: app/generator stays pure (no network / DB / clock imports)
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
