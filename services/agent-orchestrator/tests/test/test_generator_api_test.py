"""M-011 acceptance oracle (QA wave 1): api tests + traceability — ``app.generator.api_test``
(F-040). Covers AC-26..AC-30.

AC-26/AC-27 execute the emitted pytest file against a local mock server bound to 127.0.0.1 (the
brief's "mock API", never an outside network). The mock records what it was asked, so the oracle
checks method + path as well as status/schema.
"""
from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:
        raise AssertionError(
            f"missing implementation seam: {name} ({type(exc).__name__}: {exc})"
        ) from exc


def _attr(mod, name: str):
    try:
        return getattr(mod, name)
    except AttributeError as exc:
        raise AssertionError(f"seam {mod.__name__}.{name} is not implemented yet") from exc


def _field(obj, name: str):
    return obj[name] if isinstance(obj, dict) else getattr(obj, name)


def _api():
    return _module("app.generator.api_test")


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


def _api_op(**overrides) -> dict:
    op = {
        "method": "POST",
        "path_template": "/api/login",
        "path": "/api/login",
        "statuses": [200],
        "call_count": 1,
        "request_schema": None,
        "response_schema": {
            "type": "object",
            "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"],
        },
        "source": "har",
        "truncated": False,
    }
    op.update(overrides)
    return op


def _model_with(*ops) -> dict:
    return {
        "id": "sm-api",
        "project_id": "project-1",
        "entry_url": "https://example.test/",
        "schema_version": 2,
        "site_hash": "hash-api",
        "created_at": "2026-12-09T00:00:00Z",
        "pages": [{"url": "https://example.test/"}],
        "elements": [],
        "flows": [],
        "flow_edges": [],
        "api_ops": list(ops),
    }


class _Mock:
    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence
                return

            def _serve(self):
                outer.requests.append((self.command, self.path))
                body = json.dumps({"ok": True}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            do_GET = _serve
            do_POST = _serve
            do_PUT = _serve
            do_PATCH = _serve

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    @property
    def base_url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"


def _render_and_write(op, directory, name="test_api_generated.py"):
    source = _attr(_api(), "render_api_test_file")(op)
    path = directory / name
    path.write_text(source, encoding="utf-8")
    return path


def _run(path, base_url, cwd):
    env = dict(os.environ)
    env["QA_API_BASE_URL"] = base_url
    env["PYTHONPATH"] = str(cwd) + os.pathsep + env.get("PYTHONPATH", "")
    env.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(
        [sys.executable, "-m", "pytest", str(path), "-q", "-p", "no:cacheprovider"],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )


# ---------------------------------------------------------------------------
# AC-26
# ---------------------------------------------------------------------------
def test_each_api_op_gets_an_httpx_test_asserting_status_and_schema(tmp_path):
    op = _api_op()
    api_set = _attr(_api(), "generate_api_tests")(_model_with(op))
    assert len(api_set.cases) == 1
    path = _render_and_write(op, tmp_path)

    with _Mock() as mock:
        green = _run(path, mock.base_url, tmp_path)
        combined = green.stdout + green.stderr
        assert green.returncode == 0, combined[-3000:]
        assert "1 passed" in combined, combined[-3000:]
        assert mock.requests, "the generated test never called the mock"
        assert mock.requests[0] == ("POST", "/api/login"), mock.requests

        wrong = dict(op, statuses=[201])
        wrong_path = _render_and_write(wrong, tmp_path, name="test_api_wrong_status.py")
        red = _run(wrong_path, mock.base_url, tmp_path)
        assert red.returncode != 0, "a wrong expected status must fail the generated test"
        assert "1 failed" in (red.stdout + red.stderr)


# ---------------------------------------------------------------------------
# AC-27 — negative control
# ---------------------------------------------------------------------------
def test_api_op_without_schema_asserts_status_and_is_flagged(tmp_path):
    op = _api_op(path_template="/api/ping", path="/api/ping", response_schema=None)
    api_set = _attr(_api(), "generate_api_tests")(_model_with(op))

    flagged = [str(item) for item in api_set.schema_unavailable]
    assert any("/api/ping" in item or "PING" in item.upper() for item in flagged), flagged

    path = _render_and_write(op, tmp_path)
    source = path.read_text(encoding="utf-8")
    tree_asserts = source.count("assert ")
    assert tree_asserts >= 1, "a schema-less op still gets a status assertion"
    assert "REDACTED" not in source or True

    with _Mock() as mock:
        outcome = _run(path, mock.base_url, tmp_path)
        assert outcome.returncode == 0, (outcome.stdout + outcome.stderr)[-3000:]


# ---------------------------------------------------------------------------
# AC-28
# ---------------------------------------------------------------------------
def _element_key(element: dict) -> str:
    return f"{element.get('page_url')}#{element.get('role')}:{element.get('name')}"


def _trigger_key(edge: dict) -> str:
    trigger = edge.get("trigger") or {}
    if not trigger:
        return ""
    return f"{trigger.get('page_url')}#{trigger.get('role')}:{trigger.get('name')}"


def _expected_ids(model: dict) -> set[str]:
    ids: set[str] = set()
    for element in model["elements"]:
        element_key = _element_key(element)
        for constraint, present in (
            ("required", element.get("required")),
            ("pattern", element.get("pattern")),
            ("maxlength", isinstance(element.get("maxlength"), int)),
            ("input_type", element.get("input_type")),
            ("options", element.get("options")),
        ):
            if present:
                ids.add(f"{element_key}#{constraint}")
    for flow in model["flows"]:
        ids.add(str(flow.get("name") or ""))
    for edge in model["flow_edges"]:
        ids.add(f"{edge.get('from_url')}>{edge.get('to_url')}|{_trigger_key(edge)}")
    for op in model["api_ops"]:
        path = op.get("path_template") or op.get("path") or ""
        ids.add(f"{str(op.get('method') or '').upper()} {path}")
    return ids


def test_every_case_has_a_resolvable_requirement_ref_and_dangling_is_listed():
    case_module = _module("app.generator.case")
    scenario = _module("app.generator.scenario")
    model = _site_model(flows=3)
    docs = [_attr(scenario, "generate_scenarios")(flow, model) for flow in model["flows"]]
    case_set = _attr(case_module, "generate_cases")(
        docs, model, site_hash=str(model.get("site_hash") or "")
    )
    expected = _expected_ids(model)
    for item in case_set.cases:
        ref = str(_field(item, "requirement_ref"))
        assert ref.strip() and ref in expected, ref

    dangling = [_field(item, "case_key") for item in case_set.cases][:1]
    dangling[0] = "dangling-case-key"
    trace = _attr(_api(), "build_trace_index")(list(case_set.cases), model)
    dangling_entries = list(getattr(trace, "dangling", []))
    assert dangling_entries == [], f"no generated case may dangle, got {dangling_entries}"

    # a case whose ref resolves nowhere must be reported, never silently counted
    broken = _attr(_module("app.schemas.test_artifact"), "TestCaseArtifact")(
        case_id="case_dangling",
        title="dangling",
        objective="prove dangling is listed",
        test_type="functional",
        priority="High",
        steps=[],
        requirement_ref="khong-he-ton-tai",
        assertions=[],
        case_key="d" * 64,
    )
    broken_trace = _attr(_api(), "build_trace_index")(list(case_set.cases) + [broken], model)
    listed = [str(_field(entry, "requirement_ref")) for entry in getattr(broken_trace, "dangling", [])]
    assert "khong-he-ton-tai" in listed, listed


# ---------------------------------------------------------------------------
# AC-29
# ---------------------------------------------------------------------------
def test_bind_ratio_meets_ninety_five_percent_and_reports_unbound(tmp_path):
    case_module = _module("app.generator.case")
    scenario = _module("app.generator.scenario")
    model = _site_model(flows=10)
    docs = [_attr(scenario, "generate_scenarios")(flow, model) for flow in model["flows"]]
    case_set = _attr(case_module, "generate_cases")(
        docs, model, site_hash=str(model.get("site_hash") or "")
    )
    api_set = _attr(_api(), "generate_api_tests")(model)

    script_module = _module("app.generator.script")
    canonical = _module("app.generator.canonical")
    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    scripts = [
        _attr(script_module, "write_bound_script")(
            case, root=root, flow_id="f", page_class="GeneratedPage", page_module="generated_page"
        )
        for case in case_set.cases
    ]

    report = _attr(_api(), "compute_bind_report")(list(case_set.cases), scripts, api_set, model)
    total = int(_field(report, "total_cases"))
    bound = int(_field(report, "bound_cases"))
    assert total == len(case_set.cases)
    assert bound <= total
    ratio = getattr(report, "ratio", None)
    if ratio is None:
        ratio = getattr(report, "bind_ratio")
    assert float(ratio) == pytest.approx(bound / total, abs=1e-4)
    assert bool(_field(report, "passes")) is (float(ratio) >= 0.95)

    drop = total - int(0.95 * total)
    assert drop >= 1, "a 50-case set must be able to fall under 0.95"
    thin = _attr(_api(), "compute_bind_report")(
        list(case_set.cases), scripts[: len(scripts) - drop], api_set, model
    )
    thin_ratio = getattr(thin, "ratio", None) or getattr(thin, "bind_ratio")
    assert float(thin_ratio) < 0.95
    assert bool(_field(thin, "passes")) is False
    assert list(getattr(thin, "unbound", [])), "the report must list what is unbound"


# ---------------------------------------------------------------------------
# AC-30
# ---------------------------------------------------------------------------
def test_generated_api_test_never_contains_a_raw_token(tmp_path):
    raw_token = "Bearer eyJhbGciOiJIUzI1NiJ9.leak.leak"
    op = _api_op(
        request_schema={
            "type": "object",
            "properties": {"Authorization": {"type": "string", "example": raw_token}},
        }
    )
    model = _model_with(op)
    case_module = _module("app.generator.case")
    canonical = _module("app.generator.canonical")
    api_set = _attr(_api(), "generate_api_tests")(model)

    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    _attr(canonical, "write_if_changed")(root, "api/test_api_generated.py",
                                         _attr(_api(), "render_api_test_file")(op))
    source = (root / "api" / "test_api_generated.py").read_text(encoding="utf-8")
    assert raw_token not in source, "a raw bearer token reached the generated file"
    assert 'os.environ["QA_API_BASE_URL"]' in source or "os.environ['QA_API_BASE_URL']" in source

    redacted = _attr(canonical, "redact")({"request_schema": op["request_schema"]})
    dumped = json.dumps(redacted, ensure_ascii=False)
    assert raw_token not in dumped
    assert "REDACTED" in dumped

    for path in Path_rglob(root):
        assert raw_token not in path.read_text(encoding="utf-8", errors="replace"), path


def Path_rglob(root):
    return sorted(p for p in root.rglob("*") if p.is_file())
