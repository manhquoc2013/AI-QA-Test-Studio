"""Workbench data routes: a project's cases and runs, one run, its evidence.

M-020/F-070/F-071. These are the reads the workbench fills from — the Test
Explorer list, the run detail and the evidence list — mounted behind the same
token dependency as ``/settings`` and ``GET /projects``, so an anonymous call is
a 401 before any statement runs (TM-1).
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.server import create_app
from app.api.runs_router import _inside
from app.schemas.sop_models import SopArtifact
from app.storage.db import open_connection

HEADERS = {"Authorization": "Bearer s3cret"}

#: The five routes this module owns, as (method, path) for the anonymous sweep.
ROUTES = (
    ("post", "/projects"),
    ("get", "/projects/P-1/test-cases"),
    ("get", "/projects/P-1/runs"),
    ("get", "/runs/R-1"),
    ("get", "/runs/R-1/evidence"),
)


def _app(tmp_path: Path, name: str, *, token: str | None = "s3cret"):
    conn = open_connection(tmp_path / name)
    app = create_app(connection=conn, token=token)
    return conn, app


def _artifact(*, project_id: str = "P-1", story: str = "S-1", prefix: str = "TC") -> dict:
    """One story → one scenario → two cases, the F-071 shape the tree saves."""
    return {
        "sop_version": "1",
        "project_id": project_id,
        "stories": [
            {
                "story_id": story,
                "title": "Đăng nhập",
                "scenarios": [
                    {
                        "scenario_id": f"{story}-SC",
                        "title": "Đăng nhập hợp lệ",
                        "test_cases": [
                            {
                                "case_id": f"{prefix}-1",
                                "title": "Đăng nhập đúng",
                                "objective": "Vào được trang chủ",
                                "test_type": "functional",
                                "priority": "High",
                                "steps": [
                                    {
                                        "step_no": 1,
                                        "action": "mở trang đăng nhập",
                                        "expected_result": "hiện form",
                                    }
                                ],
                            },
                            {
                                "case_id": f"{prefix}-2",
                                "title": "Sai mật khẩu",
                                "objective": "Bị từ chối",
                                "test_type": "negative",
                                "priority": "Medium",
                                "steps": [
                                    {
                                        "step_no": 1,
                                        "action": "nhập sai mật khẩu",
                                        "expected_result": "báo lỗi",
                                    }
                                ],
                            },
                        ],
                    }
                ],
            }
        ],
    }


def _seed(repository) -> None:
    """One project with two cases, a campaign and two recorded runs."""
    repository.create_project(name="Bán hàng", project_id="P-1")
    repository.save_artifact(SopArtifact.model_validate(_artifact()))
    repository.create_campaign(
        project_id="P-1",
        build_identity="git",
        build_sha="a1b2c3d",
        case_set_hash="hash-1",
        case_ids=["TC-1", "TC-2"],
        campaign_id="CMP-1",
    )
    repository.record_case_result(
        project_id="P-1",
        campaign_id="CMP-1",
        case_id="TC-1",
        verdict="FAIL",
        run_id="R-1",
        exit_code=1,
        summary_text="nút lưu không phản hồi",
    )
    repository.record_case_result(
        project_id="P-1",
        campaign_id="CMP-1",
        case_id="TC-2",
        verdict="PASS",
        run_id="R-2",
        exit_code=0,
    )


@pytest.mark.parametrize("method,path", ROUTES)
def test_each_workbench_route_refuses_an_anonymous_call(tmp_path, method, path):
    conn, app = _app(tmp_path, "runs-anon.db")
    try:
        with TestClient(app) as client:
            # No token at all, and no body either: the 401 must win over the
            # 422 a missing body would otherwise raise.
            refused = getattr(client, method)(path)
            assert refused.status_code == 401, refused.text
            assert app.state.repository.list_projects() == []
    finally:
        conn.close()


# -- POST /projects ---------------------------------------------------------
# Create lives here rather than in ``test_projects_api.py``: that file is
# outside this seat's write grant, and one file keeps the five new routes and
# their one write together.


def test_create_project_trims_the_name_and_answers_with_the_list_shape(tmp_path):
    conn, app = _app(tmp_path, "projects-create.db")
    try:
        with TestClient(app) as client:
            created = client.post(
                "/projects",
                headers=HEADERS,
                json={
                    "name": "  Bán hàng  ",
                    "target_url": "https://shop.example.test",
                    "target_framework": "playwright-python",
                },
            )
            assert created.status_code == 201, created.text
            body = created.json()
            assert set(body) == {"id", "name"}
            assert body["name"] == "Bán hàng"

            # Read back through the list route the switcher already uses.
            listed = client.get("/projects", headers=HEADERS).json()["items"]
            assert listed == [{"id": body["id"], "name": "Bán hàng"}]
            stored = app.state.repository.get_project(body["id"])
            assert stored["target_url"] == "https://shop.example.test"
            assert stored["target_framework"] == "playwright-python"
            assert stored["workspace_path"] is None
    finally:
        conn.close()


def test_create_project_refuses_an_empty_or_blank_name(tmp_path):
    conn, app = _app(tmp_path, "projects-create-422.db")
    try:
        with TestClient(app) as client:
            for payload in ({"name": ""}, {"name": "   "}, {}):
                refused = client.post("/projects", headers=HEADERS, json=payload)
                assert refused.status_code == 422, payload
                assert refused.json()["detail"]["code"] == "invalid_type"
                assert refused.json()["detail"]["field"] == "name"
            assert app.state.repository.list_projects() == []
    finally:
        conn.close()


def test_create_project_refuses_a_non_string_target(tmp_path):
    conn, app = _app(tmp_path, "projects-create-type.db")
    try:
        with TestClient(app) as client:
            refused = client.post(
                "/projects", headers=HEADERS, json={"name": "Bán hàng", "target_url": 42}
            )
            assert refused.status_code == 422
            assert refused.json()["detail"]["field"] == "target_url"
            assert app.state.repository.list_projects() == []
    finally:
        conn.close()


def test_project_test_cases_lists_only_that_projects_cases(tmp_path):
    conn, app = _app(tmp_path, "cases-list.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            app.state.repository.create_project(name="Thanh toán", project_id="P-2")
            app.state.repository.save_artifact(
                SopArtifact.model_validate(_artifact(project_id="P-2", story="S-9", prefix="TC9"))
            )
            body = client.get("/projects/P-1/test-cases", headers=HEADERS).json()
            assert [case["id"] for case in body["items"]] == ["TC-1", "TC-2"]
            first = body["items"][0]
            assert first["title"] == "Đăng nhập đúng"
            assert first["priority"] == "High"
            assert first["scenario_id"] == "S-1-SC"
            assert isinstance(first["payload_json"], str)
            other = client.get("/projects/P-2/test-cases", headers=HEADERS).json()
            assert [case["id"] for case in other["items"]] == ["TC9-1", "TC9-2"]
    finally:
        conn.close()


def test_project_test_cases_404_for_an_unknown_project(tmp_path):
    conn, app = _app(tmp_path, "cases-404.db")
    try:
        with TestClient(app) as client:
            response = client.get("/projects/P-absent/test-cases", headers=HEADERS)
            assert response.status_code == 404
            assert response.json()["detail"]["code"] == "not_found"
    finally:
        conn.close()


def test_project_runs_lists_the_campaign_runs(tmp_path):
    conn, app = _app(tmp_path, "runs-list.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            body = client.get("/projects/P-1/runs", headers=HEADERS).json()
            assert sorted(run["run_id"] for run in body["items"]) == ["R-1", "R-2"]
            fail = next(run for run in body["items"] if run["run_id"] == "R-1")
            assert fail["verdict"] == "FAIL"
            assert fail["case_id"] == "TC-1"
            assert fail["case_set_hash"] == "hash-1"
            assert fail["build_identity"] == "git"
            assert fail["build_sha"] == "a1b2c3d"
            assert client.get("/projects/P-1/runs", headers=HEADERS).status_code == 200
            empty = client.get("/projects/P-absent/runs", headers=HEADERS)
            assert empty.status_code == 404
    finally:
        conn.close()


def test_get_run_returns_the_row_and_404s_when_absent(tmp_path):
    conn, app = _app(tmp_path, "run-read.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            body = client.get("/runs/R-1", headers=HEADERS).json()
            assert body["run_id"] == "R-1"
            assert body["project_id"] == "P-1"
            assert body["status"] == "FAIL"
            assert body["summary_text"] == "nút lưu không phản hồi"
            missing = client.get("/runs/R-absent", headers=HEADERS)
            assert missing.status_code == 404
            assert missing.json()["detail"] == {"code": "not_found", "run_id": "R-absent"}
    finally:
        conn.close()


def test_run_evidence_lists_the_files_under_the_evidence_dir(tmp_path):
    conn, app = _app(tmp_path, "evidence-list.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            evidence = tmp_path / "evidence" / "P-1" / "R-1"
            (evidence / "TC-1").mkdir(parents=True)
            (evidence / "TC-1" / "after.png").write_bytes(b"x" * 12)
            (evidence / "TC-1" / "run.log").write_text("ok", encoding="utf-8")
            (evidence / "manifest.json").write_text("{}", encoding="utf-8")
            app.state.repository.update_execution_run("R-1", evidence_dir=str(evidence))

            body = client.get("/runs/R-1/evidence", headers=HEADERS).json()
            by_path = {entry["path"]: entry for entry in body["items"]}
            assert set(by_path) == {
                "TC-1/after.png",
                "TC-1/run.log",
                "manifest.json",
            }
            assert by_path["TC-1/after.png"]["kind"] == "screenshot"
            assert by_path["TC-1/after.png"]["size_bytes"] == 12
            assert by_path["TC-1/after.png"]["name"] == "after.png"
            assert by_path["TC-1/run.log"]["kind"] == "log"
            assert by_path["manifest.json"]["kind"] == "json"
            assert by_path["manifest.json"]["created_at"].endswith("Z")
    finally:
        conn.close()


def test_run_evidence_is_empty_before_a_run_writes_anything(tmp_path):
    conn, app = _app(tmp_path, "evidence-empty.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            assert client.get("/runs/R-2/evidence", headers=HEADERS).json() == {"items": []}
            app.state.repository.update_execution_run(
                "R-2", evidence_dir=str(tmp_path / "never-written")
            )
            assert client.get("/runs/R-2/evidence", headers=HEADERS).json() == {"items": []}
    finally:
        conn.close()


def test_run_evidence_404s_for_an_unknown_run(tmp_path):
    conn, app = _app(tmp_path, "evidence-404.db")
    try:
        with TestClient(app) as client:
            response = client.get("/runs/R-absent/evidence", headers=HEADERS)
            assert response.status_code == 404
            assert response.json()["detail"]["code"] == "not_found"
    finally:
        conn.close()


def _link_outside_directory(link: Path, target: Path) -> None:
    """A reparse point at ``link`` pointing at ``target``, or skip this host.

    A POSIX symlink needs ``SeCreateSymbolicLinkPrivilege`` on Windows; a
    directory junction does not, and ``Path.is_symlink`` reports it too, so the
    escape vector stays testable without elevation.
    """
    try:
        os.symlink(target, link, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
            return
        except (ImportError, AttributeError, OSError):
            pass
    pytest.skip("this host cannot create a link that leaves the directory")


def test_run_evidence_never_follows_a_link_out_of_the_run_directory(tmp_path):
    conn, app = _app(tmp_path, "evidence-link.db")
    try:
        with TestClient(app) as client:
            _seed(app.state.repository)
            evidence = tmp_path / "evidence-link" / "P-1" / "R-1"
            evidence.mkdir(parents=True)
            (evidence / "kept.log").write_text("ok", encoding="utf-8")
            outside = tmp_path / "outside"
            outside.mkdir()
            (outside / "secret.txt").write_text("do not list", encoding="utf-8")
            _link_outside_directory(evidence / "leak", outside)
            app.state.repository.update_execution_run("R-1", evidence_dir=str(evidence))

            paths = [
                entry["path"]
                for entry in client.get("/runs/R-1/evidence", headers=HEADERS).json()["items"]
            ]
            assert paths == ["kept.log"]
    finally:
        conn.close()


def test_the_containment_check_refuses_a_path_outside_the_root(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    assert _inside(root / "TC-1" / "after.png", root) is True
    assert _inside(tmp_path / "elsewhere" / "secret.txt", root) is False
