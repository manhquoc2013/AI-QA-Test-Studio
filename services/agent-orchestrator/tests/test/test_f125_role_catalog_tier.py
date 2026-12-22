"""M-028 / F-125 acceptance oracles — Role Catalog Tier & Complexity Inputs (AC-19..AC-22).

Wave 1, test-first, written from ``ba/00-lean-spec.md``,
``design/00-design-plan.md`` and ``feature-brief.md`` before the backend wave
lands. Expected RED on the missing F-125 seams; GREEN once
``app.agents.catalog`` carries ``tier`` + ``tier_for_role`` / ``adjusted_tier`` /
``effective_tier`` and ``app.agents.profiles`` accepts the additive ``tier``
field.

Pinned contract (design §Seams & contracts):
- ``catalog.RoleCatalogEntry`` gains a trailing ``tier: int = 0``; ``CATALOG``
  tiers: analyzer 0, orchestrator 1, test_architect 2, optimizer 3,
  runner_healer 4; ``tier_for_role`` resolves aliases through ``normalize_role``
  (``browser_coder`` -> 3) and returns ``None`` for unknown/non-str roles.
- ``TIER_OFFSETS == {"minimal": -1, "low": 0, "medium": 0, "high": 1}``;
  ``adjusted_tier`` clamps to 1..4; ``effective_tier(role, *, signals=, level=,
  pinned_tier=)`` returns ``None`` for an unknown role, the catalog tier for a
  deterministic role (ignoring signals/level/pinned), a valid pinned int for an
  LLM role, else the catalog tier adjusted by the M-017 complexity level from
  ``complexity.score`` / ``level_for_score`` (no signal -> catalog tier).
- ``profiles.PROFILE_FIELDS`` appends ``tier`` (10th); ``default_profile`` adds
  ``tier: None``; validation: ``None`` ok, non-int/bool -> ``invalid_type``,
  outside 1..4 -> ``out_of_range``; typed 422 with zero rows/audit; a legacy
  9-field profile stays valid and reads with ``tier: null``.
- AC-22 freezes the shipped M-028 contracts (prompt golden SHA-256, bindings
  shape, readiness, schema/deps, no exec/network).
"""
from __future__ import annotations

import ast
import hashlib
import socket
import sqlite3
import subprocess
import tomllib
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from agent_profile_oracle_support import (
    ALL_ROLES,
    ALIAS_ROLE,
    DETERMINISTIC_ROLES,
    GOLDEN_BY_ROLE,
    LLM_ROLES,
    PROJECT_ID,
    RAW_SECRET,
    SettingsPut,
    error_code,
    fresh_db,
    get_profiles,
    make_app,
    need_module,
    profile_entry,
    put_profiles,
    revision_of,
    row_counts,
    seed_llm,
)

ROOT = Path(__file__).resolve().parents[2]
APP_ROOT = ROOT / "app"


def _callable(module: Any, name: str) -> Any:
    fn = getattr(module, name, None)
    if not callable(fn):
        pytest.fail(
            f"{module.__name__}.{name} is not implemented yet (F-125 wave-1 red oracle)",
            pytrace=False,
        )
    return fn


def _require_attr(module: Any, name: str) -> Any:
    if not hasattr(module, name):
        pytest.fail(
            f"{module.__name__}.{name} is not implemented yet (F-125 wave-1 red oracle)",
            pytrace=False,
        )
    return getattr(module, name)


def _catalog_ready() -> Any:
    catalog = need_module("app.agents.catalog")
    _callable(catalog, "tier_for_role")
    _callable(catalog, "adjusted_tier")
    _callable(catalog, "effective_tier")
    _require_attr(catalog, "TIER_OFFSETS")
    return catalog


# -- AC-19 ---------------------------------------------------------------------


def test_f125_ac19_catalog_tiers_alias_unknown_lookup_and_additive_constructor() -> None:
    """AC-19: each of the 5 roles has one fixed tier on its catalog entry and through
    the lookup; the alias resolves to optimizer's tier; unknown/non-str roles return
    None without raising; the positional 5-arg constructor stays valid."""
    catalog = need_module("app.agents.catalog")
    tier_for_role = _callable(catalog, "tier_for_role")

    expected = {
        "analyzer": 0,
        "orchestrator": 1,
        "test_architect": 2,
        "optimizer": 3,
        "runner_healer": 4,
    }
    assert set(expected) == set(ALL_ROLES)
    for role, tier in expected.items():
        entry = catalog.entry(role)
        assert getattr(entry, "tier", None) == tier, f"{role}: entry.tier"
        assert tier_for_role(role) == tier, f"{role}: tier_for_role"

    # alias browser_coder shares optimizer's tier
    assert tier_for_role(ALIAS_ROLE) == 3 == tier_for_role("optimizer")

    # unknown roles and non-strings return None, never raise
    for probe in ("ghost", "", "Test_Architect", None, 17, object()):
        assert tier_for_role(probe) is None, f"probe {probe!r}"

    # the existing positional 5-argument constructor stays valid; tier is additive, default 0
    legacy = catalog.RoleCatalogEntry(
        "test_architect", True, "test_architect", "test_architect", "1"
    )
    assert legacy.role == "test_architect" and legacy.uses_llm is True
    assert legacy.mcp_policy_role == "test_architect"
    assert legacy.prompt_id == "test_architect" and legacy.prompt_version == "1"
    assert getattr(legacy, "tier", None) == 0


def test_f125_ac19_catalog_identity_single_tier_source_and_wire_untouched(tmp_path: Path) -> None:
    """AC-19: role order, uses_llm, mcp_policy_role, prompt refs, aliases and the
    5 models.bindings keys are unchanged; there is no second role->tier table; the
    token-gated /agents/roles route keeps its 5-role order."""
    catalog = need_module("app.agents.catalog")
    tier_for_role = _callable(catalog, "tier_for_role")
    from app.models import bindings as bindings_mod

    assert tuple(catalog.ROLES) == ALL_ROLES
    assert tuple(catalog.LLM_ROLES) == LLM_ROLES
    assert dict(catalog.ROLE_ALIASES) == {ALIAS_ROLE: "optimizer"}
    assert tuple(bindings_mod.ROLES) == ALL_ROLES
    want_prompts = {"test_architect": ("test_architect", "1"), "optimizer": ("optimizer", "1")}
    for role in ALL_ROLES:
        entry = catalog.entry(role)
        assert entry.role == role
        assert entry.uses_llm is (role in LLM_ROLES)
        assert entry.mcp_policy_role == role
        expected_prompt = want_prompts.get(role)
        if expected_prompt is None:
            assert entry.prompt_id is None and entry.prompt_version is None
        else:
            assert (entry.prompt_id, entry.prompt_version) == expected_prompt

    # no second role->tier table anywhere in the catalog module
    roles = set(catalog.ROLES)
    tables = [
        name
        for name, value in vars(catalog).items()
        if isinstance(value, dict)
        and roles <= set(value)
        and all(isinstance(v, int) and not isinstance(v, bool) for v in value.values())
    ]
    assert tables == [], f"second role->tier table(s) in catalog: {tables}"
    assert [tier_for_role(role) for role in catalog.ROLES] == [2, 0, 3, 4, 1]

    # token gate on /agents/roles unchanged; tier lookup is catalog metadata
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")
    assert client.get("/agents/roles", headers={"Authorization": ""}).status_code == 401
    resp = client.get("/agents/roles")
    assert resp.status_code == 200, resp.text[:300]
    assert [row["role"] for row in resp.json()["roles"]] == list(ALL_ROLES)


# -- AC-20 ---------------------------------------------------------------------


def test_f125_ac20_offsets_clamp_boundaries_and_no_signal_default() -> None:
    """AC-20: the offset table, clamp boundaries 1/4, no-signal catalog default and
    M-017 TaskSignals-driven levels for the two LLM roles."""
    catalog = _catalog_ready()
    tier_for_role = catalog.tier_for_role
    adjusted_tier = catalog.adjusted_tier
    effective_tier = catalog.effective_tier
    offsets = _require_attr(catalog, "TIER_OFFSETS")

    assert dict(offsets) == {"minimal": -1, "low": 0, "medium": 0, "high": 1}

    # clamp boundaries: base 1 + minimal -> 1; base 4 + high -> 4; never 0 for an LLM role
    assert adjusted_tier(1, "minimal") == 1
    assert adjusted_tier(4, "high") == 4
    assert adjusted_tier(2, "minimal") == 1
    assert adjusted_tier(3, "high") == 4
    assert adjusted_tier(1, "high") == 2
    assert adjusted_tier(4, "minimal") == 3

    # low and medium are neutral; unknown/absent level leaves the base; base is clamped
    for base in (1, 2, 3, 4):
        assert adjusted_tier(base, "low") == base
        assert adjusted_tier(base, "medium") == base
        assert adjusted_tier(base, None) == base
        assert adjusted_tier(base, "ultra") == base
    assert adjusted_tier(0, "low") == 1
    assert adjusted_tier(5, "high") == 4

    # no signal => catalog tier (alias included)
    for role in ALL_ROLES:
        assert effective_tier(role) == tier_for_role(role)
    assert effective_tier(ALIAS_ROLE) == 3

    # explicit level
    assert effective_tier("test_architect", level="minimal") == 1
    assert effective_tier("optimizer", level="high") == 4
    assert effective_tier("test_architect", level="high") == 3
    assert effective_tier("optimizer", level="minimal") == 2
    assert effective_tier("test_architect", level="low") == 2
    assert effective_tier("test_architect", level="medium") == 2

    # TaskSignals from M-017 drive the level: empty -> minimal; healing+diff+ambiguity+2 retries
    # -> score 30+14+10+12 = 66 -> high
    from app.agents.complexity import TaskSignals

    minimal_sig = TaskSignals()
    high_sig = TaskSignals(
        retry_count=2, task_class="healing", artifact_kind="diff", ambiguity_markers=3
    )
    assert effective_tier("test_architect", signals=minimal_sig) == 1
    assert effective_tier("optimizer", signals=minimal_sig) == 2
    assert effective_tier("test_architect", signals=high_sig) == 3
    assert effective_tier("optimizer", signals=high_sig) == 4

    # a valid explicit level wins over signals; an invalid level falls back to signals then base
    assert effective_tier("optimizer", signals=high_sig, level="minimal") == 2
    assert effective_tier("optimizer", signals=high_sig, level="bogus") == 4
    assert effective_tier("optimizer", level="bogus") == 3


def test_f125_ac20_deterministic_roles_stay_on_catalog_tier_and_unknown_role_is_none() -> None:
    """AC-20: a deterministic role returns its catalog tier unadjusted; an unknown
    role returns None even with signals/level/pinned supplied."""
    catalog = _catalog_ready()
    effective_tier = catalog.effective_tier
    from app.agents.complexity import TaskSignals

    high_sig = TaskSignals(
        retry_count=2, task_class="healing", artifact_kind="diff", ambiguity_markers=3
    )
    minimal_sig = TaskSignals()
    expected = {"analyzer": 0, "orchestrator": 1, "runner_healer": 4}
    assert set(expected) == set(DETERMINISTIC_ROLES)
    for role, tier in expected.items():
        assert catalog.entry(role).uses_llm is False
        for signals in (None, minimal_sig, high_sig):
            assert effective_tier(role, signals=signals) == tier, (role, signals)
            assert effective_tier(role, signals=signals, level="high") == tier
            assert effective_tier(role, signals=signals, level="minimal") == tier
        # a pin is not applied to a deterministic role (design: deterministic ignores pinned)
        assert effective_tier(role, level="high", pinned_tier=2) == tier

    assert effective_tier("ghost") is None
    assert effective_tier("ghost", signals=high_sig, level="high", pinned_tier=2) is None
    assert effective_tier(None) is None
    assert effective_tier(17) is None


def test_f125_ac20_tier_math_reuses_m017_is_deterministic_and_pure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-20 / NFR-6: the resolver bands through complexity.score + level_for_score
    (m017.2), returns the same output for the same input, and touches no network,
    DB, subprocess or environment; catalog.py stays a pure stdlib leaf."""
    catalog = _catalog_ready()
    tier_for_role = catalog.tier_for_role
    adjusted_tier = catalog.adjusted_tier
    effective_tier = catalog.effective_tier
    from app.agents import complexity

    assert complexity.POLICY_VERSION == "m017.2"
    assert tuple(complexity.LEVELS) == ("minimal", "low", "medium", "high")

    # one signal bundle per M-017 band; the expected level comes from M-017 itself
    bundles = (
        complexity.TaskSignals(),  # score 0 -> minimal
        complexity.TaskSignals(retry_count=1),  # score 15 -> low
        complexity.TaskSignals(retry_count=2, artifact_kind="diff"),  # score 40 -> medium
        complexity.TaskSignals(
            retry_count=2, task_class="healing", artifact_kind="diff", ambiguity_markers=3
        ),  # score 66 -> high
    )
    bands: list[tuple[str, int]] = []
    for signals in bundles:
        total = complexity.score(signals)
        level = complexity.level_for_score(total)
        bands.append((level, total))
        assert effective_tier("test_architect", signals=signals) == adjusted_tier(2, level)
    assert [level for level, _ in bands] == ["minimal", "low", "medium", "high"]
    assert [total for _, total in bands] == [0, 15, 40, 66]

    # same input => same output
    for _ in range(5):
        assert tier_for_role("browser_coder") == 3
        assert adjusted_tier(3, "high") == 4
        assert effective_tier("optimizer", signals=bundles[3]) == 4

    # zero network / DB / subprocess / env dependence
    def boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("F-125 tier math must not touch I/O")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(sqlite3, "connect", boom)
    monkeypatch.setattr(subprocess, "run", boom)
    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setenv("QA_ORCH_TIER", "4")
    assert tier_for_role("test_architect") == 2
    assert adjusted_tier(2, "minimal") == 1
    assert effective_tier("optimizer", signals=bundles[0]) == 2
    assert effective_tier("optimizer", pinned_tier=4) == 4

    # static: catalog.py stays a pure leaf (no exec/import/network seams)
    source = Path(catalog.__file__).read_text(encoding="utf-8")
    for needle in ("importlib", "subprocess", "socket", "sqlite3", "urllib", "requests"):
        assert needle not in source, f"app/agents/catalog.py references {needle}"
    tree = ast.parse(source)
    forbidden_calls = {"eval", "exec", "compile", "__import__"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in forbidden_calls, f"catalog.py calls {node.func.id}()"


# -- AC-21 ---------------------------------------------------------------------


def test_f125_ac21_profile_tier_write_round_trip_audit_and_legacy_compat(tmp_path: Path) -> None:
    """AC-21: tier is the additive 10th profile field; a valid write persists 1
    app_settings row + 1 audit row and reads back; tier=null/absent defaults to null
    and a legacy 9-field profile validates and reads unchanged."""
    profiles = need_module("app.agents.profiles")
    need_module("app.api.agents_router")

    expected_fields = (
        "prompt_id",
        "prompt_version",
        "temperature",
        "max_tokens_cap",
        "effort_min",
        "effort_max",
        "skill_allowlist",
        "mcp_policy_role",
        "budget_tokens",
        "tier",
    )
    assert tuple(profiles.PROFILE_FIELDS) == expected_fields, profiles.PROFILE_FIELDS
    for role in LLM_ROLES:
        defaults = profiles.default_profile(role)
        assert "tier" in defaults and defaults["tier"] is None, defaults
        assert set(defaults) == set(expected_fields)

    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")

    # effective view for an untouched app carries the additive key tier: null
    base = get_profiles(client)
    assert base.status_code == 200, base.text[:300]
    for role in LLM_ROLES:
        profile = base.json()["profiles"][role]
        assert "tier" in profile and profile["tier"] is None, profile
        assert profile["temperature"] == 0.0
        assert profile["mcp_policy_role"] == role
        assert profile["prompt_id"] == role and profile["prompt_version"] == "1"

    # valid write: one app_settings row + one audit row, revision moves, GET returns tier
    before = row_counts(conn)
    put = put_profiles(
        client,
        {
            "test_architect": profile_entry("test_architect", tier=2),
            "optimizer": profile_entry("optimizer", tier=4),
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert put.status_code == 200, put.text[:400]
    after = row_counts(conn)
    assert after[0] == before[0] + 1, "valid tier write must add one app_settings row"
    assert after[1] == before[1] + 1, "valid tier write must add one audit row"
    written = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
    assert written["revision"] == 1
    assert written["profiles"]["test_architect"]["tier"] == 2
    assert written["profiles"]["optimizer"]["tier"] == 4
    for role in LLM_ROLES:
        value = written["profiles"][role]["tier"]
        assert isinstance(value, int) and not isinstance(value, bool)

    # update the same layer: settings row reused, one more audit row, revision grows
    updated = put_profiles(
        client,
        {
            "test_architect": profile_entry("test_architect", tier=1),
            "optimizer": profile_entry("optimizer", tier=None),
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=1,
    )
    assert updated.status_code == 200, updated.text[:400]
    after_update = row_counts(conn)
    assert after_update[0] == after[0], "an update rewrites the same app_settings row"
    assert after_update[1] == after[1] + 1, "an update appends one audit row"
    view = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
    assert view["revision"] == 2
    assert view["profiles"]["test_architect"]["tier"] == 1
    assert view["profiles"]["optimizer"]["tier"] is None

    # generic /settings/agents.profiles path validates and stores tier too
    settings_put = SettingsPut(client)
    generic = settings_put.put(
        "agents.profiles",
        {"optimizer": profile_entry("optimizer", tier=3)},
        scope="global",
    )
    assert generic.status_code == 200, generic.text[:400]
    assert get_profiles(client).json()["profiles"]["optimizer"]["tier"] == 3

    # legacy 9-field profile (no tier key) validates, stores and reads with tier: null
    legacy = {
        "prompt_id": "optimizer",
        "prompt_version": "1",
        "temperature": 0.4,
        "max_tokens_cap": None,
        "effort_min": None,
        "effort_max": None,
        "skill_allowlist": None,
        "mcp_policy_role": "optimizer",
        "budget_tokens": None,
    }
    cleaned = profiles.validate_profile_map({"optimizer": legacy})
    assert cleaned["optimizer"] == legacy, "legacy 9-field map must validate unchanged"
    assert "tier" not in cleaned["optimizer"]
    rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    legacy_put = put_profiles(
        client,
        {"optimizer": legacy},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev,
    )
    assert legacy_put.status_code == 200, legacy_put.text[:400]
    legacy_view = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()["profiles"][
        "optimizer"
    ]
    assert legacy_view["temperature"] == 0.4
    assert legacy_view["tier"] is None
    assert legacy_view["mcp_policy_role"] == "optimizer"
    via_read = profiles.read_profile(app.state.settings, "optimizer", project_id=PROJECT_ID)
    assert via_read["temperature"] == 0.4 and via_read["tier"] is None


def test_f125_ac21_profile_tier_validation_typed_422_zero_rows(tmp_path: Path) -> None:
    """AC-21: wrong type, out-of-range, deterministic/unknown roles, unknown fields
    and secrets are refused 422 typed with zero rows/audit and no revision move;
    boundaries 1 and 4 are accepted; the generic settings path shares the validator."""
    profiles = need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    conn = fresh_db(tmp_path)
    _, client = make_app(conn, keys="shipped")

    # baseline accepted tier write
    ok = put_profiles(
        client,
        {"test_architect": profile_entry("test_architect", tier=2)},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert ok.status_code == 200, ok.text[:400]

    invalid: list[tuple[str, dict[str, Any], str]] = [
        ("bool true", {"test_architect": profile_entry("test_architect", tier=True)}, "invalid_type"),
        ("bool false", {"test_architect": profile_entry("test_architect", tier=False)}, "invalid_type"),
        ("string digits", {"test_architect": profile_entry("test_architect", tier="2")}, "invalid_type"),
        ("string level", {"test_architect": profile_entry("test_architect", tier="high")}, "invalid_type"),
        ("float whole", {"test_architect": profile_entry("test_architect", tier=2.0)}, "invalid_type"),
        ("float fraction", {"test_architect": profile_entry("test_architect", tier=3.5)}, "invalid_type"),
        ("zero", {"test_architect": profile_entry("test_architect", tier=0)}, "out_of_range"),
        ("five", {"test_architect": profile_entry("test_architect", tier=5)}, "out_of_range"),
        ("negative", {"test_architect": profile_entry("test_architect", tier=-1)}, "out_of_range"),
        ("deterministic role", {"analyzer": {"tier": 2}}, "unknown_role"),
        ("unknown role", {"ghost": {"tier": 2}}, "unknown_role"),
        ("alias role", {"browser_coder": {"tier": 2}}, "unknown_role"),
        ("unknown other field", {"test_architect": {"tier": 2, "tier_pin": 1}}, "unknown_field"),
    ]
    for label, payload, expected in invalid:
        rows_before = row_counts(conn)
        current = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
        rev_before = revision_of(current)
        resp = put_profiles(
            client, payload, scope="project", scope_id=PROJECT_ID, if_revision=rev_before
        )
        assert resp.status_code == 422, f"{label}: expected 422, got {resp.status_code}: {resp.text[:300]}"
        assert error_code(resp) == expected, (
            f"{label}: {error_code(resp)!r} != {expected!r}: {resp.text[:300]}"
        )
        assert row_counts(conn) == rows_before, f"{label}: a refused write changed rows"
        after = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
        assert after["revision"] == rev_before, f"{label}: revision moved on a refusal"
        assert after["profiles"]["test_architect"]["tier"] == 2, f"{label}: effective tier changed"

    # secret literal is still refused before any echo/persistence, even beside a valid tier
    rows_before = row_counts(conn)
    rev_before = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    secret = put_profiles(
        client,
        {"test_architect": profile_entry("test_architect", tier=2, skill_allowlist=[RAW_SECRET])},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=rev_before,
    )
    assert secret.status_code == 422 and error_code(secret) == "secret_literal", secret.text[:300]
    assert RAW_SECRET not in secret.text
    assert row_counts(conn) == rows_before

    # boundaries 1 and 4 are accepted
    for tier in (1, 4):
        rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
        resp = put_profiles(
            client,
            {"test_architect": profile_entry("test_architect", tier=tier)},
            scope="project",
            scope_id=PROJECT_ID,
            if_revision=rev,
        )
        assert resp.status_code == 200, f"tier={tier}: {resp.text[:300]}"
        current = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()["profiles"]
        assert current["test_architect"]["tier"] == tier

    # the generic /settings path shares the same validator
    settings_put = SettingsPut(client)
    generic = settings_put.put(
        "agents.profiles",
        {"test_architect": profile_entry("test_architect", tier=5)},
        scope="global",
    )
    assert generic.status_code == 422 and error_code(generic) == "out_of_range", generic.text[:300]

    # token gate sits before the body: an unauthenticated PUT writes nothing
    rows_before = row_counts(conn)
    rev_before = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    gated = client.put(
        "/agents/profiles",
        json={
            "profiles": {"optimizer": profile_entry("optimizer", tier=3)},
            "scope": "project",
            "scope_id": PROJECT_ID,
            "if_revision": rev_before,
        },
        headers={"Authorization": ""},
    )
    assert gated.status_code == 401, gated.text[:300]
    assert row_counts(conn) == rows_before

    # static: profile validation never opens an exec or network seam
    source = Path(profiles.__file__).read_text(encoding="utf-8")
    for needle in ("importlib", "subprocess", "socket", "sqlite3", "urllib", "requests"):
        assert needle not in source, f"app/agents/profiles.py references {needle}"
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"eval", "exec", "compile", "__import__"}


def test_f125_ac21_profile_tier_pins_effective_tier_and_null_falls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-21 / AC-20: an explicit profile tier pins the effective tier (wins over the
    catalog tier and ignores complexity offsets); tier null falls back to catalog +
    complexity; out-of-domain pinned values are ignored."""
    profiles = need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    catalog = _catalog_ready()
    from app.agents.complexity import TaskSignals

    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    ok = put_profiles(
        client,
        {
            "test_architect": profile_entry("test_architect", tier=None),
            "optimizer": profile_entry("optimizer", tier=1),
        },
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert ok.status_code == 200, ok.text[:400]
    view = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()["profiles"]
    arch, opt = view["test_architect"], view["optimizer"]
    assert arch["tier"] is None and opt["tier"] == 1

    high_sig = TaskSignals(
        retry_count=2, task_class="healing", artifact_kind="diff", ambiguity_markers=3
    )  # M-017 score 66 -> high -> +1
    minimal_sig = TaskSignals()  # score 0 -> minimal -> -1

    # explicit profile tier pins the tier: wins over catalog and ignores complexity
    assert catalog.effective_tier("optimizer", signals=high_sig, pinned_tier=opt["tier"]) == 1
    assert catalog.effective_tier("optimizer", level="high", pinned_tier=opt["tier"]) == 1
    assert catalog.effective_tier("optimizer", pinned_tier=opt["tier"]) == 1
    assert profiles.read_profile(app.state.settings, "optimizer", project_id=PROJECT_ID)["tier"] == 1

    # tier null/absent => catalog tier + complexity (AC-20)
    assert catalog.effective_tier("test_architect", signals=high_sig, pinned_tier=arch["tier"]) == 3
    assert catalog.effective_tier(
        "test_architect", signals=minimal_sig, pinned_tier=arch["tier"]
    ) == 1
    assert catalog.effective_tier("test_architect", pinned_tier=arch["tier"]) == 2

    # out-of-domain pinned values are ignored; validation is profiles.py's job
    for bad in (0, 5, -1, True, "1", 1.0):
        assert catalog.effective_tier("optimizer", level="minimal", pinned_tier=bad) == 2, bad
        assert catalog.effective_tier("optimizer", level="high", pinned_tier=bad) == 4, bad

    # no network/subprocess on the resolver or the read path
    def boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("F-125 pin path must not touch external I/O")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(subprocess, "run", boom)
    assert catalog.effective_tier("optimizer", signals=high_sig, pinned_tier=1) == 1
    again = get_profiles(client, scope="project", scope_id=PROJECT_ID)
    assert again.status_code == 200
    assert again.json()["profiles"]["optimizer"]["tier"] == 1


# -- AC-22 ---------------------------------------------------------------------


def test_f125_ac22_shipped_m028_contracts_prompts_bindings_readiness_and_schema_frozen(
    tmp_path: Path,
) -> None:
    """AC-22: the shipped M-028 contracts stay unchanged without loosening: 5 roles,
    uses_llm only on test_architect/optimizer, prompt golden SHA-256, /agents/roles,
    readiness, /models/bindings 5-key shape, current schema head / deps / no exec path."""
    catalog = need_module("app.agents.catalog")
    prompts = need_module("app.agents.prompts")
    need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    from app.api import events, server
    from app.llm.factory import LLMFactory
    from app.models import bindings as bindings_mod
    from app.storage import migrations

    # --- catalog identity / uses_llm
    assert tuple(catalog.ROLES) == ALL_ROLES
    assert tuple(catalog.LLM_ROLES) == LLM_ROLES
    for role in ALL_ROLES:
        assert catalog.entry(role).uses_llm is (role in LLM_ROLES)
        assert catalog.is_known_role(role) is True
    assert catalog.normalize_role(ALIAS_ROLE) == "optimizer"

    # --- prompt defaults byte-identical with the pre-M-028 golden SHA-256
    assert prompts.DEFAULT_PROMPT_VERSION == "1"
    golden_sha = {
        "test_architect": "8001bc152dc4231c503c753792572ac649b45f9307d9b087dd00af1be8539597",
        "optimizer": "22d5025c880aedf7536e1d911e2a77681681376ab02e1c7f07b22f651f6a98b7",
    }
    for role, golden in GOLDEN_BY_ROLE.items():
        text = prompts.get_template(role, "1").text
        assert text == golden, f"{role} default prompt drifted from the golden bytes"
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == golden_sha[role]

    # --- no migration/DDL/SCHEMA_VERSION change and no new runtime dependency
    # F-125 adds no migration: the head stays whatever the latest shipped ladder step is
    # (v10 = F-106 test_suites) and no ladder step mentions tier.
    assert migrations.SCHEMA_VERSION == 10
    assert set(migrations._LADDER) == set(range(1, 11))
    migration_src = Path(migrations.__file__).read_text(encoding="utf-8")
    assert "tier" not in migration_src, "F-125 must not add a tier column/DDL"
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["dependencies"] == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ]

    # --- no code-execution path in the tier/profile modules
    for rel in ("app/agents/catalog.py", "app/agents/profiles.py", "app/agents/prompts.py"):
        source = (APP_ROOT / rel.removeprefix("app/")).read_text(encoding="utf-8")
        tree = ast.parse(source)
        forbidden = {"eval", "exec", "compile", "__import__"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in forbidden, f"{rel} calls {node.func.id}()"

    # --- wire contracts unchanged: /agents/roles token gate, 5 roles, readiness
    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    assert client.get("/agents/roles", headers={"Authorization": ""}).status_code == 401
    assert client.get("/agents/roles", headers={"Authorization": "Bearer wrong"}).status_code == 401
    roles_resp = client.get("/agents/roles")
    assert roles_resp.status_code == 200, roles_resp.text[:300]
    rows = roles_resp.json()["roles"]
    assert [row["role"] for row in rows] == list(ALL_ROLES)
    assert [row["role"] for row in rows if row["uses_llm"]] == list(LLM_ROLES)

    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "unconfigured", status
    assert sorted(status["missing_roles"]) == sorted(LLM_ROLES)

    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "ready", status
    assert status["missing_roles"] == []

    # --- GET /models/bindings keeps 5 keys and the binding shape
    listed = client.get("/models/bindings")
    assert listed.status_code == 200, listed.text[:300]
    body = listed.json()
    assert {"bindings", "revision", "etag", "missing_roles"} <= set(body)
    assert list(body["bindings"]) == list(ALL_ROLES)
    for role in LLM_ROLES:
        entry = body["bindings"][role]
        assert set(entry) == bindings_mod.BINDING_FIELDS, entry
        assert entry["provider_id"] == "p1" and entry["model"] == "gpt-4o-mini"
        assert entry["max_tokens"] == 2048
    for role in DETERMINISTIC_ROLES:
        assert body["bindings"][role] is None
    assert sorted(body["missing_roles"]) == sorted(DETERMINISTIC_ROLES)

    # --- frozen WS event names and bare app boot contract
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
    assert server.DEFAULT_SETTING_KEYS == ()
