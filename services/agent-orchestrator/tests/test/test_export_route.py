"""M-033/F-110 AC-5 — export route: token gate, typed errors, empty project, read-only.

Wave-1 oracle. Calls the route through TestClient so a missing implementation
fails as an assertion (404/import-free), never a collection error.
"""
from __future__ import annotations

import re

from m033_oracle_support import (
    AUTH,
    FORMATS,
    assert_valid_document,
    client_for,
    fresh_db,
    seed_project,
    seed_tree,
)


def _dump(conn) -> list[str]:
    return list(conn.iterdump())


def test_f110_ac5_export_route_auth_not_found_bad_format_empty_project_read_only(tmp_path):
    conn, app = fresh_db(tmp_path)
    try:
        seed_tree(conn, "P1")
        seed_project(conn, "P2")  # empty project: 0 cases
        before = _dump(conn)
        with client_for(app) as client:
            # --- 401 gate: missing and wrong bearer token -----------------
            refused = client.get("/projects/P1/exports/md")
            assert refused.status_code == 401, refused.status_code
            assert refused.json()["detail"]["code"] == "unauthorized"
            assert refused.headers.get("www-authenticate") == "Bearer"
            wrong = client.get(
                "/projects/P1/exports/md", headers={"Authorization": "Bearer wrong"}
            )
            assert wrong.status_code == 401
            assert wrong.json()["detail"]["code"] == "unauthorized"

            # --- 404 unknown project (guard order: token -> project -> format)
            missing = client.get("/projects/ghost/exports/md", headers=AUTH)
            assert missing.status_code == 404, missing.status_code
            assert missing.json()["detail"]["code"] == "not_found"
            assert missing.json()["detail"].get("project_id") == "ghost"
            ghost_bad = client.get("/projects/ghost/exports/exe", headers=AUTH)
            assert ghost_bad.status_code == 404, ghost_bad.status_code
            assert ghost_bad.json()["detail"]["code"] == "not_found"

            # --- 422 unknown format (typed invalid_format + allowed list) --
            for bad in ("exe", "html", "MD", "docx2"):
                rejected = client.get(f"/projects/P1/exports/{bad}", headers=AUTH)
                assert rejected.status_code == 422, (bad, rejected.status_code)
                detail = rejected.json()["detail"]
                assert detail.get("code") == "invalid_format", rejected.text
                assert detail.get("field") == "format", rejected.text
                assert sorted(detail.get("allowed") or []) == [
                    "docx",
                    "md",
                    "pdf",
                    "xlsx",
                ], rejected.text

            # --- empty project still yields a valid document ------------
            for fmt in FORMATS:
                empty = client.get(f"/projects/P2/exports/{fmt}", headers=AUTH)
                assert empty.status_code == 200, (fmt, empty.status_code, empty.text[:200])
                text = assert_valid_document(fmt, empty.content, "P2")
                assert re.search(r"(?i)total\D{0,12}0", text), (
                    f"{fmt}: empty project must still report a zero total"
                )

        assert _dump(conn) == before, "export route must not write to the database"
    finally:
        conn.close()
