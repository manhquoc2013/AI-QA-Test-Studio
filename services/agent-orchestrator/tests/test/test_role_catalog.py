"""M-028 / F-094 acceptance oracles — Role Catalog, alias policy & attribution (AC-7, AC-8, AC-10, AC-11).

Wave 1, test-first. Contract pinned from ``design/00-design-plan.md``:
- ``app.agents.catalog``: ``ROLES`` (5, fixed order == ``models.bindings.ROLES``),
  ``LLM_ROLES == ("test_architect", "optimizer")``, ``ROLE_ALIASES == {"browser_coder": "optimizer"}``,
  ``RoleCatalogEntry(role, uses_llm, mcp_policy_role, prompt_id, prompt_version)``,
  ``entry(role)``, ``normalize_role(role)``, ``is_known_role(role)``;
- ``GET /agents/roles`` → ``{roles: [...], missing_roles, revision, etag}`` behind the token gate;
- policy: ``browser_coder`` is an alias of ``optimizer`` everywhere (decide, visible_tools,
  connection spawn gate); legacy rules naming ``browser_coder`` stay valid;
- profile ``mcp_policy_role`` is the effective policy role of a step;
  deterministic roles never call an LLM and never read a profile.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from agent_profile_oracle_support import (
    ALIAS_ROLE,
    ALL_ROLES,
    DETERMINISTIC_ROLES,
    GOLDEN_OPTIMIZER_PROMPT,
    GOLDEN_TEST_ARCHITECT_PROMPT,
    LLM_ROLES,
    PROJECT_ID,
    RAW_SECRET,
    RecordingLLM,
    error_code,
    fresh_db,
    get_profiles,
    make_app,
    need_module,
    profile_entry,
    put_bindings,
    put_profiles,
    put_provider,
    revision_of,
    row_counts,
    seed_llm,
    temperature_of,
)


class _Out(BaseModel):
    ok: bool


def _binding_state(item: dict[str, Any]) -> bool:
    """The role entry's binding indicator (design: ``binding.bound``)."""
    binding = item.get("binding")
    if isinstance(binding, dict):
        return bool(binding.get("bound"))
    if isinstance(binding, bool):
        return binding
    if "bound" in item:
        return bool(item["bound"])
    raise AssertionError(f"no binding state on role entry: {item!r}")


def _runtime(app: Any, llm: Any, role: str | None, *, project_id: str = PROJECT_ID, base_max_tokens: int = 2048):
    from app.agents.runtime import AgentRuntime

    return AgentRuntime(
        llm,
        settings=app.state.settings,
        project_id=project_id,
        role=role,
        base_max_tokens=base_max_tokens,
    )


# -- AC-7 ----------------------------------------------------------------------


def test_f094_ac7_roles_route_catalog_shape_token_gate_and_bindings_preserved(tmp_path: Path) -> None:
    """AC-7: GET /agents/roles returns the 5 roles in fixed order with uses_llm + defaults
    + effective binding state, sits behind the token gate, and GET /models/bindings
    keeps its 5 keys and shape."""
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")

    # token gate: missing / wrong token → 401 before any read
    assert client.get("/agents/roles", headers={"Authorization": ""}).status_code == 401
    assert client.get("/agents/roles", headers={"Authorization": "Bearer wrong"}).status_code == 401

    resp = client.get("/agents/roles")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    assert "roles" in body
    rows = body["roles"]
    assert [row["role"] for row in rows] == list(ALL_ROLES)
    for row in rows:
        assert isinstance(row["uses_llm"], bool), row
        assert row["mcp_policy_role"] == row["role"], row
        assert isinstance(_binding_state(row), bool), row
        assert _binding_state(row) is False, "fresh database has no bound role"
    llm_rows = [row for row in rows if row["uses_llm"]]
    assert [row["role"] for row in llm_rows] == list(LLM_ROLES)
    for row in llm_rows:
        assert row["prompt_id"] == row["role"] and row["prompt_id"].strip()
        assert row["prompt_version"] == "1"
    for row in rows:
        if not row["uses_llm"]:
            assert not row.get("prompt_id"), f"deterministic role exposes a prompt: {row}"
            assert not row.get("prompt_version"), f"deterministic role exposes a prompt version: {row}"

    # binding state reflects the effective models.bindings map
    # seed_llm writes provider p1 (if_revision=0) once, then the 5 bindings
    seed_llm(client, roles=ALL_ROLES, max_tokens=2048)
    bound = {row["role"]: row for row in client.get("/agents/roles").json()["roles"]}
    for role in ALL_ROLES:
        assert _binding_state(bound[role]) is True, f"{role} should read as bound"
        binding = bound[role].get("binding")
        if isinstance(binding, dict):
            assert binding.get("provider_id") == "p1"
            assert binding.get("model") == "gpt-4o-mini"

    # GET /models/bindings keeps its 5 keys and shape
    listed = client.get("/models/bindings")
    assert listed.status_code == 200, listed.text[:300]
    map_body = listed.json()
    assert {"bindings", "revision", "etag", "missing_roles"} <= set(map_body)
    assert list(map_body["bindings"]) == list(ALL_ROLES)
    assert map_body["missing_roles"] == []
    health = client.get("/healthz").json()
    assert "models" in health and "status" in health["models"]


# -- AC-8 ----------------------------------------------------------------------


def test_f094_ac8_single_catalog_no_drift(tmp_path: Path) -> None:
    """AC-8: the catalog is the single role source — same 5 roles as models.bindings,
    uses_llm matches the two LLM roles, prompts ids exist in the F-095 registry,
    and the browser_coder alias lives only in the catalog."""
    catalog = need_module("app.agents.catalog")
    prompts = need_module("app.agents.prompts")
    from app.models import bindings as bindings_mod

    assert tuple(catalog.ROLES) == tuple(bindings_mod.ROLES) == ALL_ROLES
    assert tuple(catalog.LLM_ROLES) == LLM_ROLES
    assert dict(catalog.ROLE_ALIASES) == {ALIAS_ROLE: "optimizer"}

    cat = catalog.CATALOG
    keys = [getattr(item, "role", item if isinstance(item, str) else None) for item in cat]
    if isinstance(cat, dict):
        keys = list(cat)
    assert keys == list(ALL_ROLES), f"CATALOG order drifted: {keys}"

    for role in ALL_ROLES:
        entry = catalog.entry(role)
        assert entry.role == role
        assert entry.uses_llm is (role in LLM_ROLES), entry
        assert entry.mcp_policy_role == role
    uses_llm_set = {role for role in ALL_ROLES if catalog.entry(role).uses_llm}
    assert uses_llm_set == set(LLM_ROLES)

    # every default prompt id in the catalog exists in the prompt registry
    for role in LLM_ROLES:
        entry = catalog.entry(role)
        assert entry.prompt_id == catalog.default_prompt_id(role) == role
        tpl = prompts.get_template(entry.prompt_id, entry.prompt_version)
        assert tpl is not None and tpl.text.strip(), f"prompt {entry.prompt_id} missing from registry"

    # alias: not a role, canonicalized only through the catalog
    assert ALIAS_ROLE not in catalog.ROLES
    assert ALIAS_ROLE not in bindings_mod.ROLES
    assert catalog.normalize_role(ALIAS_ROLE) == "optimizer"
    assert catalog.normalize_role("optimizer") == "optimizer"
    assert catalog.normalize_role("ghost") is None
    assert catalog.is_known_role(ALIAS_ROLE) is True
    assert catalog.is_known_role("ghost") is False

    # readiness role set is the catalog's uses_llm set (not a second hard-coded list)
    from app.llm.factory import LLMFactory

    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    assert put_provider(client, "p1", if_revision=0).status_code == 200
    # bind only the two LLM roles: ready even though the 3 deterministic roles are null
    ok = put_bindings(
        client,
        {role: {"provider_id": "p1", "model": "gpt-4o-mini", "max_tokens": 2048} for role in catalog.LLM_ROLES},
        if_revision=0,
    )
    assert ok.status_code == 200, ok.text[:300]
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "ready", status
    assert status["missing_roles"] == []

    # the role list served by /models/bindings is the same catalog order
    assert client.get("/models/bindings").json()["roles"] == list(ALL_ROLES)


# -- AC-10 ---------------------------------------------------------------------


def test_f094_ac10_policy_alias_browser_coder_to_optimizer(tmp_path: Path) -> None:
    """AC-10: browser_coder resolves to optimizer in policy decide, visible_tools and the
    spawn gate; legacy rules naming browser_coder stay valid; a non-matching role is denied."""
    need_module("app.agents.catalog")
    from app.mcp.policy import decide, validate_policy, visible_tools
    from app.mcp.runtime import connection_condition_met

    rule_opt = {"id": "allow-opt", "then": "allow", "tools": ["MCP-X:*"], "when": {"role": ["optimizer"]}}
    rule_bc = {"id": "allow-bc", "then": "allow", "tools": ["MCP-X:*"], "when": {"role": [ALIAS_ROLE]}}
    rule_ta = {"id": "allow-ta", "then": "allow", "tools": ["MCP-X:*"], "when": {"role": ["test_architect"]}}
    rule_ghost = {"id": "allow-ghost", "then": "allow", "tools": ["MCP-X:*"], "when": {"role": ["ghost_role"]}}

    # all three role spellings are valid policy roles (legacy alias included)
    for rule in (rule_opt, rule_bc, rule_ta, rule_ghost):
        validated = validate_policy({"version": 1, "rules": [rule]})
        assert validated["rules"], f"policy rule was dropped: {rule}"

    # allow rule naming optimizer admits the browser_coder alias
    allowed = decide((rule_opt,), connection="MCP-X", tool="ping", role=ALIAS_ROLE)
    assert allowed["decision"] == "allow", allowed
    # and does not admit a different catalog role
    denied = decide((rule_opt,), connection="MCP-X", tool="ping", role="test_architect")
    assert denied["decision"] != "allow", denied

    # legacy rule naming browser_coder admits both spellings (canonical and alias)
    for role in (ALIAS_ROLE, "optimizer"):
        legacy = decide((rule_bc,), connection="MCP-X", tool="ping", role=role)
        assert legacy["decision"] == "allow", f"legacy browser_coder rule rejected role={role}: {legacy}"

    # visible_tools applies the same alias mapping
    rows = {
        row["tool"]: row
        for row in visible_tools((rule_opt,), [("MCP-X", "ping"), ("MCP-X", "pong")], role=ALIAS_ROLE)
    }
    assert rows and all(row["decision"] == "allow" for row in rows.values()), rows
    hidden = visible_tools((rule_opt,), [("MCP-X", "ping")], role="test_architect")
    assert all(row["decision"] != "allow" for row in hidden), hidden

    # the spawn gate only spawns for a connection a role can actually use
    assert connection_condition_met([rule_bc], "MCP-X") is True
    assert connection_condition_met([rule_opt], "MCP-X") is True
    assert connection_condition_met([rule_ta], "MCP-X") is True
    assert connection_condition_met([rule_ghost], "MCP-X") is False
    assert connection_condition_met([rule_opt], "MCP-OTHER") is False

    # HTTP simulate route resolves the alias the same way (token-gated)
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")
    assert client.post("/mcp/policy/simulate", json={}, headers={"Authorization": ""}).status_code == 401


# -- AC-11 ---------------------------------------------------------------------


def test_f094_ac11_role_attribution_no_cross_apply_and_policy_role_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-11: each role gets its own profile, prompt and policy role; a profile's
    mcp_policy_role is what the step's MCP call is evaluated with; deterministic
    roles never read a profile or call an LLM."""
    need_module("app.agents.profiles")
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    from app.llm.adapter import LLMReply, ToolCall
    from app.mcp import policy as policy_mod
    from app.mcp import tool_calling

    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)

    # distinct profiles for the two LLM roles; test_architect overrides its policy role
    put_ta = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect", temperature=0.3, mcp_policy_role="optimizer"
            )
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert put_ta.status_code == 200, put_ta.text[:400]
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    # whole-map PUT at the project layer: keep the test_architect entry in the same map
    put_opt = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect", temperature=0.3, mcp_policy_role="optimizer"
            ),
            "optimizer": profile_entry("optimizer", temperature=0.7),
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert put_opt.status_code == 200, put_opt.text[:400]

    # each role sends its own prompt and temperature; no cross-application
    ta_llm = RecordingLLM('{"ok": true}')
    _runtime(app, ta_llm, "test_architect").run_step(
        "m028-ac11-ta", system="__caller_placeholder__", user="u", schema=_Out
    )
    opt_llm = RecordingLLM('{"ok": true}')
    _runtime(app, opt_llm, "optimizer", base_max_tokens=1024).run_step(
        "m028-ac11-opt", system="__caller_placeholder__", user="u", schema=_Out
    )
    ta_system = str(ta_llm.calls[0]["system"])
    opt_system = str(opt_llm.calls[0]["system"])
    assert ta_system == GOLDEN_TEST_ARCHITECT_PROMPT
    assert opt_system == GOLDEN_OPTIMIZER_PROMPT
    assert GOLDEN_OPTIMIZER_PROMPT[:40] not in ta_system
    assert GOLDEN_TEST_ARCHITECT_PROMPT[:40] not in opt_system
    assert temperature_of(ta_llm.calls[0]) == 0.3
    assert temperature_of(opt_llm.calls[0]) == 0.7

    # effective policy role: profile mcp_policy_role ("optimizer") reaches tool definitions
    # and tool execution; the policy allow-rule naming only optimizer admits the call.
    seen: list[dict[str, Any]] = []

    def fake_tool_definitions(registry: Any, connections: Any, *, rules: Any = (), role: Any = None):
        seen.append({"kind": "defs", "role": role})
        return [
            {
                "type": "function",
                "function": {
                    "name": "MCP-X:ping",
                    "description": "ping",
                    "parameters": {"type": "object", "properties": {}},
                },
            }
        ]

    def fake_execute(registry: Any, name: str, arguments: Any = None, *, rules: Any = (), role: Any = None, **_: Any):
        seen.append({"kind": "exec", "role": role, "name": name})
        return {"ok": True, "result": {"content": [{"type": "text", "text": "pong"}]}}

    monkeypatch.setattr(tool_calling, "tool_definitions", fake_tool_definitions)
    monkeypatch.setattr(tool_calling, "execute", fake_execute)

    rule_opt = {"id": "allow-opt", "then": "allow", "tools": ["MCP-X:*"], "when": {"role": ["optimizer"]}}
    tool_llm = RecordingLLM(
        replies=[
            LLMReply(content="", tool_calls=(ToolCall(id="c1", name="MCP-X:ping", arguments={}),)),
            LLMReply(content='{"ok": true}'),
        ]
    )
    _runtime(app, tool_llm, "test_architect").run_step(
        "m028-ac11-tool",
        system="__caller_placeholder__",
        user="u",
        schema=_Out,
        mcp_servers=("MCP-X",),
        mcp_registry=object(),
        mcp_rules=(rule_opt,),
    )
    roles_used = [row["role"] for row in seen]
    assert roles_used and set(roles_used) == {"optimizer"}, f"policy role override not applied: {seen}"
    # the rule the runtime honoured admits the effective role
    effective = policy_mod.decide((rule_opt,), connection="MCP-X", tool="ping", role=roles_used[0])
    assert effective["decision"] == "allow", effective

    # without the override the effective role is the catalog role, which that rule denies
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    reset = put_profiles(
        client,
        {"test_architect": profile_entry("test_architect", temperature=0.3, mcp_policy_role="test_architect")},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert reset.status_code == 200, reset.text[:400]
    seen.clear()
    tool_llm2 = RecordingLLM(
        replies=[
            LLMReply(content="", tool_calls=(ToolCall(id="c2", name="MCP-X:ping", arguments={}),)),
            LLMReply(content='{"ok": true}'),
        ]
    )
    _runtime(app, tool_llm2, "test_architect").run_step(
        "m028-ac11-tool-2",
        system="__caller_placeholder__",
        user="u",
        schema=_Out,
        mcp_servers=("MCP-X",),
        mcp_registry=object(),
        mcp_rules=(rule_opt,),
    )
    assert seen and {row["role"] for row in seen} == {"test_architect"}, seen
    denied = policy_mod.decide((rule_opt,), connection="MCP-X", tool="ping", role="test_architect")
    assert denied["decision"] != "allow", denied

    # deterministic roles: never LLM-backed, never profile-addressable
    rows = {row["role"]: row for row in client.get("/agents/roles").json()["roles"]}
    for role in DETERMINISTIC_ROLES:
        assert rows[role]["uses_llm"] is False
        assert not rows[role].get("prompt_id")
    profiles_view = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()["profiles"]
    assert set(profiles_view) == set(LLM_ROLES), profiles_view
    before = row_counts(conn)
    refused = put_profiles(
        client,
        {"analyzer": {"temperature": 0.5}},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json()),
    )
    assert refused.status_code == 422 and error_code(refused) == "unknown_role", refused.text[:300]
    assert row_counts(conn) == before


# -- AC-12 ---------------------------------------------------------------------


def test_f094_ac12_bare_app_boots_and_routes_unregistered(tmp_path: Path) -> None:
    """AC-12: bare create_app (DEFAULT_SETTING_KEYS == ()) boots; /agents/roles and
    /agents/profiles refuse 503 not_registered instead of 500 and write no row."""
    need_module("app.api.agents_router")
    from app.api import server

    assert server.DEFAULT_SETTING_KEYS == ()
    conn = fresh_db(tmp_path)
    app_bare, client_bare = make_app(conn, keys="bare")
    assert [spec.key for spec in app_bare.state.settings_registry] == []

    health = client_bare.get("/healthz")
    assert health.status_code == 200, health.text[:300]

    for method, path in (
        ("GET", "/agents/roles"),
        ("GET", "/agents/profiles"),
    ):
        resp = client_bare.request(method, path)
        assert resp.status_code == 503, f"{method} {path} bare -> {resp.status_code}: {resp.text[:200]}"
        assert error_code(resp) == "not_registered", resp.text[:200]

    put = client_bare.put(
        "/agents/profiles",
        json={"profiles": {}, "scope": "global", "scope_id": "", "if_revision": 0},
    )
    assert put.status_code == 503, put.text[:200]
    assert error_code(put) == "not_registered", put.text[:200]
    assert row_counts(conn) == (0, 0), "the bare app wrote a settings or audit row"

    # missing / wrong token is refused before any key logic (401/403)
    for headers in ({"Authorization": ""}, {"Authorization": "Bearer nope"}):
        gated = client_bare.get("/agents/roles", headers=headers)
        assert gated.status_code in (401, 403), f"bare token gate -> {gated.status_code}"
    assert row_counts(conn) == (0, 0)

    # with the shipped catalog the same routes answer 200
    _, client = make_app(conn, keys="shipped")
    assert client.get("/agents/roles").status_code == 200
    assert client.get("/agents/profiles").status_code == 200
