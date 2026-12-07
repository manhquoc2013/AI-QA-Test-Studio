# Owed test cases — WO-browser-coder (block cho QA dán vào oracle)

File oracle `services/agent-orchestrator/tests/test_browser_coder.py` bị C-020/INC-006 chặn với mọi producer
seat (dev không được sửa bài kiểm mà mình phải qua), nên 5 check còn lại của §2 QA report KHÔNG thể do dev
thêm. Blốc dưới đây đã được chứng minh tương đương bằng script scratch (8/8 PASS, receipt ở
`05-dev-w1-browser-coder.md` §Evidence) và đã chạy thật trên chính module đã giao — qa-engineer chỉ cần dán
vào cuối file, thêm import, và chạy `pytest tests/test_browser_coder.py -q`.

**Import thêm vào khối import đầu file:**

```python
from app.agents.runtime import StepFailed
from app.browser.a11y_snapshot import flatten_snapshot, render_compact
from app.browser.browser_coder import _codegen_locator
from app.browser.pom_codegen import compile_check, generate_page_object, generate_test_file, identifier
from app.browser.playwright_binding import FakeBrowserBinding, RunResult, record_run_evidence
from app.evidence.store import EvidenceStore
from app.security.secret_masker import API_KEY, PASSWORD
```

**Blốc test dán cuối file (dùng lại SNAPSHOT / MATCHED_PLAN_ELEMENTS / _FakeRepository / _element_name có sẵn):**

```python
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
            {"step_no": 2, "action": "fill", "input_data": "user@example.test",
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
    assert outcome.missing_reasons == ["unknown ref [e9] is not in the a11y snapshot",
                                       "không thấy màn hình xác thực 2 lớp"]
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
    prompt = runtime.prompts[0]["user"]
    assert render_compact(flatten_snapshot(SNAPSHOT)) in prompt
    for leak in ("<div", "outerHTML", "<script"):
        assert leak not in prompt

    hostile = _case(steps=[{"step_no": 1, "action": "<div>click</div> <script>steal()</script>",
                            "input_data": "", "expected_result": "ok"}])
    hostile_snapshot = {"role": "WebArea", "name": "Login",
                        "children": [{"role": "button", "name": "<b>Đăng nhập</b>"}]}
    _, _, runtime2 = _bind(plan, snapshot=hostile_snapshot, case=hostile)
    prompt2 = runtime2.prompts[0]["user"]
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
```

`Path` cần `from pathlib import Path` nếu file chưa import.

**Lưu hành vi đã chốt (đứng trước khi viết assertion khác):**
1. Nhánh UNBOUND **cũng** gọi `update_case_binding(binding_status="UNBOUND", …)` để `missing_screen_or_element` bền vững; nếu muốn seam im lặng ở nhánh đó thì sửa `_keep_unbound` trong `app/browser/browser_coder.py`, không sửa test.
2. Bất kỳ `missing` nào còn lại (kể cả ref lạ) ⇒ case giữ UNBOUND, dù có phần tử khớp.
3. `include_iframes=True` mới được truyền xuống `binding.snapshot`; mặc định chỉ `snapshot(url)`.