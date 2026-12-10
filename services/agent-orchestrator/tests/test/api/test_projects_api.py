"""GET /projects — the read surface behind the workbench project switcher.

M-020/F-071 needs the list the topbar control shows. The route is read-only and
carries the same token dependency as ``/settings`` (TM-1), so a caller without
the bearer token is refused before any statement runs.
"""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.storage.db import open_connection


def _app(tmp_path: Path, name: str, *, token: str | None = "s3cret"):
    conn = open_connection(tmp_path / name)
    app = create_app(connection=conn, token=token)
    return conn, app


def test_projects_requires_the_bearer_token(tmp_path):
    conn, app = _app(tmp_path, "projects-auth.db")
    try:
        with TestClient(app) as client:
            refused = client.get("/projects")
            assert refused.status_code == 401
            allowed = client.get("/projects", headers={"Authorization": "Bearer s3cret"})
            assert allowed.status_code == 200
            assert allowed.json() == {"items": []}
    finally:
        conn.close()


def test_projects_lists_what_the_repository_holds(tmp_path):
    conn, app = _app(tmp_path, "projects-list.db")
    try:
        with TestClient(app) as client:
            app.state.repository.create_project(name="Bán hàng", project_id="P-1")
            app.state.repository.create_project(name="Thanh toán", project_id="P-2")
            body = client.get(
                "/projects", headers={"Authorization": "Bearer s3cret"}
            ).json()
            assert [row["id"] for row in body["items"]] == ["P-1", "P-2"]
            assert [row["name"] for row in body["items"]] == ["Bán hàng", "Thanh toán"]
    finally:
        conn.close()
