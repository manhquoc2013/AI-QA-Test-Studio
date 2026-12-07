"""M-006/F-021 WO-healing-patch-repo — persistence oracle cho API healing_patches.

Bao phủ seam `app/repository/repository.py` (additive-only, 0 DDL — hai bảng
healing_patches/execution_runs đã ship trong storage/db.py của M-002 F-006):

- insert LUÔN ghi approval_status=PENDING_APPROVAL và không tham số nào bỏ qua được (D4, AC-20);
- list theo run_id / case_id / approval_status đọc trên connection của người gọi, không queue;
- transition status hợp lệ, patch lạ → KeyError và trạng thái cũ còn nguyên;
- execution_runs + case run state roundtrip (AC-21);
- roundtrip `self_healing.build_patch(tier 0.9)` → PENDING_APPROVAL;
- roundtrip `update_case_binding` → BOUND (đường riêng vì save_artifact ép UNBOUND).

Chạy: `pytest tests/test_healing_patch_persistence.py -q`.
"""

from __future__ import annotations

import inspect
import sqlite3

import pytest

from app.browser.self_healing import HealingTier, build_patch, tier_for
from app.repository.repo import Repository
from app.schemas.sop_models import SopArtifact
from app.storage import initialize_schema, open_connection

PROJECT_ID = "P-HEAL"
CASE_ID = "TC-HEAL-1"


@pytest.fixture
def repo(tmp_path):
    """Repository thật trên SQLite WAL, đã có project + một TestCase UNBOUND."""
    conn = open_connection(tmp_path / "heal.db")
    initialize_schema(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (PROJECT_ID, "Dự án self-healing"),
    )
    conn.commit()
    repository = Repository(conn)
    repository.save_artifact(_artifact())
    try:
        yield repository, conn
    finally:
        conn.close()


def _artifact():
    return SopArtifact.model_validate(
        {
            "sop_version": "1.0",
            "project_id": PROJECT_ID,
            "stories": [
                {
                    "story_id": "ST-HEAL",
                    "title": "Luồng đăng nhập",
                    "scenarios": [
                        {
                            "scenario_id": "SC-HEAL",
                            "title": "Đăng nhập hợp lệ",
                            "test_cases": [
                                {
                                    "case_id": CASE_ID,
                                    "title": "Đăng nhập thành công",
                                    "objective": "Người dùng vào được trang chủ",
                                    "test_type": "functional",
                                    "priority": "High",
                                    "steps": [
                                        {
                                            "step_no": 1,
                                            "action": "click",
                                            "expected_result": "Điều hướng về trang chủ",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ],
        }
    )


def _run(repo, run_id="RUN-1", case_id=CASE_ID):
    return repo.record_execution_run(
        run_id=run_id,
        project_id=PROJECT_ID,
        case_id=case_id,
        runner_type="playwright-python",
        status="FAILED",
        exit_code=1,
        duration_ms=1200,
        summary_text="locator '#submit' không còn",
        evidence_dir="evidence/RUN-1",
    )


def _patch(repo, run_id="RUN-1", patch_id="HP-1", confidence=0.9):
    return repo.insert_healing_patch(
        run_id=run_id,
        case_id=CASE_ID,
        confidence=confidence,
        loop_tier=HealingTier.PERSIST_DIFF_085,
        old_selector="#submit",
        new_selector='get_by_role("button", name="Đăng nhập")',
        unified_diff="--- a/tests/test_login.py\n+++ b/tests/test_login.py\n@@\n-#submit\n+login\n",
        patch_id=patch_id,
    )


def test_insert_always_lands_PENDING_APPROVAL_and_has_no_bypass(repo):
    """AC-20: mọi patch vào hàng đợi duyệt; không có tham số nào chèn APPLIED."""
    repository, conn = repo
    _run(repository)
    stored = _patch(repository)

    assert stored["patch_id"] == "HP-1"
    assert stored["approval_status"] == "PENDING_APPROVAL"
    assert stored["loop_tier"] == "PERSIST_DIFF_085"
    assert stored["confidence"] == 0.9
    assert repository.list_healing_patches(approval_status="APPLIED") == []
    assert repository.list_healing_patches(approval_status="PENDING_APPROVAL")[0]["patch_id"] == "HP-1"

    # không tham số nào của seam cho phép bỏ qua bước duyệt
    parameters = set(inspect.signature(Repository.insert_healing_patch).parameters)
    assert "approval_status" not in parameters
    assert "status" not in parameters
    row = conn.execute(
        "SELECT approval_status FROM healing_patches WHERE id = 'HP-1'"
    ).fetchone()
    assert row[0] == "PENDING_APPROVAL"


@pytest.mark.parametrize(
    ("confidence", "loop_tier", "unified_diff"),
    [
        (1.2, "PERSIST_DIFF_085", "diff"),
        (-0.1, "PERSIST_DIFF_085", "diff"),
        ("0.9", "PERSIST_DIFF_085", "diff"),
        (0.9, "REJECT", "diff"),
        (0.9, "AUTO_APPLY", "diff"),
        (0.9, "PERSIST_DIFF_085", "   "),
        (0.9, "PERSIST_DIFF_085", ""),
    ],
)
def test_insert_rejects_out_of_contract_input(repo, confidence, loop_tier, unified_diff):
    """ValueError trước khi chạm database: confidence ngoài [0,1], tier lạ, diff rỗng."""
    repository, conn = repo
    _run(repository)
    before = conn.execute("SELECT COUNT(*) FROM healing_patches").fetchone()[0]
    with pytest.raises(ValueError):
        repo[0].insert_healing_patch(
            run_id="RUN-1",
            case_id=CASE_ID,
            confidence=confidence,
            loop_tier=loop_tier,
            old_selector="#submit",
            new_selector="login",
            unified_diff=unified_diff,
        )
    assert conn.execute("SELECT COUNT(*) FROM healing_patches").fetchone()[0] == before


def test_list_filters_by_run_case_and_approval_status(repo):
    """Đọc đúng theo từng khoá; bộ lọc kết hợp lại AND."""
    repository, _ = repo
    _run(repository, run_id="RUN-1")
    _run(repository, run_id="RUN-2")
    _patch(repository, run_id="RUN-1", patch_id="HP-1", confidence=0.9)
    _patch(repository, run_id="RUN-2", patch_id="HP-2", confidence=0.86)
    repository.set_healing_patch_status("HP-1", "REJECTED")

    assert [p["patch_id"] for p in repository.list_healing_patches(run_id="RUN-1")] == ["HP-1"]
    assert [p["patch_id"] for p in repository.list_healing_patches(run_id="RUN-2")] == ["HP-2"]
    assert [p["patch_id"] for p in repository.list_healing_patches(case_id=CASE_ID)] == ["HP-1", "HP-2"]
    assert [p["patch_id"] for p in repository.list_healing_patches(approval_status="PENDING_APPROVAL")] == ["HP-2"]
    assert [p["patch_id"] for p in repository.list_healing_patches(approval_status="REJECTED")] == ["HP-1"]
    assert [
        p["patch_id"]
        for p in repository.list_healing_patches(run_id="RUN-1", approval_status="APPLIED")
    ] == []
    assert len(repository.list_healing_patches()) == 2

    with pytest.raises(ValueError):
        repository.list_healing_patches(approval_status="AUTO_APPROVED")


def test_status_transitions_are_explicit_and_unknown_patch_raises(repo):
    """Transition hợp lệ được ghi; patch lạ → KeyError, trạng thái cũ còn nguyên."""
    repository, conn = repo
    _run(repository)
    _patch(repository)

    applied = repository.set_healing_patch_status("HP-1", "APPLIED")
    assert applied["approval_status"] == "APPLIED"
    repository.set_healing_patch_status("HP-1", "REJECTED")
    assert repository.list_healing_patches(approval_status="REJECTED")[0]["patch_id"] == "HP-1"

    with pytest.raises(ValueError):
        repository.set_healing_patch_status("HP-1", "AUTO_APPLIED")
    with pytest.raises(KeyError):
        repository.set_healing_patch_status("HP-404", "APPLIED")
    assert conn.execute(
        "SELECT approval_status FROM healing_patches WHERE id = 'HP-1'"
    ).fetchone()[0] == "REJECTED"


def test_execution_run_roundtrip(repo):
    """record → update → đọc lại; run lạ và lời gọi rỗng bị từ chối."""
    repository, conn = repo
    recorded = _run(repository)
    assert recorded["run_id"] == "RUN-1"
    assert recorded["status"] == "FAILED" and recorded["exit_code"] == 1
    assert recorded["project_id"] == PROJECT_ID

    updated = repository.update_execution_run(
        "RUN-1", status="REHEALED", exit_code=0, duration_ms=900, summary_text="đã sửa locator"
    )
    assert updated["status"] == "REHEALED" and updated["exit_code"] == 0
    assert conn.execute(
        "SELECT summary_text, evidence_dir FROM execution_runs WHERE id = 'RUN-1'"
    ).fetchone() == ("đã sửa locator", "evidence/RUN-1")

    with pytest.raises(ValueError):
        repository.update_execution_run("RUN-1")
    with pytest.raises(KeyError):
        repository.update_execution_run("RUN-404", status="FAILED")
    assert conn.execute(
        "SELECT status FROM execution_runs WHERE id = 'RUN-1'"
    ).fetchone()[0] == "REHEALED"


def test_update_case_binding_makes_the_case_BOUND_and_merges_payload(repo):
    """AC-13: save_artifact ép UNBOUND, nên BOUND đi qua đường riêng này."""
    repository, conn = repo

    def binding_status():
        tree = repository.load_tree(PROJECT_ID)
        return tree["stories"][0]["scenarios"][0]["cases"][0]["binding_status"]

    assert binding_status() == "UNBOUND"  # GĐ1 projection không cho BOUND

    updated = repository.update_case_binding(
        CASE_ID,
        payload={
            "binding_notes": {"missing_screen_or_element": []},
            "automation_ref": {
                "framework": "playwright-python",
                "page_object": "pages/dang_nhap.py",
                "test_file": "tests/test_dang_nhap.py",
            },
        },
        binding_status="BOUND",
        script_path="tests/test_dang_nhap.py",
    )
    assert updated["binding_status"] == "BOUND"
    assert updated["script_path"] == "tests/test_dang_nhap.py"
    assert binding_status() == "BOUND"
    assert conn.execute(
        "SELECT payload_json FROM test_cases WHERE id = ?", (CASE_ID,)
    ).fetchone()[0].find("automation_ref") >= 0

    # payload mới chỉ merge, không xoá notes đã ghi từ lần bind trước
    repository.update_case_binding(
        CASE_ID,
        payload={"binding_notes": {"missing_screen_or_element": ["thiếu màn OTP"]}},
        binding_status="UNBOUND",
    )
    payload = conn.execute(
        "SELECT payload_json FROM test_cases WHERE id = ?", (CASE_ID,)
    ).fetchone()[0]
    assert "thiếu màn OTP" in payload and "automation_ref" in payload

    with pytest.raises(ValueError):
        repository.update_case_binding(CASE_ID, payload={}, binding_status="AUTO_BOUND")
    with pytest.raises(ValueError):
        repository.update_case_binding(CASE_ID, payload=["not", "a", "mapping"])
    with pytest.raises(KeyError):
        repository.update_case_binding("TC-404", payload={})


def test_update_case_run_state_roundtrip(repo):
    """AC-21: trạng thái chạy gần nhất + confidence của lần heal được ghi đủ vòng."""
    repository, conn = repo
    updated = repository.update_case_run_state(
        CASE_ID, last_run_status="HEALED", heal_confidence=0.91
    )
    assert updated["last_run_status"] == "HEALED"
    assert updated["heal_confidence"] == 0.91
    assert conn.execute(
        "SELECT last_run_status, heal_confidence FROM test_cases WHERE id = ?", (CASE_ID,)
    ).fetchone() == ("HEALED", 0.91)

    without_confidence = repository.update_case_run_state(CASE_ID, last_run_status="FAILED")
    assert without_confidence["heal_confidence"] is None

    with pytest.raises(ValueError):
        repository.update_case_run_state(CASE_ID, last_run_status="HEALED", heal_confidence=1.4)
    with pytest.raises(ValueError):
        repository.update_case_run_state(CASE_ID, last_run_status="  ")
    with pytest.raises(KeyError):
        repository.update_case_run_state("TC-404", last_run_status="FAILED")


def test_build_patch_roundtrip_lands_PENDING_APPROVAL(repo):
    """AC-21: patch 0.9 từ build_patch vào repository vẫn chờ người duyệt."""
    repository, _ = repo
    _run(repository)
    assert tier_for(0.9) is HealingTier.PERSIST_DIFF_085

    patch = build_patch(
        case_id=CASE_ID,
        confidence=0.9,
        old_selector="#submit",
        new_selector='page.get_by_role("button", name="Đăng nhập")',
        old_source='page.click("#submit")\n',
        new_source='page.get_by_role("button", name="Đăng nhập").click()\n',
        file_path="tests/test_login.py",
    )
    assert patch is not None and patch.tier is HealingTier.PERSIST_DIFF_085

    stored = repository.insert_healing_patch(
        run_id="RUN-1",
        case_id=patch.case_id,
        confidence=patch.confidence,
        loop_tier=patch.tier,
        old_selector=patch.old_selector,
        new_selector=patch.new_selector,
        unified_diff=patch.unified_diff,
    )
    assert stored["approval_status"] == "PENDING_APPROVAL"
    assert stored["loop_tier"] == HealingTier.PERSIST_DIFF_085.value
    assert stored["unified_diff"] == patch.unified_diff

    repository.update_case_run_state(
        CASE_ID, last_run_status="HEALED", heal_confidence=patch.confidence
    )
    assert repository.list_healing_patches(case_id=CASE_ID)[0]["approval_status"] == "PENDING_APPROVAL"
    assert isinstance(repository.list_healing_patches()[0]["created_at"], str)


def test_reads_are_never_queued_and_schema_is_untouched(repo):
    """Đọc chạy trên connection người gọi; 0 DDL mới được thêm vào."""
    repository, conn = repo
    _run(repository)
    _patch(repository)
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    repository.list_healing_patches(case_id=CASE_ID)
    repository.load_tree(PROJECT_ID)
    conn.set_trace_callback(None)
    joined_statements = [s.strip() for s in statements if s.strip()]
    assert joined_statements, "trace callback did not fire"
    # Every statement a read path emits leads with SELECT: no write, no DDL.
    for statement in joined_statements:
        head = statement.split(None, 1)[0].upper()
        assert head == "SELECT", statement
    upper = "\n".join(joined_statements).upper()
    assert "SELECT" in upper
    for write in ("INSERT", "UPDATE", "DELETE", "CREATE", "ALTER", "DROP", "REPLACE"):
        assert not any(
            s.upper().startswith(write) for s in joined_statements
        ), f"a read path emitted a {write} statement"
    assert isinstance(conn, sqlite3.Connection)