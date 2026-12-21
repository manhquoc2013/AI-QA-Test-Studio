"""M-029 / F-097 acceptance oracles — pricing & capability catalog (AC-7, AC-8).

Aligned with ``design/00-design-plan.md`` §Seams: ``app.models.pricing_catalog``
exposes ``PricingEntry``, read-only ``PRICING_CATALOG``, ``lookup(model_id)``,
``capabilities(model_id)`` and ``cost_for(tokens_in, tokens_out, entry)``.
Expected red until the module and the v8 ``llm_usage`` table land.
"""
from __future__ import annotations

import ast
import socket
import subprocess
import urllib.request
from decimal import Decimal
from typing import Any, Mapping

import pytest

import usage_oracle_support as support
from usage_oracle_support import (
    COST_KEY,
    TOKENS_KEY,
    UNKNOWN_MODEL,
    Harness,
    decimal_of,
    insert_project,
    insert_run,
    insert_usage,
    need_module,
    pick_priced_model,
    pricing_module,
    require_setting_keys,
    require_v8,
)

CAP_KEYS = {"tools", "vision", "reasoning", "context_window"}


def _entry_cls(pricing: Any) -> Any:
    entry_cls = getattr(pricing, "PricingEntry", None)
    assert entry_cls is not None, "app.models.pricing_catalog.PricingEntry is required"
    return entry_cls


def _make_entry(pricing: Any, **over: Any) -> Any:
    entry_cls = _entry_cls(pricing)
    fields: dict[str, Any] = {
        "model_id": "model-good",
        "input_usd_per_mtok": Decimal("2"),
        "output_usd_per_mtok": Decimal("8"),
        "tools": True,
        "vision": False,
        "reasoning": False,
        "context_window": 128000,
    }
    fields.update(over)
    return entry_cls(**fields)


def test_ac7_catalog_exact_model_id_lookup_and_capabilities() -> None:
    pricing = pricing_module()
    entries = getattr(pricing, "PRICING_CATALOG", None)
    assert isinstance(entries, Mapping) and entries, "PRICING_CATALOG must be non-empty"
    lookup = getattr(pricing, "lookup", None)
    capabilities = getattr(pricing, "capabilities", None)
    assert callable(lookup), "app.models.pricing_catalog.lookup(model_id) is required"
    assert callable(capabilities), "app.models.pricing_catalog.capabilities(model_id) is required"

    model_id = sorted(entries)[0]
    entry = lookup(model_id)
    assert entry is not None
    assert entry.input_usd_per_mtok == entries[model_id].input_usd_per_mtok
    assert entry.output_usd_per_mtok == entries[model_id].output_usd_per_mtok

    caps = capabilities(model_id)
    assert isinstance(caps, Mapping) and set(caps) == CAP_KEYS
    assert isinstance(caps["tools"], bool)
    assert isinstance(caps["vision"], bool)
    assert isinstance(caps["reasoning"], bool)
    assert isinstance(caps["context_window"], int) and not isinstance(
        caps["context_window"], bool
    )
    assert caps["context_window"] > 0

    # exact match only: no prefix, suffix, case-fold or fuzzy matching
    assert lookup(UNKNOWN_MODEL) is None
    assert lookup(f"{model_id}-unknown") is None
    assert lookup(model_id[:-1]) is None
    if model_id.upper() != model_id:
        assert lookup(model_id.upper()) is None
    assert capabilities(UNKNOWN_MODEL) is None
    assert capabilities(f"{model_id}-unknown") is None


def test_ac7_every_shipped_entry_is_valid_and_catalog_is_read_only() -> None:
    pricing = pricing_module()
    entries = pricing.PRICING_CATALOG
    assert len(entries) >= 1
    for model_id, entry in entries.items():
        assert isinstance(model_id, str) and model_id
        assert entry.model_id == model_id, (model_id, entry.model_id)
        p_in = entry.input_usd_per_mtok
        p_out = entry.output_usd_per_mtok
        assert isinstance(p_in, Decimal) and isinstance(p_out, Decimal)
        assert p_in.is_finite() and p_out.is_finite()
        assert p_in >= 0 and p_out >= 0
        for flag in ("tools", "vision", "reasoning"):
            assert isinstance(getattr(entry, flag), bool), (model_id, flag)
        assert isinstance(entry.context_window, int) and not isinstance(
            entry.context_window, bool
        )
        assert entry.context_window > 0

    with pytest.raises((TypeError, AttributeError)):
        entries["m029-injected"] = entries[sorted(entries)[0]]  # type: ignore[index]
    entry = entries[sorted(entries)[0]]
    with pytest.raises((AttributeError, TypeError)):
        entry.input_usd_per_mtok = Decimal("-1")  # type: ignore[misc]


def test_ac7_invalid_catalog_entry_is_rejected_on_load() -> None:
    pricing = pricing_module()
    good = _make_entry(pricing)
    assert good.model_id == "model-good"
    assert good.input_usd_per_mtok == Decimal("2")

    invalid = [
        {"input_usd_per_mtok": Decimal("-1")},
        {"output_usd_per_mtok": Decimal("-0.5")},
        {"input_usd_per_mtok": "2"},
        {"output_usd_per_mtok": True},
        {"input_usd_per_mtok": Decimal("NaN")},
        {"output_usd_per_mtok": Decimal("Infinity")},
        {"input_usd_per_mtok": float("inf")},
        {"context_window": 0},
        {"context_window": -1},
        {"context_window": True},
        {"context_window": "128000"},
    ]
    for over in invalid:
        with pytest.raises((ValueError, TypeError)):
            _make_entry(pricing, **over)
    free = _make_entry(pricing, input_usd_per_mtok=Decimal("0"), output_usd_per_mtok=Decimal("0"))
    assert free.input_usd_per_mtok == Decimal("0")


def test_ac7_catalog_reads_no_network_file_or_code(monkeypatch: pytest.MonkeyPatch) -> None:
    pricing = pricing_module()
    source_path = getattr(pricing, "__file__", None)
    assert source_path, "pricing catalog must be an in-code module"
    with open(source_path, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    banned_imports = {"socket", "http", "urllib", "requests", "httpx", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in banned_imports, alias.name
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            assert root not in banned_imports, node.module
        elif isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            assert name not in {"eval", "exec", "__import__", "compile"}, name

    def _boom(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("pricing catalog touched an external resource")

    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)

    model_id, _, _ = pick_priced_model()
    entry = pricing.lookup(model_id)
    assert entry is not None
    assert pricing.capabilities(model_id) is not None
    assert pricing.cost_for(1000, 500, entry) is not None
    assert pricing.lookup("Unknown-Model-Exact-Miss") is None


def test_ac8_cost_for_is_exact_decimal_with_no_float_drift() -> None:
    pricing = pricing_module()
    cost_for = getattr(pricing, "cost_for", None)
    assert callable(cost_for), "app.models.pricing_catalog.cost_for is required"
    entry = _make_entry(pricing, input_usd_per_mtok=Decimal("2"), output_usd_per_mtok=Decimal("8"))

    cost = cost_for(1000, 500, entry)
    assert isinstance(cost, Decimal), f"cost_for must return Decimal, got {type(cost)!r}"
    assert cost == Decimal("0.006"), cost
    assert cost_for(0, 0, entry) == Decimal("0")
    assert cost_for(0, 0, None) == Decimal("0")
    assert cost_for(1, 0, entry) == Decimal("0.000002")
    assert cost_for(0, 1, entry) == Decimal("0.000008")
    assert cost_for(1_000_000, 0, entry) == Decimal("2")
    assert cost_for(0, 1_000_000, entry) == Decimal("8")
    assert cost_for(1000, 500, None) is None

    total = sum((cost_for(1000, 500, entry) for _ in range(3)), Decimal("0"))
    assert total == Decimal("0.018")
    scaled = _make_entry(
        pricing, input_usd_per_mtok=Decimal("0.15"), output_usd_per_mtok=Decimal("0.60")
    )
    assert cost_for(123456, 654321, scaled) == Decimal("0.411111")


def test_ac8_cost_matches_shipped_catalog_and_unknown_is_none() -> None:
    pricing = pricing_module()
    model_id, p_in, p_out = pick_priced_model()
    entry = pricing.lookup(model_id)
    assert entry is not None
    expected = (Decimal(1000) * p_in + Decimal(500) * p_out) / Decimal(1_000_000)
    assert pricing.cost_for(1000, 500, entry) == expected
    assert pricing.lookup(UNKNOWN_MODEL) is None
    assert pricing.lookup(f"{model_id}-suffix") is None
    assert pricing.cost_for(1000, 500, pricing.lookup(UNKNOWN_MODEL)) is None


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


def test_ac8_summary_cost_matches_catalog_and_updates_after_new_usage(h: Any) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY)
    model_id, p_in, p_out = pick_priced_model()
    insert_project(h.conn, "P8")
    insert_run(h.conn, "R8", "P8")
    insert_usage(
        h.conn,
        row_id="u8-1",
        run_id="R8",
        model=model_id,
        tokens_in=500,
        tokens_out=250,
    )
    expected_first = (Decimal(500) * p_in + Decimal(250) * p_out) / Decimal(1_000_000)

    first = h.get("/usage/summary", params={"run_id": "R8"})
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["calls"] == 1
    assert decimal_of(body["cost_usd"]) == expected_first

    again = h.get("/usage/summary", params={"run_id": "R8"})
    assert again.status_code == 200, again.text
    assert decimal_of(again.json()["cost_usd"]) == expected_first

    insert_usage(
        h.conn,
        row_id="u8-2",
        run_id="R8",
        model=model_id,
        tokens_in=500,
        tokens_out=250,
    )
    second = h.get("/usage/summary", params={"run_id": "R8"})
    assert second.status_code == 200, second.text
    assert second.json()["calls"] == 2
    assert decimal_of(second.json()["cost_usd"]) == expected_first * 2
