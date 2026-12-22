"""M-028 / F-093 acceptance oracles — Agent Profile Registry (AC-1, AC-2, AC-3, AC-5, AC-6).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the F-093 brief and
``design/00-design-plan.md`` before implementation. Expected red until
``app.agents.profiles`` / ``app.agents.catalog`` / ``app.api.agents_router`` ship
and the two keys join ``SHIPPED_SETTING_KEYS``.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):
- settings keys ``agents.profiles`` / ``agents.prompts`` (object, default ``{}``,
  non-secret) in ``SHIPPED_SETTING_KEYS``; ``DEFAULT_SETTING_KEYS == ()`` still boots;
- ``GET /agents/profiles`` → ``{profiles, roles, revision, etag, scope, scope_id}``;
- ``PUT /agents/profiles`` body ``{profiles, if_revision, scope, scope_id}``;
- typed 422 codes: ``unknown_role``, ``unknown_field``, ``invalid_type``,
  ``out_of_range``, ``unknown_prompt``, ``unknown_prompt_version``, ``secret_literal``;
- a role-bound ``AgentRuntime`` (``role=`` or ``LLMFactory.runtime_for(role)``) reads
  the effective profile on every step: temperature, ``max_tokens_cap`` as a cap
  only, ``skill_allowlist``, ``budget_tokens``; ``browser_coder`` is NOT a profile key.
"""
from __future__ import annotations

import ast
import json
import tomllib
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from agent_profile_oracle_support import (
    ALL_ROLES,
    GOLDEN_OPTIMIZER_PROMPT,
    GOLDEN_TEST_ARCHITECT_PROMPT,
    HEADERS,
    LLM_ROLES,
    OTHER_PROJECT_ID,
    OTHER_WORKSPACE_PATH,
    PROJECT_ID,
    PROFILES_KEY,
    PROMPTS_KEY,
    RAW_SECRET,
    WORKSPACE_PATH,
    RecordingLLM,
    SettingsPut,
    binding_record,
    builtin_report,
    capture_wire,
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
    skill_prompt,
    temperature_of,
)

ROOT = Path(__file__).resolve().parents[2]
APP_ROOT = ROOT / "app"

PROFILE_DEFAULT_FIELDS = {
    "prompt_id",
    "prompt_version",
    "temperature",
    "max_tokens_cap",
    "effort_min",
    "effort_max",
    "skill_allowlist",
    "mcp_policy_role",
    "budget_tokens",
}


class _Out(BaseModel):
    ok: bool


def _schema_items(client: Any) -> list[dict[str, Any]]:
    resp = client.get("/settings/schema")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    if isinstance(body, list):
        return body
    for key in ("items", "schema", "keys"):
        if isinstance(body.get(key), list):
            return body[key]
    raise AssertionError(f"unexpected /settings/schema shape: {body!r}")


# -- AC-1 ----------------------------------------------------------------------


def test_f093_ac1_settings_keys_defaults_and_shipped_composition(tmp_path: Path) -> None:
    """AC-1: both keys are declared object / default {} / non-secret; the bare app
    still boots; effective defaults for every LLM role are the documented values."""
    profiles_mod = need_module("app.agents.profiles")
    prompts_mod = need_module("app.agents.prompts")
    need_module("app.api.agents_router")
    from app.api import server

    shipped = {spec.key: spec for spec in server.SHIPPED_SETTING_KEYS}
    for key in (PROFILES_KEY, PROMPTS_KEY):
        assert key in shipped, f"{key} missing from SHIPPED_SETTING_KEYS"
        spec = shipped[key]
        assert spec.type == "object", f"{key} type {spec.type!r}"
        assert spec.default == {}, f"{key} default {spec.default!r}"
        assert spec.secret is False, f"{key} must be non-secret"

    # module-owned key tuples are merged into the shipped catalog, not duplicated
    assert getattr(profiles_mod, "PROFILES_SETTING_KEY").key == PROFILES_KEY
    assert getattr(prompts_mod, "PROMPTS_SETTING_KEY").key == PROMPTS_KEY
    agent_keys = getattr(profiles_mod, "AGENT_SETTING_KEYS", None)
    assert agent_keys is not None, "app.agents.profiles must export AGENT_SETTING_KEYS"
    assert {spec.key for spec in agent_keys} == {PROFILES_KEY, PROMPTS_KEY}

    # existing keys still compose; the shipped catalog never loses them
    for key in ("models.providers", "models.bindings", "vision.enabled"):
        assert key in shipped, f"SHIPPED_SETTING_KEYS lost existing key {key}"

    # bare create_app (DEFAULT_SETTING_KEYS == ()) stays bootable
    assert server.DEFAULT_SETTING_KEYS == ()
    conn = fresh_db(tmp_path)
    app_bare, client_bare = make_app(conn, keys="bare")
    assert client_bare.get("/healthz").status_code == 200
    assert [spec.key for spec in app_bare.state.settings_registry] == []

    # the shipped app declares both keys on /settings/schema
    app, client = make_app(conn, keys="shipped")
    items = {item.get("key"): item for item in _schema_items(client)}
    for key in (PROFILES_KEY, PROMPTS_KEY):
        assert key in items, f"{key} absent from /settings/schema"
        spec = items[key]
        assert spec.get("type") == "object"
        assert spec.get("default") == {}
        assert spec.get("secret") is False

    # effective default profile for every LLM role
    resp = get_profiles(client)
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    assert "profiles" in body and "revision" in body and "etag" in body
    profiles = body["profiles"]
    for role in LLM_ROLES:
        assert role in profiles, f"missing effective profile for {role}"
        profile = profiles[role]
        assert PROFILE_DEFAULT_FIELDS <= set(profile), profile
        assert profile["prompt_id"] == role and isinstance(profile["prompt_id"], str)
        assert profile["prompt_id"].strip() != ""
        assert profile["prompt_version"] == "1"
        assert profile["temperature"] == 0.0
        assert profile["max_tokens_cap"] is None
        assert profile["effort_min"] is None and profile["effort_max"] is None
        assert profile["skill_allowlist"] is None
        assert profile["mcp_policy_role"] == role
        assert profile["budget_tokens"] is None

    # /agents/roles carries the same default prompt_id / prompt_version
    roles = client.get("/agents/roles")
    assert roles.status_code == 200, roles.text[:400]
    rows = {row["role"]: row for row in roles.json()["roles"]}
    for role in LLM_ROLES:
        assert rows[role]["prompt_id"] == profiles[role]["prompt_id"]
        assert rows[role]["prompt_id"].strip() != ""
        assert rows[role]["prompt_version"] == "1"

    # an explicit profile supersedes the default; a role without profile keeps it
    put = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.4)},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert put.status_code == 200, put.text[:400]
    after = {r: p for r, p in get_profiles(client, scope="project", scope_id=PROJECT_ID).json()["profiles"].items()}
    assert after["optimizer"]["temperature"] == 0.4
    assert after["test_architect"]["temperature"] == 0.0
    assert app is not None


# -- AC-2 ----------------------------------------------------------------------


def test_f093_ac2_profile_validation_typed_422_zero_rows(tmp_path: Path) -> None:
    """AC-2: unknown role/field, wrong type, out-of-range and unknown prompt refs
    are refused 422 with a typed code, and no statement writes a row or audit."""
    need_module("app.agents.catalog")
    need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")
    settings_put = SettingsPut(client)

    # one valid baseline write lands and is audited
    before = row_counts(conn)
    ok = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect",
                temperature=0.2,
                max_tokens_cap=2048,
                effort_min="low",
                effort_max="high",
                skill_allowlist=["S-EVIDENCE-FIRST"],
                mcp_policy_role="test_architect",
                budget_tokens=6000,
            )
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert ok.status_code == 200, ok.text[:400]
    assert row_counts(conn)[0] == before[0] + 1
    assert row_counts(conn)[1] == before[1] + 1
    baseline = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
    assert baseline["profiles"]["test_architect"]["temperature"] == 0.2

    invalid: list[tuple[str, dict[str, Any], str]] = [
        ("alias key", {"browser_coder": profile_entry("test_architect")}, "unknown_role"),
        ("deterministic role", {"analyzer": {"temperature": 0.1}}, "unknown_role"),
        ("unknown role", {"ghost": {"temperature": 0.1}}, "unknown_role"),
        ("unknown field", {"test_architect": {"temperature": 0.1, "top_p": 0.9}}, "unknown_field"),
        ("temperature type", {"test_architect": {"temperature": "warm"}}, "invalid_type"),
        ("cap type", {"test_architect": {"max_tokens_cap": "1024"}}, "invalid_type"),
        ("allowlist type", {"test_architect": {"skill_allowlist": "S-EVIDENCE-FIRST"}}, "invalid_type"),
        ("policy role type", {"test_architect": {"mcp_policy_role": 7}}, "invalid_type"),
        ("temperature low", {"test_architect": {"temperature": -0.1}}, "out_of_range"),
        ("temperature high", {"test_architect": {"temperature": 2.1}}, "out_of_range"),
        ("cap zero", {"test_architect": {"max_tokens_cap": 0}}, "out_of_range"),
        ("cap high", {"test_architect": {"max_tokens_cap": 40000}}, "out_of_range"),
        ("budget zero", {"test_architect": {"budget_tokens": 0}}, "out_of_range"),
        ("effort unknown", {"test_architect": {"effort_min": "ultra"}}, "out_of_range"),
        ("effort inverted", {"test_architect": {"effort_min": "high", "effort_max": "low"}}, "out_of_range"),
        ("unknown prompt", {"test_architect": {"prompt_id": "ghost_prompt"}}, "unknown_prompt"),
        (
            "unknown prompt version",
            {"test_architect": {"prompt_id": "test_architect", "prompt_version": "99"}},
            "unknown_prompt_version",
        ),
    ]
    for label, profiles, expected in invalid:
        rows_before = row_counts(conn)
        rev_before = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
        resp = put_profiles(
            client,
            profiles,
            scope="project",
            scope_id=PROJECT_ID,
            if_revision=rev_before,
        )
        assert resp.status_code == 422, f"{label}: expected 422, got {resp.status_code}: {resp.text[:300]}"
        assert error_code(resp) == expected, f"{label}: {error_code(resp)!r} != {expected!r}: {resp.text[:300]}"
        assert row_counts(conn) == rows_before, f"{label}: a refused write changed rows"
        after = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
        assert after["profiles"]["test_architect"]["temperature"] == 0.2, f"{label}: effective profile changed"
        assert after["revision"] == rev_before, f"{label}: revision moved on a refusal"

    # the generic /settings/{key} write path cannot bypass the same validator
    generic = settings_put.put(
        PROFILES_KEY,
        {"browser_coder": profile_entry("test_architect")},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert generic.status_code == 422, generic.text[:300]
    assert error_code(generic) == "unknown_role", generic.text[:300]

    # body shape: profiles must be an object
    bad_shape = client.put(
        "/agents/profiles",
        json={"profiles": [], "scope": "project", "scope_id": PROJECT_ID, "if_revision": 1},
    )
    assert bad_shape.status_code == 422, bad_shape.text[:300]
    assert error_code(bad_shape) in {"invalid_type", "unknown_field"}


# -- AC-3 ----------------------------------------------------------------------


def test_f093_ac3_no_secret_literal_and_effective_view_no_echo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3: every secret literal in a profile is refused 422 secret_literal without
    echo; neither overwritten row nor effective views/schema echo the env secret."""
    need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")

    # a provider pointing at the env secret is the realistic leak surface
    prov = put_provider(client, "p1", if_revision=0)
    assert prov.status_code == 200, prov.text[:300]

    literals = [
        RAW_SECRET,
        "sk-or-v1-" + "0123456789abcdef" * 2,
        "ghp_" + "abcdefghijklmnopqrstuvwxyz0123456789",
        # assembled at runtime so no raw private-key block literal lives in source
        "-----BEGIN " + "PRIVATE KEY-----" + "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC",
        "Bearer " + "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc123def456",
    ]
    for literal in literals:
        rows = row_counts(conn)
        resp = put_profiles(
            client,
            {"test_architect": profile_entry("test_architect", skill_allowlist=[literal])},
            scope="project",
            scope_id=PROJECT_ID,
            if_revision=0,
        )
        assert resp.status_code == 422, f"{literal[:14]}… accepted: {resp.text[:300]}"
        assert error_code(resp) == "secret_literal", resp.text[:300]
        assert literal not in resp.text, "the 422 body echoed the secret literal"
        assert row_counts(conn) == rows, "a refused secret literal wrote a row"
        stored = conn.execute("SELECT value_json FROM app_settings").fetchall()
        assert all(literal not in (row[0] or "") for row in stored), "secret persisted in app_settings"

    # the prompts override validator applies the same rule
    settings_put = SettingsPut(client)
    resp = settings_put.put(
        PROMPTS_KEY,
        {"optimizer": {"1": "You are an optimizer. Key: " + "sk-or-v1-" + "ab" * 16}},
        scope="global",
    )
    assert resp.status_code == 422, resp.text[:300]
    assert error_code(resp) == "secret_literal", resp.text[:300]

    # effective views and schema never echo the env secret
    for path in ("/settings/schema", "/agents/profiles", "/agents/roles", "/models/providers"):
        view = client.get(path)
        assert view.status_code == 200, f"{path}: {view.status_code} {view.text[:200]}"
        assert RAW_SECRET not in view.text, f"{path} echoed the env secret"
    assert RAW_SECRET not in json.dumps(row_counts(conn))


# -- AC-5 ----------------------------------------------------------------------


def test_f093_ac5_profile_applied_to_step_boundaries_and_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5: temperature, max_tokens_cap (cap only), skill_allowlist, budget_tokens and
    per-role application on the real step seam; no profile / no role = baseline."""
    need_module("app.agents.profiles")
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    from app.agents.runtime import AgentRuntime, StepFailed

    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(
        tmp_path,
        projects=(
            (PROJECT_ID, WORKSPACE_PATH),
            (OTHER_PROJECT_ID, OTHER_WORKSPACE_PATH),
        ),
    )
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)
    report = builtin_report()
    monkeypatch.setattr(AgentRuntime, "_selection_source", lambda self, pins=None: report)

    evidence_prompt = skill_prompt("evidence-first.json")
    headroom_prompt = skill_prompt("headroom.json")
    declared_skills = ("S-EVIDENCE-FIRST", "S-HEADROOM")

    # 1) baseline — no profile at all, role-bound runtime
    baseline_llm = RecordingLLM('{"ok": true}')
    baseline_runtime = AgentRuntime(
        baseline_llm,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        role="test_architect",
        base_max_tokens=2048,
    )
    baseline_runtime.run_step(
        "m028-baseline-1",
        system=GOLDEN_TEST_ARCHITECT_PROMPT,
        user="requirement delta",
        schema=_Out,
        skills=declared_skills,
    )
    assert len(baseline_llm.calls) == 1
    base_call = baseline_llm.calls[0]
    assert temperature_of(base_call) == 0.0
    baseline_max = int(base_call["max_tokens"])
    assert baseline_max >= 2048, f"baseline max_tokens {baseline_max} ignores the binding ceiling"
    assert evidence_prompt in str(base_call["system"])
    assert headroom_prompt in str(base_call["system"])

    # 2) profile with low cap + temperature + allowlist at project scope
    put = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect",
                temperature=0.3,
                max_tokens_cap=1024,
                effort_min="low",
                effort_max="high",
                skill_allowlist=["S-EVIDENCE-FIRST"],
                mcp_policy_role="test_architect",
                budget_tokens=200000,
            )
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert put.status_code == 200, put.text[:400]
    llm = RecordingLLM('{"ok": true}')
    runtime = AgentRuntime(
        llm,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        role="test_architect",
        base_max_tokens=2048,
    )
    runtime.run_step(
        "m028-profile-1",
        system=GOLDEN_TEST_ARCHITECT_PROMPT,
        user="requirement delta",
        schema=_Out,
        skills=declared_skills,
    )
    assert len(llm.calls) == 1, llm.calls
    call = llm.calls[0]
    assert temperature_of(call) == 0.3
    assert int(call["max_tokens"]) == min(baseline_max, 1024) == 1024
    assert evidence_prompt in str(call["system"])
    assert headroom_prompt not in str(call["system"]), "a skill outside skill_allowlist leaked into the prompt"

    # 3) a high cap never raises the baseline ceiling
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    high_cap = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect",
                temperature=0.3,
                max_tokens_cap=32768,
                skill_allowlist=["S-EVIDENCE-FIRST"],
            )
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert high_cap.status_code == 200, high_cap.text[:400]
    runtime.run_step(
        "m028-profile-2",
        system=GOLDEN_TEST_ARCHITECT_PROMPT,
        user="requirement delta",
        schema=_Out,
        skills=declared_skills,
    )
    assert len(llm.calls) == 2
    assert int(llm.calls[1]["max_tokens"]) == baseline_max, "max_tokens_cap raised the baseline ceiling"

    # 4) budget_tokens exceeded ⇒ typed budget_exceeded, zero outbound request
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    low_budget = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect",
                temperature=0.3,
                budget_tokens=10,
                skill_allowlist=["S-EVIDENCE-FIRST"],
            )
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert low_budget.status_code == 200, low_budget.text[:400]
    calls_before = len(llm.calls)
    with pytest.raises(StepFailed) as excinfo:
        runtime.run_step(
            "m028-budget-1",
            system=GOLDEN_TEST_ARCHITECT_PROMPT,
            user="requirement delta",
            schema=_Out,
            skills=declared_skills,
        )
    assert "budget_exceeded" in str(getattr(excinfo.value, "reason", "") or excinfo.value)
    assert len(llm.calls) == calls_before, "a budget-exceeded step still issued an LLM request"

    # 5) role without profile (other project) stays baseline 0.0
    opt_llm = RecordingLLM('{"ok": true}')
    opt_runtime = AgentRuntime(
        opt_llm,
        settings=app.state.settings,
        project_id=OTHER_PROJECT_ID,
        role="optimizer",
        base_max_tokens=1024,
    )
    opt_runtime.run_step(
        "m028-opt-default",
        system=GOLDEN_OPTIMIZER_PROMPT,
        user="bind the case",
        schema=_Out,
    )
    assert temperature_of(opt_llm.calls[0]) == 0.0

    # 6) optimizer profile applies to its own role only (whole-map PUT keeps the
    # test_architect entry at the same project layer, CAS: current project revision)
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    put_opt = put_profiles(
        client,
        {
            "test_architect": profile_entry(
                "test_architect",
                temperature=0.3,
                skill_allowlist=["S-EVIDENCE-FIRST"],
                budget_tokens=200000,
            ),
            "optimizer": profile_entry("optimizer", temperature=0.7),
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert put_opt.status_code == 200, put_opt.text[:400]
    opt_llm2 = RecordingLLM('{"ok": true}')
    opt_runtime2 = AgentRuntime(
        opt_llm2,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        role="optimizer",
        base_max_tokens=1024,
    )
    opt_runtime2.run_step(
        "m028-opt-profile",
        system=GOLDEN_OPTIMIZER_PROMPT,
        user="bind the case",
        schema=_Out,
    )
    assert temperature_of(opt_llm2.calls[0]) == 0.7
    ta_llm = RecordingLLM('{"ok": true}')
    ta_runtime = AgentRuntime(
        ta_llm,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        role="test_architect",
        base_max_tokens=2048,
    )
    ta_runtime.run_step(
        "m028-cross-check",
        system=GOLDEN_TEST_ARCHITECT_PROMPT,
        user="requirement delta",
        schema=_Out,
    )
    assert temperature_of(ta_llm.calls[0]) == 0.3, "optimizer profile leaked into test_architect"

    # 7) a runtime with no role keeps the baseline even when profiles exist
    free_llm = RecordingLLM('{"ok": true}')
    free_runtime = AgentRuntime(
        free_llm,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        base_max_tokens=2048,
    )
    free_runtime.run_step(
        "m028-roleless",
        system=GOLDEN_TEST_ARCHITECT_PROMPT,
        user="requirement delta",
        schema=_Out,
        max_tokens=512,
    )
    assert temperature_of(free_llm.calls[0]) == 0.0
    assert int(free_llm.calls[0]["max_tokens"]) == 512

    # 8) the wire temperature reaches the OpenAI-compatible payload
    wire = capture_wire(monkeypatch, '{"ok": true}')
    client_llm = app.state.llm_factory.client_for("test_architect")
    client_llm.complete(system="sys", user="usr", max_tokens=16, temperature=0.3)
    client_llm.complete(system="sys", user="usr", max_tokens=16)
    assert len(wire) == 2, wire
    assert wire[0]["temperature"] == 0.3, wire[0]
    assert wire[1]["temperature"] == 0.0, wire[1]


# -- AC-6 ----------------------------------------------------------------------


def test_f093_ac6_security_dependencies_schema_and_frozen_contracts(tmp_path: Path) -> None:
    """AC-6: no code-exec/dynamic import in profile modules, dependencies unchanged,
    schema v7 and the M-016/M-026 frozen contracts untouched."""
    need_module("app.agents.catalog")
    need_module("app.agents.profiles")
    need_module("app.agents.prompts")
    need_module("app.api.agents_router")
    from app.agents import catalog
    from app.api import events, server
    from app.models import bindings as bindings_mod
    from app.storage import migrations

    # --- static: profile values are data, never code
    new_files = (
        "app/agents/catalog.py",
        "app/agents/profiles.py",
        "app/agents/prompts.py",
        "app/api/agents_router.py",
    )
    forbidden_call_names = {"eval", "exec", "compile", "__import__"}
    forbidden_attr_names = {"system", "popen", "spawn", "run", "call", "check_output", "Popen"}
    for rel in new_files:
        path = APP_ROOT / rel.removeprefix("app/")
        assert path.exists(), f"missing module file {rel}"
        source = path.read_text(encoding="utf-8")
        assert "importlib" not in source, f"{rel} imports importlib"
        assert "subprocess" not in source, f"{rel} imports subprocess"
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name):
                    assert func.id not in forbidden_call_names, f"{rel} calls {func.id}()"
                elif isinstance(func, ast.Attribute) and func.attr in forbidden_attr_names:
                    base = func.value.id if isinstance(func.value, ast.Name) else ""
                    assert base not in {"os", "subprocess", "importlib", "shutil"}, (
                        f"{rel} calls {base}.{func.attr}()"
                    )

    # --- dependencies unchanged (pydantic, fastapi, uvicorn only)
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    deps = pyproject["project"]["dependencies"]
    assert deps == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ], f"pyproject dependencies changed: {deps}"

    # --- schema v7 and the migration ladder are untouched by M-028
    assert migrations.SCHEMA_VERSION == 10
    assert set(migrations._LADDER) == set(range(1, 11))
    migration_src = Path(migrations.__file__).read_text(encoding="utf-8")
    for needle in ("agents.profiles", "agents.prompts", "agent_profiles", "prompt_templates"):
        assert needle not in migration_src, f"M-028 touched migrations.py ({needle})"
    conn = fresh_db(tmp_path)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(app_settings)")}
    assert not any("agent" in col for col in columns), columns

    # --- models.bindings contract still holds (5 keys, 4 fields, same response shape)
    assert bindings_mod.BINDINGS_KEY == "models.bindings"
    assert tuple(bindings_mod.ROLES) == ALL_ROLES
    import dataclasses

    fields = {f.name for f in dataclasses.fields(bindings_mod.Binding)}
    assert fields == {"provider_id", "model", "max_tokens", "fallback"}, fields

    _, client = make_app(conn, keys="shipped")
    listed = client.get("/models/bindings")
    assert listed.status_code == 200, listed.text[:300]
    body = listed.json()
    assert {"bindings", "revision", "etag", "missing_roles"} <= set(body)
    assert list(body["bindings"]) == list(ALL_ROLES)
    if "roles" in body:
        assert body["roles"] == list(ALL_ROLES)
    contract = getattr(server, "MODEL_BINDINGS_CONTRACT", None)
    if contract is not None:
        assert set(contract) >= {"bindings", "revision", "etag", "missing_roles"}

    # --- WS frame stays the 8 shipped events
    assert tuple(events.WS_EVENT_NAMES) == (
        "session.started",
        "agent.status",
        "sop.updated",
        "test.progress",
        "healing.diff_ready",
        "session.completed",
        "session.error",
        "settings.changed",
    )

    # --- catalog roles equal the service role vocabulary in fixed order
    cat_roles = getattr(catalog, "ROLES", None)
    assert cat_roles is not None, "app.agents.catalog must export ROLES"
    assert tuple(cat_roles) == ALL_ROLES
    assert tuple(getattr(catalog, "LLM_ROLES", ())) == LLM_ROLES
    assert HEADERS  # shared auth header constant stays referenced
    assert binding_record is not None and put_bindings is not None
