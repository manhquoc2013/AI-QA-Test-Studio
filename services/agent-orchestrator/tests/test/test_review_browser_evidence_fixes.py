"""Review fixes: H-04 (BOUND assertions), M-21 (evidence symlink leaf), M-28 (a11y whitelist)."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from app.browser.browser_coder import BindingPlan, BrowserCoderAgent, _reduce
from app.browser.playwright_binding import (
    A11Y_NODE_KEYS,
    FakeBrowserBinding,
    RunResult,
    record_run_evidence,
)
from app.evidence.store import EvidenceError, EvidenceStore, verify_bundle_dir
from app.schemas.sop_models import TestCase

SNAPSHOT = {
    "role": "WebArea",
    "name": "Login page",
    "children": [
        {"role": "button", "name": "Đăng nhập"},
        {"role": "textbox", "name": "Email"},
    ],
}

MATCHED_ELEMENTS = [
    {
        "ref": "[e2]",
        "role": "button",
        "name": "Đăng nhập",
        "locator": {"role": "button", "name": "Đăng nhập"},
        "matched_step_no": 1,
    },
    {
        "ref": "[e3]",
        "role": "textbox",
        "name": "Email",
        "locator": {"role": "textbox", "name": "Email"},
        "matched_step_no": 2,
    },
]


class _FakeRuntime:
    def __init__(self, plan):
        self._plan = plan

    def run_step(self, *args, **kwargs):
        return self._plan


class _FakeRepository:
    def __init__(self):
        self.calls = []

    def update_case_binding(self, case_id, *, payload, binding_status="BOUND", script_path=None):
        self.calls.append(
            {
                "case_id": case_id,
                "payload": payload,
                "binding_status": binding_status,
                "script_path": script_path,
            }
        )


def _case():
    return TestCase(
        case_id="TC-1",
        title="Đăng nhập thành công",
        objective="Kiểm tra luồng đăng nhập",
        test_type="functional",
        priority="High",
        steps=[
            {
                "step_no": 1,
                "action": "click Đăng nhập",
                "input_data": "",
                "expected_result": "Vào trang chủ",
            }
        ],
    )


def _agent(plan, repository=None):
    return BrowserCoderAgent(
        runtime=_FakeRuntime(plan),
        binding=FakeBrowserBinding(snapshot=SNAPSHOT),
        repository=repository or _FakeRepository(),
    )


def _run() -> RunResult:
    return RunResult(
        run_id="run-1",
        timed_out=False,
        exit_code=0,
        passed=1,
        failed=0,
        stdout_tail="1 passed",
        duration_ms=5,
        evidence_dir="e/run-1",
    )


def _plant_symlink(monkeypatch, link: Path, target: Path) -> None:
    """Create a symlink, or simulate the reparse attribute when Windows denies it."""
    try:
        os.symlink(target, link)
        if link.is_symlink():
            return
    except (OSError, NotImplementedError):
        pass
    import app.evidence.store as store_mod

    real = store_mod._is_link_like
    monkeypatch.setattr(
        store_mod,
        "_is_link_like",
        lambda path: Path(path) == link or real(path),
    )


# -- H-04 -------------------------------------------------------------------


def test_h04_bound_case_generates_bound_assertions_and_no_skip(monkeypatch):
    import app.browser.browser_coder as coder_mod

    plan = BindingPlan(elements=MATCHED_ELEMENTS, missing=[])
    repository = _FakeRepository()
    captured = {}
    real_generate = coder_mod.generate_test_file

    def spy(*args, **kwargs):
        source = real_generate(*args, **kwargs)
        captured["source"] = source
        captured["assertions"] = kwargs.get("assertions")
        return source

    monkeypatch.setattr(coder_mod, "generate_test_file", spy)
    agent = _agent(plan, repository)
    outcome = agent.bind_case(_case(), project_id="p-1", url="https://example.test/login")

    assert outcome.case.binding_status == "BOUND"
    assert repository.calls[-1]["binding_status"] == "BOUND"
    source = captured["source"]
    assert "pytest.skip(" not in source
    assert "TODO(bind)" not in source
    assert captured["assertions"]
    assert source.count("assert pom.") == 2
    assert ".is_visible()" in source
    assert "assert pom.role_dang_nhap.is_visible()" in source


def test_h04_bind_without_bound_assertions_stays_UNBOUND():
    repository = _FakeRepository()
    agent = _agent(BindingPlan(elements=[], missing=[]), repository)
    case = _case()
    outcome = agent._bind(case, [], "https://example.test/login")
    assert outcome.case.binding_status == "UNBOUND"
    assert outcome.case.automation_ref is None
    assert repository.calls[-1]["binding_status"] == "UNBOUND"
    assert any("no bound assertion" in reason for reason in outcome.missing_reasons)


def test_h04_bound_assertion_line_is_compilable():
    from app.browser.pom_codegen import assertion_line, compile_check

    line = assertion_line({"kind": "bound_visible", "locator": "role_login"})
    assert line == "assert pom.role_login.is_visible()"
    compile_check(f"def test_x():\n    {line}\n")


# -- M-21 -------------------------------------------------------------------


def test_m21_record_rejects_symlink_leaf_escaping_case_dir(tmp_path, monkeypatch):
    store = EvidenceStore(tmp_path / "root")
    case_dir = store.case_dir("p-1", "r-1", "c-1")
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"stay")
    leaf = case_dir / "screenshot.png"
    _plant_symlink(monkeypatch, leaf, outside)

    with pytest.raises(EvidenceError):
        store.record(
            project_id="p-1",
            run_id="r-1",
            case_id="c-1",
            kind="screenshot",
            filename="screenshot.png",
            data=b"overwrite",
        )
    assert outside.read_bytes() == b"stay"


def test_m21_verify_bundle_dir_skips_symlink_leaf(tmp_path, monkeypatch):
    directory = tmp_path / "bundle"
    directory.mkdir()
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"\x89PNGsafe")
    leaf = directory / "screenshot.png"
    _plant_symlink(monkeypatch, leaf, outside)
    manifest = [
        {
            "kind": "screenshot",
            "file": "screenshot.png",
            "sha256": hashlib.sha256(outside.read_bytes()).hexdigest(),
            "size": len(outside.read_bytes()),
        }
    ]
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    result = verify_bundle_dir(directory, required=("screenshot",))
    assert result["entries"] == []
    assert result["status"] == "incomplete"
    assert result["missing"] == ["screenshot"]


# -- M-28 -------------------------------------------------------------------


def test_m28_reduce_whitelists_reduced_a11y_keys():
    node = {
        "ref": "[e1]",
        "role": "button",
        "name": "Đăng nhập",
        "value": "",
        "test_id": "login-btn",
        "placeholder": "Email",
        "html": "<button onclick='steal()'>Đăng nhập</button>",
        "attributes": {"onclick": "steal()"},
        "outerHTML": "<button>",
        "children": [{"html": "<span>x</span>"}],
    }
    reduced, by_ref = _reduce(
        {"nodes": [node], "truncated": False, "raw_html": "<html>raw</html>"}
    )
    stored = reduced["nodes"][0]
    assert "html" not in stored
    assert "attributes" not in stored
    assert "outerHTML" not in stored
    assert "children" not in stored
    assert stored["test_id"] == "login-btn"
    assert stored["placeholder"] == "Email"
    assert stored["name"] == "Đăng nhập"
    assert "raw_html" not in reduced
    assert set(stored) <= set(A11Y_NODE_KEYS)
    assert by_ref["[e1]"]["name"] == "Đăng nhập"


def test_m28_record_evidence_whitelists_prebuilt_a11y_nodes(tmp_path):
    store = EvidenceStore(tmp_path)
    raw = {
        "nodes": [
            {
                "ref": "[e1]",
                "role": "button",
                "name": "Go",
                "value": "",
                "depth": 1,
                "html": "<button>secret</button>",
                "attributes": {"data-token": "secret"},
            }
        ],
        "truncated": False,
        "html": "<html>raw</html>",
    }
    paths = record_run_evidence(
        store,
        project_id="p-1",
        run_id="r-1",
        case_id="c-1",
        run=_run(),
        a11y_raw=raw,
    )
    text = (tmp_path / paths[1]).read_text(encoding="utf-8")
    tree = json.loads(text)
    assert set(tree) == {"nodes", "truncated"}
    node = tree["nodes"][0]
    assert set(node) <= set(A11Y_NODE_KEYS)
    assert "html" not in node and "attributes" not in node
    assert node["name"] == "Go"
    assert node["depth"] == 1
    assert "<button>" not in text
    assert "secret" not in text


def test_m28_record_evidence_flattens_raw_tree_without_html(tmp_path):
    store = EvidenceStore(tmp_path)
    raw = {
        "role": "WebArea",
        "name": "Home",
        "html": "<html>raw</html>",
        "attributes": {"onload": "steal()"},
        "children": [
            {"role": "button", "name": "Go", "html": "<button>Go</button>"}
        ],
    }
    paths = record_run_evidence(
        store,
        project_id="p-1",
        run_id="r-1",
        case_id="c-1",
        run=_run(),
        a11y_raw=raw,
    )
    text = (tmp_path / paths[1]).read_text(encoding="utf-8")
    tree = json.loads(text)
    assert set(tree) == {"nodes", "truncated"}
    assert all(set(node) <= set(A11Y_NODE_KEYS) for node in tree["nodes"])
    assert "<html>" not in text
    assert "<button" not in text
    assert [node["name"] for node in tree["nodes"]][:2] == ["Home", "Go"]
