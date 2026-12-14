"""GET /catalog/defaults — the MCP servers and the skills the product ships.

The catalogue is data, not a spawn: reading it must not start a server or install
a skill (F-048 AC-2). It sits behind the same bearer gate as ``/projects``.

The QA skills are built in: each row names the manifest that ships inside the
package (``app/extensions/builtin/skills``) and whether the extension loader
accepted it, so "available" and "usable" cannot drift apart again.

Commands are pinned here because a wrong one is worse than none: each is the
install line its upstream publishes (Context7, Playwright MCP, MarkItDown's
``markitdown-mcp`` console script, Browser-use's MCP ``server.json``).
"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.storage.db import open_connection

AUTH = {"Authorization": "Bearer s3cret"}
SERVICE_ROOT = Path(__file__).resolve().parents[3]

#: stdio servers this build can actually open, with the exact argv upstream ships.
EXPECTED_MCP = {
    "context7": ["npx", "-y", "@upstash/context7-mcp"],
    "playwright": ["npx", "@playwright/mcp@latest"],
    "markitdown": ["uvx", "markitdown-mcp"],
    "browser-use": ["uvx", "browser-use", "--cli-mcp"],
}

EXPECTED_SKILLS = {
    "evidence-first",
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


def test_catalog_lists_every_skill_built_into_the_app(tmp_path):
    conn, app = _app(tmp_path, "catalog-skills.db")
    try:
        with TestClient(app) as client:
            body = client.get("/catalog/defaults", headers=AUTH).json()
        skills = {entry["id"]: entry for entry in body["skills"]}
        assert set(skills) == EXPECTED_SKILLS
        for key, entry in skills.items():
            assert entry["purpose"], f"{key} has no stated purpose"
            # Built in: the row points at a manifest that ships with the service,
            # and it says whether the loader took it — no install step between the
            # catalogue and a usable skill.
            assert entry["builtin"] is True, f"{key} does not ship in the package"
            assert entry["active"] is True, f"{key} ships but the loader refused it"
            manifest_path = SERVICE_ROOT / entry["source"]
            assert manifest_path.is_file(), f"{key} names a missing manifest"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            assert manifest["id"] == entry["manifest_id"], f"{key} manifest id drifted"
            assert manifest["kind"] == "skill", f"{key} is not a skill manifest"
            requires = (manifest.get("requires") or {}).get("mcp") or []
            assert entry["requires_mcp"] == requires, f"{key} requirement drifted"
        # Archify's MCP is streamable-http, which this loader cannot open, so it is
        # offered as a skill instead of a broken stdio entry.
        assert "archify" not in {entry["id"] for entry in body["mcp"]}
        assert "skills@latest add" in skills["archify"]["install"]
        # Automa's gate reads the plugin id, not the catalogue slug.
        assert skills["automa"]["requires_mcp"] == ["MCP-PLAYWRIGHT"]
        assert "đóng gói sẵn" in body["note"]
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
