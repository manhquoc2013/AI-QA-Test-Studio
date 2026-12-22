"""M-029 / F-126 acceptance oracles — usage & cost ledger by routing tier (AC-19..AC-24).

Wave 1, test-first: written from the frozen F-126 brief, lean spec (AC-19..AC-24)
and design plan (S1–S6, OD-8..OD-11). Every oracle is expected red until the
developer wave lands ``normalize_tier``, the trailing ``tier`` field, the
stateless column probe and ``role_model_stats`` in ``app.llm.usage``. No model
or network is called for real; a simulated v10 ``llm_usage`` surface stands in
for F-106's additive DDL, declared (never edited) by F-126.
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import logging
import re
import sqlite3
import sys
import urllib.request
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

import usage_oracle_support as support
from app.security.secrets import scan_db
from usage_oracle_support import (
    LLM_USAGE_COLUMNS,
    Harness,
    all_table_text,
    insert_project,
    insert_run,
    insert_usage,
    make_factory,
    need_module,
    pick_priced_model,
    require_v8,
    runtime_with_client,
)

#: The two additive v10 objects F-126 declares for F-106 (OD-8, design S6).
TIER_ADD_DDL = "ALTER TABLE llm_usage ADD COLUMN tier TEXT NOT NULL DEFAULT 'unassigned'"
TIER_INDEX_DDL = (
    "CREATE INDEX idx_llm_usage_role_model_created ON llm_usage(role, model, created_at)"
)
TIER_COLUMNS = LLM_USAGE_COLUMNS + ["tier"]
TIER_LABEL_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
STATS_KEYS = [
    "role",
    "model",
    "calls",
    "failed_calls",
    "error_rate",
    "tokens_in",
    "tokens_out",
    "tokens_estimated_calls",
    "cost_usd",
    "cost_per_token",
    "tiers",
]

_V8_LLM_USAGE_DDL = (
    "CREATE TABLE llm_usage ("
    " id TEXT PRIMARY KEY,"
    " run_id TEXT,"
    " step_key TEXT NOT NULL,"
    " role TEXT NOT NULL,"
    " provider_id TEXT NOT NULL,"
    " model TEXT NOT NULL,"
    " prompt_id TEXT,"
    " prompt_version TEXT,"
    " tokens_in INTEGER NOT NULL DEFAULT 0,"
    " tokens_out INTEGER NOT NULL DEFAULT 0,"
    " tokens_estimated INTEGER NOT NULL DEFAULT 0 CHECK(tokens_estimated IN (0,1)),"
    " latency_ms INTEGER,"
    " fallback_used INTEGER NOT NULL DEFAULT 0 CHECK(fallback_used IN (0,1)),"
    " status TEXT NOT NULL CHECK(status IN ('OK','FAILED')),"
    " created_at TEXT NOT NULL)"
)


class _Out(BaseModel):
    ok: bool


class _Answer(BaseModel):
    answer: str


# -- seam and database helpers ------------------------------------------------


def _usage() -> Any:
    return need_module("app.llm.usage")


def _need(name: str) -> Any:
    module = _usage()
    value = getattr(module, name, None)
    if value is None:
        pytest.fail(
            f"F-126 seam missing: app.llm.usage.{name} is not implemented yet",
            pytrace=False,
        )
    return value


def rows_of(conn: sqlite3.Connection, where: str = "", params: tuple[Any, ...] = ()) -> list[dict]:
    sql = "SELECT * FROM llm_usage"
    if where:
        sql += f" WHERE {where}"
    sql += " ORDER BY rowid"
    cursor = conn.execute(sql, params)
    names = [description[0] for description in cursor.description]
    return [dict(zip(names, tuple(row))) for row in cursor.fetchall()]


def simulate_v10(conn: sqlite3.Connection) -> sqlite3.Connection:
    """Apply the declared v10 objects once, for a DB that does not have them."""
    if "tier" not in support.column_names(conn, "llm_usage"):
        conn.execute(TIER_ADD_DDL)
    indexes = {row[1] for row in conn.execute("PRAGMA index_list(llm_usage)").fetchall()}
    if "idx_llm_usage_role_model_created" not in indexes:
        conn.execute(TIER_INDEX_DDL)
    conn.commit()
    return conn


def force_v9_surface(conn: sqlite3.Connection) -> sqlite3.Connection:
    """Make ``llm_usage`` the 15-column v8 shape even if a later head added tier."""
    if "tier" not in support.column_names(conn, "llm_usage"):
        return conn
    conn.execute("ALTER TABLE llm_usage RENAME TO llm_usage_v10")
    conn.execute(_V8_LLM_USAGE_DDL)
    columns = ", ".join(LLM_USAGE_COLUMNS)
    conn.execute(f"INSERT INTO llm_usage ({columns}) SELECT {columns} FROM llm_usage_v10")
    conn.execute("DROP TABLE llm_usage_v10")
    conn.execute("CREATE INDEX idx_llm_usage_run ON llm_usage(run_id)")
    conn.execute("CREATE INDEX idx_llm_usage_role_created ON llm_usage(role, created_at)")
    conn.commit()
    return conn


def insert_tier_row(
    conn: sqlite3.Connection,
    row_id: str,
    *,
    role: str = "test_architect",
    model: str = "gpt-4o-mini",
    tier: str | None = "unassigned",
    run_id: str | None = None,
    tokens_in: int = 0,
    tokens_out: int = 0,
    tokens_estimated: int = 0,
    status: str = "OK",
    fallback_used: int = 0,
    latency_ms: int | None = 10,
    created_at: str = "2026-12-22T00:00:00Z",
) -> None:
    if "tier" in support.column_names(conn, "llm_usage"):
        conn.execute(
            "INSERT INTO llm_usage (id, run_id, step_key, role, provider_id, model,"
            " prompt_id, prompt_version, tokens_in, tokens_out, tokens_estimated,"
            " latency_ms, fallback_used, status, created_at, tier)"
            " VALUES (?, ?, 'oracle.step', ?, 'pa', ?, NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                row_id,
                run_id,
                role,
                model,
                tokens_in,
                tokens_out,
                tokens_estimated,
                latency_ms,
                fallback_used,
                status,
                created_at,
                tier if tier is not None else "unassigned",
            ),
        )
    else:
        insert_usage(
            conn,
            row_id=row_id,
            role=role,
            model=model,
            run_id=run_id,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            tokens_estimated=tokens_estimated,
            latency_ms=latency_ms,
            status=status,
            fallback_used=fallback_used,
            created_at=created_at,
        )
    conn.commit()


def priced_catalog(
    model: str = "tier-priced-model",
    price_in: str = "2",
    price_out: str = "8",
) -> dict[str, Any]:
    pricing = need_module("app.models.pricing_catalog")
    entry = pricing.PricingEntry(
        model_id=model,
        input_usd_per_mtok=Decimal(price_in),
        output_usd_per_mtok=Decimal(price_out),
    )
    return {model: entry}


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


@pytest.fixture
def v10(tmp_path: Path) -> Any:
    conn = support.open_db(tmp_path, name="f126-v10.sqlite")
    simulate_v10(conn)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def v9(tmp_path: Path) -> Any:
    conn = support.open_db(tmp_path, name="f126-v9.sqlite")
    force_v9_surface(conn)
    try:
        yield conn
    finally:
        conn.close()


# -- AC-19: tier label on CallContext / UsageRow / LedgeredClient ------------


def test_ac19_normalize_tier_valid_invalid_and_boundaries() -> None:
    normalize_tier = _need("normalize_tier")
    assert _need("DEFAULT_TIER") == "unassigned"

    valid = [
        ("2", "2"),
        ("tier-2", "tier-2"),
        (" Tier-2 ", "tier-2"),
        ("ANALYSIS", "analysis"),
        ("a", "a"),
        ("0", "0"),
        ("a" * 32, "a" * 32),
        ("a" + "-_" * 15 + "b", "a" + "-_" * 15 + "b"),
    ]
    for raw, expected in valid:
        assert normalize_tier(raw) == expected, raw
    assert normalize_tier(" Tier-2 ") == normalize_tier(normalize_tier(" Tier-2 "))

    invalid: list[Any] = [
        None,
        "",
        "   ",
        "\t\n",
        "-lead",
        "_lead",
        "has space",
        "tier/2",
        "tier.2",
        "tier@2",
        "2 tier",
        "a" * 33,
        "a" * 32 + "-",
        2,
        True,
        False,
        2.5,
        ["2"],
        {"t": "2"},
    ]
    for value in invalid:
        assert normalize_tier(value) == "unassigned", repr(value)


def test_ac19_call_context_and_usage_row_tier_is_trailing_optional_none() -> None:
    module = _usage()
    CallContext = getattr(module, "CallContext", None)
    UsageRow = getattr(module, "UsageRow", None)
    assert CallContext is not None and UsageRow is not None

    ctx = CallContext()
    assert ctx.run_id is None and ctx.step_key == "" and ctx.role is None
    assert getattr(ctx, "tier", "missing") is None
    assert CallContext(tier=" Tier-2 ").tier == " Tier-2 "

    usage_fields = dataclasses.fields(UsageRow)
    assert [f.name for f in usage_fields][-1] == "tier", [f.name for f in usage_fields]
    assert usage_fields[-1].default is None
    ctx_fields = dataclasses.fields(CallContext)
    assert [f.name for f in ctx_fields][-1] == "tier"
    assert ctx_fields[-1].default is None

    # Existing constructors without tier keep working (AC-24 diff-zero).
    row = UsageRow(
        "R1", "s", "test_architect", "pa", "gpt-4o-mini", None, None, 10, 2, 0, 5, 0, "OK"
    )
    assert getattr(row, "tier", "missing") is None
    legacy = CallContext(
        run_id="R1", step_key="s", role="test_architect", prompt_id=None, prompt_version=None
    )
    assert legacy.tier is None


def test_ac19_ledgered_client_writes_normalized_tier_and_preserves_role(
    v10: sqlite3.Connection,
) -> None:
    UsageLedger = _need("UsageLedger")
    CallContext = _need("CallContext")
    LedgeredClient = _need("LedgeredClient")
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    ledger = UsageLedger(v10, clock=lambda: 1_700_000_000.0)
    inner = ScriptedLLM(
        [
            LLMReply(content='{"ok": true}', usage=LLMUsage(120, 30)),
            LLMReply(content='{"ok": false}', usage=LLMUsage(40, 10)),
        ]
    )
    client = LedgeredClient(
        inner,
        provider_id="pa",
        model="gpt-4o-mini",
        ledger=ledger,
        clock=lambda: 1.0,
    )
    client.bind_context(
        CallContext(run_id="R19", step_key="role.step", role="test_architect", tier=" Tier-2 ")
    )
    reply = client.chat(messages=[{"role": "user", "content": "hi"}])
    assert reply.content == '{"ok": true}'
    rows = rows_of(v10)
    assert len(rows) == 1
    row = rows[0]
    assert row["role"] == "test_architect"
    assert row["tier"] == "tier-2"
    assert row["run_id"] == "R19"
    assert row["step_key"] == "role.step"
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (120, 30, 0)
    assert row["status"] == "OK"

    client.bind_context(
        CallContext(run_id="R19", step_key="role.step", role="optimizer", tier="4")
    )
    client.chat(messages=[{"role": "user", "content": "again"}])
    rows = rows_of(v10)
    assert len(rows) == 2
    assert [r["tier"] for r in rows] == ["tier-2", "4"]
    assert [r["role"] for r in rows] == ["test_architect", "optimizer"]


def test_ac19_failed_call_and_ledger_fault_keep_tier_semantics(
    v10: sqlite3.Connection, caplog: pytest.LogCaptureFixture
) -> None:
    UsageLedger = _need("UsageLedger")
    CallContext = _need("CallContext")
    LedgeredClient = _need("LedgeredClient")
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    class _Boom:
        def chat(self, **kwargs: Any) -> Any:
            raise RuntimeError("provider blew up")

    ledger = UsageLedger(v10, clock=lambda: 1_700_000_000.0)
    failing = LedgeredClient(
        _Boom(), provider_id="pa", model="gpt-4o-mini", ledger=ledger, clock=lambda: 1.0
    )
    failing.bind_context(
        CallContext(run_id=None, step_key="boom.step", role="test_architect", tier=" Tier-2 ")
    )
    with pytest.raises(RuntimeError, match="provider blew up"):
        failing.chat(messages=[{"role": "user", "content": "hi"}])
    rows = rows_of(v10, "step_key = ?", ("boom.step",))
    assert len(rows) == 1
    assert rows[0]["status"] == "FAILED"
    assert rows[0]["tier"] == "tier-2"

    class _BrokenConnection:
        def execute(self, *args: Any, **kwargs: Any) -> Any:
            raise sqlite3.OperationalError("disk I/O error")

        def commit(self) -> None:
            raise sqlite3.OperationalError("disk I/O error")

    good = ScriptedLLM([LLMReply(content='{"ok": true}', usage=LLMUsage(5, 1))])
    faulty = LedgeredClient(
        good,
        provider_id="pa",
        model="gpt-4o-mini",
        ledger=UsageLedger(_BrokenConnection()),
        clock=lambda: 1.0,
    )
    faulty.bind_context(
        CallContext(run_id=None, step_key="fault.step", role="test_architect", tier="2")
    )
    caplog.set_level(logging.WARNING)
    result = faulty.chat(messages=[{"role": "user", "content": "hi"}])
    assert result.content == '{"ok": true}'
    assert "usage_record outcome=failed event=llm_usage" in caplog.text


def test_ac19_runtime_step_without_tier_writes_one_unassigned_row(h: Harness) -> None:
    require_v8(h.conn)
    simulate_v10(h.conn)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 50, "completion_tokens": 5}},
    )
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role="test_architect", run_id=None
    )
    result = runtime.run_step("tier.one", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert result.ok is True
    rows = rows_of(h.conn)
    assert len(rows) == 1
    row = rows[0]
    assert row["role"] == "test_architect"
    assert row["tier"] == "unassigned"
    assert row["step_key"] == "tier.one"
    assert (row["tokens_in"], row["tokens_out"]) == (50, 5)


# -- AC-20: v10 DDL, 16/15-column dual write, no migrations edit ------


def test_ac20_v10_surface_shape_and_ledger_writes_all_16_columns(
    v10: sqlite3.Connection,
) -> None:
    UsageLedger = _need("UsageLedger")
    CallContext = _need("CallContext")
    LedgeredClient = _need("LedgeredClient")
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    info = {column["name"]: column for column in support.table_info(v10, "llm_usage")}
    assert list(info) == TIER_COLUMNS
    tier_info = info["tier"]
    assert tier_info["type"] == "TEXT"
    assert tier_info["notnull"] == 1
    assert str(tier_info["default"]).strip("'\"") == "unassigned"
    assert support.index_columns(v10, "idx_llm_usage_role_model_created") == [
        "role",
        "model",
        "created_at",
    ]

    # The DDL default fills tier when an insert names only the 15 v8 columns.
    insert_usage(v10, row_id="default-tier", model="gpt-4o-mini")
    assert rows_of(v10, "id = ?", ("default-tier",))[0]["tier"] == "unassigned"

    ledger = UsageLedger(v10, clock=lambda: 1_700_000_000.0)
    client = LedgeredClient(
        ScriptedLLM([LLMReply(content='{"ok": true}', usage=LLMUsage(100, 20))]),
        provider_id="pa",
        model="gpt-4o-mini",
        ledger=ledger,
        clock=lambda: 1.0,
    )
    client.bind_context(
        CallContext(run_id="R20", step_key="v10.step", role="test_architect", tier=" Tier-2 ")
    )
    client.chat(messages=[{"role": "user", "content": "hi"}])
    row = rows_of(v10, "step_key = ?", ("v10.step",))[0]
    assert list(row) == TIER_COLUMNS
    assert row["tier"] == "tier-2"
    assert row["role"] == "test_architect"
    assert row["run_id"] == "R20"
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (100, 20, 0)
    assert row["status"] == "OK"
    assert row["created_at"]
    assert row["id"]


def test_ac20_v9_surface_writes_15_columns_loses_no_row_and_reads_unassigned(
    v9: sqlite3.Connection,
) -> None:
    UsageLedger = _need("UsageLedger")
    CallContext = _need("CallContext")
    LedgeredClient = _need("LedgeredClient")
    role_model_stats = _need("role_model_stats")
    summary = _need("summary")
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    assert support.column_names(v9, "llm_usage") == LLM_USAGE_COLUMNS
    ledger = UsageLedger(v9, clock=lambda: 1_700_000_000.0)
    client = LedgeredClient(
        ScriptedLLM([LLMReply(content='{"ok": true}', usage=LLMUsage(100, 20))]),
        provider_id="pa",
        model="gpt-4o-mini",
        ledger=ledger,
        clock=lambda: 1.0,
    )
    client.bind_context(
        CallContext(run_id=None, step_key="v9.step", role="test_architect", tier=" Tier-2 ")
    )
    reply = client.chat(messages=[{"role": "user", "content": "hi"}])
    assert reply.content == '{"ok": true}'

    rows = rows_of(v9)
    assert len(rows) == 1
    row = rows[0]
    assert "tier" not in row
    assert list(row) == LLM_USAGE_COLUMNS
    assert row["step_key"] == "v9.step"
    assert row["role"] == "test_architect"
    assert (row["tokens_in"], row["tokens_out"]) == (100, 20)

    stats = role_model_stats(v9)
    assert len(stats) == 1
    assert stats[0]["calls"] == 1
    assert stats[0]["tiers"] == {"unassigned": 1}
    assert len(role_model_stats(v9, tier="unassigned")) == 1
    assert role_model_stats(v9, tier="tier-2") == []
    assert role_model_stats(v9, tier="ghost") == []
    assert summary(v9)["calls"] == 1

    # Direct ledger record with a tier on a v9 table also succeeds with 15 columns.
    ledger.record(
        _need("UsageRow")(
            None, "v9.direct", "analyzer", "pa", "gpt-4o-mini", None, None, 5, 1, 0, 2, 0, "OK",
            tier="3",
        )
    )
    assert len(rows_of(v9)) == 2
    assert "tier" not in rows_of(v9)[1]


def test_ac20_head_migration_rerun_is_noop_and_v8_prefix_intact(tmp_path: Path) -> None:
    migrations = need_module("app.storage.migrations")
    conn = support.open_db(tmp_path, name="f126-head.sqlite")
    try:
        version = migrations.current_version(conn)
        assert version == migrations.SCHEMA_VERSION
        assert support.column_names(conn, "llm_usage")[:15] == LLM_USAGE_COLUMNS

        statements: list[str] = []
        conn.set_trace_callback(statements.append)
        try:
            reached = migrations.migrate(conn)
        finally:
            conn.set_trace_callback(None)
        assert reached == version
        mutating = [
            statement
            for statement in statements
            if re.search(r"\b(CREATE|ALTER|DROP|INSERT|UPDATE|DELETE)\b", statement, re.I)
        ]
        assert mutating == [], f"migrate() re-run must be a no-op, executed: {mutating}"
        assert support.column_names(conn, "llm_usage")[:15] == LLM_USAGE_COLUMNS
    finally:
        conn.close()


# -- AC-21: role_model_stats entry shape, ordering, filters, Python sums ------


def test_ac21_groups_by_role_model_sorted_with_full_entry_shape(
    v10: sqlite3.Connection,
) -> None:
    role_model_stats = _need("role_model_stats")
    pricing = need_module("app.models.pricing_catalog")

    insert_tier_row(
        v10, "a1", role="test_architect", model="gpt-4o-mini", tier="2",
        tokens_in=100, tokens_out=20,
    )
    insert_tier_row(
        v10, "a2", role="test_architect", model="gpt-4o-mini", tier="tier-2",
        tokens_in=50, tokens_out=0, tokens_estimated=1, status="FAILED",
    )
    insert_tier_row(
        v10, "a3", role="optimizer", model="gpt-4o-mini", tier="unassigned",
        tokens_in=200, tokens_out=40,
    )
    insert_tier_row(
        v10, "a4", role="analyzer", model="gpt-4o", tier="4", tokens_in=300, tokens_out=60,
    )
    insert_tier_row(
        v10, "a5", role="analyzer", model="gpt-4o", tier="4", status="FAILED",
    )

    stats = role_model_stats(v10)
    assert type(stats) is list
    assert [(e["role"], e["model"]) for e in stats] == [
        ("analyzer", "gpt-4o"),
        ("optimizer", "gpt-4o-mini"),
        ("test_architect", "gpt-4o-mini"),
    ]
    for entry in stats:
        assert isinstance(entry, dict)
        assert list(entry) == STATS_KEYS
        assert list(entry["tiers"]) == sorted(entry["tiers"])
        assert isinstance(entry["error_rate"], float)
        assert isinstance(entry["cost_usd"], float)
        assert isinstance(entry["cost_per_token"], float)
        assert isinstance(entry["tiers"], dict)

    analyzer, optimizer, architect = stats
    assert (analyzer["calls"], analyzer["failed_calls"]) == (2, 1)
    assert analyzer["error_rate"] == 0.5
    assert (analyzer["tokens_in"], analyzer["tokens_out"]) == (300, 60)
    assert analyzer["tokens_estimated_calls"] == 0
    assert analyzer["tiers"] == {"4": 2}
    entry_gpt4o = pricing.lookup("gpt-4o")
    assert entry_gpt4o is not None
    cost_gpt4o = (
        Decimal(300) * entry_gpt4o.input_usd_per_mtok
        + Decimal(60) * entry_gpt4o.output_usd_per_mtok
    ) / Decimal(1_000_000)
    assert Decimal(str(analyzer["cost_usd"])) == cost_gpt4o
    assert analyzer["cost_per_token"] == float(cost_gpt4o / Decimal(360))

    assert (optimizer["calls"], optimizer["failed_calls"]) == (1, 0)
    assert optimizer["error_rate"] == 0.0
    assert optimizer["tokens_estimated_calls"] == 0
    assert optimizer["tiers"] == {"unassigned": 1}

    assert (architect["calls"], architect["failed_calls"]) == (2, 1)
    assert architect["error_rate"] == 0.5
    assert (architect["tokens_in"], architect["tokens_out"]) == (150, 20)
    assert architect["tokens_estimated_calls"] == 1
    assert architect["tiers"] == {"2": 1, "tier-2": 1}

    # Plain JSON values: the entry survives a json.dumps round trip unchanged.
    assert json.loads(json.dumps(stats)) == stats


def test_ac21_filters_match_summary_semantics_and_never_raise(
    v10: sqlite3.Connection,
) -> None:
    role_model_stats = _need("role_model_stats")
    summary = _need("summary")
    insert_project(v10, "P1")
    insert_project(v10, "P2")
    insert_run(v10, "r1", "P1")
    insert_run(v10, "r2", "P2")
    insert_tier_row(
        v10, "f_a", role="test_architect", model="gpt-4o-mini", tier="2", run_id="r1",
        tokens_in=100, tokens_out=10,
    )
    insert_tier_row(
        v10, "f_b", role="optimizer", model="gpt-4o-mini", tier="2", run_id="r2",
        tokens_in=200, tokens_out=20,
    )
    insert_tier_row(
        v10, "f_c", role="test_architect", model="gpt-4o-mini", tier="unassigned",
        run_id=None, tokens_in=300, tokens_out=30,
    )
    insert_tier_row(
        v10, "f_d", role="optimizer", model="gpt-4o", tier="4", run_id="r1",
        tokens_in=400, tokens_out=40, status="FAILED",
    )

    def by_pair(entries: list[dict]) -> dict[tuple[str, str], dict]:
        return {(e["role"], e["model"]): e for e in entries}

    unfiltered = by_pair(role_model_stats(v10))
    assert set(unfiltered) == {
        ("test_architect", "gpt-4o-mini"),
        ("optimizer", "gpt-4o-mini"),
        ("optimizer", "gpt-4o"),
    }
    assert unfiltered[("test_architect", "gpt-4o-mini")]["calls"] == 2
    assert unfiltered[("test_architect", "gpt-4o-mini")]["tokens_in"] == 400

    project_one = by_pair(role_model_stats(v10, project_id="P1"))
    assert set(project_one) == {("test_architect", "gpt-4o-mini"), ("optimizer", "gpt-4o")}
    assert project_one[("test_architect", "gpt-4o-mini")]["calls"] == 1

    project_two = by_pair(role_model_stats(v10, project_id="P2"))
    assert set(project_two) == {("optimizer", "gpt-4o-mini")}

    run_two = by_pair(role_model_stats(v10, run_id="r2"))
    assert set(run_two) == {("optimizer", "gpt-4o-mini")}

    optimizer = by_pair(role_model_stats(v10, role="optimizer"))
    assert set(optimizer) == {("optimizer", "gpt-4o-mini"), ("optimizer", "gpt-4o")}
    assert optimizer[("optimizer", "gpt-4o")]["calls"] == 1
    assert optimizer[("optimizer", "gpt-4o")]["failed_calls"] == 1

    tier_two = by_pair(role_model_stats(v10, tier="2"))
    assert set(tier_two) == {("test_architect", "gpt-4o-mini"), ("optimizer", "gpt-4o-mini")}

    tier_unassigned = by_pair(role_model_stats(v10, tier="unassigned"))
    assert set(tier_unassigned) == {("test_architect", "gpt-4o-mini")}
    assert tier_unassigned[("test_architect", "gpt-4o-mini")]["calls"] == 1

    combined = role_model_stats(v10, project_id="P1", role="optimizer")
    assert len(combined) == 1
    assert combined[0]["model"] == "gpt-4o"
    assert (combined[0]["calls"], combined[0]["failed_calls"]) == (1, 1)
    assert combined[0]["error_rate"] == 1.0

    blank = by_pair(
        role_model_stats(v10, project_id="", run_id="", role="", tier="")
    )
    assert blank == unfiltered

    for kwargs in (
        {"project_id": "P404"},
        {"run_id": "R404"},
        {"role": "ghost"},
        {"tier": "ghost"},
    ):
        assert role_model_stats(v10, **kwargs) == []

    summary_p1 = summary(v10, project_id="P1")
    assert summary_p1["calls"] == sum(e["calls"] for e in project_one.values())
    assert summary_p1["tokens_in"] == sum(e["tokens_in"] for e in project_one.values())
    assert summary_p1["tokens_out"] == sum(e["tokens_out"] for e in project_one.values())


def test_ac21_python_sums_no_sql_aggregate_and_int64_safe(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    big = 2**63 - 1
    catalog = priced_catalog("big-model", "1", "1")
    insert_tier_row(
        v10, "big-1", role="test_architect", model="big-model", tier="2",
        tokens_in=big, tokens_out=0,
    )
    insert_tier_row(
        v10, "big-2", role="test_architect", model="big-model", tier="2",
        tokens_in=big, tokens_out=0,
    )

    statements: list[str] = []
    v10.set_trace_callback(statements.append)
    try:
        stats = role_model_stats(v10, catalog=catalog)
    finally:
        v10.set_trace_callback(None)

    assert len(stats) == 1
    entry = stats[0]
    assert entry["calls"] == 2
    assert entry["tokens_in"] == 2 * big
    assert entry["tokens_out"] == 0
    expected_cost = float(Decimal(2 * big) * Decimal(1) / Decimal(1_000_000))
    assert entry["cost_usd"] == expected_cost
    assert entry["cost_per_token"] == expected_cost / float(2 * big)

    joined = "\n".join(statements).upper()
    assert "SUM(" not in joined
    assert "COUNT(" not in joined
    assert "GROUP BY" not in joined
    selects = [
        statement
        for statement in statements
        if "FROM LLM_USAGE" in statement.upper()
        and statement.lstrip().upper().startswith("SELECT")
    ]
    assert len(selects) <= 1, statements

    # Parity with a direct Python fold over the same raw rows.
    raw = rows_of(v10)
    assert entry["calls"] == len(raw)
    assert entry["tokens_in"] == sum(int(r["tokens_in"] or 0) for r in raw)
    assert entry["tokens_out"] == sum(int(r["tokens_out"] or 0) for r in raw)
    assert entry["failed_calls"] == sum(1 for r in raw if r["status"] == "FAILED")
    assert entry["tokens_estimated_calls"] == sum(
        1 for r in raw if int(r["tokens_estimated"] or 0)
    )
    assert sum(entry["tiers"].values()) == len(raw)


def test_ac21_empty_table_and_signature_contract(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    pricing = need_module("app.models.pricing_catalog")

    assert role_model_stats(v10) == []

    signature = inspect.signature(role_model_stats)
    assert list(signature.parameters) == [
        "conn",
        "project_id",
        "run_id",
        "role",
        "tier",
        "catalog",
    ]
    for name in ("project_id", "run_id", "role", "tier", "catalog"):
        assert signature.parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["project_id"].default is None
    assert signature.parameters["run_id"].default is None
    assert signature.parameters["role"].default is None
    assert signature.parameters["tier"].default is None
    assert signature.parameters["catalog"].default is pricing.PRICING_CATALOG

    insert_tier_row(v10, "empty-label", role="", model="", tier="2")
    stats = role_model_stats(v10)
    assert len(stats) == 1
    assert stats[0]["role"] == "unassigned"
    assert stats[0]["model"] == "unassigned"
    assert stats[0]["tiers"] == {"2": 1}


# -- AC-22: exact cost math, unpriced rule, zero-token boundary --------------


def test_ac22_cost_exact_decimal_and_json_float(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    catalog = priced_catalog("tier-priced-model", "2", "8")
    insert_tier_row(
        v10, "c1", role="test_architect", model="tier-priced-model", tier="2",
        tokens_in=1000, tokens_out=500,
    )
    stats = role_model_stats(v10, catalog=catalog)
    assert len(stats) == 1
    entry = stats[0]
    assert entry["cost_usd"] == 0.006
    assert entry["cost_per_token"] == 0.000004
    assert isinstance(entry["cost_usd"], float)
    assert isinstance(entry["cost_per_token"], float)
    assert Decimal(str(entry["cost_usd"])) == Decimal("0.006")
    assert Decimal(str(entry["cost_per_token"])) == Decimal("0.000004")

    insert_tier_row(
        v10, "c2", role="split", model="tier-priced-model", tier="2",
        tokens_in=500, tokens_out=250,
    )
    insert_tier_row(
        v10, "c3", role="split", model="tier-priced-model", tier="2",
        tokens_in=500, tokens_out=250,
    )
    split = [e for e in role_model_stats(v10, catalog=catalog) if e["role"] == "split"][0]
    assert split["cost_usd"] == 0.006
    assert split["cost_per_token"] == 0.000004

    model, price_in, price_out = pick_priced_model()
    insert_tier_row(
        v10, "c4", role="shipped", model=model, tier="2", tokens_in=1000, tokens_out=500
    )
    shipped = [e for e in role_model_stats(v10) if e["role"] == "shipped"][0]
    expected_cost = (Decimal(1000) * price_in + Decimal(500) * price_out) / Decimal(1_000_000)
    assert Decimal(str(shipped["cost_usd"])) == expected_cost
    assert shipped["cost_per_token"] == float(expected_cost / Decimal(1500))

    first = role_model_stats(v10, catalog=catalog)
    assert role_model_stats(v10, catalog=catalog) == first
    assert json.loads(json.dumps(first)) == first


def test_ac22_unpriced_and_zero_token_boundaries(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    catalog = priced_catalog("tier-priced-model", "2", "8")
    insert_tier_row(
        v10, "u1", role="mixed", model="tier-priced-model", tier="2",
        tokens_in=1000, tokens_out=500,
    )
    insert_tier_row(v10, "u2", role="mixed", model="unknown-model", tier="2", tokens_in=10,
                    tokens_out=5)
    insert_tier_row(v10, "z1", role="zero", model="tier-priced-model", tier="2")
    insert_tier_row(v10, "z2", role="zero", model="unknown-model", tier="2")
    insert_tier_row(v10, "uz1", role="unpriced-zero", model="unknown-model", tier="2")
    insert_tier_row(v10, "zp1", role="zero-priced", model="tier-priced-model", tier="2")
    insert_tier_row(
        v10, "pz1", role="priced-plus-unpriced-zero", model="tier-priced-model", tier="2",
        tokens_in=1000, tokens_out=500,
    )
    insert_tier_row(
        v10, "pz2", role="priced-plus-unpriced-zero", model="unknown-model", tier="2"
    )

    stats = role_model_stats(v10, catalog=catalog)
    assert [(e["role"], e["model"]) for e in stats] == sorted(
        (e["role"], e["model"]) for e in stats
    )
    entries = {(e["role"], e["model"]): e for e in stats}
    assert len(entries) == 8

    mixed_priced = entries[("mixed", "tier-priced-model")]
    assert mixed_priced["calls"] == 1
    assert (mixed_priced["tokens_in"], mixed_priced["tokens_out"]) == (1000, 500)
    assert mixed_priced["cost_usd"] == 0.006
    assert mixed_priced["cost_per_token"] == 0.000004

    mixed_unpriced = entries[("mixed", "unknown-model")]
    assert mixed_unpriced["calls"] == 1
    assert (mixed_unpriced["tokens_in"], mixed_unpriced["tokens_out"]) == (10, 5)
    assert mixed_unpriced["cost_usd"] is None
    assert mixed_unpriced["cost_per_token"] is None

    for model in ("tier-priced-model", "unknown-model"):
        zero = entries[("zero", model)]
        assert zero["calls"] == 1
        assert (zero["tokens_in"], zero["tokens_out"]) == (0, 0)
        assert zero["cost_usd"] == 0.0
        assert zero["cost_usd"] is not None
        assert zero["cost_per_token"] is None

    unpriced_zero = entries[("unpriced-zero", "unknown-model")]
    assert unpriced_zero["cost_usd"] == 0.0
    assert unpriced_zero["cost_per_token"] is None

    zero_priced = entries[("zero-priced", "tier-priced-model")]
    assert zero_priced["cost_usd"] == 0.0
    assert zero_priced["cost_per_token"] is None

    priced_plus_priced = entries[("priced-plus-unpriced-zero", "tier-priced-model")]
    assert priced_plus_priced["cost_usd"] == 0.006
    assert priced_plus_priced["cost_per_token"] == 0.000004

    priced_plus_unpriced = entries[("priced-plus-unpriced-zero", "unknown-model")]
    assert priced_plus_unpriced["cost_usd"] == 0.0
    assert priced_plus_unpriced["cost_per_token"] is None


def test_ac22_cost_is_derived_at_read_time_not_persisted(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    columns = support.column_names(v10, "llm_usage")
    assert not [c for c in columns if "cost" in c.lower()]
    assert columns == TIER_COLUMNS

    insert_tier_row(
        v10, "d1", role="test_architect", model="tier-priced-model", tier="2",
        tokens_in=1000, tokens_out=500,
    )
    cheap = priced_catalog("tier-priced-model", "2", "8")
    dear = priced_catalog("tier-priced-model", "4", "16")
    first = role_model_stats(v10, catalog=cheap)[0]
    assert first["cost_usd"] == 0.006
    doubled = role_model_stats(v10, catalog=dear)[0]
    assert doubled["cost_usd"] == 0.012

    insert_tier_row(
        v10, "d2", role="test_architect", model="tier-priced-model", tier="2",
        tokens_in=1000, tokens_out=500,
    )
    again = role_model_stats(v10, catalog=cheap)[0]
    assert again["calls"] == 2
    assert again["cost_usd"] == 0.012


# -- AC-23: tier breakdown, filter, error rate and leak scan -----------------


def test_ac23_tiers_breakdown_and_exact_tier_filter(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    insert_tier_row(
        v10, "t1", role="test_architect", model="gpt-4o-mini", tier="2",
        tokens_in=100, tokens_out=10,
    )
    insert_tier_row(
        v10, "t2", role="test_architect", model="gpt-4o-mini", tier="2",
        tokens_in=200, tokens_out=20, status="FAILED",
    )
    insert_tier_row(
        v10, "t3", role="test_architect", model="gpt-4o-mini", tier="tier-2",
        tokens_in=300, tokens_out=30,
    )
    insert_tier_row(
        v10, "t4", role="test_architect", model="gpt-4o-mini", tier="unassigned",
        tokens_in=400, tokens_out=40,
    )
    insert_tier_row(
        v10, "t5", role="optimizer", model="gpt-4o-mini", tier="2",
        tokens_in=500, tokens_out=50,
    )

    unfiltered = {e["role"]: e for e in role_model_stats(v10)}
    architect = unfiltered["test_architect"]
    assert architect["calls"] == 4
    assert architect["tiers"] == {"2": 2, "tier-2": 1, "unassigned": 1}
    assert list(architect["tiers"]) == ["2", "tier-2", "unassigned"]
    assert unfiltered["optimizer"]["tiers"] == {"2": 1}

    tier_two = {e["role"]: e for e in role_model_stats(v10, tier="2")}
    assert set(tier_two) == {"test_architect", "optimizer"}
    assert tier_two["test_architect"]["calls"] == 2
    assert tier_two["test_architect"]["failed_calls"] == 1
    assert tier_two["test_architect"]["error_rate"] == 0.5
    assert (tier_two["test_architect"]["tokens_in"],
            tier_two["test_architect"]["tokens_out"]) == (300, 30)
    assert tier_two["test_architect"]["tiers"] == {"2": 2}
    assert tier_two["optimizer"]["calls"] == 1

    tier_dash = role_model_stats(v10, tier="tier-2")
    assert len(tier_dash) == 1
    assert tier_dash[0]["calls"] == 1
    assert tier_dash[0]["tokens_in"] == 300
    assert tier_dash[0]["tiers"] == {"tier-2": 1}

    tier_unassigned = role_model_stats(v10, tier="unassigned")
    assert len(tier_unassigned) == 1
    assert tier_unassigned[0]["calls"] == 1
    assert tier_unassigned[0]["tokens_in"] == 400

    # Exact match: the filter is bound verbatim, not normalised.
    assert role_model_stats(v10, tier="TIER-2") == []
    assert role_model_stats(v10, tier=" 2 ") == []
    assert role_model_stats(v10, tier="ghost") == []

    combined = role_model_stats(v10, tier="2", role="optimizer")
    assert len(combined) == 1
    assert combined[0]["calls"] == 1
    assert combined[0]["tiers"] == {"2": 1}


def test_ac23_error_rate_is_failed_over_calls(v10: sqlite3.Connection) -> None:
    role_model_stats = _need("role_model_stats")
    for index in range(3):
        insert_tier_row(v10, f"ok-{index}", role="no-fail", model="gpt-4o-mini", tier="2")
    for index in range(4):
        insert_tier_row(
            v10, f"sf-{index}", role="some-fail", model="gpt-4o-mini", tier="2",
            status="FAILED" if index == 0 else "OK",
        )
    for index in range(2):
        insert_tier_row(
            v10, f"af-{index}", role="all-fail", model="gpt-4o-mini", tier="2",
            status="FAILED",
        )
    entries = {e["role"]: e for e in role_model_stats(v10)}
    assert entries["no-fail"]["error_rate"] == 0.0
    assert entries["some-fail"]["failed_calls"] == 1
    assert entries["some-fail"]["error_rate"] == 0.25
    assert entries["all-fail"]["failed_calls"] == 2
    assert entries["all-fail"]["error_rate"] == 1.0
    for entry in entries.values():
        assert entry["error_rate"] == entry["failed_calls"] / entry["calls"]
        assert 0.0 <= entry["error_rate"] <= 1.0
        assert isinstance(entry["error_rate"], float)


def test_ac23_invalid_tier_stored_unassigned_and_no_text_leak(
    h: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    require_v8(h.conn)
    simulate_v10(h.conn)
    CallContext = _need("CallContext")
    role_model_stats = _need("role_model_stats")

    body_tag = "f126" + "-leak-" + "7c1d2e3f"
    cred = "s" + "k-" + "live" + "-" + body_tag
    prompt_sentinel = "PROMPT-SENTINEL-F126"
    response_sentinel = "RESPONSE-SENTINEL-F126"
    sentinels = [cred, prompt_sentinel, response_sentinel]

    insert_project(h.conn, "P23")
    insert_run(h.conn, "R23", "P23")
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {
            "content": json.dumps({"answer": response_sentinel}),
            "usage": {"prompt_tokens": 120, "completion_tokens": 30},
        },
        {
            "content": json.dumps({"answer": response_sentinel}),
            "usage": {"prompt_tokens": 60, "completion_tokens": 15},
        },
    )
    caplog.set_level(logging.DEBUG)
    factory = make_factory(h.store)
    client = factory.client_for("test_architect")
    user_prompt = f"{prompt_sentinel} key={cred}"

    client.bind_context(
        CallContext(
            run_id="R23", step_key="leak.valid", role="test_architect", tier=" Tier-2 "
        )
    )
    client.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": user_prompt},
        ],
        model="gpt-4o-mini",
    )
    valid_row = rows_of(h.conn, "step_key = ?", ("leak.valid",))[0]
    assert valid_row["tier"] == "tier-2"
    assert valid_row["role"] == "test_architect"

    invalid_tier = f"NOT A TIER: {prompt_sentinel}"
    client.bind_context(
        CallContext(
            run_id="R23", step_key="leak.invalid", role="test_architect", tier=invalid_tier
        )
    )
    client.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": user_prompt},
        ],
        model="gpt-4o-mini",
    )
    invalid_row = rows_of(h.conn, "step_key = ?", ("leak.invalid",))[0]
    assert invalid_row["tier"] == "unassigned"

    for (tier_value,) in h.conn.execute("SELECT DISTINCT tier FROM llm_usage").fetchall():
        assert isinstance(tier_value, str)
        assert TIER_LABEL_RE.fullmatch(tier_value), tier_value
        assert len(tier_value) <= 32

    stats_json = json.dumps(role_model_stats(h.conn))
    summary_body = h.get("/usage/summary").json()
    budget_body = h.get("/usage/budget", params={"run_id": "R23"}).json()
    db_text = all_table_text(h.conn)
    for sentinel in sentinels:
        assert sentinel not in stats_json, "sentinel leaked into stats"
        assert sentinel not in json.dumps(summary_body), "sentinel leaked into summary"
        assert sentinel not in json.dumps(budget_body), "sentinel leaked into budget"
        assert sentinel not in db_text, "sentinel leaked into the database"
        assert sentinel not in caplog.text, "sentinel leaked into logs"
        for suffix in ("", "-wal", "-shm"):
            path = Path(str(h.db_path) + suffix)
            if path.exists():
                raw = path.read_bytes().decode("utf-8", errors="ignore")
                assert sentinel not in raw, f"sentinel leaked into {path.name}"
    scan_db(h.conn)


# -- AC-24: back-compat of summary, forms, routes, settings, callers ---------


def test_ac24_summary_unchanged_with_tier_and_existing_http_contracts_hold(
    h: Harness,
) -> None:
    require_v8(h.conn)
    insert_project(h.conn, "P24")
    insert_run(h.conn, "R24", "P24")
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 1000, "completion_tokens": 500}},
    )
    factory = make_factory(h.store)
    runtime = support.runtime_for_role(factory, "test_architect", run_id="R24")
    result = runtime.run_step(
        "summary.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True

    summary = _need("summary")
    base = summary(h.conn)
    assert set(base) == {
        "tokens_in",
        "tokens_out",
        "cost_usd",
        "calls",
        "latency_p50_ms",
        "latency_p95_ms",
        "fallback_calls",
    }
    assert base["calls"] == 1
    assert (base["tokens_in"], base["tokens_out"]) == (1000, 500)

    simulate_v10(h.conn)
    h.conn.execute("UPDATE llm_usage SET tier = '2'")
    h.conn.commit()
    assert summary(h.conn) == base

    route = h.get("/usage/summary")
    assert route.status_code == 200, route.text
    assert route.json() == base
    budget = h.get("/usage/budget", params={"run_id": "R24"})
    assert budget.status_code == 200, budget.text
    assert set(budget.json()) == {"limits", "spent", "remaining"}
    assert budget.json()["spent"]["tokens"] == 1500

    assert h.client.get("/usage/summary").status_code == 401

    schema_paths = set(h.app.openapi()["paths"])
    usage_paths = {path for path in schema_paths if path.startswith("/usage")}
    assert usage_paths == {"/usage/summary", "/usage/budget"}, sorted(usage_paths)

    events = need_module("app.api.events")
    assert events.WS_EVENT_NAMES == (
        "session.started",
        "agent.status",
        "sop.updated",
        "test.progress",
        "healing.diff_ready",
        "session.completed",
        "session.error",
        "settings.changed",
    )
    bindings = need_module("app.models.bindings")
    assert bindings.BINDING_FIELDS == frozenset(
        {"provider_id", "model", "max_tokens", "fallback"}
    )

    registry = need_module("app.settings.registry")
    assert registry.DEFAULT_SETTING_KEYS == ()
    usage_keys = {spec.key for spec in registry.USAGE_SETTING_KEYS}
    assert usage_keys == {
        "usage.budget.max_tokens_per_run",
        "usage.budget.max_cost_usd_per_run",
        "models.cooldown_seconds",
    }
    assert not [spec for spec in support.shipped_keys() if "tier" in spec.key]


def test_ac24_caller_without_tier_zero_diff_and_retry_rows(
    h: Harness,
) -> None:
    require_v8(h.conn)
    simulate_v10(h.conn)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 70, "completion_tokens": 7}},
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 70, "completion_tokens": 7}},
    )
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id=None
    )
    result = runtime.run_step(
        "compat.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    rows = rows_of(h.conn, "step_key = ?", ("compat.step",))
    assert len(rows) == 1
    assert rows[0]["tier"] == "unassigned"
    assert rows[0]["role"] == "unassigned"

    runtime_payload = h.net.last_payload("pa.m029.test")
    direct = factory.client_for("test_architect")
    direct.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": "USR!"},
        ],
        model="gpt-4o-mini",
        temperature=0.0,
    )
    direct_payload = h.net.last_payload("pa.m029.test")
    assert runtime_payload == direct_payload
    assert "tier" not in json.dumps(runtime_payload)

    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    llm = ScriptedLLM(
        [
            LLMReply(content="not-json", usage=LLMUsage(10, 2)),
            LLMReply(content='{"ok": true}', usage=LLMUsage(20, 3)),
        ]
    )
    retry_runtime = runtime_with_client(
        llm, h.store, role=None, run_id=None, max_retries=1
    )
    retry_result = retry_runtime.run_step(
        "tier.retry", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert retry_result.ok is True
    retry_rows = rows_of(h.conn, "step_key = ?", ("tier.retry",))
    assert len(retry_rows) == 2
    assert [r["tier"] for r in retry_rows] == ["unassigned", "unassigned"]
    assert [(r["tokens_in"], r["tokens_out"]) for r in retry_rows] == [(10, 2), (20, 3)]


def test_ac24_module_exports_and_no_new_third_party_dependency() -> None:
    module = _usage()
    exported = set(getattr(module, "__all__", ()))
    for name in ("DEFAULT_TIER", "RoleModelStats", "normalize_tier", "role_model_stats"):
        assert name in exported, f"app.llm.usage.__all__ is missing {name}"
        assert hasattr(module, name), f"app.llm.usage is missing {name}"

    source_path = Path(__file__).resolve().parents[2] / "app" / "llm" / "usage.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
            assert "migrations" not in node.module, "F-126 must not import or edit migrations"
    allowed = set(sys.stdlib_module_names) | {"app"}
    assert imported <= allowed, f"new third-party dependency in usage.py: {imported - allowed}"
