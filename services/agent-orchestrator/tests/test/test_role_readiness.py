"""M-028 / F-094 acceptance oracle — readiness over the two LLM roles (AC-9).

Wave 1, test-first. Readiness now asks only for the catalog roles with
``uses_llm == True`` (``test_architect``, ``optimizer``); the three deterministic
roles stay in the 5-key bindings map (F-059 contract) but never gate readiness.
"""
from __future__ import annotations

from pathlib import Path

from agent_profile_oracle_support import (
    ALL_ROLES,
    DETERMINISTIC_ROLES,
    LLM_ROLES,
    fresh_db,
    make_app,
    need_module,
    put_bindings,
    put_provider,
)


def _bindings_for(roles: tuple[str, ...], *, max_tokens: int = 2048) -> dict[str, object]:
    return {role: {"provider_id": "p1", "model": "gpt-4o-mini", "max_tokens": max_tokens} for role in roles}


def test_f094_ac9_readiness_requires_only_the_two_llm_roles(tmp_path: Path) -> None:
    """AC-9: with test_architect + optimizer bound to one enabled provider the status
    is ready (deterministic roles null); missing/disabled one LLM role degrades with
    only that role in missing_roles; no provider is unconfigured."""
    need_module("app.agents.catalog")
    need_module("app.llm.factory")
    from app.llm.factory import LLMFactory

    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")

    # no provider configured yet: unconfigured, missing = the 2 LLM roles only
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "unconfigured", status
    assert sorted(status["missing_roles"]) == sorted(LLM_ROLES), status
    health = client.get("/healthz").json()["models"]
    assert health["status"] == "unconfigured", health

    # one enabled provider; only the two LLM roles bound
    assert put_provider(client, "p1", if_revision=0).status_code == 200
    ok = put_bindings(client, _bindings_for(LLM_ROLES), if_revision=0)
    assert ok.status_code == 200, ok.text[:300]

    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "ready", status
    assert status["missing_roles"] == [], status
    health = client.get("/healthz").json()["models"]
    assert health["status"] == "ready", health
    assert health["missing_roles"] == [], health

    # map-level contract preserved: the 5 keys are listed, deterministic ones null
    listed = client.get("/models/bindings").json()
    assert list(listed["bindings"]) == list(ALL_ROLES)
    for role in DETERMINISTIC_ROLES:
        assert listed["bindings"][role] is None
    assert sorted(listed["missing_roles"]) == sorted(DETERMINISTIC_ROLES)

    # unbinding optimizer degrades with only optimizer missing
    only_ta = put_bindings(
        client,
        {"test_architect": _bindings_for(("test_architect",))["test_architect"]},
        if_revision=1,
    )
    assert only_ta.status_code == 200, only_ta.text[:300]
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "degraded", status
    assert status["missing_roles"] == ["optimizer"], status
    assert client.get("/healthz").json()["models"]["status"] == "degraded"

    # rebind both, then disable the provider: only the 2 LLM roles are reported missing
    both = put_bindings(client, _bindings_for(LLM_ROLES), if_revision=2)
    assert both.status_code == 200, both.text[:300]
    assert LLMFactory(app.state.settings).status()["status"] == "ready"
    from agent_profile_oracle_support import provider_record

    disabled = client.put(
        "/models/providers/p1",
        json={**provider_record(enabled=False), "if_revision": 1},
    )
    assert disabled.status_code == 200, disabled.text[:300]
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "degraded", status
    assert sorted(status["missing_roles"]) == sorted(LLM_ROLES), status
    for role in DETERMINISTIC_ROLES:
        assert role not in status["missing_roles"]
    health = client.get("/healthz").json()["models"]
    assert health["status"] == "degraded"
    assert sorted(health["missing_roles"]) == sorted(LLM_ROLES)
