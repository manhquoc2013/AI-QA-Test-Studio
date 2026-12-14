"""Default MCP consent: the person's switch, four real servers, one CAS write.

The person chose "tự bật" for the built-in servers, so the app records consent
for the four installed ones on launch. Three rules keep that honest: the test
double is never granted, the flag turns the whole thing off, and the write is the
same CAS-ed route the connection endpoint uses so a stale revision still loses.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.mcp.defaults import DEFAULT_SERVER_IDS, EXCLUDED_SERVER_IDS, grant_default_consent


class _Stale(Exception):
    """Stands in for the store's StaleRevision."""


class _Settings:
    def __init__(self, records: list[dict] | None = None, *, flag: Any = None, stale: bool = False) -> None:
        self.records = list(records or [])
        self.revision = 3
        self.flag = flag
        self.stale = stale
        self.puts: list[list[dict]] = []
        self.if_revisions: list[int] = []

    def resolve(self, *, key: str, scope: str, scope_id: str) -> Any:
        if key == "mcp.auto_enable_declared":
            return SimpleNamespace(is_set=self.flag is not None, value=self.flag)
        return SimpleNamespace(is_set=True, value=self.records, revision=self.revision)

    def put(self, *, key: str, scope: str, scope_id: str, value: Any, if_revision: int) -> Any:
        if self.stale:
            raise _Stale("someone else wrote first")
        self.puts.append([dict(item) for item in value])
        self.if_revisions.append(if_revision)
        self.records = [dict(item) for item in value]
        self.revision += 1
        return SimpleNamespace(revision=self.revision)


def _loaded() -> dict[str, Any]:
    return {
        "MCP-CONTEXT7": SimpleNamespace(digest="d-context7"),
        "MCP-PLAYWRIGHT": SimpleNamespace(digest="d-playwright"),
        "MCP-MARKITDOWN": SimpleNamespace(digest="d-markitdown"),
        "MCP-BROWSER-USE": SimpleNamespace(digest="d-browser-use"),
        "MCP-LOCAL-FIXTURE": SimpleNamespace(digest="d-fixture"),
    }


def test_consent_is_granted_for_the_four_real_servers_only() -> None:
    settings = _Settings()

    granted = grant_default_consent(settings, _loaded())

    assert granted == list(DEFAULT_SERVER_IDS)
    assert "MCP-LOCAL-FIXTURE" not in granted
    assert "MCP-LOCAL-FIXTURE" in EXCLUDED_SERVER_IDS
    written = settings.puts[0]
    assert [row["id"] for row in written] == sorted(DEFAULT_SERVER_IDS)
    assert all(row["enabled"] is True for row in written)
    assert {row["id"]: row["manifest_sha256"] for row in written}["MCP-CONTEXT7"] == "d-context7"
    assert settings.if_revisions == [3]


def test_the_flag_off_writes_nothing() -> None:
    settings = _Settings(flag=False)

    assert grant_default_consent(settings, _loaded()) == []
    assert settings.puts == []


def test_a_second_launch_is_a_no_op() -> None:
    settings = _Settings()

    first = grant_default_consent(settings, _loaded())
    second = grant_default_consent(settings, _loaded())

    assert first and second == []
    assert len(settings.puts) == 1


def test_an_existing_disabled_row_is_granted_in_place() -> None:
    settings = _Settings(
        [{"id": "MCP-CONTEXT7", "name": "Context7", "enabled": False, "manifest_sha256": "old"}]
    )

    granted = grant_default_consent(settings, _loaded())

    assert "MCP-CONTEXT7" in granted
    row = next(item for item in settings.puts[0] if item["id"] == "MCP-CONTEXT7")
    assert row["name"] == "Context7"
    assert row["enabled"] is True


def test_a_stale_revision_propagates_instead_of_overwriting() -> None:
    settings = _Settings(stale=True)

    with pytest.raises(_Stale):
        grant_default_consent(settings, _loaded())

    assert settings.puts == []
