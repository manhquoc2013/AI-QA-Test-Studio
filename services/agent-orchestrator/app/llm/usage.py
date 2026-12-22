"""Usage ledger, summary and budget guard (M-029 / F-096, F-097).

One row per provider call — including retries and fallbacks — holding only
counts, ids, latency and status. Prompt text, response text and credentials
never reach this module, the ledger table or a log record (AC-5).

Cost is derived at read time from :mod:`app.models.pricing_catalog` with exact
``Decimal`` arithmetic; a token-bearing row whose model is unpriced makes the
whole answer ``None`` instead of a partial sum (OD-2).
"""
from __future__ import annotations

import logging
import math
import re
import sqlite3
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Callable, Iterable, Mapping, TypedDict

from app.models.pricing_catalog import PRICING_CATALOG, cost_for, lookup

LOGGER = logging.getLogger(__name__)

#: The three M-029 settings keys (F-097 / F-098); all non-secret.
MAX_TOKENS_KEY = "usage.budget.max_tokens_per_run"
MAX_COST_KEY = "usage.budget.max_cost_usd_per_run"
COOLDOWN_KEY = "models.cooldown_seconds"

#: OD-4: the breaker cooldown when no row is set.
DEFAULT_COOLDOWN_SECONDS = 60

#: SEC-M029-01: SQLite INTEGER is int64, so a provider-supplied count is
#: clamped before INSERT instead of raising OverflowError mid-transaction.
INT64_MAX = 2**63 - 1

STATUS_OK = "OK"
STATUS_FAILED = "FAILED"

#: F-126: the tier label a row carries when the caller supplies none (AC-19).
DEFAULT_TIER = "unassigned"

#: F-126 AC-19: a short lower-case label; anything else stores ``unassigned``.
_TIER_LABEL_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")


def estimate_tokens(text: Any) -> int:
    """AC-2: ``ceil(len(text) / 4)`` — the only estimate this module makes."""
    return int(math.ceil(len(str(text or "")) / 4))


def _bound_int(value: Any) -> int:
    """A non-negative int clamped to int64 (SEC-M029-01)."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    if number < 0:
        return 0
    return min(number, INT64_MAX)


def _utc_now(epoch: float) -> str:
    return (
        datetime.fromtimestamp(float(epoch), tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


def normalize_tier(value: Any) -> str:
    """F-126 AC-19: a short routing-tier label, or ``unassigned`` when invalid.

    Only a ``str`` is accepted (an int/bool/other is ``unassigned``); the label
    is trimmed and lower-cased, then must fullmatch ``[a-z0-9][a-z0-9_-]{0,31}``.
    Idempotent: ``normalize_tier(normalize_tier(v)) == normalize_tier(v)``.
    """
    if not isinstance(value, str):
        return DEFAULT_TIER
    candidate = value.strip().lower()
    if not _TIER_LABEL_RE.fullmatch(candidate):
        return DEFAULT_TIER
    return candidate


@dataclass(frozen=True)
class UsageRow:
    """One provider call, in the shape the v8 ``llm_usage`` table holds."""

    run_id: str | None
    step_key: str
    role: str
    provider_id: str
    model: str
    prompt_id: str | None
    prompt_version: str | None
    tokens_in: int
    tokens_out: int
    tokens_estimated: int
    latency_ms: int | None
    fallback_used: int
    status: str
    tier: str | None = None


@dataclass(frozen=True)
class CallContext:
    """What the runtime tells a client about the call it is about to make."""

    run_id: str | None = None
    step_key: str = ""
    role: str | None = None
    prompt_id: str | None = None
    prompt_version: str | None = None
    tier: str | None = None


def _has_tier_column(conn: Any) -> bool:
    """Whether ``llm_usage`` carries the v10 ``tier`` column (F-126 AC-20).

    Read per call (no cache) so an in-process v9 -> v10 migration is seen at
    once; a connection that cannot answer the PRAGMA (test fake, broken link)
    is treated as the v9 surface instead of raising.
    """
    try:
        rows = conn.execute("PRAGMA table_info(llm_usage)").fetchall()
    except Exception:  # noqa: BLE001 - a probe fault falls back to the v9 shape
        return False
    for row in rows:
        try:
            if row[1] == "tier":
                return True
        except (IndexError, KeyError, TypeError):
            continue
    return False


class UsageLedger:
    """Append-only writer over ``llm_usage``; a fault never changes a call result."""

    def __init__(self, connection: Any, clock: Callable[[], float] = time.time) -> None:
        self._connection = connection
        self._clock = clock

    def record(self, row: UsageRow) -> None:
        if self._connection is None:
            return
        try:
            values: list[Any] = [
                uuid.uuid4().hex,
                row.run_id,
                row.step_key,
                row.role or DEFAULT_TIER,
                row.provider_id,
                row.model,
                row.prompt_id,
                row.prompt_version,
                _bound_int(row.tokens_in),
                _bound_int(row.tokens_out),
                1 if row.tokens_estimated else 0,
                _bound_int(row.latency_ms) if row.latency_ms is not None else None,
                1 if row.fallback_used else 0,
                row.status if row.status in (STATUS_OK, STATUS_FAILED) else STATUS_FAILED,
                _utc_now(self._clock()),
            ]
            columns = (
                "id, run_id, step_key, role, provider_id, model,"
                " prompt_id, prompt_version, tokens_in, tokens_out, tokens_estimated,"
                " latency_ms, fallback_used, status, created_at"
            )
            if _has_tier_column(self._connection):
                # v10 surface: the 16th column binds the normalised tier label.
                columns += ", tier"
                values.append(normalize_tier(row.tier))
            placeholders = ", ".join(["?"] * len(values))
            self._connection.execute(
                f"INSERT INTO llm_usage ({columns}) VALUES ({placeholders})",
                tuple(values),
            )
            self._connection.commit()
        except Exception:  # noqa: BLE001 - a ledger fault must not fail the step
            LOGGER.warning("usage_record outcome=failed event=llm_usage")


def _filters(
    *, project_id: Any, run_id: Any, role: Any
) -> tuple[str, tuple[Any, ...]]:
    """Bound SQL filters; empty/absent params are ignored, never interpolated."""
    clauses: list[str] = []
    params: list[Any] = []
    if project_id:
        clauses.append("run_id IN (SELECT id FROM execution_runs WHERE project_id = ?)")
        params.append(project_id)
    if run_id:
        clauses.append("run_id = ?")
        params.append(run_id)
    if role:
        clauses.append("role = ?")
        params.append(role)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return where, tuple(params)


def _percentile(values: list[int], fraction: float) -> int | None:
    """Nearest-rank percentile: ``ceil(fraction * n)``-th of the sorted values."""
    if not values:
        return None
    ordered = sorted(values)
    rank = int(math.ceil(fraction * len(ordered)))
    return int(ordered[max(0, min(rank, len(ordered)) - 1)])


def summary(
    conn: sqlite3.Connection,
    *,
    project_id: Any = None,
    run_id: Any = None,
    role: Any = None,
    catalog: Mapping[str, Any] = PRICING_CATALOG,
) -> dict[str, Any]:
    """The seven summary keys (AC-4); cost is ``None`` when any token row is unpriced."""
    where, params = _filters(project_id=project_id, run_id=run_id, role=role)
    # SEC-M029-C2: sums run in Python over int64-clamped rows, never SQLite SUM,
    # so two provider values near INT64_MAX cannot overflow the aggregate.
    calls = tokens_in = tokens_out = fallback_calls = 0
    latencies: list[int] = []
    cost = Decimal(0)
    priced = True
    for model, row_in, row_out, row_fallback, latency in conn.execute(
        "SELECT model, tokens_in, tokens_out, fallback_used, latency_ms FROM llm_usage" + where,
        params,
    ):
        calls += 1
        tin = int(row_in or 0)
        tout = int(row_out or 0)
        tokens_in += tin
        tokens_out += tout
        fallback_calls += int(row_fallback or 0)
        if latency is not None:
            latencies.append(int(latency))
        if tin == 0 and tout == 0:
            continue  # a zero-token row costs zero, priced or not
        entry = catalog.get(model) if isinstance(catalog, Mapping) else lookup(model)
        amount = cost_for(tin, tout, entry)
        if amount is None:
            priced = False
        else:
            cost += amount

    return {
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": None if calls == 0 or not priced else float(cost),
        "calls": calls,
        "latency_p50_ms": _percentile(latencies, 0.50),
        "latency_p95_ms": _percentile(latencies, 0.95),
        "fallback_calls": fallback_calls,
    }


class RoleModelStats(TypedDict):
    """One ``(role, model)`` scorecard signal entry (F-126 AC-21)."""

    role: str
    model: str
    calls: int
    failed_calls: int
    error_rate: float
    tokens_in: int
    tokens_out: int
    tokens_estimated_calls: int
    cost_usd: float | None
    cost_per_token: float | None
    tiers: dict[str, int]


def role_model_stats(
    conn: sqlite3.Connection,
    *,
    project_id: Any = None,
    run_id: Any = None,
    role: Any = None,
    tier: Any = None,
    catalog: Mapping[str, Any] = PRICING_CATALOG,
) -> list[RoleModelStats]:
    """F-126 AC-21: one entry per observed ``(role, model)``, sorted ascending.

    One SELECT over ``llm_usage`` with ``summary()``'s bound filters; sums run
    in Python (SEC-M029-C2) and cost is ``Decimal`` via ``cost_for`` at read
    time (OD-2). On a v9 table without the ``tier`` column every row reads as
    ``unassigned`` and a non-matching ``tier`` filter yields ``[]``; on v10 the
    tier filter is bound verbatim (exact match, never normalised).
    """
    has_tier = _has_tier_column(conn)
    if tier and not has_tier and tier != DEFAULT_TIER:
        return []
    where, params = _filters(project_id=project_id, run_id=run_id, role=role)
    select = "SELECT role, model, status, tokens_in, tokens_out, tokens_estimated"
    if has_tier:
        select += ", tier"
        if tier:
            where = f"{where} AND tier = ?" if where else " WHERE tier = ?"
            params = params + (tier,)
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for row in conn.execute(select + " FROM llm_usage" + where, params):
        if has_tier:
            raw_role, raw_model, status, row_in, row_out, row_estimated, raw_tier = row
        else:
            raw_role, raw_model, status, row_in, row_out, row_estimated = row
            raw_tier = DEFAULT_TIER
        role_label = raw_role if isinstance(raw_role, str) and raw_role else DEFAULT_TIER
        model_label = raw_model if isinstance(raw_model, str) and raw_model else DEFAULT_TIER
        accum = groups.get((role_label, model_label))
        if accum is None:
            accum = {
                "calls": 0,
                "failed_calls": 0,
                "tokens_in": 0,
                "tokens_out": 0,
                "tokens_estimated_calls": 0,
                "cost": Decimal(0),
                "priced": True,
                "tiers": {},
            }
            groups[(role_label, model_label)] = accum
        accum["calls"] += 1
        if status == STATUS_FAILED:
            accum["failed_calls"] += 1
        tin = int(row_in or 0)
        tout = int(row_out or 0)
        accum["tokens_in"] += tin
        accum["tokens_out"] += tout
        if int(row_estimated or 0):
            accum["tokens_estimated_calls"] += 1
        tier_label = normalize_tier(raw_tier)
        tiers = accum["tiers"]
        tiers[tier_label] = tiers.get(tier_label, 0) + 1
        if tin == 0 and tout == 0:
            continue  # a zero-token row costs zero, priced or not
        entry = catalog.get(model_label) if isinstance(catalog, Mapping) else lookup(model_label)
        amount = cost_for(tin, tout, entry)
        if amount is None:
            accum["priced"] = False
        else:
            accum["cost"] += amount

    results: list[RoleModelStats] = []
    for key in sorted(groups):
        accum = groups[key]
        calls = accum["calls"]
        failed_calls = accum["failed_calls"]
        total_tokens = accum["tokens_in"] + accum["tokens_out"]
        if accum["priced"]:
            cost_usd: float | None = float(accum["cost"])
            cost_per_token: float | None = (
                float(accum["cost"] / Decimal(total_tokens)) if total_tokens else None
            )
        else:
            cost_usd = None
            cost_per_token = None
        results.append(
            RoleModelStats(
                role=key[0],
                model=key[1],
                calls=calls,
                failed_calls=failed_calls,
                error_rate=(failed_calls / calls) if calls else 0.0,
                tokens_in=accum["tokens_in"],
                tokens_out=accum["tokens_out"],
                tokens_estimated_calls=accum["tokens_estimated_calls"],
                cost_usd=cost_usd,
                cost_per_token=cost_per_token,
                tiers={label: accum["tiers"][label] for label in sorted(accum["tiers"])},
            )
        )
    return results


def connection_for(settings: Any) -> Any:
    """The store's connection, when the caller did not name the scope ids."""
    repository = getattr(settings, "_repository", None)
    for name in ("connection", "conn", "_connection", "_conn"):
        candidate = getattr(repository, name, None)
        if candidate is not None:
            return candidate
    return None


def _resolve(settings: Any, key: str, *, project_id: Any = None, workspace_id: Any = None) -> Any:
    """Resolve ``key`` down the M-015 ladder (project > workspace > global).

    A layer that is absent or unreadable is skipped; the declared default of the
    first layer that resolves stands. Never raises (a settings fault must not
    block a call).
    """
    if settings is None:
        return None
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        try:
            from app.settings.resolve import normalize_workspace_id

            normalized = normalize_workspace_id(workspace_id)
        except Exception:  # noqa: BLE001 - an unnormalisable path leaves no layer
            normalized = ""
        if normalized:
            layers.append(("workspace", normalized))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(key=key, scope=scope, scope_id=scope_id)
        except Exception:  # noqa: BLE001 - absent layer or settings fault
            continue
        if resolved is not None:
            return getattr(resolved, "value", None)
    return None


def read_usage_settings(
    settings: Any,
    *,
    project_id: Any = None,
    workspace_id: Any = None,
    scope: str | None = None,
    scope_id: str = "",
) -> tuple[int | None, Decimal | None, int]:
    """``(max_tokens, max_cost_usd, cooldown_seconds)`` at the effective scope.

    ``project_id`` / ``workspace_id`` walk the M-015 ladder (AC-9/AC-11: a limit
    written at project scope is the one enforced); ``scope`` / ``scope_id`` stay
    accepted for a factory bound to one scope.
    """
    if scope == "project" and project_id is None and scope_id:
        project_id = scope_id
    elif scope == "workspace" and workspace_id is None and scope_id:
        workspace_id = scope_id
    tokens = _resolve(settings, MAX_TOKENS_KEY, project_id=project_id, workspace_id=workspace_id)
    cost = _resolve(settings, MAX_COST_KEY, project_id=project_id, workspace_id=workspace_id)
    cooldown = _resolve(settings, COOLDOWN_KEY, project_id=project_id, workspace_id=workspace_id)

    max_tokens = tokens if isinstance(tokens, int) and not isinstance(tokens, bool) else None
    max_cost: Decimal | None
    if isinstance(cost, bool) or not isinstance(cost, (int, float, Decimal)):
        max_cost = None
    else:
        max_cost = cost if isinstance(cost, Decimal) else Decimal(str(cost))
    if not isinstance(cooldown, int) or isinstance(cooldown, bool) or cooldown < 0:
        cooldown = DEFAULT_COOLDOWN_SECONDS
    return max_tokens, max_cost, int(cooldown)


def spent_totals(conn: sqlite3.Connection, *, run_id: Any = None) -> tuple[int, Decimal | None]:
    """``(spent_tokens, spent_cost_usd)`` over one run's ledger rows.

    SEC-M029-C2: sums run in Python (arbitrary-precision ints), never SQLite
    ``SUM``, so two rows clamped to INT64_MAX cannot raise OverflowError.
    Review B3: priced rows are summed and unpriced token-bearing rows skipped;
    the cost is ``None`` only when no priced row exists (cost unknown).
    """
    where, params = _filters(project_id=None, run_id=run_id, role=None)
    spent_tokens = 0
    cost = Decimal(0)
    has_priced = False
    has_unpriced = False
    for model, row_in, row_out in conn.execute(
        "SELECT model, tokens_in, tokens_out FROM llm_usage" + where, params
    ):
        tin = int(row_in or 0)
        tout = int(row_out or 0)
        spent_tokens += tin + tout
        if tin == 0 and tout == 0:
            continue
        amount = cost_for(tin, tout, lookup(model))
        if amount is None:
            has_unpriced = True
        else:
            has_priced = True
            cost += amount
    if has_priced:
        return spent_tokens, cost
    if has_unpriced:
        return spent_tokens, None
    return spent_tokens, Decimal(0)


def budget_status(
    conn: sqlite3.Connection,
    settings: Any,
    *,
    project_id: Any = None,
    workspace_id: Any = None,
    scope: str | None = None,
    scope_id: str = "",
    run_id: Any = None,
) -> dict[str, Any]:
    """``{limits, spent, remaining}`` for ``GET /usage/budget`` (AC-12)."""
    max_tokens, max_cost, _cooldown = read_usage_settings(
        settings,
        project_id=project_id,
        workspace_id=workspace_id,
        scope=scope,
        scope_id=scope_id,
    )
    limits = {
        "max_tokens_per_run": max_tokens,
        "max_cost_usd_per_run": float(max_cost) if max_cost is not None else None,
    }
    if not run_id:
        # Review B4: without a run filter there is no per-run spend to report.
        return {"limits": limits, "spent": None, "remaining": None}
    where, params = _filters(project_id=None, run_id=run_id, role=None)
    row_count = int(conn.execute("SELECT COUNT(*) FROM llm_usage" + where, params).fetchone()[0] or 0)
    if row_count == 0:
        # No ledger row for this run: nothing spent and nothing to subtract from.
        return {"limits": limits, "spent": None, "remaining": None}
    spent_tokens, spent_cost = spent_totals(conn, run_id=run_id)
    spent = {
        "tokens": spent_tokens,
        "cost_usd": float(spent_cost) if spent_cost is not None else None,
    }
    if max_tokens is None and max_cost is None:
        remaining: dict[str, Any] | None = None
    else:
        remaining = {
            "tokens": None if max_tokens is None else max(0, max_tokens - spent_tokens),
            "cost_usd": None
            if (max_cost is None or spent_cost is None)
            else float(max(Decimal(0), max_cost - spent_cost)),
        }
    return {"limits": limits, "spent": spent, "remaining": remaining}


def estimate_cost(tokens: int, model_id: Any) -> Decimal | None:
    """The catalog price of ``tokens`` for ``model_id``; ``None`` when unpriced."""
    entry = lookup(model_id) if isinstance(model_id, str) else None
    if entry is None:
        return None
    return cost_for(tokens, 0, entry)


def outbound_text(kwargs: Mapping[str, Any]) -> str:
    """The prompt text a call carries, for the AC-2 estimate; never logged."""
    if "system" in kwargs or "user" in kwargs:
        return f"{kwargs.get('system') or ''}{kwargs.get('user') or ''}"
    messages = kwargs.get("messages")
    if isinstance(messages, Iterable) and not isinstance(messages, (str, bytes)):
        parts: list[str] = []
        for message in messages:
            if isinstance(message, Mapping):
                parts.append(str(message.get("content") or ""))
        return "".join(parts)
    return ""


def reply_text(reply: Any) -> str:
    """The answer text of a reply, tool calls included (AC-2 estimate)."""
    if reply is None:
        return ""
    if isinstance(reply, str):
        return reply
    content = str(getattr(reply, "content", "") or "")
    calls = getattr(reply, "tool_calls", None) or ()
    extra: list[str] = []
    for call in calls:
        name = str(getattr(call, "name", "") or "")
        arguments = getattr(call, "arguments", None)
        extra.append(f"{name}{arguments if arguments is not None else ''}")
    return content + "".join(extra)


class LedgeredClient:
    """Wraps one concrete client: one ledger row per provider call (AC-2/AC-3).

    The wrapper holds no prompt or response text — only counts, ids, latency and
    status — and a ledger fault never changes what the call returns.
    """

    def __init__(
        self,
        inner: Any,
        *,
        provider_id: str = "",
        model: str = "",
        ledger: UsageLedger | None = None,
        fallback_used: bool = False,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._inner = inner
        self.provider_id = provider_id or "unassigned"
        self.model = model or "unassigned"
        self._ledger = ledger
        self._fallback_used = 1 if fallback_used else 0
        self._clock = clock
        self._context = CallContext()

    # -- context ------------------------------------------------------------

    @property
    def inner(self) -> Any:
        """The concrete client under this wrapper (inspection seam)."""
        return self._inner

    def bind_context(self, context: CallContext) -> None:
        self._context = context

    # -- proxy surface ------------------------------------------------------

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    @property
    def supports_reasoning_effort(self) -> bool:
        return bool(getattr(self._inner, "supports_reasoning_effort", False))

    @property
    def supported_efforts(self) -> tuple[str, ...]:
        return tuple(getattr(self._inner, "supported_efforts", ()) or ())

    def complete(self, **kwargs: Any) -> Any:
        started = self._clock()
        outbound = outbound_text(kwargs)
        try:
            result = self._inner.complete(**kwargs)
        except BaseException as exc:  # noqa: BLE001 - recorded, then re-raised
            self._record(outbound, None, exc, started)
            raise
        self._record(outbound, result, None, started)
        return result

    def chat(self, **kwargs: Any) -> Any:
        started = self._clock()
        outbound = outbound_text(kwargs)
        try:
            result = self._inner.chat(**kwargs)
        except BaseException as exc:  # noqa: BLE001 - recorded, then re-raised
            self._record(outbound, None, exc, started)
            raise
        self._record(outbound, result, None, started)
        return result

    # -- the row ------------------------------------------------------------

    def _record(self, outbound: str, reply: Any, exc: BaseException | None, started: float) -> None:
        if self._ledger is None:
            return
        if not self._context.step_key:
            # Only a runtime-bound step writes a ledger row: a bare factory client
            # call outside any step (health probe, direct test call) leaves no row.
            return
        latency_ms = max(0, int(round((self._clock() - started) * 1000)))
        if exc is None:
            usage = getattr(reply, "usage", None)
            if usage is None:
                # ``complete()`` returns text; the usage lives on the inner client's
                # last reply object (AC-2: provider counts, never an estimate).
                last = getattr(self._inner, "last_reply", None)
                usage = getattr(last, "usage", None)
            prompt = getattr(usage, "prompt_tokens", None)
            completion = getattr(usage, "completion_tokens", None)
            if (
                isinstance(prompt, int)
                and not isinstance(prompt, bool)
                and prompt >= 0
                and isinstance(completion, int)
                and not isinstance(completion, bool)
                and completion >= 0
            ):
                tokens_in, tokens_out, estimated = prompt, completion, 0
            else:
                tokens_in = estimate_tokens(outbound)
                tokens_out = estimate_tokens(reply_text(reply))
                estimated = 1
            status = STATUS_OK
        else:
            tokens_in = estimate_tokens(outbound)
            tokens_out = 0
            estimated = 1
            status = STATUS_FAILED
        self._ledger.record(
            UsageRow(
                run_id=self._context.run_id,
                step_key=self._context.step_key,
                role=self._context.role or "unassigned",
                provider_id=self.provider_id,
                model=self.model,
                prompt_id=self._context.prompt_id,
                prompt_version=self._context.prompt_version,
                tokens_in=_bound_int(tokens_in),
                tokens_out=_bound_int(tokens_out),
                tokens_estimated=estimated,
                latency_ms=latency_ms,
                fallback_used=self._fallback_used,
                status=status,
                tier=self._context.tier,
            )
        )


__all__ = [
    "COOLDOWN_KEY",
    "DEFAULT_COOLDOWN_SECONDS",
    "DEFAULT_TIER",
    "MAX_COST_KEY",
    "MAX_TOKENS_KEY",
    "CallContext",
    "LedgeredClient",
    "RoleModelStats",
    "UsageLedger",
    "UsageRow",
    "budget_status",
    "estimate_cost",
    "estimate_tokens",
    "normalize_tier",
    "read_usage_settings",
    "role_model_stats",
    "spent_totals",
    "summary",
]