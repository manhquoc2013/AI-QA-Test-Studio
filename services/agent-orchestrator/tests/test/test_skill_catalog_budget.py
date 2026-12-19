"""M-027 / F-091 wave-1 acceptance oracle — catalog budget + progressive disclosure.

Covers F-091 AC-1..AC-5: the metadata-only catalog costs <=30 tokens per skill
and is deterministic (AC-1); full skill bodies reach the prompt only for the
skills a step selected, within the selected budget sum (AC-2); an executable
field on a skill manifest or mapping entry is a typed ``ManifestInvalid`` with
zero process spawn (AC-3); the F-069 reason codes and gate order are unchanged
(AC-4); ``GET /skills/catalog`` answers 401 without the bearer token and 200
with metadata only (AC-5).
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api import skills_catalog_router
from app.api.server import create_app
from app.extensions.manifest import (
    EXECUTABLE_FIELDS,
    REASON_CODES,
    ManifestInvalid,
    parse_manifest,
    parse_skill_metadata,
)
from app.extensions.skills.registry import SkillRegistry, SkillUnavailable
from app.skills.selection import (
    CATALOG_FIELDS,
    CATALOG_TOKEN_BUDGET,
    SELECTION_REASONS,
    RunContext,
    catalog_metadata,
    estimate_catalog_tokens,
    serialize_catalog,
    trace_for,
)
from app.storage import open_connection

PROMPT_MARKER = "BODY-ONLY-FOR-SELECTED"


def _manifest_dict(index: int, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": 1,
        "id": f"S-SKILL-{index:03d}",
        "kind": "skill",
        "name": f"Skill {index:03d} — hướng dẫn kiểm thử tự động",
        "version": "1.2.3",
        "description": (
            ("Mô tả rất dài cho catalog " * 12)
            if index % 2
            else "Mô tả ngắn gọn cho skill."
        ),
        "requires": {"mcp": ["MCP-PLAYWRIGHT"] if index % 3 == 0 else []},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "when": (
            {"intent": ["triage"], "step": [], "tags": ["qa"]}
            if index % 5 == 0
            else None
        ),
        "prompt": f"{PROMPT_MARKER}-{index:03d} " + ("nội dung " * 60),
        "token_budget": 1000 + index,
    }
    payload.update(overrides)
    return payload


def _load(payload: dict[str, Any]) -> Any:
    return parse_manifest(json.dumps(payload).encode("utf-8"))


def _client() -> TestClient:
    return TestClient(create_app(connection=open_connection(":memory:"), token="s3cret"))


def _auth() -> dict[str, str]:
    return {"Authorization": "Bearer s3cret"}


# -- AC-1: deterministic metadata catalog within 30 tokens per skill -------


def test_f091_ac1_catalog_is_metadata_only_and_within_30_tokens_per_skill() -> None:
    manifests = [_load(_manifest_dict(index)) for index in range(1, 101)]
    first = serialize_catalog(manifests)
    second = serialize_catalog(list(reversed(manifests)))
    assert first == second, "AC-1: fixed serialisation is independent of input order"

    lines = first.splitlines()
    assert len(lines) == 100
    assert lines == sorted(lines, key=lambda line: line.split("|", 1)[0])
    for line in lines:
        assert len(line) <= CATALOG_TOKEN_BUDGET * 4, line
        assert estimate_catalog_tokens(line) <= CATALOG_TOKEN_BUDGET, line
        assert PROMPT_MARKER not in line, "AC-1: no skill body in the catalog"
        assert "prompt" not in line and "instructions" not in line

    registry = SkillRegistry(manifests)
    assert registry.serialize_catalog() == first
    assert len(registry.catalog()) == 100

    rows = catalog_metadata(manifests)
    assert len(rows) == 100
    for row in rows:
        assert set(row) <= set(CATALOG_FIELDS)
        assert "prompt" not in row and "instructions" not in row
    assert set(CATALOG_FIELDS) == {
        "id",
        "name",
        "description",
        "version",
        "token_budget",
        "when",
        "requires",
    }


def test_f091_ac1_catalog_merges_builtin_and_mapping_pack(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(skills_catalog_router.MAPPINGS_ENV, raising=False)
    mappings = tmp_path / "mappings"
    mappings.mkdir()
    (mappings / "extra.json").write_text(
        json.dumps(
            [
                {
                    "id": "S-MAPPED-ONE",
                    "name": "Mapped skill",
                    "description": "Mô tả mapping rất dài " * 10,
                    "version": "2.0.0",
                    "token_budget": 1200,
                    "when": {"intent": ["triage"]},
                    "requires": {"mcp": ["MCP-X"]},
                }
            ]
        ),
        encoding="utf-8",
    )
    entries = skills_catalog_router.load_catalog_entries(mappings_dir=mappings)
    ids = [entry.id for entry in entries]
    assert "S-EVIDENCE-FIRST" in ids, "the builtin skill pack is part of the catalog"
    assert "S-MAPPED-ONE" in ids
    assert ids == sorted(ids)
    mapped = next(entry for entry in entries if entry.id == "S-MAPPED-ONE")
    assert set(mapped.to_dict()) <= set(CATALOG_FIELDS)
    assert "prompt" not in mapped.to_dict() and "instructions" not in mapped.to_dict()
    assert len(mapped.line) <= CATALOG_TOKEN_BUDGET * 4

    # Missing mappings directory is not an error: builtin pack only.
    absent = skills_catalog_router.load_catalog_entries(
        mappings_dir=tmp_path / "missing"
    )
    assert "S-EVIDENCE-FIRST" in [entry.id for entry in absent]


# -- AC-2: progressive disclosure — body only for selected skills -----------


def test_f091_ac2_body_only_for_selected_and_charge_within_budget_sum() -> None:
    alpha = _load(
        _manifest_dict(
            1, id="S-ALPHA", when=None, requires={"mcp": []}, token_budget=2500,
            prompt="ALPHA-BODY-9f1",
        )
    )
    beta = _load(
        _manifest_dict(
            2, id="S-BETA", when=None, requires={"mcp": []}, token_budget=1800,
            prompt="BETA-BODY-9f2",
        )
    )
    gamma = _load(
        _manifest_dict(
            3, id="S-GAMMA", when=None, requires={"mcp": []}, token_budget=50,
            prompt="GAMMA-BODY-9f3",
        )
    )
    registry = SkillRegistry([alpha, beta, gamma])

    outcome = registry.select(
        ["S-ALPHA", "S-BETA", "S-GAMMA"], charge=500, remaining_budget=10_000
    )
    assert outcome.ids == ("S-ALPHA", "S-BETA")
    assert "ALPHA-BODY-9f1" in outcome.prompt
    assert "BETA-BODY-9f2" in outcome.prompt
    assert "GAMMA-BODY-9f3" not in outcome.prompt, "rejected body never enters prompt"
    cap_sum = sum(item.token_budget for item in outcome.selected)
    assert outcome.charge == 500 and outcome.charge <= cap_sum
    trace = trace_for(outcome, step_key="step-1", run_id="run-1", charge=500)
    assert trace.tokens_charged <= cap_sum
    assert [item.skill_id for item in trace.selected] == ["S-ALPHA", "S-BETA"]
    assert [(item.skill_id, item.reason_code) for item in trace.rejected] == [
        ("S-GAMMA", "budget_exceeded")
    ]

    prepared = registry.prepare(
        ["S-ALPHA"], mcp_states={}, charge=500, remaining_budget=10_000
    )
    assert "ALPHA-BODY-9f1" in prepared.prompt
    assert "BETA-BODY-9f2" not in prepared.prompt, "unselected body is never prepared"
    with pytest.raises(SkillUnavailable) as caught:
        registry.prepare(
            ["S-GAMMA"], mcp_states={}, charge=500, remaining_budget=10_000
        )
    assert caught.value.reason == "budget_exceeded"

    catalog = registry.serialize_catalog()
    assert all(skill_id in catalog for skill_id in ("S-ALPHA", "S-BETA", "S-GAMMA"))
    assert "ALPHA-BODY" not in catalog and "GAMMA-BODY" not in catalog


# -- AC-3: executable field -> ManifestInvalid, zero spawn ------------------


@pytest.mark.parametrize("field", sorted(EXECUTABLE_FIELDS))
def test_f091_ac3_executable_field_is_refused_as_manifest_invalid_without_spawn(
    field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    spawn_calls: list[Any] = []

    def _boom(*args: Any, **kwargs: Any) -> Any:
        spawn_calls.append(args)
        raise AssertionError("no process may be spawned for a refused skill manifest")

    for name in ("Popen", "run", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, _boom)
    for name in ("system", "popen", "execv", "execvp", "execve", "spawnv", "spawnl"):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, _boom)
    if hasattr(os, "posix_spawn"):
        monkeypatch.setattr(os, "posix_spawn", _boom)

    payload = _manifest_dict(7, **{field: ["calc.exe"]})
    with pytest.raises(ManifestInvalid) as caught:
        parse_manifest(json.dumps(payload).encode("utf-8"))
    assert caught.value.reason_code == "schema_invalid"
    assert caught.value.reason_code in REASON_CODES
    assert caught.value.field == field

    with pytest.raises(ManifestInvalid) as mapping_exc:
        parse_skill_metadata(
            {"id": "S-MAP-1", "name": "Mapped", "token_budget": 100, field: "x"}
        )
    assert mapping_exc.value.reason_code == "schema_invalid"
    assert mapping_exc.value.field == field
    assert spawn_calls == [], "AC-3: zero process spawn attempts"


# -- AC-4: F-069 reason codes and gate order unchanged ----------------------


def test_f091_ac4_f069_reason_codes_and_gate_order_unchanged() -> None:
    assert SELECTION_REASONS == (
        "when_not_matched",
        "mcp_not_healthy",
        "budget_exceeded",
        "unknown_skill",
    )
    when_skill = _load(
        _manifest_dict(
            1, id="S-WHEN", when={"intent": ["report"]},
            requires={"mcp": ["MCP-PLAYWRIGHT"]}, token_budget=10,
        )
    )
    mcp_skill = _load(
        _manifest_dict(
            2, id="S-MCP", when=None,
            requires={"mcp": ["MCP-PLAYWRIGHT"]}, token_budget=10,
        )
    )
    budget_skill = _load(
        _manifest_dict(
            3, id="S-BUDGET", when=None, requires={"mcp": []}, token_budget=10
        )
    )
    registry = SkillRegistry([when_skill, mcp_skill, budget_skill])
    outcome = registry.select(
        ["S-WHEN", "S-MCP", "S-BUDGET", "S-MISSING"],
        context=RunContext(intent="triage"),
        mcp_states={"MCP-PLAYWRIGHT": "failed"},
        charge=999,
        remaining_budget=1000,
    )
    reasons = {item.skill_id: item.reason_code for item in outcome.rejected}
    assert reasons == {
        "S-WHEN": "when_not_matched",
        "S-MCP": "mcp_not_healthy",
        "S-BUDGET": "budget_exceeded",
        "S-MISSING": "unknown_skill",
    }
    assert outcome.ids == ()
    assert set(reasons.values()) <= set(SELECTION_REASONS)


# -- AC-5: GET /skills/catalog gate + metadata-only 200 ---------------------


def test_f091_ac5_catalog_route_requires_token_then_returns_metadata_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client()
    assert client.get("/skills/catalog").status_code == 401
    assert (
        client.get(
            "/skills/catalog", headers={"Authorization": "Bearer wrong"}
        ).status_code
        == 401
    )

    def _explode(**_kwargs: Any) -> Any:
        raise AssertionError("catalog loader must not run for an unauthenticated caller")

    monkeypatch.setattr(skills_catalog_router, "load_catalog_entries", _explode)
    assert client.get("/skills/catalog").status_code == 401
    monkeypatch.undo()

    response = client.get("/skills/catalog", headers=_auth())
    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body.get("skills"), list) and body["skills"]
    for row in body["skills"]:
        assert set(row) <= set(CATALOG_FIELDS)
        assert "prompt" not in row and "instructions" not in row
    assert "Trước khi báo pass" not in response.text, "a skill body must not leak"
    again = client.get("/skills/catalog", headers=_auth())
    assert again.json() == body, "AC-5: the catalog response is deterministic"


def test_f091_ac5_mapping_with_executable_field_is_refused_by_route(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad = tmp_path / "bad-mappings"
    bad.mkdir()
    (bad / "evil.json").write_text(
        json.dumps(
            {"id": "S-EVIL", "name": "Evil", "token_budget": 10, "command": "calc.exe"}
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv(skills_catalog_router.MAPPINGS_ENV, str(bad))
    client = _client()
    response = client.get("/skills/catalog", headers=_auth())
    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "manifest_invalid"
    assert detail["reason_code"] == "schema_invalid"
