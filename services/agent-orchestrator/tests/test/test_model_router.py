"""F-112 acceptance oracle — role/tier router (M-034 AC-1..AC-6, test-first).

Pins the seam contracts of docs/modules/M-034-model-router/design/00-design-plan.md:
``app.llm.router`` (``decide_route`` / ``route_role`` / ``RoutingUnavailable``),
the settings key ``models.routing_bindings`` (OD-1), and their wiring into
``LLMFactory`` (tier map wins over ``models.bindings[role]``) and the
``CallContext.tier`` routing payload. Ruling (b): ``llm_usage`` stays v10 (no
``tier`` column); tier delivery is asserted through the runtime's CallContext
and a test-local 16-column ``ALTER TABLE`` simulation like the F-120 oracle,
with a plain v10 ledger reading every row as ``unassigned``.
"""
from __future__ import annotations

import time
import urllib.request
from typing import Any

import pytest
from pydantic import BaseModel

import usage_oracle_support as support

TIER_KEY = "models.routing_bindings"
MAX_TOKENS_CEILING = 32768
DECISION_KEYS = {"role", "tier", "tier_label", "source", "binding"}
BINDING_KEYS = {"provider_id", "model", "max_tokens", "fallback"}
#: F-120 oracle pattern: test-local simulation of F-106's future 16th column.
TIER_ADD_DDL = "ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'"


class _Out(BaseModel):
    ok: bool


def _router() -> Any:
    module = support.need_module("app.llm.router")
    for name in ("decide_route", "route_role", "RoutingUnavailable"):
        assert hasattr(module, name), f"app.llm.router must export {name}"
    return module


def _not_configured() -> Any:
    module = support.need_module("app.llm.binding_resolver")
    return module.ModelNotConfigured


def _entry(provider_id: str = "pa", model: str = "tier-model", **over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"provider_id": provider_id, "model": model}
    body.update(over)
    return body


def _binding(provider_id: str = "pa", model: str = "base-model") -> dict[str, Any]:
    return {"provider_id": provider_id, "model": model, "max_tokens": 128, "fallback": None}


def _tier_column(conn: Any) -> None:
    """Add the F-106 tier column locally when the v10 schema lacks it."""
    cols = [row[1] for row in conn.execute("PRAGMA table_info(llm_usage)").fetchall()]
    if "tier" not in cols:
        conn.execute(TIER_ADD_DDL)
        conn.commit()


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = support.Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen, raising=False)
    try:
        yield harness
    finally:
        harness.close()


# -- AC-1: pure decision, canonical role, pins, unknown role ------------------


def test_ac1_decide_route_alias_pins_deterministic_roles_and_unknown_role() -> None:
    router = _router()
    decide = router.decide_route
    role_map = {"test_architect": _binding("pa", "m-ta"), "optimizer": _binding("pa", "m-opt")}

    alias = decide("browser_coder", role_bindings=role_map)
    assert alias.as_dict()["role"] == "optimizer"
    assert (alias.tier, alias.tier_label, alias.source) == (3, "3", "role_binding")
    assert alias.binding == role_map["optimizer"]
    assert set(alias.as_dict()) == DECISION_KEYS

    for pinned in (1, 2, 3, 4):
        decided = decide("test_architect", pinned_tier=pinned, role_bindings=role_map)
        assert (decided.role, decided.tier, decided.tier_label) == (
            "test_architect",
            pinned,
            str(pinned),
        )

    # deterministic roles (uses_llm=false) keep the catalog tier even with a pin
    for role, tier in (("analyzer", 0), ("orchestrator", 1), ("runner_healer", 4)):
        decided = decide(role, pinned_tier=3, role_bindings=role_map)
        assert decided.tier == tier, role
    assert decide("analyzer", role_bindings=role_map).source == "none"
    assert decide("analyzer", role_bindings=role_map).binding is None

    for bad in ("no_such_role", 123, None, ""):
        with pytest.raises(router.RoutingUnavailable) as info:
            decide(bad)
        assert info.value.code == "unknown_role", bad

    first = decide("optimizer", pinned_tier=3, role_bindings=role_map).as_dict()
    second = decide("optimizer", pinned_tier=3, role_bindings=role_map).as_dict()
    assert first == second
    start = time.perf_counter()
    for _ in range(100):
        decide("test_architect", pinned_tier=1, role_bindings=role_map)
    assert (time.perf_counter() - start) < 1.0  # well under NFR-1 (<=10 ms/decision)


# -- AC-2: source precedence --------------------------------------------------


def test_ac2_tier_entry_wins_then_role_binding_then_none() -> None:
    router = _router()
    decide = router.decide_route
    role_map = {"test_architect": _binding("pa", "m-ta"), "optimizer": _binding("pa", "m-opt")}
    tier_map = {"2": _entry("pb", "tier-two", max_tokens=256)}

    hit = decide("test_architect", tier_map=tier_map, role_bindings=role_map)
    assert hit.source == "tier_map"
    assert hit.tier == 2 and hit.tier_label == "2"
    assert set(hit.binding) == BINDING_KEYS
    assert hit.binding["provider_id"] == "pb"
    assert hit.binding["model"] == "tier-two"
    assert hit.binding["max_tokens"] == 256

    # no entry for the effective tier => fallback to models.bindings[role]
    miss = decide("test_architect", pinned_tier=4, tier_map=tier_map, role_bindings=role_map)
    assert miss.source == "role_binding"
    assert miss.tier == 4 and miss.tier_label == "4"
    assert miss.binding == role_map["test_architect"]

    # absent map (None or empty) => baseline F-059/F-060 behaviour
    for empty in (None, {}):
        base = decide("optimizer", tier_map=empty, role_bindings=role_map)
        assert base.source == "role_binding"
        assert base.binding == role_map["optimizer"]

    # uses_llm=false never resolves a binding, even when a tier entry exists
    det = decide("analyzer", tier_map={"1": _entry()}, role_bindings=role_map)
    assert (det.source, det.binding, det.tier_label) == ("none", None, "0")


# -- AC-3: settings tier map validated like F-059, one audit row per write ----


def test_ac3_valid_tier_bindings_write_audits_and_takes_effect_on_next_read(h: Any) -> None:
    h.seed_provider("pa", model="base-model")
    h.seed_provider("pb", model="other-model")
    h.bind_all("pa", "base-model")
    before_audit = support.audit_count(h.conn, TIER_KEY)
    value = {"2": _entry("pb", "tier-two", max_tokens=256)}

    response = h.set_setting(TIER_KEY, value, if_revision=0)
    assert response.status_code == 200, response.text
    assert support.audit_count(h.conn, TIER_KEY) == before_audit + 1
    stored = h.client.get(f"/settings/{TIER_KEY}", headers=support.AUTH).json()
    assert stored["value"] == value

    router = _router()
    decision = router.route_role(h.store, "test_architect")
    assert decision.source == "tier_map" and decision.tier == 2
    assert decision.binding["model"] == "tier-two"
    assert decision.binding["max_tokens"] == 256


@pytest.mark.parametrize(
    "payload",
    [
        {"5": {"provider_id": "pb", "model": "m"}},
        {"tier-1": {"provider_id": "pb", "model": "m"}},
        {"2": {"provider_id": "pb", "model": "m", "temperature": 0.1}},
        {"2": {"provider_id": "missing", "model": "m"}},
        {"2": {"provider_id": "pc", "model": "m"}},
        {"2": {"provider_id": "pb", "model": ""}},
        {"2": {"provider_id": "pb", "model": "m", "max_tokens": 0}},
        {"2": {"provider_id": "pb", "model": "m", "max_tokens": MAX_TOKENS_CEILING + 1}},
        {"2": {"provider_id": "pb", "model": "m", "fallback": {"provider_id": "pb", "model": "n"}}},
        {"2": {"provider_id": "pb", "model": "m", "api_key": "s" + "k-live-oracle-0001"}},
        {"2": "not-an-object"},
        ["2"],
    ],
)
def test_ac3_invalid_tier_bindings_write_is_422_with_zero_rows_and_zero_audit(
    h: Any, payload: Any
) -> None:
    h.seed_provider("pa", model="base-model")
    h.seed_provider("pb", model="other-model")
    h.seed_provider("pc", model="disabled-model", enabled=False)
    audit_before = support.audit_count(h.conn)
    rows_before = support.count_rows(h.conn, "app_settings", "key = ?", (TIER_KEY,))

    response = h.set_setting(TIER_KEY, payload, if_revision=0)
    assert response.status_code == 422, (payload, response.status_code, response.text)
    envelope = response.json()
    coded = envelope.get("error") or envelope.get("detail") or {}
    assert coded.get("code"), response.text
    # a pre-ship unknown_key 422 is not the validation refusal this AC requires
    assert coded.get("code") != "unknown_key", response.text
    assert support.audit_count(h.conn) == audit_before
    assert support.count_rows(h.conn, "app_settings", "key = ?", (TIER_KEY,)) == rows_before
    assert "sk-live-oracle-0001" not in response.text


# -- AC-4: runtime records the effective tier label in llm_usage -------------


def test_ac4_runtime_writes_tier_label_and_canonical_alias_role(h: Any) -> None:
    h.seed_provider("pa", model="base-model")
    h.seed_provider("pb", model="other-model")
    h.bind_all("pa", "base-model")
    written = h.set_setting(
        TIER_KEY,
        {
            "2": _entry("pb", "tier-two", max_tokens=64),
            "3": _entry("pb", "tier-three", max_tokens=64),
        },
        if_revision=0,
    )
    assert written.status_code == 200, written.text
    factory = support.make_factory(h.store)
    usage = support.need_module("app.llm.usage")

    # Ruling (b): llm_usage stays v10 and carries no tier column.
    assert "tier" not in support.column_names(h.conn, "llm_usage")

    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(10, 2)))
    runtime = factory.runtime_for("test_architect", run_id="R-ac4")
    result = runtime.run_step("ac4.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert result.ok is True
    rows = h.usage_rows("run_id = ?", ("R-ac4",))
    assert len(rows) == 1
    row = rows[0]
    assert (row["role"], row["model"]) == ("test_architect", "tier-two")
    assert h.net.last_payload("pb.m029.test")["model"] == "tier-two"
    # The tier label travels as CallContext routing payload on the ledgered client.
    assert runtime._ledgered._primary._context.tier == "2"
    # Without the F-106 tier column a plain v10 ledger reads every row as unassigned.
    stats = usage.role_model_stats(h.conn, run_id="R-ac4")
    assert len(stats) == 1
    assert stats[0]["tiers"] == {"unassigned": 1}

    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(10, 2)))
    alias = factory.runtime_for("browser_coder", run_id="R-alias")
    alias.run_step("alias.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    alias_rows = h.usage_rows("run_id = ?", ("R-alias",))
    assert [(r["role"], r["model"]) for r in alias_rows] == [("optimizer", "tier-three")]
    assert alias._ledgered._primary._context.tier == "3"

    # roleless runtime records the baseline unassigned tier
    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(3, 1)))
    roleless = support.runtime_with_client(factory.client_for("optimizer"), h.store, run_id="R-n")
    roleless.run_step("n.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    plain_rows = h.usage_rows("run_id = ?", ("R-n",))
    assert len(plain_rows) == 1
    assert plain_rows[0]["role"] == "unassigned"
    assert roleless._ledgered._primary._context.tier is None

    # deterministic role (analyzer, uses_llm=false) never reaches the network or ledger
    before_calls = len(h.usage_rows())
    with pytest.raises(Exception):
        det = factory.runtime_for("analyzer", run_id="R-det")
        det.run_step("det.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert len(h.usage_rows()) == before_calls
    assert h.net.count("pa.m029.test") == 0

    # Test-local 16-column simulation (F-120 oracle pattern): when the tier column
    # exists, usage.py writes "2"/"3" for routed calls and "unassigned" for roleless.
    _tier_column(h.conn)
    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(10, 2)))
    routed16 = factory.runtime_for("test_architect", run_id="R-ac4-16")
    assert routed16.run_step("ac4.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}).ok
    rows16 = h.usage_rows("run_id = ?", ("R-ac4-16",))
    assert [(r["role"], r["tier"], r["model"]) for r in rows16] == [
        ("test_architect", "2", "tier-two")
    ]

    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(10, 2)))
    alias16 = factory.runtime_for("browser_coder", run_id="R-alias-16")
    assert alias16.run_step(
        "alias.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    ).ok
    alias_rows16 = h.usage_rows("run_id = ?", ("R-alias-16",))
    assert [(r["role"], r["tier"], r["model"]) for r in alias_rows16] == [
        ("optimizer", "3", "tier-three")
    ]

    h.net.queue("pb.m029.test", support.ok('{"ok": true}', usage=support.scripted_usage(3, 1)))
    roleless16 = support.runtime_with_client(
        factory.client_for("optimizer"), h.store, run_id="R-n-16"
    )
    assert roleless16.run_step(
        "n.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    ).ok
    roleless_rows16 = h.usage_rows("run_id = ?", ("R-n-16",))
    assert [(r["role"], r["tier"]) for r in roleless_rows16] == [("unassigned", "unassigned")]


# -- AC-5: unusable tier entry is refused, never silently downgraded ---------


def test_ac5_disabled_tier_provider_refuses_with_tier_binding_unusable(h: Any) -> None:
    pa_host = h.seed_provider("pa", model="base-model")
    pb_host = h.seed_provider("pb", model="other-model")
    h.bind_all("pa", "base-model")
    written = h.set_setting(TIER_KEY, {"2": _entry("pb", "tier-two")}, if_revision=0)
    assert written.status_code == 200, written.text

    disable = support.provider_body("pb", pb_host, model="other-model", enabled=False)
    disable["if_revision"] = h._prov_rev
    disabled = h.put("/models/providers/pb", json=disable)
    assert disabled.status_code == 200, disabled.text

    factory = support.make_factory(h.store)
    audit_before = support.audit_count(h.conn)
    ModelNotConfigured = _not_configured()
    with pytest.raises(ModelNotConfigured) as info:
        factory.runtime_for("test_architect", run_id="R-ac5")
    assert info.value.code == "tier_binding_unusable"
    assert info.value.role == "test_architect"
    # no silent downgrade to models.bindings[test_architect] and no LLM call
    assert h.net.count(pa_host) == 0
    assert h.net.count(pb_host) == 0
    assert h.usage_rows() == []
    assert support.audit_count(h.conn) == audit_before


# -- AC-6: no tier map keeps the baseline binding path and zero schema churn --


def test_ac6_absent_tier_map_keeps_baseline_binding_and_no_schema_change(h: Any) -> None:
    schema_before = support.schema_objects(h.conn)
    assert not any("tier_binding" in name or "recommend" in name for name in schema_before)

    host = h.seed_provider("pa", model="base-model")
    h.bind_all("pa", "base-model", roles=("test_architect",))
    factory = support.make_factory(h.store)

    h.net.queue(host, support.ok('{"ok": true}', usage=support.scripted_usage(8, 2)))
    runtime = factory.runtime_for("test_architect", run_id="R-ac6")
    result = runtime.run_step("ac6.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert result.ok is True
    rows = h.usage_rows("run_id = ?", ("R-ac6",))
    assert len(rows) == 1 and rows[0]["model"] == "base-model"
    assert h.net.last_payload(host)["model"] == "base-model"

    router = _router()
    decision = router.route_role(h.store, "test_architect")
    assert decision.source == "role_binding"
    assert decision.binding["model"] == "base-model"

    ModelNotConfigured = _not_configured()
    with pytest.raises(ModelNotConfigured) as info:
        factory.resolve_binding("optimizer")
    assert info.value.code == "binding_unbound"

    assert support.schema_objects(h.conn) == schema_before
