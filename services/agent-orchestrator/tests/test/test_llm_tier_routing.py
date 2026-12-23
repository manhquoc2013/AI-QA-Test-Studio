"""M-016 / F-120 acceptance oracles — tier routing in the LLM factory (AC-1..AC-7).

Wave 1, test-first: written from the frozen F-120 brief, lean spec (AC-1..AC-7,
BR-F120-1..8, NFR-1..4) and the committed design plan
(``design/00-design-plan.md``, S1-S5, OD-1..OD-2, NEW-1..NEW-2).

Seams pinned here (every one is named in the F-120 QA wave-1 report):

* ``app.models.tier_router`` (NEW-1, owned by M-034/F-112): ``resolve_tier_route(
  settings, role, *, scope, scope_id) -> TierRoute | None`` whose result carries
  ``effective_tier``, ``provider_id`` and ``model``. F-120 tests never import the
  real module; they inject a stub through ``LLMFactory(..., tier_router=...)``
  (NEW-2) or block it from ``sys.modules`` for the default-off contract.
* ``app.llm.binding_resolver.routed_binding(base, *, provider, effective_tier,
  model) -> ResolvedBinding`` plus the trailing ``tier`` / ``source`` fields.
* ``FallbackClient(..., tier=...)``; read-only ``tier``; ``bind_context`` stamps
  ``tier`` only when the caller passed none (``context.tier is None``).

Red before the developer wave is expected for every test that touches NEW-1/2.
"""
from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

import usage_oracle_support as support
from app.llm.binding_resolver import ModelNotConfigured, resolve_binding
from app.llm.usage import CallContext, role_model_stats
from app.models.bindings import read_bindings

#: Same trailing additive column F-126 declared for the ledger (v10).
TIER_ADD_DDL = "ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'"

#: A synthetic JWT-shaped prompt token and the placeholder the masker replaces it with.
JWT_SENTINEL = ".".join(["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiJmMTIwIn0", "c2lnbmF0dXJl"])
MASKED_JWT = "[" + "REDACTED" + "_JWT]"


class _Out(BaseModel):
    ok: bool


@dataclass
class _Route:
    """Stand-in for ``app.models.tier_router.TierRoute`` (same attributes)."""

    effective_tier: int
    provider_id: str
    model: str


class _StubRouter:
    """Callable stub for ``resolve_tier_route(settings, role, *, scope, scope_id)``."""

    def __init__(self, answer: Any = None) -> None:
        self.answer = answer
        self.error: BaseException | None = None
        self.calls: list[dict[str, Any]] = []

    def __call__(self, settings: Any, role: str, *, scope: str = "global", scope_id: str = "") -> Any:
        self.calls.append({"role": role, "scope": scope, "scope_id": scope_id})
        if self.error is not None:
            raise self.error
        if callable(self.answer):
            return self.answer(role)
        return self.answer


@pytest.fixture
def h(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = support.Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


# -- helpers -----------------------------------------------------------------


def _factory(h: support.Harness, router: Any = None) -> Any:
    from app.llm.factory import LLMFactory

    try:
        return LLMFactory(h.store, tier_router=router)
    except TypeError as exc:  # pragma: no cover - the red path before the dev wave
        pytest.fail(
            f"LLMFactory must accept the trailing tier_router= keyword (NEW-2): {exc}",
            pytrace=False,
        )


def _concrete(client: Any) -> Any:
    """Unwrap FallbackClient / LedgeredClient down to OpenAICompatibleClient."""
    seen: set[int] = set()
    while id(client) not in seen:
        seen.add(id(client))
        inner = getattr(client, "inner", None)
        if inner is None:
            break
        client = inner
    return client


def _seed(h: support.Harness, *, max_tokens: int = 2048) -> None:
    h.seed_provider("qa-primary", host="qa.m029.test", model="role-model", timeout=5)
    h.seed_provider("junk-proxy", host="junk.m029.test", model="proxy-model", timeout=9)
    h.seed_provider("pb", host="pb.m029.test", model="fallback-model", timeout=7)
    h.seed_provider("off-route", host="off.m029.test", model="off-model", enabled=False)
    h.bind_all(
        "qa-primary",
        "role-model",
        fallback={"provider_id": "pb", "model": "fallback-model"},
        max_tokens=max_tokens,
    )


def _tier_column(conn: sqlite3.Connection) -> None:
    cols = [row[1] for row in conn.execute("PRAGMA table_info(llm_usage)").fetchall()]
    if "tier" not in cols:
        conn.execute(TIER_ADD_DDL)
        conn.commit()


def _rows_of(
    conn: sqlite3.Connection, where: str = "", params: tuple[Any, ...] = ()
) -> list[dict[str, Any]]:
    sql = "SELECT * FROM llm_usage"
    if where:
        sql += f" WHERE {where}"
    cur = conn.execute(sql, params)
    columns = [desc[0] for desc in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def _run(runtime: Any, step_key: str) -> Any:
    return runtime.run_step(
        step_key, system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )


# -- AC-1: route drives provider/model/timeout/secret, keeps max_tokens, stamps tier


def test_routed_target_drives_provider_model_timeout_secret_keeps_max_tokens(h: Any) -> None:
    _seed(h)
    router = _StubRouter(_Route(3, "junk-proxy", "cheap-route-model"))
    factory = _factory(h, router)

    client = factory.client_for("test_architect")
    concrete = _concrete(client)

    assert concrete._model == "cheap-route-model", "route model must override the binding model"
    assert concrete._timeout == 9, "timeout must come from the routed provider record"
    assert "junk.m029.test" in concrete._url, "base URL must come from the routed provider record"
    assert concrete._api_key == support.RAW_SECRET, "routed provider secret_ref is opened in-process"
    assert concrete.provider_id == "junk-proxy"

    # The binding's fallback is kept untouched (it is never part of the route).
    fallback = _concrete(client._fallback)
    assert fallback._model == "fallback-model"
    assert "pb.m029.test" in fallback._url
    assert getattr(client, "tier", None) == "3"

    # runtime_for carries the same routed target and keeps max_tokens from the role binding.
    runtime = factory.runtime_for("test_architect")
    assert _concrete(runtime._llm)._model == "cheap-route-model"
    assert runtime._llm.tier == "3"
    assert runtime._base_max_tokens == 2048, "max_tokens stays role-binding sourced (M-016 OD-4)"

    assert h.net.count() == 0, "resolution makes no provider request"
    assert [call["role"] for call in router.calls] == ["test_architect", "test_architect"]


def test_routed_binding_keeps_fallback_max_tokens_and_marks_source(h: Any) -> None:
    from app.llm.binding_resolver import routed_binding
    from app.models.bindings import read_providers

    _seed(h)
    base = resolve_binding(h.store, "test_architect")
    providers, _ = read_providers(h.store, scope="global", scope_id="")
    provider = next(item for item in providers if item.get("id") == "junk-proxy")

    routed = routed_binding(base, provider=provider, effective_tier=2, model="cheap-route-model")

    assert routed.role == "test_architect"
    assert routed.provider_id == "junk-proxy"
    assert routed.model == "cheap-route-model"
    assert routed.base_url == provider["base_url"]
    assert routed.timeout == float(provider["timeout"])
    assert routed.secret_ref == provider["secret_ref"]
    assert routed.max_tokens == base.max_tokens == 2048
    assert routed.fallback == base.fallback
    assert routed.tier == 2
    assert routed.source == "tier"


def test_routed_call_stamps_tier_in_ledger_16_col_surface(h: Any) -> None:
    _seed(h)
    _tier_column(h.conn)
    router = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    h.net.queue(
        "junk.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    factory = _factory(h, router)
    runtime = factory.runtime_for("test_architect", run_id="R120")

    result = _run(runtime, "tier.routed")
    assert result.ok is True

    rows = _rows_of(h.conn, "step_key = ?", ("tier.routed",))
    assert len(rows) == 1
    row = rows[0]
    assert row["tier"] == "2"
    assert row["role"] == "test_architect"
    assert row["provider_id"] == "junk-proxy"
    assert row["model"] == "cheap-route-model"
    assert (row["tokens_in"], row["tokens_out"]) == (120, 30)
    assert row["fallback_used"] == 0


def test_callcontext_explicit_tier_is_kept_and_unset_tier_is_stamped(h: Any) -> None:
    _seed(h)
    _tier_column(h.conn)
    router = _StubRouter(_Route(3, "junk-proxy", "cheap-route-model"))
    h.net.queue(
        "junk.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
    )
    factory = _factory(h, router)
    client = factory.client_for("optimizer")

    explicit = CallContext(run_id="R-exp", step_key="explicit.tier", role="optimizer", tier="tier-2")
    client.bind_context(explicit)
    client.complete(system="SYS!", user="USR!", max_tokens=16)
    row = _rows_of(h.conn, "step_key = ?", ("explicit.tier",))[0]
    assert row["tier"] == "tier-2", "an explicit caller tier must not be overwritten"

    unstamped = CallContext(run_id="R-exp", step_key="stamped.tier", role="optimizer", tier=None)
    client.bind_context(unstamped)
    client.complete(system="SYS!", user="USR!", max_tokens=16)
    row2 = _rows_of(h.conn, "step_key = ?", ("stamped.tier",))[0]
    assert row2["tier"] == "3"


def test_route_change_applies_next_resolve(h: Any) -> None:
    _seed(h, max_tokens=1024)
    router = _StubRouter(_Route(1, "junk-proxy", "cheap-a"))
    factory = _factory(h, router)

    first = factory.client_for("test_architect")
    assert _concrete(first)._model == "cheap-a"
    assert first.tier == "1"

    router.answer = _Route(4, "pb", "strong-b")
    h.bind_all(
        "qa-primary",
        "role-model",
        fallback={"provider_id": "pb", "model": "fallback-model"},
        max_tokens=4096,
    )
    second = factory.client_for("test_architect")
    assert _concrete(second)._model == "strong-b"
    assert _concrete(second).provider_id == "pb"
    assert second.tier == "4"
    assert _concrete(second._fallback)._model == "fallback-model"
    assert factory.runtime_for("test_architect")._base_max_tokens == 4096

    h.seed_provider("pb", host="pb2.m029.test", model="fallback-model", timeout=11)
    third = factory.client_for("test_architect")
    assert "pb2.m029.test" in _concrete(third)._url
    assert _concrete(third)._timeout == 11


# -- AC-2: absent/tier-off routing is byte-for-byte F-060 --------------------


def test_routing_off_is_f060_identical(h: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _seed(h)
    # No M-034 module in this process (or no tier_router wired): F-060 contract.
    monkeypatch.setitem(sys.modules, "app.models.tier_router", None)
    factory = _factory(h, None)

    client = factory.client_for("test_architect")
    concrete = _concrete(client)
    assert concrete._model == "role-model"
    assert concrete._timeout == 5
    assert concrete._api_key == support.RAW_SECRET
    assert "qa.m029.test" in concrete._url
    assert _concrete(client._fallback)._model == "fallback-model"
    assert getattr(client, "tier", None) is None
    assert factory.runtime_for("test_architect")._base_max_tokens == 2048

    status = factory.status()
    assert status["status"] == "ready"
    assert set(status) == {"status", "missing_roles", "providers", "message"}
    assert "tier" not in json.dumps(status).lower()

    bindings, _ = read_bindings(h.store, scope="global", scope_id="")
    assert set(bindings) == {"test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator"}

    _tier_column(h.conn)
    h.net.queue(
        "qa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 50, "completion_tokens": 5}},
    )
    runtime = factory.runtime_for("test_architect", run_id="Roff")
    assert _run(runtime, "tier.off").ok is True
    row = _rows_of(h.conn, "step_key = ?", ("tier.off",))[0]
    assert row["provider_id"] == "qa-primary"
    assert row["model"] == "role-model"
    assert row["tier"] == "unassigned", "routing off keeps the ledger tier unassigned"

    # Unbound role keeps the F-060 ModelNotConfigured code.
    h.seed_bindings({role: None for role in bindings})
    with pytest.raises(ModelNotConfigured) as failed:
        factory.client_for("test_architect")
    assert failed.value.code == "binding_unbound"
    assert failed.value.role == "test_architect"


# -- AC-3: normalization, LLM roles only, alias, unknown role ----------------


def test_llm_roles_route_alias_browser_coder_as_optimizer_tier3(h: Any) -> None:
    from app.agents.catalog import LLM_ROLES

    _seed(h)

    def answer(role: str) -> _Route:
        if role == "optimizer":
            return _Route(3, "junk-proxy", "cheap-optimizer-model")
        return _Route(2, "junk-proxy", "cheap-architect-model")

    router = _StubRouter(answer)
    factory = _factory(h, router)

    aliased = factory.client_for("browser_coder")
    assert _concrete(aliased)._model == "cheap-optimizer-model"
    assert aliased.tier == "3"
    canonical = factory.client_for("optimizer")
    assert _concrete(canonical)._model == "cheap-optimizer-model"
    assert canonical.tier == "3"
    architect = factory.client_for("test_architect")
    assert _concrete(architect)._model == "cheap-architect-model"
    assert architect.tier == "2"

    seen = [call["role"] for call in router.calls]
    assert seen == ["optimizer", "optimizer", "test_architect"], "router only sees canonical roles"
    assert set(seen) <= set(LLM_ROLES)


def test_deterministic_roles_never_call_router(h: Any) -> None:
    from app.agents.catalog import LLM_ROLES, ROLES

    _seed(h)
    deterministic = [role for role in ROLES if role not in LLM_ROLES]
    assert deterministic, "catalog must still declare deterministic roles"
    router = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    factory = _factory(h, router)

    for role in deterministic:
        client = factory.client_for(role)
        assert _concrete(client)._model == "role-model", f"{role} must stay on its role binding"
        assert "qa.m029.test" in _concrete(client)._url
        assert getattr(client, "tier", None) is None

    assert router.calls == [], "a deterministic (tier 0) role must never call the router"
    assert h.net.count() == 0


def test_unknown_role_still_raises_valueerror(h: Any) -> None:
    _seed(h)
    router = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    factory = _factory(h, router)

    with pytest.raises(ValueError):
        factory.client_for("not_a_catalog_role")
    with pytest.raises(ValueError):
        factory.client_for("browser_coder_typo")
    assert router.calls == [], "unknown roles fail before any route lookup"


# -- AC-4: one-hop fallback, no chain, no fallback on 4xx, disabled never hit -


def test_routed_primary_one_hop_fallback_on_5xx_timeout(h: Any) -> None:
    _seed(h)
    _tier_column(h.conn)
    router = _StubRouter(_Route(3, "junk-proxy", "cheap-route-model"))

    # scenario A: 5xx on the routed primary -> exactly one hop to binding.fallback
    h.net.queue("junk.m029.test", {"status": 503})
    h.net.queue(
        "pb.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 40, "completion_tokens": 10}},
    )
    factory_a = _factory(h, router)
    rt_a = factory_a.runtime_for("optimizer", run_id="Rfb")
    assert _run(rt_a, "tier.fallback.5xx").ok is True

    rows_a = _rows_of(h.conn, "step_key = ?", ("tier.fallback.5xx",))
    assert len(rows_a) == 2, "one primary failure row + one fallback success row"
    assert {row["tier"] for row in rows_a} == {"3"}
    assert [row["provider_id"] for row in rows_a] == ["junk-proxy", "pb"]
    assert [row["fallback_used"] for row in rows_a] == [0, 1]
    assert rows_a[1]["model"] == "fallback-model"
    assert h.net.count("junk.m029.test") == 1
    assert h.net.count("pb.m029.test") == 1

    # scenario B: timeout on the routed primary -> same single hop; new factory resets breaker state
    h.net.queue("junk.m029.test", {"raise": "timeout"})
    h.net.queue(
        "pb.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 40, "completion_tokens": 10}},
    )
    factory_b = _factory(h, router)
    rt_b = factory_b.runtime_for("optimizer", run_id="Rfb")
    assert _run(rt_b, "tier.fallback.timeout").ok is True

    rows_b = _rows_of(h.conn, "step_key = ?", ("tier.fallback.timeout",))
    assert len(rows_b) == 2
    assert [row["provider_id"] for row in rows_b] == ["junk-proxy", "pb"]
    assert [row["fallback_used"] for row in rows_b] == [0, 1]
    assert {row["tier"] for row in rows_b} == {"3"}
    assert h.net.count("junk.m029.test") == 2
    assert h.net.count("pb.m029.test") == 2


def test_4xx_no_fallback_and_disabled_provider_never_targeted(h: Any) -> None:
    _seed(h)
    _tier_column(h.conn)
    router = _StubRouter(_Route(3, "junk-proxy", "cheap-route-model"))

    for status in (400, 401, 403, 404):
        h.net.queue("junk.m029.test", {"status": status})
        h.net.queue("pb.m029.test", {"content": '{"ok": true}'})
        factory = _factory(h, router)
        client = factory.client_for("optimizer")
        ctx = CallContext(run_id="R4xx", step_key=f"tier.no-fallback.{status}", role="optimizer")
        client.bind_context(ctx)
        with pytest.raises(Exception):
            client.complete(system="SYS!", user="USR!", max_tokens=16)

    assert h.net.count("pb.m029.test") == 0, "a 4xx refusal must not trigger the fallback"
    assert h.net.count("junk.m029.test") == 4
    rows = _rows_of(h.conn, "run_id = ?", ("R4xx",))
    assert rows and {row["fallback_used"] for row in rows} == {0}
    assert {row["tier"] for row in rows} == {"3"}

    # a disabled routed provider is never targeted: the call degrades to the role binding
    disabled_router = _StubRouter(_Route(2, "off-route", "off-model"))
    factory_off = _factory(h, disabled_router)
    client_off = factory_off.client_for("test_architect")
    assert _concrete(client_off)._model == "role-model"
    assert "qa.m029.test" in _concrete(client_off)._url
    assert h.net.count("off.m029.test") == 0
    assert disabled_router.calls, "the router was consulted before the disabled-provider check"


# -- AC-5: zero-leak on routed calls -----------------------------------------


def test_routed_payload_masked_error_names_role_provider_scheme_only(h: Any) -> None:
    _seed(h)
    h.seed_provider(
        "dead-ref",
        host="dead.m029.test",
        model="dead-model",
        secret_ref="env://QA_STUDIO_F120_MISSING_KEY",
    )
    router = _StubRouter(_Route(2, "dead-ref", "dead-model"))
    factory = _factory(h, router)

    with pytest.raises(ModelNotConfigured) as failed:
        factory.client_for("test_architect")
    message = str(failed.value)
    assert "test_architect" in message
    assert "dead-ref" in message
    assert "env://" in message
    assert support.RAW_SECRET not in message
    assert "QA_STUDIO_F120_MISSING_KEY" not in message, "only role + provider + scheme are named"

    # routed payload masking: the routed provider sees masked prompt text, never the secret
    router.answer = _Route(2, "junk-proxy", "cheap-route-model")
    _tier_column(h.conn)
    h.net.queue(
        "junk.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
    )
    client = factory.client_for("test_architect")
    client.bind_context(CallContext(run_id="Rmask", step_key="mask.routed", role="test_architect"))
    reply = client.complete(
        system=f"keys {support.RAW_SECRET} jwt {JWT_SENTINEL}",
        user=f"user prompt {JWT_SENTINEL}",
        max_tokens=16,
    )
    assert reply == '{"ok": true}'

    sent = json.dumps(h.net.last_payload("junk.m029.test"))
    assert support.RAW_SECRET not in sent
    assert JWT_SENTINEL not in sent
    assert MASKED_JWT in sent, "SecretMasker must run before the routed provider request"
    row = _rows_of(h.conn, "step_key = ?", ("mask.routed",))[0]
    stored = json.dumps(row, default=str)
    assert support.RAW_SECRET not in stored
    assert JWT_SENTINEL not in stored


def test_leak_scan_20_routed_5_errors_clean(h: Any) -> None:
    from app.security.secrets import scan_db

    _seed(h)
    _tier_column(h.conn)
    prompt_sentinel = "PROMPT_F120_LEAK_SENTINEL"
    router = _StubRouter(_Route(3, "junk-proxy", "cheap-route-model"))
    factory = _factory(h, router)
    client = factory.client_for("optimizer")

    for index in range(20):
        h.net.queue(
            "junk.m029.test",
            {"content": '{"ok": true}', "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
        )
        ctx = CallContext(run_id="Rleak", step_key=f"leak.ok.{index}", role="optimizer")
        client.bind_context(ctx)
        client.complete(
            system=f"SYS {support.RAW_SECRET} {JWT_SENTINEL}",
            user=f"USR {prompt_sentinel}",
            max_tokens=8,
        )

    error_messages: list[str] = []
    # Drop the last repeating OK behaviour left on the queue by the 20 OK calls above.
    h.net._queues.pop("junk.m029.test", None)
    for index in range(5):
        h.net.queue("junk.m029.test", {"status": 500})
        h.net.queue("pb.m029.test", {"status": 500})
        ctx = CallContext(run_id="Rleak", step_key=f"leak.err.{index}", role="optimizer")
        client.bind_context(ctx)
        with pytest.raises(Exception) as failed:
            client.complete(
                system=f"SYS {support.RAW_SECRET} {JWT_SENTINEL}",
                user=f"USR {prompt_sentinel}",
                max_tokens=8,
            )
        error_messages.append(f"{type(failed.value).__name__}: {failed.value}")

    rows = _rows_of(h.conn, "run_id = ?", ("Rleak",))
    assert len(rows) == 26, f"expected 20 ok + 6 failed-attempt rows, got {len(rows)}"
    assert {row["tier"] for row in rows} == {"3"}
    assert {row["provider_id"] for row in rows} == {"junk-proxy", "pb"}

    for text in error_messages:
        assert support.RAW_SECRET not in text
        assert JWT_SENTINEL not in text
        assert prompt_sentinel not in text

    table_text = support.all_table_text(h.conn)
    assert support.RAW_SECRET not in table_text
    assert JWT_SENTINEL not in table_text
    assert prompt_sentinel not in table_text
    for suffix in ("", "-wal", "-shm"):
        path = Path(str(h.db_path) + suffix)
        if path.exists():
            raw = path.read_bytes().decode("utf-8", errors="ignore")
            assert support.RAW_SECRET not in raw
            assert JWT_SENTINEL not in raw
            assert prompt_sentinel not in raw
    scan_db(h.conn)


# -- AC-6: routed call is charged once on the routed model; budget guard holds


def test_routed_call_one_row_charged_routed_model(h: Any) -> None:
    _seed(h)
    _tier_column(h.conn)
    priced_model, price_in, price_out = support.pick_priced_model()
    router = _StubRouter(_Route(2, "junk-proxy", priced_model))
    h.net.queue(
        "junk.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 1000, "completion_tokens": 500}},
    )
    factory = _factory(h, router)
    runtime = factory.runtime_for("test_architect", run_id="R120c")

    assert _run(runtime, "tier.charged").ok is True

    rows = _rows_of(h.conn, "step_key = ?", ("tier.charged",))
    assert len(rows) == 1, "one routed call writes exactly one ledger row"
    row = rows[0]
    assert row["provider_id"] == "junk-proxy"
    assert row["model"] == priced_model
    assert row["tier"] == "2"
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (1000, 500, 0)

    stats = role_model_stats(h.conn, role="test_architect")
    entry = next(item for item in stats if item["model"] == priced_model)
    assert entry["calls"] == 1
    expected = (Decimal(1000) * price_in + Decimal(500) * price_out) / Decimal(1_000_000)
    assert Decimal(str(entry["cost_usd"])) == expected, "cost is computed on the routed model"


def test_budget_exceeded_on_routed_call(h: Any) -> None:
    from app.agents.runtime import BudgetExceeded

    support.require_v8(h.conn)
    support.require_setting_keys(support.TOKENS_KEY, support.COST_KEY)
    _seed(h)
    _tier_column(h.conn)
    router = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    factory = _factory(h, router)

    # token limit 0 blocks the routed call before any provider request
    assert h.put_setting_value(support.TOKENS_KEY, 0).status_code == 200
    rt_blocked = factory.runtime_for("test_architect", run_id="R120tok")
    with pytest.raises(BudgetExceeded):
        _run(rt_blocked, "budget.token.blocked")
    assert h.net.count() == 0
    assert _rows_of(h.conn, "step_key = ?", ("budget.token.blocked",)) == []

    # cost limit on a priced routed model: 0 blocks; generous limit lets the routed call through
    priced_model, _, _ = support.pick_priced_model()
    router.answer = _Route(2, "junk-proxy", priced_model)
    assert h.put_setting_value(support.TOKENS_KEY, 1_000_000).status_code == 200
    assert h.put_setting_value(support.COST_KEY, 0).status_code == 200
    rt_cost = factory.runtime_for("test_architect", run_id="R120cost")
    with pytest.raises(BudgetExceeded):
        _run(rt_cost, "budget.cost.blocked")
    assert h.net.count() == 0
    assert _rows_of(h.conn, "step_key = ?", ("budget.cost.blocked",)) == []

    assert h.put_setting_value(support.COST_KEY, 1000).status_code == 200
    h.net.queue(
        "junk.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 50, "completion_tokens": 10}},
    )
    rt_ok = factory.runtime_for("test_architect", run_id="R120ok")
    assert _run(rt_ok, "budget.allowed").ok is True
    row = _rows_of(h.conn, "step_key = ?", ("budget.allowed",))[0]
    assert row["model"] == priced_model
    assert row["tier"] == "2"


# -- AC-7: degrade on route miss / fault; both unusable -> F-060 error code ---


def test_route_miss_unknown_disabled_or_router_error_degrades_to_binding(h: Any) -> None:
    _seed(h)
    cases: list[tuple[str, _StubRouter]] = []

    missing = _StubRouter(None)
    cases.append(("no-target", missing))

    raising = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    raising.error = RuntimeError("router down")
    cases.append(("router-error", raising))

    unknown = _StubRouter(_Route(2, "ghost-provider", "cheap-route-model"))
    cases.append(("unknown-provider", unknown))

    disabled = _StubRouter(_Route(2, "off-route", "off-model"))
    cases.append(("disabled-provider", disabled))

    empty_model = _StubRouter(_Route(2, "junk-proxy", ""))
    cases.append(("empty-model", empty_model))

    malformed = _StubRouter("not-a-route")
    cases.append(("malformed-return", malformed))

    for label, router in cases:
        factory = _factory(h, router)
        client = factory.client_for("test_architect")
        concrete = _concrete(client)
        assert concrete._model == "role-model", f"{label}: must degrade to the role binding model"
        assert "qa.m029.test" in concrete._url, f"{label}: must degrade to the role binding provider"
        assert getattr(client, "tier", None) is None, f"{label}: no tier when degraded"
        assert factory.runtime_for("test_architect")._base_max_tokens == 2048
        assert router.calls, f"{label}: router must have been consulted"

    assert h.net.count() == 0


def test_both_unusable_raises_model_not_configured_code(h: Any) -> None:
    _seed(h)
    router = _StubRouter(_Route(2, "ghost-provider", "cheap-route-model"))
    factory = _factory(h, router)

    # route unusable -> degrades to binding, which still works here
    ok_client = factory.client_for("test_architect")
    assert _concrete(ok_client)._model == "role-model"

    # disable the role binding's provider: now both sides are unusable
    h.seed_provider("qa-primary", host="qa.m029.test", model="role-model", enabled=False)
    with pytest.raises(ModelNotConfigured) as failed:
        factory.client_for("test_architect")
    assert failed.value.code == "provider_disabled"
    assert failed.value.provider_id == "qa-primary"
    assert failed.value.role == "test_architect"

    # unbound binding + missing route -> binding_unbound, F-060 code
    h.seed_bindings(
        {role: None for role in ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")}
    )
    no_route = _factory(h, _StubRouter(None))
    with pytest.raises(ModelNotConfigured) as unbound:
        no_route.client_for("test_architect")
    assert unbound.value.code == "binding_unbound"


def test_healthz_stays_200_with_router_error(h: Any) -> None:
    _seed(h)
    router = _StubRouter(_Route(2, "junk-proxy", "cheap-route-model"))
    router.error = RuntimeError("router unavailable")
    factory = _factory(h, router)

    health = h.client.get("/healthz")
    assert health.status_code == 200
    assert health.json()["models"]["status"] == "ready"
    assert router.calls == [], "/healthz must not resolve role routes or open secrets"

    # a routed resolve under a broken router still degrades instead of crashing
    client = factory.client_for("test_architect")
    assert _concrete(client)._model == "role-model"
    assert support.RAW_SECRET not in health.text
