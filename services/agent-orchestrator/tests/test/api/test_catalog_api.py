"""GET /catalog/defaults — the MCP servers and skills the product declares.

The catalogue is data, not a spawn: reading it must not start a server or install
a skill (F-048 AC-2). It sits behind the same bearer gate as ``/projects``.

Commands are pinned here because a wrong one is worse than none: each is the
install line its upstream publishes (Context7, Playwright MCP, MarkItDown's
``markitdown-mcp`` console script, Browser-use's MCP ``server.json``).
"""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.storage.db import open_connection

AUTH = {"Authorization": "Bearer s3cret"}

#: stdio servers this build can actually open, with the exact argv upstream ships.
EXPECTED_MCP = {
    "context7": ["npx", "-y", "@upstash/context7-mcp"],
    "playwright": ["npx", "@playwright/mcp@latest"],
    "markitdown": ["uvx", "markitdown-mcp"],
    "browser-use": ["uvx", "browser-use", "--cli-mcp"],
}

EXPECTED_SKILLS = {
    "headroom",
    "anthropic-cybersecurity-skills",
    "ai-memory",
    "scientific-agent-skills",
    "automa",
    "archify",
}


def _app(tmp_path: Path, name: str):
    conn = open_connection(tmp_path / name)
    app = create_app(connection=conn, token="s3cret")
    return conn, app


def test_catalog_requires_the_bearer_token(tmp_path):
    conn, app = _app(tmp_path, "catalog-auth.db")
    try:
        with TestClient(app) as client:
            assert client.get("/catalog/defaults").status_code == 401
            allowed = client.get("/catalog/defaults", headers=AUTH)
            assert allowed.status_code == 200
    finally:
        conn.close()


def test_catalog_declares_the_four_servers_with_their_upstream_argv(tmp_path):
    conn, app = _app(tmp_path, "catalog-mcp.db")
    try:
        with TestClient(app) as client:
            body = client.get("/catalog/defaults", headers=AUTH).json()
        by_id = {entry["id"]: entry for entry in body["mcp"]}
        assert set(by_id) == set(EXPECTED_MCP)
        for key, argv in EXPECTED_MCP.items():
            entry = by_id[key]
            assert entry["command"] == argv, f"{key} command drifted"
            assert entry["transport"] == "stdio", f"{key} must be spawnable here"
            # Windows needs the cmd /c wrapper in front of an npx shim.
            assert entry["windows_command"], f"{key} has no Windows form"
            assert entry["source"].startswith("https://"), f"{key} names no source"
        assert [entry["id"] for entry in body["mcp"]] == [
            "context7",
            "playwright",
            "markitdown",
            "browser-use",
        ]
    finally:
        conn.close()


def test_catalog_declares_the_system_skills_and_keeps_http_mcp_out(tmp_path):
    conn, app = _app(tmp_path, "catalog-skills.db")
    try:
        with TestClient(app) as client:
            body = client.get("/catalog/defaults", headers=AUTH).json()
        skills = {entry["id"]: entry for entry in body["skills"]}
        assert set(skills) == EXPECTED_SKILLS
        for key, entry in skills.items():
            assert entry["purpose"], f"{key} has no stated purpose"
            assert entry.get("reference_path") or entry.get("install"), (
                f"{key} names neither a reference path nor an install line"
            )
        # Archify's MCP is streamable-http, which this loader cannot open, so it is
        # offered as a skill instead of a broken stdio entry.
        assert "archify" not in {entry["id"] for entry in body["mcp"]}
        assert "skills@latest add" in skills["archify"]["install"]
        assert skills["automa"]["requires_mcp"] == ["playwright"]
    finally:
        conn.close()


def test_reading_the_catalog_starts_nothing(tmp_path):
    conn, app = _app(tmp_path, "catalog-inert.db")
    try:
        with TestClient(app) as client:
            body = client.get("/catalog/defaults", headers=AUTH).json()
        # A declaration is not a spawn: the response says so, and the lifecycle
        # object exists but was never asked to open a connection.
        assert body["started"] == []
        assert app.state.mcp is not None
    finally:
        conn.close()
