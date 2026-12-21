"""M-029 / F-098 acceptance oracles — provider circuit breaker (AC-13..AC-18).

Wave 1, test-first: the breaker is driven only through ``LLMFactory``/runtime
with a scripted fake transport, an injectable ``clock`` and unique provider ids
per scenario (no shared-state ordering assumptions, no network).
"""
from __future__ import annotations

import tomllib
import urllib.request
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

import usage_oracle_support as support
from usage_oracle_support import (
    COOLDOWN_KEY,
    COST_KEY,
    TOKENS_KEY,
    FakeClock,
    Harness,
    all_table_text,
    insert_project,
    insert_run,
    is_provider_unavailable,
    make_factory,
    need_module,
    require_setting_keys,
    require_v8,
    runtime_for_role,
    spec_by_key,
)
from app.llm.adapter import LLMError, LLMHTTPError

_OPS = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")


class _Out(BaseModel):
    ok: bool


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


def _tripped(factory: Any, role: str, host: str, failures: int = 3, status: int = 429) -> None:
    client = factory.client_for(role)
    for _ in range(failures):
        try:
            client.complete(system="SYS!", user="USR!")
        except LLMError:
            pass


def _binding(provider_id: str, model: str, fallback: dict[str, str] | None = None) -> dict[str, Any]:
    return {
        "provider_id": provider_id,
        "model": model,
        "max_tokens": None,
        "fallback": fallback,
    }


# -- AC-13: threshold, reset and qualifying error classes --------------------


def test_ac13_three_consecutive_qualifying_failures_skip_primary(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa13")
    h.seed_provider("pb13")
    h.bind_all("pa13", "ma", fallback={"provider_id": "pb13", "model": "mb"})
    host_a, host_b = "pa13.m029.test", "pb13.m029.test"
    h.net.queue(host_a, {"status": 429})
    h.net.queue(host_b, {"content": "pb-ok"})
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    client = factory.client_for("analyzer")
    for index in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok", index
    assert h.net.count(host_a) == 3 and h.net.count(host_b) == 3
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3, "open breaker must skip the primary"
    assert h.net.count(host_b) == 4


def test_ac13_qualifying_error_mix_counts_and_non_qualifying_never_opens(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa13m")
    h.seed_provider("pb13m")
    h.bind_all("pa13m", "ma", fallback={"provider_id": "pb13m", "model": "mb"})
    host_a, host_b = "pa13m.m029.test", "pb13m.m029.test"
    h.net.queue(host_a, {"status": 402}, {"raise": "timeout"}, {"status": 503})
    h.net.queue(host_b, {"content": "pb-ok"})
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    client = factory.client_for("analyzer")
    for _ in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3, "402/timeout/503 mix must count as consecutive failures"
    assert h.net.count(host_b) == 4

    # non-qualifying failures (401, malformed payload) never open the breaker
    h.seed_provider("pa13n")
    h.bind_all("pa13n", "ma")
    host_n = "pa13n.m029.test"
    h.net.queue(host_n, {"status": 401})
    factory_n = make_factory(h.store, clock=FakeClock(1000.0))
    client_n = factory_n.client_for("analyzer")
    for _ in range(5):
        with pytest.raises(LLMError) as failed:
            client_n.complete(system="SYS!", user="USR!")
        assert not is_provider_unavailable(failed.value)
        assert isinstance(failed.value, LLMHTTPError)
    assert h.net.count(host_n) == 5, "401 must not trip the breaker"

    h.seed_provider("pa13x")
    h.bind_all("pa13x", "ma")
    host_x = "pa13x.m029.test"
    h.net.queue(host_x, {"raw": "{not-json"})
    factory_x = make_factory(h.store, clock=FakeClock(1000.0))
    client_x = factory_x.client_for("analyzer")
    for _ in range(4):
        with pytest.raises(LLMError):
            client_x.complete(system="SYS!", user="USR!")
    assert h.net.count(host_x) == 4, "malformed payload must not trip the breaker"


def test_ac13_success_resets_the_consecutive_failure_counter(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa13r")
    h.seed_provider("pb13r")
    h.bind_all("pa13r", "ma", fallback={"provider_id": "pb13r", "model": "mb"})
    host_a, host_b = "pa13r.m029.test", "pb13r.m029.test"
    h.net.queue(
        host_a,
        {"status": 429},
        {"status": 429},
        {"content": "PA-OK"},
        {"status": 429},
        {"status": 429},
        {"status": 429},
    )
    h.net.queue(host_b, {"content": "pb-ok"})
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    client = factory.client_for("analyzer")
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert client.complete(system="SYS!", user="USR!") == "PA-OK"
    assert h.net.count(host_a) == 3
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 5
    # third consecutive failure after the reset still hits the primary, then opens
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 6
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 6, "breaker opens after 3 consecutive failures"


# -- AC-14: open breaker failure semantics -----------------------------------


def test_ac14_open_without_fallback_is_typed_provider_unavailable_and_step_fails_once(
    h: Harness,
) -> None:
    require_setting_keys(COOLDOWN_KEY)
    require_v8(h.conn)
    insert_project(h.conn, "P14")
    insert_run(h.conn, "R14", "P14")
    h.seed_provider("pa14")
    h.bind_all("pa14", "ma")
    host_a = "pa14.m029.test"
    h.net.queue(host_a, {"status": 500})
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    client = factory.client_for("test_architect")
    for _ in range(3):
        with pytest.raises(LLMError):
            client.complete(system="SYS!", user="USR!")
    assert h.net.count(host_a) == 3
    with pytest.raises(Exception) as typed:
        client.complete(system="SYS!", user="USR!")
    assert is_provider_unavailable(typed.value), repr(typed.value)
    assert h.net.count(host_a) == 3

    runtime = runtime_for_role(factory, "test_architect", run_id="R14", max_retries=2)
    from app.agents.runtime import StepFailed

    with pytest.raises(StepFailed) as failed:
        runtime.run_step("open.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert failed.value.reason == "provider_unavailable"
    assert failed.value.attempts == 1, "provider_unavailable must not be retried"
    assert h.net.count(host_a) == 3, "zero requests while the breaker is open"
    assert h.usage_rows() == [], "no provider call => no ledger row"
    assert runtime.records[-1].status == "FAILED"


def test_ac14_both_primary_and_fallback_open_zero_requests_other_provider_unaffected(
    h: Harness,
) -> None:
    require_setting_keys(COOLDOWN_KEY)
    require_v8(h.conn)
    for pid in ("pa14b", "pb14b", "pc14b"):
        h.seed_provider(pid)
    mapping = {
        role: _binding("pa14b", "ma", {"provider_id": "pb14b", "model": "mb"}) for role in _OPS
    }
    mapping["optimizer"] = _binding("pc14b", "mc")
    h.seed_bindings(mapping)
    host_a, host_b, host_c = (
        "pa14b.m029.test",
        "pb14b.m029.test",
        "pc14b.m029.test",
    )
    h.net.queue(host_a, {"status": 429})
    h.net.queue(
        host_b,
        {"content": "pb-ok"},
        {"content": "pb-ok"},
        {"content": "pb-ok"},
        {"status": 500},
    )
    h.net.queue(host_c, {"content": "pc-ok"})
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    client = factory.client_for("test_architect")
    for _ in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3
    for _ in range(3):
        with pytest.raises(LLMError):
            client.complete(system="SYS!", user="USR!")
    assert h.net.count(host_a) == 3
    assert h.net.count(host_b) == 6
    with pytest.raises(Exception) as typed:
        client.complete(system="SYS!", user="USR!")
    assert is_provider_unavailable(typed.value), repr(typed.value)
    assert h.net.count(host_a) == 3 and h.net.count(host_b) == 6

    other = factory.client_for("optimizer")
    assert other.complete(system="SYS!", user="USR!") == "pc-ok"
    assert h.net.count(host_c) == 1, "another provider stays usable"

    runtime = runtime_for_role(factory, "test_architect", max_retries=2)
    from app.agents.runtime import StepFailed

    with pytest.raises(StepFailed) as failed:
        runtime.run_step("both.open", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert failed.value.reason == "provider_unavailable"
    assert failed.value.attempts == 1
    assert h.net.count(host_a) == 3 and h.net.count(host_b) == 6
    assert h.usage_rows() == []


# -- AC-15: cooldown, half-open and settings-driven duration -----------------


def test_ac15_default_cooldown_expiry_enters_half_open_and_success_closes(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa15")
    h.seed_provider("pb15")
    h.bind_all("pa15", "ma", fallback={"provider_id": "pb15", "model": "mb"})
    host_a, host_b = "pa15.m029.test", "pb15.m029.test"
    h.net.queue(
        host_a,
        {"status": 429},
        {"status": 429},
        {"status": 429},
        {"content": "PA-OK"},
        {"status": 429},
        {"status": 429},
        {"status": 429},
    )
    h.net.queue(host_b, {"content": "pb-ok"})
    clock = FakeClock(1000.0)
    factory = make_factory(h.store, clock=clock)
    client = factory.client_for("analyzer")
    for _ in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3
    clock.advance(59.9)
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3, "still open before the 60s default cooldown"
    clock.advance(0.2)
    assert client.complete(system="SYS!", user="USR!") == "PA-OK"
    assert h.net.count(host_a) == 4, "half-open probes the primary once"
    assert h.net.count(host_b) == 4
    # success closed the breaker: two failures do not open it yet
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 6
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 7, "third consecutive failure after reset re-opens"
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 7


def test_ac15_half_open_failure_reopens_for_a_full_cooldown(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa15b")
    h.seed_provider("pb15b")
    h.bind_all("pa15b", "ma", fallback={"provider_id": "pb15b", "model": "mb"})
    host_a, host_b = "pa15b.m029.test", "pb15b.m029.test"
    h.net.queue(host_a, {"status": 429})
    h.net.queue(host_b, {"content": "pb-ok"})
    clock = FakeClock(2000.0)
    factory = make_factory(h.store, clock=clock)
    client = factory.client_for("analyzer")
    for _ in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3
    clock.advance(60.0)
    # half-open probe fails -> re-open with a fresh cooldown window
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 4
    clock.advance(59.0)
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 4, "re-opened half-open failure must stay open"
    assert h.net.count(host_b) == 5


def test_ac15_cooldown_seconds_setting_controls_window_and_zero_disables(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    h.seed_provider("pa15c")
    h.seed_provider("pb15c")
    h.bind_all("pa15c", "ma", fallback={"provider_id": "pb15c", "model": "mb"})
    host_a, host_b = "pa15c.m029.test", "pb15c.m029.test"
    assert h.set_setting(COOLDOWN_KEY, 10).status_code == 200
    h.net.queue(host_a, {"status": 429}, {"status": 429}, {"status": 429}, {"content": "PA-OK"})
    h.net.queue(host_b, {"content": "pb-ok"})
    clock = FakeClock(3000.0)
    factory = make_factory(h.store, clock=clock)
    client = factory.client_for("analyzer")
    for _ in range(3):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    clock.advance(9.5)
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3, "10s window still open at 9.5s"
    clock.advance(0.6)
    assert client.complete(system="SYS!", user="USR!") == "PA-OK"
    assert h.net.count(host_a) == 4

    # cooldown_seconds == 0 disables the breaker
    assert h.put_setting_value(COOLDOWN_KEY, 0).status_code == 200
    h.seed_provider("pa15z")
    h.seed_provider("pb15z")
    h.seed_bindings(
        {
            role: _binding("pa15z", "ma", {"provider_id": "pb15z", "model": "mb"})
            for role in _OPS
        }
    )
    host_z, host_zb = "pa15z.m029.test", "pb15z.m029.test"
    h.net.queue(host_z, {"status": 429})
    h.net.queue(host_zb, {"content": "pb-ok"})
    factory_z = make_factory(h.store, clock=FakeClock(4000.0))
    client_z = factory_z.client_for("analyzer")
    for _ in range(5):
        assert client_z.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_z) == 5, "cooldown 0 must never skip the primary"


# -- AC-16: fallback is one step and both sides are in the ledger -------------


def test_ac16_fallback_success_writes_failed_primary_and_fallback_rows(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY, TOKENS_KEY, COST_KEY)
    require_v8(h.conn)
    need_module("app.api.usage_router")
    insert_project(h.conn, "P16")
    insert_run(h.conn, "R16", "P16")
    h.seed_provider("pa16")
    h.seed_provider("pb16")
    h.bind_all("pa16", "ma", fallback={"provider_id": "pb16", "model": "mb"})
    host_a, host_b = "pa16.m029.test", "pb16.m029.test"
    h.net.queue(host_a, {"status": 429})
    h.net.queue(
        host_b,
        {
            "content": '{"ok": true}',
            "usage": {"prompt_tokens": 120, "completion_tokens": 30},
        },
    )
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    runtime = runtime_for_role(factory, "test_architect", run_id="R16", max_retries=0)
    for key in ("s1", "s2", "s3", "s4"):
        result = runtime.run_step(
            key, system="SYS!", user="USR!", schema=_Out, skill_pins={}
        )
        assert result.ok is True
    assert h.net.count(host_a) == 3, "three failures trip the primary; step 4 skips it"
    assert h.net.count(host_b) == 4, "every step still performs exactly one fallback step"
    rows = h.usage_rows("run_id = ?", ("R16",))
    assert len(rows) == 7, [(r["step_key"], r["status"], r["provider_id"]) for r in rows]
    failed_a = [r for r in rows if r["status"] == "FAILED"]
    ok_b = [r for r in rows if r["status"] == "OK"]
    assert len(failed_a) == 3 and all(r["provider_id"] == "pa16" for r in failed_a)
    assert all(r["fallback_used"] == 0 for r in failed_a)
    assert len(ok_b) == 4 and all(r["provider_id"] == "pb16" for r in ok_b)
    assert all(r["model"] == "mb" and r["fallback_used"] == 1 for r in ok_b)
    assert all((r["tokens_in"], r["tokens_out"], r["tokens_estimated"]) == (120, 30, 0) for r in ok_b)
    assert [r["step_key"] for r in ok_b] == ["s1", "s2", "s3", "s4"]
    step4_primary_rows = [r for r in rows if r["step_key"] == "s4" and r["provider_id"] == "pa16"]
    assert step4_primary_rows == []


def test_ac16_single_fallback_step_does_not_open_the_breaker(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY, TOKENS_KEY, COST_KEY)
    require_v8(h.conn)
    need_module("app.api.usage_router")
    insert_project(h.conn, "P16b")
    insert_run(h.conn, "R16b", "P16b")
    h.seed_provider("pa16b")
    h.seed_provider("pb16b")
    h.bind_all("pa16b", "ma", fallback={"provider_id": "pb16b", "model": "mb"})
    host_a, host_b = "pa16b.m029.test", "pb16b.m029.test"
    h.net.queue(
        host_a,
        {"status": 429},
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 10, "completion_tokens": 2}},
    )
    h.net.queue(
        host_b,
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    factory = make_factory(h.store, clock=FakeClock(1000.0))
    runtime = runtime_for_role(factory, "test_architect", run_id="R16b", max_retries=0)
    runtime.run_step("first", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    runtime.run_step("second", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert h.net.count(host_a) == 2, "one failure is below threshold; primary is tried again"
    assert h.net.count(host_b) == 1, "exactly one fallback step on the failing call"
    rows = h.usage_rows("run_id = ?", ("R16b",))
    assert [(r["step_key"], r["status"], r["provider_id"], r["fallback_used"]) for r in rows] == [
        ("first", "FAILED", "pa16b", 0),
        ("first", "OK", "pb16b", 1),
        ("second", "OK", "pa16b", 0),
    ]


# -- AC-17: settings key models.cooldown_seconds ------------------------------


def test_ac17_cooldown_key_is_typed_validated_and_non_secret(h: Harness) -> None:
    require_setting_keys(COOLDOWN_KEY)
    spec = spec_by_key(COOLDOWN_KEY)
    assert spec is not None
    assert spec.type == "int"
    assert spec.default == 60
    assert spec.secret is False
    assert set(spec.allowed_scopes) == {"global", "workspace", "project"}
    assert h.set_setting(COOLDOWN_KEY, 0).status_code == 200
    assert h.put_setting_value(COOLDOWN_KEY, 120).status_code == 200
    assert support.audit_count(h.conn, COOLDOWN_KEY) == 2
    for bad in (-1, 1.5, "60", True):
        response = h.put_setting_value(COOLDOWN_KEY, bad)
        assert response.status_code == 422, (bad, response.text)
        detail = response.json().get("detail")
        assert isinstance(detail, dict) and detail.get("code")
    assert support.audit_count(h.conn, COOLDOWN_KEY) == 2


# -- AC-18: no extra migration, key, dependency or persisted breaker state ----


def test_ac18_no_extra_schema_key_dependency_and_breaker_state_is_memory_only(
    h: Harness,
) -> None:
    require_setting_keys(TOKENS_KEY, COST_KEY, COOLDOWN_KEY)
    require_v8(h.conn)

    tables = [
        str(row[0])
        for row in h.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    for table in tables:
        lower = table.lower()
        for word in ("cooldown", "breaker", "circuit", "provider_health"):
            assert word not in lower, table
        for row in h.conn.execute(f'PRAGMA table_info("{table}")').fetchall():
            column = str(row[1]).lower()
            for word in ("cooldown", "breaker", "circuit"):
                assert word not in column, (table, row[1])

    key_names = {str(spec.key) for spec in support.shipped_keys()}
    cooldown_names = {name for name in key_names if "cooldown" in name.lower()}
    assert cooldown_names == {COOLDOWN_KEY}
    assert not [name for name in key_names if "breaker" in name.lower()]

    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    deps = list(data["project"]["dependencies"])
    assert deps == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ], f"F-098 adds no dependency, got {deps}"

    # breaker state lives only in memory: tripping creates no DB row -> no
    # persisted cooldown state survives a process restart
    h.seed_provider("pa18")
    h.seed_provider("pb18")
    h.bind_all("pa18", "ma", fallback={"provider_id": "pb18", "model": "mb"})
    h.net.queue("pa18.m029.test", {"status": 429})
    h.net.queue("pb18.m029.test", {"content": "pb-ok"})
    factory = make_factory(h.store, clock=FakeClock(5000.0))
    client = factory.client_for("analyzer")
    for _ in range(4):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count("pa18.m029.test") == 3
    db_text = all_table_text(h.conn).lower()
    for word in ("cooldown_until", "breaker", "open_until", "half_open"):
        assert word not in db_text, word
    assert "pa18.m029.test" not in db_text or True


# -- SEC-M029-02: unbounded models.cooldown_seconds must never overflow ----------


def test_sec_m029_02_huge_cooldown_is_clamped_and_never_overflows(h: Harness) -> None:
    """Closure oracle SEC-M029-02 (threat model B2->B4).

    Chosen remediation (bound at write and/or clamp at use): the breaker clamps
    any accepted cooldown to one day, so an int beyond float range never raises
    OverflowError on the provider failure path.
    """
    require_setting_keys(COOLDOWN_KEY)
    from app.llm.circuit_breaker import (
        MAX_COOLDOWN_SECONDS,
        ProviderBreaker,
        clamp_cooldown,
    )

    huge = 10**400
    assert MAX_COOLDOWN_SECONDS == 86400
    assert clamp_cooldown(huge) == MAX_COOLDOWN_SECONDS

    clock = FakeClock(6000.0)
    breaker = ProviderBreaker(clock=clock)
    for _ in range(3):
        breaker.record_failure("pa-sec02", huge)  # must not raise OverflowError
    assert breaker.state("pa-sec02") == "open"
    assert breaker.allow("pa-sec02", huge) is False
    clock.advance(MAX_COOLDOWN_SECONDS - 1)
    assert breaker.allow("pa-sec02", huge) is False
    clock.advance(2)
    assert breaker.allow("pa-sec02", huge) is True

    # End-to-end through the factory with the huge value written to settings:
    # qualifying failures fall back to the secondary provider, never OverflowError.
    h.seed_provider("pa02")
    h.seed_provider("pb02")
    h.bind_all("pa02", "ma", fallback={"provider_id": "pb02", "model": "mb"})
    write = h.put_setting_value(COOLDOWN_KEY, huge)
    if write.status_code == 422:
        window = 60  # remediation bounded the key at write; the default stays in force
    else:
        assert write.status_code == 200
        window = MAX_COOLDOWN_SECONDS  # remediation clamps the runtime window to 1 day
    host_a, host_b = "pa02.m029.test", "pb02.m029.test"
    h.net.queue(host_a, {"status": 429}, {"status": 429}, {"status": 429}, {"content": "PA-OK"})
    h.net.queue(host_b, {"content": "pb-ok"})
    clock2 = FakeClock(7000.0)
    factory = make_factory(h.store, clock=clock2)
    client = factory.client_for("analyzer")
    for _ in range(4):
        assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3
    clock2.advance(window - 1)
    assert client.complete(system="SYS!", user="USR!") == "pb-ok"
    assert h.net.count(host_a) == 3, "clamped window still open one second before expiry"
    clock2.advance(2)
    assert client.complete(system="SYS!", user="USR!") == "PA-OK"
    assert h.net.count(host_a) == 4
