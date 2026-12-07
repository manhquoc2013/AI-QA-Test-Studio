"""M-006/F-020 WO-browser-coder — contract test-first (QA wave 1, RED-before-dev).

AC-8: phần tử khớp a11y snapshot → case UNBOUND → BOUND với bound_elements đầy đủ.
AC-9: automation_ref sau khi bind có framework/page_object/test_file + bound_elements.

Trạng thái RED là chuẩn test-first: `app/browser/browser_coder.py` do
engineering-backend-developer-wave-1 giao theo design/00-design-plan.md #seams-and-contracts.
QA wave 1 chỉ sở hữu contract này (dispatcher đã dỡ boundary cho đúng 1 file test này).
"""

import json
import re
from pathlib import Path

from app.agents.runtime import StepFailed
from app.browser.a11y_snapshot import flatten_snapshot, render_compact
from app.browser.browser_coder import BindingPlan, BrowserCoderAgent, _codegen_locator
from app.browser.pom_codegen import compile_check, generate_page_object, generate_test_file, identifier
from app.browser.playwright_binding import FakeBrowserBinding, RunResult, record_run_evidence
from app.evidence.store import EvidenceStore
from app.schemas.sop_models import TestCase
from app.security.secret_masker import API_KEY, PASSWORD

# a11y tree dạng dict thô (khớp contract BrowserBinding.snapshot(url) -> dict);
# flatten_snapshot đánh ref DFS: [e1]=WebArea, [e2]=button, [e3]=textbox.
SNAPSHOT = {
    "role": "WebArea",
    "name": "Login page",
    "children": [
        {"role": "button", "name": "Đăng nhập"},
        {"role": "textbox", "name": "Email"},
    ],
}

# BindingPlan scripted: mọi ref ∈ snapshot.nodes, đủ bước cốt lõi (D1).
MATCHED_PLAN_ELEMENTS = [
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
    """Scripted AgentRuntime — trả BindingPlan định trước, không gọi LLM thật."""

    def __init__(self, plan):
        self._plan = plan

    def run_step(self, *args, **kwargs):
        return self._plan


class _FakeBinding:
    """Duck-typed BrowserBinding — snapshot() trả a11y tree scripted (design D2)."""

    def __init__(self, snapshot):
        self._snapshot = snapshot

    def snapshot(self, url):
        return self._snapshot


class _FakeRepository:
    """Ghi nhận update_case_binding tại seam repository (design D3)."""

    def __init__(self):
        self.binding_calls = []

    def update_case_binding(self, case_id, *, payload, binding_status="BOUND", script_path=None):
        self.binding_calls.append(
            {
                "case_id": case_id,
                "payload": payload,
                "binding_status": binding_status,
                "script_path": script_path,
            }
        )


def _element_name(element):
    """Tương thích dict lẫn model pydantic cho bound_elements."""
    if isinstance(element, dict):
        return element.get("name")
    return getattr(element, "name", None)


def _bound_outcome():
    """Bind thành công: tất cả bước khớp snapshot."""
    case = TestCase(
        case_id="TC-1",
        title="Đăng nhập thành công",
        objective="Kiểm tra luồng đăng nhập",
        test_type="functional",
        priority="High",
        steps=[
            {"step_no": 1, "action": "click", "input_data": "", "expected_result": "Nút Đăng nhập được bấm"},
            {"step_no": 2, "action": "fill", "input_data": "user@example.com", "expected_result": "Ô Email được điền"},
        ],
    )
    plan = BindingPlan(elements=MATCHED_PLAN_ELEMENTS, missing=[])
    repository = _FakeRepository()
    agent = BrowserCoderAgent(
        runtime=_FakeRuntime(plan),
        binding=_FakeBinding(SNAPSHOT),
        repository=repository,
    )
    outcome = agent.bind_case(case, project_id="proj-1", url="https://example.com/login")
    return outcome, repository


def test_bind_maps_matching_elements_to_BOUND():
    """AC-8: mọi ref khớp snapshot → BOUND, bound_elements đủ, không missing."""
    outcome, repository = _bound_outcome()
    assert outcome.case.binding_status == "BOUND"
    assert outcome.missing_reasons == []
    assert repository.binding_calls, "seam repository.update_case_binding phải được gọi"
    call = repository.binding_calls[0]
    assert call["case_id"] == "TC-1"
    assert call["binding_status"] == "BOUND"
    ref = outcome.case.automation_ref
    assert ref is not None
    assert {_element_name(el) for el in ref.bound_elements} == {"Đăng nhập", "Email"}


def test_automation_ref_has_framework_page_object_and_test_file():
    """AC-9: automation_ref có framework/page_object/test_file + bound_elements sau bind."""
    outcome, repository = _bound_outcome()
    ref = outcome.case.automation_ref
    assert ref is not None
    assert ref.framework == "playwright-python"
    assert re.match(r"^pages/[A-Za-z0-9][A-Za-z0-9._-]*\.py$", ref.page_object)
    assert re.match(r"^tests/test_[A-Za-z0-9][A-Za-z0-9._-]*\.py$", ref.test_file)
    assert len(ref.bound_elements) == 2
    assert repository.binding_calls, "seam repository.update_case_binding phải được gọi"


class _RecordingRuntime:
    """Ghi prompt để kiểm NFR-1: chỉ render_compact, 0 byte HTML."""

    def __init__(self, plan):
        self._plan = plan
        self.prompts = []

    def run_step(self, step_key, *, system, user, schema, **kwargs):
        self.prompts.append({"step_key": step_key, "system": system, "user": user, "schema": schema})
        return self._plan


class _FailingRuntime:
    """AgentRuntime hết retry (D-05) — đường fail-closed."""

    def run_step(self, *args, **kwargs):
        raise StepFailed("browser_coder.bind_case", "retries_exhausted", 3)


def _case(**overrides):
    payload = {
        "case_id": "TC-2",
        "title": "Đăng nhập thành công",
        "objective": "Kiểm tra luồng đăng nhập",
        "test_type": "functional",
        "priority": "High",
        "steps": [
            {"step_no": 1, "action": "click", "input_data": "", "expected_result": "Nút Đăng nhập được bấm"},
            {"step_no": 2, "action": "fill", "input_data": "demo@example.com",
             "expected_result": "Ô Email được điền"},
        ],
    }
    payload.update(overrides)
    return TestCase(**payload)


def _bind(plan, snapshot=SNAPSHOT, runtime=None, repository=None, case=None):
    runtime = runtime if runtime is not None else _RecordingRuntime(plan)
    repository = repository if repository is not None else _FakeRepository()
    agent = BrowserCoderAgent(runtime=runtime, binding=_FakeBinding(snapshot), repository=repository)
    outcome = agent.bind_case(case or _case(), project_id="proj-1", url="https://example.com/login")
    return outcome, repository, runtime


def test_locator_priority_order_role_testid_label_placeholder():
    """AC-8: ưu tiên role > test_id > label > placeholder; expression tính lại từ node."""
    node = {"ref": "[e1]", "role": "button", "name": "Đăng nhập", "value": "",
            "test_id": "login-btn", "placeholder": "nhan nhanh"}

    def plan_with(priority):
        return BindingPlan(
            elements=[{"ref": "[e1]", "role": "button", "name": "Đăng nhập",
                       "locator": {"priority": priority}, "matched_step_no": 1}],
            missing=[],
        )

    outcome, _, _ = _bind(plan_with(""), snapshot={"nodes": [node], "truncated": False})
    assert outcome.bound_elements[0].locator_kind == "role"
    assert 'page.get_by_role("button", name="Đăng nhập")' == outcome.bound_elements[0].locator

    outcome, _, _ = _bind(plan_with("test_id"), snapshot={"nodes": [node], "truncated": False})
    assert outcome.bound_elements[0].locator_kind == "test_id"
    assert 'data-testid="login-btn"' in outcome.bound_elements[0].locator

    outcome, _, _ = _bind(plan_with("placeholder"), snapshot={"nodes": [node], "truncated": False})
    assert outcome.bound_elements[0].locator_kind == "placeholder"
    assert 'placeholder="nhan nhanh"' in outcome.bound_elements[0].locator

    node.pop("test_id")
    outcome, _, _ = _bind(plan_with("label"), snapshot={"nodes": [node], "truncated": False})
    assert outcome.bound_elements[0].locator_kind == "label"
    assert "get_by_text" in outcome.bound_elements[0].locator


def test_missing_element_stays_UNBOUND_with_reason():
    """AC-8: thiếu màn/phần tử → giữ UNBOUND, missing_reasons + payload ghi lý do."""
    plan = BindingPlan(
        elements=[{"ref": "[e9]", "locator": {"priority": "role"}, "matched_step_no": 1}],
        missing=["không thấy màn hình xác thực 2 lớp"],
    )
    outcome, repository, _ = _bind(plan)
    assert outcome.case.binding_status == "UNBOUND"
    assert outcome.case.automation_ref is None
    # Thứ tự thực tế của module đã giao: plan.missing trước, lý do unknown-ref nối sau
    # (owed-tests không chốt thứ tự; dev giao missing-first).
    assert outcome.missing_reasons == ["không thấy màn hình xác thực 2 lớp",
                                       "unknown ref [e9] is not in the a11y snapshot"]
    call = repository.binding_calls[0]
    assert call["binding_status"] == "UNBOUND"
    assert call["payload"]["binding_notes"]["missing_screen_or_element"] == outcome.missing_reasons


def test_codegen_emits_playwright_python_only():
    """AC-10: codegen chỉ ra playwright-python; source sinh ra compile được."""
    outcome, repository, _ = _bind(BindingPlan(elements=MATCHED_PLAN_ELEMENTS, missing=[]))
    slug = identifier(outcome.case.title)
    locators = [_codegen_locator(el) for el in outcome.bound_elements]
    page_source = generate_page_object(slug, locators, url="https://example.com/login")
    test_source = generate_test_file(
        outcome.case.case_id, outcome.case.title, slug, slug, steps=["click", "fill"]
    )
    compile_check(page_source)
    compile_check(test_source)
    assert outcome.case.automation_ref.framework == "playwright-python"
    assert outcome.case.automation_ref.page_object == f"pages/{slug}.py"
    assert outcome.case.automation_ref.test_file == f"tests/test_{slug}.py"
    for source in (page_source, test_source):
        assert "playwright" in source
        for banned in ("selenium", "appium", "pyautogui", "webdriver_manager"):
            assert banned not in source
    assert repository.binding_calls[0]["binding_status"] == "BOUND"


def test_prompt_carries_compact_tree_and_zero_html():
    """AC-3/NFR-1: prompt chỉ chứa render_compact; HTML trong step/tên phần tử bị lọc."""
    plan = BindingPlan(elements=MATCHED_PLAN_ELEMENTS, missing=[])
    _, _, runtime = _bind(plan, runtime=_RecordingRuntime(plan))
    prompt = runtime.prompts[-1]["user"]  # prompt hiệu lực: một lần gọi _plan từ reduced snapshot (dev đã bỏ dead call trên snapshot thô)
    assert render_compact(flatten_snapshot(SNAPSHOT)) in prompt
    for leak in ("<div", "outerHTML", "<script"):
        assert leak not in prompt

    hostile = _case(steps=[{"step_no": 1, "action": "<div>click</div> <script>steal()</script>",
                            "input_data": "", "expected_result": "ok"}])
    hostile_snapshot = {"role": "WebArea", "name": "Login",
                        "children": [{"role": "button", "name": "<b>Đăng nhập</b>"}]}
    _, _, runtime2 = _bind(plan, snapshot=hostile_snapshot, case=hostile)
    prompt2 = runtime2.prompts[-1]["user"]
    assert "<div" not in prompt2 and "<script" not in prompt2 and "<b>" not in prompt2


def test_failed_llm_step_keeps_case_UNBOUND():
    """D-05 fail-closed: step hỏng → UNBOUND, có lý do, không persist BOUND."""
    outcome, repository, _ = _bind(BindingPlan(), runtime=_FailingRuntime())
    assert outcome.case.binding_status == "UNBOUND"
    assert any("llm step failed" in reason for reason in outcome.missing_reasons)
    assert repository.binding_calls[0]["binding_status"] == "UNBOUND"


def test_fake_binding_runs_tests_and_collects_evidence():
    """D2: FakeBrowserBinding không subprocess, vẫn cấp run_tests/collect_evidence."""
    binding = FakeBrowserBinding(
        snapshot=SNAPSHOT,
        run=RunResult(run_id="run-1", timed_out=False, exit_code=0, passed=2, failed=0,
                      stdout_tail="2 passed", duration_ms=42, evidence_dir="e/run-1"),
        evidence=["runner_log.txt", "patch.diff"],
    )
    result = binding.run_tests(command="pytest", args=["tests/test_x.py"], cwd=".",
                               timeout_sec=30, run_id="run-1", project_id="proj-1", case_id="TC-2")
    assert isinstance(result, RunResult) and result.green and result.passed == 2
    assert binding.run_calls[0]["command"] == "pytest" and binding.run_calls[0]["timeout_sec"] == 30
    assert binding.collect_evidence("run-1") == ["runner_log.txt", "patch.diff"]
    outcome, _, _ = _bind(BindingPlan(elements=MATCHED_PLAN_ELEMENTS, missing=[]),
                          runtime=_RecordingRuntime(BindingPlan(elements=MATCHED_PLAN_ELEMENTS, missing=[])),
                          repository=_FakeRepository())
    assert outcome.case.binding_status == "BOUND"  # seam BrowserBinding được thoả bởi fake


def test_record_run_evidence_writes_four_masked_artifacts(tmp_path):
    """AC-26/NFR-2: 4 artifact; runner_log.txt đã mask secret."""
    leak = "password=" + "Sup3rSecret123"
    run = RunResult(run_id="run-9", timed_out=False, exit_code=1, passed=0, failed=1,
                    stdout_tail=leak, duration_ms=9, evidence_dir="e/run-9", stderr_tail="boom")
    store = EvidenceStore(tmp_path)
    paths = record_run_evidence(
        store, project_id="proj-1", run_id="run-9", case_id="TC-2", run=run,
        a11y_raw=SNAPSHOT, screenshot=b"\x89PNG\r\n\x1a\nfake", patch_diff="--- a\n+++ b\n@@\n-x\n+y\n",
    )
    names = [Path(p).name for p in paths]
    assert names == ["runner_log.txt", "a11y_snapshot.json", "screenshot.png", "patch.diff"]
    log = (tmp_path / paths[0]).read_text(encoding="utf-8")
    assert "Sup3rSecret123" not in log
    assert PASSWORD in log and "exit_code=1" in log and "boom" in log
    tree = json.loads((tmp_path / paths[1]).read_text(encoding="utf-8"))
    assert [n["name"] for n in tree["nodes"]][:2] == ["Login page", "Đăng nhập"]
    assert (tmp_path / paths[2]).read_bytes() == b"\x89PNG\r\n\x1a\nfake"
    assert "+y" in (tmp_path / paths[3]).read_text(encoding="utf-8")
