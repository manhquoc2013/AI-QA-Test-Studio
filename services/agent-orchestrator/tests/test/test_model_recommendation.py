"""F-113 acceptance oracle — model recommendation (M-034 AC-7..AC-12, test-first).

Pins the seam contracts of docs/modules/M-034-model-router/design/00-design-plan.md:
``app.llm.recommendation`` (``score_pairs`` / ``build_suggestions`` /
``read_recommend_thresholds`` / ``recommend`` / ``RECOMMEND_SETTING_KEYS``),
the five ``models.recommend.*`` threshold keys and the read-only
``GET /models/recommendations`` route. Wave-1 red: the module and keys do not
exist yet, so each test fails at its seam guard until the developer waves land.
"""
from __future__ import annotations

import urllib.request
from decimal import Decimal
from typing import Any

import pytest

import usage_oracle_support as support

RECOMMEND_KEYS = (
    "models.recommend.min_calls",
    "models.recommend.error_rate_threshold",
    "models.recommend.cost_usd_per_mtok_threshold",
    "models.recommend.min_saving_pct",
    "models.recommend.quality_tolerance",
)
DEFAULTS = {
    "min_calls": 20,
    "error_rate_threshold": 0.10,
    "cost_usd_per_mtok_threshold": 5.0,
    "min_saving_pct": 25,
    "quality_tolerance": 0.05,
}
SCORED_KEYS = {"role", "model", "calls", "cost_per_token", "error_rate", "quality", "sufficient"}
SUGGESTION_KEYS = {
    "role",
    "from_model",
    "to_model",
    "reason",
    "estimated_saving_pct",
    "quality_comparable",
    "calls",
}


def _rec() -> Any:
    module = support.need_module("app.llm.recommendation")
    for name in (
        "score_pairs",
        "build_suggestions",
        "read_recommend_thresholds",
        "recommend",
        "RECOMMEND_SETTING_KEYS",
    ):
        assert hasattr(module, name), f"app.llm.recommendation must export {name}"
    return module


def _pricing() -> Any:
    return support.need_module("app.models.pricing_catalog")


def _entry(model_id: str, price_in: str, price_out: str, *, vision: bool = True) -> Any:
    pricing = _pricing()
    return pricing.PricingEntry(
        model_id=model_id,
        input_usd_per_mtok=Decimal(price_in),
        output_usd_per_mtok=Decimal(price_out),
        tools=True,
        vision=vision,
        reasoning=True,
        context_window=128_000,
    )


def _pair(
    role: str,
    model: str,
    *,
    calls: int = 25,
    error_rate: float | None = 0.02,
    cost_per_token: float | None = 1e-6,
    quality: float | None = None,
) -> dict[str, Any]:
    return {
        "role": role,
        "model": model,
        "calls": calls,
        "cost_per_token": cost_per_token,
        "error_rate": error_rate,
        "quality": quality,
        "sufficient": calls >= DEFAULTS["min_calls"],
    }


def _thresholds(h: Any, rec: Any) -> dict[str, Any]:
    return rec.read_recommend_thresholds(h.store, scope="global", scope_id="")


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = support.Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen, raising=False)
    try:
        yield harness
    finally:
        harness.close()


def _seed_pair(
    h: Any,
    *,
    role: str = "test_architect",
    model: str = "gpt-4o",
    calls: int = 25,
    failed: int = 0,
    tokens_in: int = 1_000_000,
    run_id: str | None = None,
) -> None:
    for index in range(calls):
        support.insert_usage(
            h.conn,
            row_id=f"{role}-{model}-{index}-{h.next_id()}",
            role=role,
            model=model,
            run_id=run_id,
            tokens_in=tokens_in if index == 0 else 0,
            status="FAILED" if index < failed else "OK",
        )


def _strip(scored: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop stats fields so hand-built pairs match the engine's scored shape."""
    return [{key: pair.get(key) for key in SCORED_KEYS} for pair in scored]


# -- AC-7: scoring pairs, sufficiency boundary, nulls never become zero ------


def test_ac7_score_pairs_shape_sufficiency_boundary_and_nulls() -> None:
    rec = _rec()
    stats = [
        {"role": "test_architect", "model": "gpt-4o", "calls": 25, "error_rate": 0.04,
         "cost_per_token": 2.5e-6},
        {"role": "test_architect", "model": "gpt-4o-mini", "calls": 19, "error_rate": 0.0,
         "cost_per_token": 0.15e-6},
        {"role": "optimizer", "model": "unpriced-model", "calls": 20, "error_rate": None,
         "cost_per_token": None},
    ]
    quality_map = {("test_architect", "gpt-4o"): 0.91}

    scored = rec.score_pairs(stats, quality_map=quality_map)
    assert len(scored) == 3
    for item in scored:
        assert set(item) == SCORED_KEYS
        assert isinstance(item["sufficient"], bool)
    by_key = {(item["role"], item["model"]): item for item in scored}

    top = by_key[("test_architect", "gpt-4o")]
    assert top["calls"] == 25 and top["sufficient"] is True
    assert top["quality"] == 0.91
    assert top["cost_per_token"] == pytest.approx(2.5e-6)

    under = by_key[("test_architect", "gpt-4o-mini")]
    assert under["calls"] == 19 and under["sufficient"] is False
    assert under["quality"] is None  # absent quality stays null, never 0

    unpriced = by_key[("optimizer", "unpriced-model")]
    assert unpriced["sufficient"] is True
    assert unpriced["cost_per_token"] is None  # null cost never becomes 0
    assert unpriced["error_rate"] is None

    # min_calls is the boundary knob (19/20/21)
    for calls, expected in ((19, False), (20, True), (21, True)):
        one = [{"role": "r", "model": "m", "calls": calls, "error_rate": 0.0, "cost_per_token": 0.0}]
        assert rec.score_pairs(one, min_calls=20)[0]["sufficient"] is expected, calls

    # deterministic order, independent of input order
    shuffled = [stats[2], stats[0], stats[1]]
    assert rec.score_pairs(shuffled, quality_map=quality_map) == scored
    assert rec.score_pairs(stats, quality_map=None) != scored  # quality map actually applied


def test_ac7_scoring_from_live_ledger_is_offline_and_deterministic(h: Any) -> None:
    rec = _rec()
    _seed_pair(h, role="test_architect", model="gpt-4o", calls=25)
    _seed_pair(h, role="test_architect", model="gpt-4o-mini", calls=5, failed=5)
    stats = support.need_module("app.llm.usage").role_model_stats(h.conn)
    scored = rec.score_pairs(stats)
    assert [item["model"] for item in scored] == ["gpt-4o", "gpt-4o-mini"]
    expensive = scored[0]
    assert expensive["sufficient"] is True
    assert expensive["cost_per_token"] == pytest.approx(2.50 / 1_000_000)
    thin = scored[1]
    assert thin["sufficient"] is False and thin["error_rate"] == pytest.approx(1.0)
    assert h.net.count() == 0  # 0 network / LLM


# -- AC-8: error_rate and cost suggestions with defaults ----------------------


def test_ac8_error_rate_reason_and_priority_over_cost_and_catalog(h: Any) -> None:
    rec = _rec()
    thresholds = _thresholds(h, rec)
    scored = _strip(
        [
            _pair("test_architect", "gpt-4o", calls=25, error_rate=0.20, cost_per_token=2.5e-6,
                  quality=0.90),
            _pair("test_architect", "gpt-4.1-mini", calls=25, error_rate=0.05,
                  cost_per_token=0.4e-6, quality=0.88),
            _pair("test_architect", "gpt-4o-mini", calls=25, error_rate=0.05, cost_per_token=0.15e-6,
                  quality=0.90),
        ]
    )
    suggestions = rec.build_suggestions(
        scored,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    )
    assert len(suggestions) == 1
    item = suggestions[0]
    assert set(item) == SUGGESTION_KEYS
    assert (item["role"], item["from_model"], item["reason"]) == (
        "test_architect",
        "gpt-4o",
        "error_rate",
    )
    # cheapest candidate wins among lower-error candidates (gpt-4o-mini 0.15 < 0.4)
    assert item["to_model"] == "gpt-4o-mini"
    assert item["calls"] == 25
    assert item["quality_comparable"] is True
    assert item["estimated_saving_pct"] == pytest.approx(94.0, abs=0.1)

    # error_rate == threshold is not > threshold: no error_rate suggestion
    at_boundary = _strip(
        [
            _pair("optimizer", "gpt-4o", calls=25, error_rate=0.10, cost_per_token=2.5e-6,
                  quality=0.9),
            _pair("optimizer", "gpt-4o-mini", calls=25, error_rate=0.01, cost_per_token=2.0e-6,
                  quality=0.9),
        ]
    )
    assert rec.build_suggestions(
        at_boundary,
        thresholds=thresholds,
        current_models={"optimizer": "gpt-4o"},
        role_tiers={"optimizer": 3},
    ) == []


def test_ac8_cost_reason_quality_tolerance_and_min_saving(h: Any) -> None:
    rec = _rec()
    thresholds = _thresholds(h, rec)
    # ruling (a): reason="cost" needs current cost > 5.0 USD/MTok. Current 6.0 USD/MTok
    # (6.0e-6 USD/token) and a candidate 0.36e-6 => 94% saving, quality 0.86 >= 0.90 - 0.05.
    current = _pair("test_architect", "gpt-4o", calls=25, error_rate=0.02,
                    cost_per_token=6.0e-6, quality=0.90)
    good = _pair("test_architect", "gpt-4o-mini", calls=25, error_rate=0.02,
                 cost_per_token=0.36e-6, quality=0.86)  # 0.86 >= 0.90 - 0.05
    suggestions = rec.build_suggestions(
        _strip([current, good]),
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    )
    assert len(suggestions) == 1
    item = suggestions[0]
    assert (item["reason"], item["to_model"]) == ("cost", "gpt-4o-mini")
    assert item["quality_comparable"] is True
    assert item["estimated_saving_pct"] == pytest.approx(94.0, abs=0.1)
    assert item["calls"] == 25

    # cost threshold boundary: a current cost at/below 5.0 USD/MTok never yields reason=cost
    cheap_current = _pair("test_architect", "gpt-4o", calls=25, error_rate=0.02,
                          cost_per_token=2.5e-6, quality=0.90)
    assert rec.build_suggestions(
        _strip([cheap_current, good]),
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    ) == []

    # quality below current - tolerance: candidate rejected (0.84 < 0.90 - 0.05)
    too_low = _pair("test_architect", "gpt-4o-mini", calls=25, error_rate=0.02,
                    cost_per_token=0.36e-6, quality=0.84)
    assert rec.build_suggestions(
        _strip([current, too_low]),
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    ) == []

    # saving under min_saving_pct (25%): 5.4e-6 vs 6.0e-6 is 10% cheaper, not suggested
    weak = _pair("test_architect", "gpt-4o-mini", calls=25, error_rate=0.02,
                 cost_per_token=5.4e-6, quality=0.90)
    assert rec.build_suggestions(
        _strip([current, weak]),
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    ) == []

    # raising min_saving_pct above the 94% saving suppresses the suggestion
    strict = {**thresholds, "min_saving_pct": 95}
    assert rec.build_suggestions(
        _strip([current, good]),
        thresholds=strict,
        current_models={"test_architect": "gpt-4o"},
        role_tiers={"test_architect": 2},
    ) == []


# -- AC-9: catalog-only candidates, capability by tier, dedup, deterministic --


def test_ac9_catalog_candidate_reason_tier4_vision_dedup_and_tie_break(h: Any) -> None:
    rec = _rec()
    thresholds = _thresholds(h, rec)
    catalog = {
        "gpt-4o": _pricing().PRICING_CATALOG["gpt-4o"],
        "cheap-vision": _entry("cheap-vision", "0.15", "0.60", vision=True),
        "cheap-novision": _entry("cheap-novision", "0.40", "1.60", vision=False),
    }
    current_only = _strip(
        [_pair("test_architect", "gpt-4o", calls=25, error_rate=0.02,
               cost_per_token=2.5e-6, quality=None)]
    )
    suggestions = rec.build_suggestions(
        current_only,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        catalog=catalog,
        role_tiers={"test_architect": 2},
    )
    assert len(suggestions) == 1
    item = suggestions[0]
    assert (item["reason"], item["from_model"], item["to_model"]) == (
        "catalog",
        "gpt-4o",
        "cheap-vision",
    )
    assert item["calls"] == 0
    assert item["quality_comparable"] is None
    assert item["estimated_saving_pct"] == pytest.approx(94.0, abs=0.1)

    # tier 4 requires vision=true: a cheaper but non-vision candidate is skipped
    no_vision_catalog = {
        "gpt-4o": catalog["gpt-4o"],
        "cheap-novision": catalog["cheap-novision"],
    }
    assert rec.build_suggestions(
        current_only,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        catalog=no_vision_catalog,
        role_tiers={"test_architect": 4},
    ) == []
    low_tier = rec.build_suggestions(
        current_only,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        catalog=no_vision_catalog,
        role_tiers={"test_architect": 2},
    )
    assert [s["to_model"] for s in low_tier] == ["cheap-novision"]

    # equal saving: tie broken by smaller to_model name (lexicographic)
    tie_catalog = {
        "gpt-4o": catalog["gpt-4o"],
        "beta-cheap": _entry("beta-cheap", "0.15", "0.60"),
        "alpha-cheap": _entry("alpha-cheap", "0.15", "0.60"),
    }
    tied = rec.build_suggestions(
        current_only,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o"},
        catalog=tie_catalog,
        role_tiers={"test_architect": 2},
    )
    assert [s["to_model"] for s in tied] == ["alpha-cheap"]

    # at most one suggestion per role, and the same snapshot gives the same answer
    two_roles = _strip(
        [
            _pair("test_architect", "gpt-4o", calls=25, error_rate=0.02,
                  cost_per_token=2.5e-6, quality=None),
            _pair("optimizer", "gpt-4o", calls=25, error_rate=0.02,
                  cost_per_token=2.5e-6, quality=None),
        ]
    )
    first = rec.build_suggestions(
        two_roles,
        thresholds=thresholds,
        current_models={"test_architect": "gpt-4o", "optimizer": "gpt-4o"},
        catalog=catalog,
        role_tiers={"test_architect": 2, "optimizer": 3},
    )
    second = rec.build_suggestions(
        list(reversed(two_roles)),
        thresholds=thresholds,
        current_models={"optimizer": "gpt-4o", "test_architect": "gpt-4o"},
        catalog=catalog,
        role_tiers={"optimizer": 3, "test_architect": 2},
    )
    assert first == second
    assert sorted(item["role"] for item in first) == ["optimizer", "test_architect"]
    # already on the cheapest catalog model => no suggestion
    settled = rec.build_suggestions(
        _strip([_pair("test_architect", "cheap-vision", calls=25, error_rate=0.02,
                      cost_per_token=0.15e-6)]),
        thresholds=thresholds,
        current_models={"test_architect": "cheap-vision"},
        catalog=catalog,
        role_tiers={"test_architect": 2},
    )
    assert settled == []


# -- AC-10: advisory only, no side effects, approval stays the existing PUT --


def test_ac10_recommend_is_read_only_and_approval_is_the_existing_bindings_put(h: Any) -> None:
    rec = _rec()
    host = h.seed_provider("pa", model="gpt-4o")
    h.seed_provider("pb", model="gpt-4o-mini")
    h.bind_all("pa", "gpt-4o")
    _seed_pair(h, role="test_architect", model="gpt-4o", calls=25)

    settings_before = h.conn.execute(
        "SELECT key, scope, scope_id, revision, value_json FROM app_settings ORDER BY key"
    ).fetchall()
    audit_before = support.audit_count(h.conn)
    usage_before = len(h.usage_rows())
    bindings_before = h.client.get("/models/bindings", headers=support.AUTH).json()

    first = rec.recommend(h.conn, h.store, scope="global", scope_id="")
    second = rec.recommend(h.conn, h.store, scope="global", scope_id="")
    assert first == second
    suggestions = first["suggestions"] if isinstance(first, dict) else first
    assert len(suggestions) == 1
    item = suggestions[0]
    assert (item["role"], item["from_model"], item["reason"]) == (
        "test_architect",
        "gpt-4o",
        "catalog",
    )
    settings_after = h.conn.execute(
        "SELECT key, scope, scope_id, revision, value_json FROM app_settings ORDER BY key"
    ).fetchall()
    assert settings_after == settings_before
    assert support.audit_count(h.conn) == audit_before
    assert len(h.usage_rows()) == usage_before
    assert h.net.count(host) == 0
    assert h.client.get("/models/bindings", headers=support.AUTH).json() == bindings_before

    # approval is the operator's explicit PUT /models/bindings (F-059)
    revision = int(bindings_before["revision"])
    mapping = dict(bindings_before["bindings"])
    target = dict(mapping["test_architect"])
    target["model"] = item["to_model"]
    mapping["test_architect"] = target
    approved = h.client.put(
        "/models/bindings",
        json={"bindings": mapping, "if_revision": revision},
        headers=support.AUTH,
    )
    assert approved.status_code == 200, approved.text
    after = h.client.get("/models/bindings", headers=support.AUTH).json()
    assert after["bindings"]["test_architect"]["model"] == item["to_model"]


# -- AC-11: GET /models/recommendations ---------------------------------------


def test_ac11_recommendations_route_auth_empty_query_and_conditional_mount(h: Any) -> None:
    assert h.client.get("/models/recommendations").status_code == 401
    empty = h.client.get("/models/recommendations", headers=support.AUTH)
    assert empty.status_code == 200, empty.text
    body = empty.json()
    assert set(body) >= {"suggestions", "thresholds"}
    assert body["suggestions"] == []
    assert {k: body["thresholds"][k] for k in DEFAULTS} == DEFAULTS

    h.seed_provider("pa", model="gpt-4o")
    h.bind_all("pa", "gpt-4o")
    _seed_pair(h, role="test_architect", model="gpt-4o", calls=25)
    filled = h.client.get(
        "/models/recommendations", params={"role": "test_architect"}, headers=support.AUTH
    )
    assert filled.status_code == 200, filled.text
    suggestions = filled.json()["suggestions"]
    assert len(suggestions) == 1
    assert set(suggestions[0]) == SUGGESTION_KEYS
    assert suggestions[0]["reason"] == "catalog"
    assert support.RAW_SECRET not in filled.text

    bad = h.client.get("/models/recommendations", params={"role": "no-such-role"},
                       headers=support.AUTH)
    assert bad.status_code == 422, bad.text
    bad_body = bad.json()
    assert (bad_body.get("error") or bad_body.get("detail") or {}).get("code"), bad.text


def test_ac11_route_is_not_mounted_without_recommend_settings_keys(tmp_path: Any) -> None:
    shipped = support.shipped_keys()
    kept = tuple(k for k in shipped if not str(k.key).startswith("models.recommend."))
    assert len(kept) < len(shipped), "models.recommend.* keys are not shipped yet"
    bare = support.Harness(tmp_path, keys=kept)
    try:
        response = bare.client.get("/models/recommendations", headers=support.AUTH)
        assert response.status_code == 404, response.text
    finally:
        bare.close()


# -- AC-12: threshold settings on the M-015 ladder ---------------------------


def test_ac12_threshold_keys_ship_with_defaults_and_typed_validation(h: Any) -> None:
    rec = _rec()
    assert {key for key in RECOMMEND_KEYS} <= set(rec.RECOMMEND_SETTING_KEYS)
    shipped = {str(k.key): k for k in support.shipped_keys()}
    for key in RECOMMEND_KEYS:
        assert key in shipped, f"{key} missing from SHIPPED_SETTING_KEYS"
        assert getattr(shipped[key], "secret", False) is False, key
    assert _thresholds(h, rec) == DEFAULTS

    invalid = [
        ("models.recommend.min_calls", 0),
        ("models.recommend.min_calls", -1),
        ("models.recommend.min_calls", "20"),
        ("models.recommend.min_calls", True),
        ("models.recommend.error_rate_threshold", -0.01),
        ("models.recommend.error_rate_threshold", 1.01),
        ("models.recommend.error_rate_threshold", "0.1"),
        ("models.recommend.cost_usd_per_mtok_threshold", -1),
        ("models.recommend.min_saving_pct", 0),
        ("models.recommend.min_saving_pct", 101),
        ("models.recommend.quality_tolerance", -0.1),
        ("models.recommend.quality_tolerance", 1.1),
    ]
    for key, value in invalid:
        audit_before = support.audit_count(h.conn, key)
        rows_before = support.count_rows(h.conn, "app_settings", "key = ?", (key,))
        response = h.set_setting(key, value, if_revision=0)
        assert response.status_code == 422, (key, value, response.status_code, response.text)
        envelope = response.json()
        coded = envelope.get("error") or envelope.get("detail") or {}
        assert coded.get("code"), (key, value, response.text)
        assert support.audit_count(h.conn, key) == audit_before
        assert support.count_rows(h.conn, "app_settings", "key = ?", (key,)) == rows_before

    # valid write => 1 row + 1 audit row, effective on the next read
    schema_before = support.schema_objects(h.conn)
    rows_total = support.count_rows(h.conn, "app_settings", "key = ?", ("models.recommend.min_calls",))
    audit_before = support.audit_count(h.conn, "models.recommend.min_calls")
    ok = h.set_setting("models.recommend.min_calls", 30, if_revision=0)
    assert ok.status_code == 200, ok.text
    assert support.count_rows(h.conn, "app_settings", "key = ?",
                              ("models.recommend.min_calls",)) == rows_total + 1
    assert support.audit_count(h.conn, "models.recommend.min_calls") == audit_before + 1
    assert _thresholds(h, rec)["min_calls"] == 30

    # an invalid rewrite keeps the previous value intact
    rejected = h.set_setting("models.recommend.min_calls", 0, if_revision=ok.json()["revision"])
    assert rejected.status_code == 422, rejected.text
    assert _thresholds(h, rec)["min_calls"] == 30
    assert support.schema_objects(h.conn) == schema_before
