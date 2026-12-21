"""Shared harness for the M-029 wave-1 acceptance oracles (AC-1..AC-18).

Not a test module (the name does not start with ``test_``) so pytest never
collects it. It pins the seams recorded in
``docs/modules/M-029-model-usage/qa/07-qa-report-w1.md``:

* schema v8 (``app.storage.migrations`` + ``app.storage.db.initialize_schema``)
* ``app.models.pricing`` — ``PricingEntry``, ``validate_catalog``, ``PRICING``,
  ``lookup``, ``capabilities_for``, ``compute_cost``, ``cost_for``
* ``LLMReply.usage`` normalised to ``tokens_in`` / ``tokens_out`` /
  ``tokens_estimated``; optional ``latency_ms``
* ``AgentRuntime(..., run_id=...)`` + ``BudgetExceeded``; ``LLMFactory(settings,
  clock=...)`` + ``ProviderUnavailableError``
* ``/usage/summary`` and ``/usage/budget``; settings keys
  ``usage.budget.max_tokens_per_run``, ``usage.budget.max_cost_usd_per_run``,
  ``models.cooldown_seconds``.

Everything is deterministic: a scripted fake ``urllib.request.urlopen`` replaces
the network, and an injectable clock replaces wall time.
"""
from __future__ import annotations

import importlib
import json
import math
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from decimal import Decimal
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterable, Mapping

import pytest
from fastapi.testclient import TestClient

from app.api.server import SHIPPED_SETTING_KEYS, create_app
from app.agents.catalog import ROLES as CATALOG_ROLES
from app.storage import db as storage_db
from app.storage import migrations

TOKEN = "m029-oracle-bearer"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
ENV_SECRET_NAME = "QA_STUDIO_MODEL"
ENV_SECRET_REF = f"env://{ENV_SECRET_NAME}"
RAW_SECRET = "s" + "k-qaoracle-m029-6e1f0c2a"  # never a literal in source
ROLES = tuple(CATALOG_ROLES)
TOKENS_KEY = "usage.budget.max_tokens_per_run"
COST_KEY = "usage.budget.max_cost_usd_per_run"
COOLDOWN_KEY = "models.cooldown_seconds"
UNKNOWN_MODEL = "m029-model-not-in-catalog-xyz"

#: supplement P8 §E — exact column lists (F-096 / AC-1).
LLM_USAGE_COLUMNS = [
    "id",
    "run_id",
    "step_key",
    "role",
    "provider_id",
    "model",
    "prompt_id",
    "prompt_version",
    "tokens_in",
    "tokens_out",
    "tokens_estimated",
    "latency_ms",
    "fallback_used",
    "status",
    "created_at",
]
EVAL_SCORECARD_COLUMNS = [
    "id",
    "suite",
    "variant",
    "prompt_version",
    "model_key",
    "policy_version",
    "score",
    "passed",
    "total",
    "details_json",
    "created_at",
]
CAMPAIGN_SCORECARD_COLUMNS = [
    "campaign_id",
    "summary_json",
    "computed_at",
]

_MISSING = object()


# -- seam guards -------------------------------------------------------------


def need_module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name == name or str(exc.name or "").startswith(name + "."):
            pytest.fail(
                f"expected module {name!r} is not implemented yet ({exc})",
                pytrace=False,
            )
        raise


def require_v8(conn: sqlite3.Connection) -> None:
    if migrations.SCHEMA_VERSION < 8:
        pytest.fail(
            "F-096 schema v8 not implemented: "
            f"migrations.SCHEMA_VERSION == {migrations.SCHEMA_VERSION} (expected 8)",
            pytrace=False,
        )
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='llm_usage'"
    ).fetchone()
    if row is None:
        pytest.fail(
            "F-096 schema v8 not implemented: table llm_usage is missing",
            pytrace=False,
        )


def shipped_keys() -> tuple[Any, ...]:
    return tuple(SHIPPED_SETTING_KEYS)


def require_setting_keys(*keys: str) -> None:
    present = {str(getattr(spec, "key", "")) for spec in shipped_keys()}
    missing = [key for key in keys if key not in present]
    if missing:
        pytest.fail(
            "M-029 setting key(s) not shipped in SHIPPED_SETTING_KEYS: "
            + ", ".join(missing),
            pytrace=False,
        )


def spec_by_key(key: str) -> Any | None:
    for spec in shipped_keys():
        if getattr(spec, "key", None) == key:
            return spec
    return None


# -- sqlite helpers ----------------------------------------------------------


def open_db(tmp_path: Path, name: str = "m029.sqlite") -> sqlite3.Connection:
    conn = storage_db.open_connection(tmp_path / name)
    storage_db.initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def table_info(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return [
        {
            "cid": row[0],
            "name": row[1],
            "type": str(row[2]).upper(),
            "notnull": row[3],
            "default": row[4],
            "pk": row[5],
        }
        for row in rows
    ]


def column_names(conn: sqlite3.Connection, table: str) -> list[str]:
    return [column["name"] for column in table_info(conn, table)]


def index_columns(conn: sqlite3.Connection, index: str) -> list[str]:
    rows = conn.execute(f"PRAGMA index_info({index})").fetchall()
    return [row[2] for row in rows]


def schema_objects(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    rows = conn.execute(
        "SELECT name, type, sql FROM sqlite_master "
        "WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return {str(row[0]): (str(row[1]), str(row[2] or "")) for row in rows}


def scalar(conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> Any:
    row = conn.execute(sql, tuple(params)).fetchone()
    return None if row is None else row[0]


def count_rows(
    conn: sqlite3.Connection, table: str, where: str = "", params: Iterable[Any] = ()
) -> int:
    sql = f'SELECT COUNT(*) FROM "{table}"'
    if where:
        sql += f" WHERE {where}"
    return int(scalar(conn, sql, params) or 0)


def audit_count(conn: sqlite3.Connection, key: str | None = None) -> int:
    if key is None:
        return count_rows(conn, "app_settings_audit")
    return count_rows(conn, "app_settings_audit", "key = ?", (key,))


def insert_run(
    conn: sqlite3.Connection,
    run_id: str,
    project_id: str,
    *,
    created_at: str = "2026-12-21T00:00:00Z",
) -> None:
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, runner_type, status, created_at)"
        " VALUES (?, ?, 'oracle', 'PASSED', ?)",
        (run_id, project_id, created_at),
    )
    conn.commit()


def insert_project(
    conn: sqlite3.Connection,
    project_id: str,
    *,
    name: str = "M-029 oracle project",
    workspace_path: str | None = "/ws/m029-oracle",
) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects"
        " (id, name, workspace_path, created_at, updated_at)"
        " VALUES (?, ?, ?, '2026-12-21T00:00:00Z', '2026-12-21T00:00:00Z')",
        (project_id, name, workspace_path),
    )
    conn.commit()


def insert_usage(
    conn: sqlite3.Connection,
    *,
    row_id: str,
    step_key: str = "oracle.step",
    role: str = "test_architect",
    provider_id: str = "pa",
    model: str,
    run_id: str | None = None,
    prompt_id: str | None = None,
    prompt_version: str | None = None,
    tokens_in: int = 0,
    tokens_out: int = 0,
    tokens_estimated: int = 0,
    latency_ms: int | None = 10,
    status: str = "OK",
    fallback_used: int = 0,
    created_at: str = "2026-12-21T00:00:00Z",
) -> None:
    conn.execute(
        "INSERT INTO llm_usage (id, run_id, step_key, role, provider_id, model,"
        " prompt_id, prompt_version, tokens_in, tokens_out, tokens_estimated,"
        " latency_ms, status, fallback_used, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row_id,
            run_id,
            step_key,
            role,
            provider_id,
            model,
            prompt_id,
            prompt_version,
            tokens_in,
            tokens_out,
            tokens_estimated,
            latency_ms,
            status,
            fallback_used,
            created_at,
        ),
    )
    conn.commit()


# -- deterministic clock and fake network ------------------------------------


class FakeClock:
    """Callable epoch clock for breaker cooldown and adapter latency tests."""

    def __init__(self, now: float = 1000.0) -> None:
        self.now = float(now)

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += float(seconds)


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc: Any) -> bool:
        return False


@dataclass
class _Completion:
    content: str
    usage: Any = _MISSING
    tool_calls: Any = None


def ok(content: str = '{"ok": true}', usage: Any = _MISSING, **over: Any) -> dict[str, Any]:
    """A successful provider response body behaviour."""
    return {"content": content, "usage": usage, **over}


class FakeNet:
    """Scripted replacement for ``urllib.request.urlopen`` keyed by host.

    A queued behaviour may be a string (completion content), a dict
    (``{"content", "usage"}`` completion, ``{"status": 429}`` HTTP refusal,
    ``{"raise": "timeout"|"urlerror"}`` transport failure, ``{"raw": "..."}``
    malformed body) or a callable. The last queued behaviour repeats, so one
    entry models a provider that keeps failing.
    """

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self._queues: dict[str, list[Any]] = {}
        self.clock: FakeClock | None = None
        self.latency_seconds: float = 0.0

    def queue(self, host: str, *behaviors: Any) -> None:
        self._queues.setdefault(host, []).extend(behaviors)

    @staticmethod
    def host_of(url: str) -> str:
        return urllib.parse.urlparse(url).netloc

    def calls_for(self, host: str) -> list[dict[str, Any]]:
        return [item for item in self.requests if item["host"] == host]

    def count(self, host: str | None = None) -> int:
        if host is None:
            return len(self.requests)
        return len(self.calls_for(host))

    def last_payload(self, host: str | None = None) -> dict[str, Any]:
        calls = self.calls_for(host) if host is not None else self.requests
        assert calls, "no request captured by FakeNet"
        return calls[-1]["payload"]

    def urlopen(self, request: Any, timeout: float | None = None) -> FakeResponse:
        url = str(request.full_url)
        host = self.host_of(url)
        raw = getattr(request, "data", None)
        payload = json.loads(raw.decode("utf-8")) if raw else None
        self.requests.append({"url": url, "host": host, "payload": payload})
        if self.clock is not None and self.latency_seconds:
            self.clock.advance(self.latency_seconds)
        queue = self._queues.get(host)
        if not queue:
            raise AssertionError(f"unexpected request to {host}: {url}")
        behavior = queue.pop(0) if len(queue) > 1 else queue[0]
        if callable(behavior):
            behavior = behavior(request, payload)
        return self._respond(url, behavior)

    def _respond(self, url: str, behavior: Any) -> FakeResponse:
        if isinstance(behavior, str):
            return FakeResponse(self._completion(behavior))
        if isinstance(behavior, dict):
            if "status" in behavior:
                raise urllib.error.HTTPError(
                    url, int(behavior["status"]), "fake", Message(), None
                )
            if "raise" in behavior:
                kind = behavior["raise"]
                if kind == "timeout":
                    raise TimeoutError("fake timeout")
                if kind == "urlerror":
                    raise urllib.error.URLError("fake transport")
                raise AssertionError(f"unknown raise kind {kind!r}")
            if "raw" in behavior:
                return FakeResponse(str(behavior["raw"]).encode("utf-8"))
            return FakeResponse(
                self._completion(
                    str(behavior.get("content", '{"ok": true}')),
                    behavior.get("usage", _MISSING),
                    behavior.get("tool_calls"),
                )
            )
        raise AssertionError(f"unknown fake behaviour {behavior!r}")

    def _completion(self, content: str, usage: Any = _MISSING, tool_calls: Any = None) -> bytes:
        message: dict[str, Any] = {"role": "assistant", "content": content}
        if tool_calls is not None:
            message["tool_calls"] = tool_calls
        body: dict[str, Any] = {"choices": [{"message": message}]}
        if usage is not _MISSING:
            body["usage"] = usage
        return json.dumps(body).encode("utf-8")


def inject_adapter_clock(monkeypatch: Any, clock: FakeClock) -> None:
    """Replace ``time`` in the adapter module so latency is deterministic."""
    module = importlib.import_module("app.llm.adapter")
    shim = SimpleNamespace(
        monotonic=clock,
        perf_counter=clock,
        time=clock,
        monotonic_ns=lambda: int(clock() * 1_000_000_000),
        perf_counter_ns=lambda: int(clock() * 1_000_000_000),
        time_ns=lambda: int(clock() * 1_000_000_000),
        sleep=lambda seconds: None,
    )
    if hasattr(module, "time"):
        monkeypatch.setattr(module, "time", shim)
    for name in ("monotonic", "perf_counter", "monotonic_ns", "perf_counter_ns"):
        if hasattr(module, name):
            monkeypatch.setattr(module, name, getattr(shim, name))


# -- usage / pricing extraction helpers --------------------------------------


def usage_parts(usage: Any) -> tuple[Any, Any, Any]:
    """Read (tokens_in, tokens_out, tokens_estimated) from a reply usage value."""
    if usage is None:
        return (None, None, None)

    def get(*names: str) -> Any:
        for name in names:
            if isinstance(usage, Mapping) and name in usage:
                return usage[name]
            if hasattr(usage, name):
                return getattr(usage, name)
        return None

    return (
        get("tokens_in", "prompt_tokens", "input_tokens"),
        get("tokens_out", "completion_tokens", "output_tokens"),
        get("tokens_estimated", "estimated"),
    )


def scripted_usage(tokens_in: int, tokens_out: int, estimated: int = 0) -> dict[str, int]:
    return {"tokens_in": tokens_in, "tokens_out": tokens_out, "tokens_estimated": estimated}


def ceil_div4(text: str) -> int:
    return int(math.ceil(len(text) / 4))


def provider_body(
    provider_id: str,
    host: str,
    *,
    model: str = "gpt-4o-mini",
    **over: Any,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "openai",
        "name": f"Provider {provider_id}",
        "base_url": f"https://{host}/v1",
        "model": model,
        "secret_ref": ENV_SECRET_REF,
        "timeout": 5,
        "retry": 0,
        "headers": {},
        "enabled": True,
    }
    body.update(over)
    return body


# -- harness -----------------------------------------------------------------


class Harness:
    """A temp v8 SQLite app with auth, scripted network and seed helpers."""

    def __init__(self, tmp_path: Path, *, keys: Any = None) -> None:
        self.tmp_path = Path(tmp_path)
        self.db_path = self.tmp_path / "m029.sqlite"
        self.conn = open_db(self.tmp_path)
        self.keys = shipped_keys() if keys is None else tuple(keys)
        self.app = create_app(connection=self.conn, settings_keys=self.keys, token=TOKEN)
        self.store = self.app.state.settings
        self.client = TestClient(self.app)
        self.net = FakeNet()
        self._prov_rev = 0
        self._bind_rev = 0
        self._seq = 0

    # HTTP helpers ---------------------------------------------------------

    def get(self, url: str, **kwargs: Any) -> Any:
        return self.client.get(url, headers=AUTH, **kwargs)

    def put(self, url: str, **kwargs: Any) -> Any:
        return self.client.put(url, headers=AUTH, **kwargs)

    def post(self, url: str, **kwargs: Any) -> Any:
        return self.client.post(url, headers=AUTH, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> Any:
        headers = {**AUTH, **kwargs.pop("headers", {})}
        return self.client.delete(url, headers=headers, **kwargs)

    # seeding --------------------------------------------------------------

    def seed_provider(
        self,
        provider_id: str,
        *,
        host: str | None = None,
        model: str = "gpt-4o-mini",
        **over: Any,
    ) -> str:
        actual_host = host or f"{provider_id}.m029.test"
        body = provider_body(provider_id, actual_host, model=model, **over)
        body["if_revision"] = self._prov_rev
        response = self.put(f"/models/providers/{provider_id}", json=body)
        assert response.status_code == 200, response.text
        self._prov_rev = response.json()["revision"]
        return actual_host

    def seed_bindings(self, mapping: Mapping[str, Any]) -> None:
        response = self.put(
            "/models/bindings",
            json={"bindings": dict(mapping), "if_revision": self._bind_rev},
        )
        assert response.status_code == 200, response.text
        self._bind_rev = response.json()["revision"]

    def bind_all(
        self,
        provider_id: str,
        model: str = "gpt-4o-mini",
        *,
        fallback: Mapping[str, str] | None = None,
        max_tokens: int | None = None,
        roles: Iterable[str] | None = None,
    ) -> Mapping[str, Any]:
        fb = dict(fallback) if fallback is not None else None
        mapping = {
            role: {
                "provider_id": provider_id,
                "model": model,
                "max_tokens": max_tokens,
                "fallback": dict(fb) if fb is not None else None,
            }
            for role in (roles or ROLES)
        }
        self.seed_bindings(mapping)
        return mapping

    def set_setting(
        self,
        key: str,
        value: Any,
        *,
        scope: str = "global",
        scope_id: str = "",
        if_revision: int = 0,
    ) -> Any:
        body: dict[str, Any] = {"value": value, "if_revision": if_revision}
        if scope != "global" or scope_id:
            body["scope"] = scope
            body["scope_id"] = scope_id
        return self.put(f"/settings/{key}", json=body)

    def rev_of(self, key: str, *, scope: str = "global", scope_id: str = "") -> int:
        row = self.conn.execute(
            "SELECT revision FROM app_settings WHERE key = ? AND scope = ? AND scope_id = ?",
            (key, scope, scope_id),
        ).fetchone()
        assert row is not None, f"no app_settings row for {key} at {scope}/{scope_id}"
        return int(row[0])

    def put_setting_value(
        self, key: str, value: Any, *, scope: str = "global", scope_id: str = ""
    ) -> Any:
        """PUT that negotiates the current revision (after callers seeded a row)."""
        try:
            revision = self.rev_of(key, scope=scope, scope_id=scope_id)
        except AssertionError:
            revision = 0
        return self.set_setting(key, value, scope=scope, scope_id=scope_id, if_revision=revision)

    def put_setting_raw(
        self, key: str, content: str, *, scope: str = "global", scope_id: str = ""
    ) -> Any:
        url = f"/settings/{key}"
        if scope != "global" or scope_id:
            url += f"?scope={scope}&scope_id={scope_id}"
        headers = {**AUTH, "Content-Type": "application/json"}
        return self.client.put(url, content=content.encode("utf-8"), headers=headers)

    def usage_rows(self, where: str = "", params: Iterable[Any] = ()) -> list[Any]:
        sql = "SELECT * FROM llm_usage"
        if where:
            sql += f" WHERE {where}"
        sql += " ORDER BY rowid"
        return self.conn.execute(sql, tuple(params)).fetchall()

    def next_id(self, prefix: str = "m029") -> str:
        self._seq += 1
        return f"{prefix}-{self._seq}"

    def close(self) -> None:
        try:
            self.app.state.repository.close()
        except Exception:  # noqa: BLE001 - best effort cleanup
            pass
        try:
            self.conn.close()
        except Exception:  # noqa: BLE001
            pass


def make_factory(settings: Any, clock: Callable[[], float] | None = None) -> Any:
    module = need_module("app.llm.factory")
    factory_cls = getattr(module, "LLMFactory", None)
    if factory_cls is None:
        pytest.fail("app.llm.factory must export LLMFactory", pytrace=False)
    if clock is None:
        return factory_cls(settings)
    attempts: list[dict[str, Any]] = [{"clock": clock}]
    try:
        breaker_mod = importlib.import_module("app.llm.circuit_breaker")
        breaker_cls = getattr(breaker_mod, "ProviderBreaker", None)
        if breaker_cls is not None:
            attempts.append({"breaker": breaker_cls(clock=clock)})
    except ModuleNotFoundError:
        pass
    for kwargs in attempts:
        try:
            return factory_cls(settings, **kwargs)
        except TypeError:
            continue
    pytest.fail(
        "LLMFactory must accept an injectable clock/breaker for deterministic cooldown",
        pytrace=False,
    )


def is_provider_unavailable(exc: BaseException) -> bool:
    for attr in ("reason", "code"):
        if getattr(exc, attr, None) == "provider_unavailable":
            return True
    return exc.__class__.__name__ in {"ProviderUnavailable", "ProviderUnavailableError"}


def decimal_of(value: Any) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise AssertionError(f"boolean is not a cost value: {value!r}")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def pricing_module() -> Any:
    return need_module("app.models.pricing_catalog")


def pick_priced_model() -> tuple[str, Decimal, Decimal]:
    """Return (model_id, input_usd_per_mtok, output_usd_per_mtok) from PRICING."""
    pricing = pricing_module()
    entries = getattr(pricing, "PRICING_CATALOG", None)
    if not isinstance(entries, Mapping) or not entries:
        pytest.fail(
            "app.models.pricing_catalog.PRICING_CATALOG must be a non-empty read-only mapping",
            pytrace=False,
        )
    for model_id in sorted(entries):
        entry = entries[model_id]
        p_in = getattr(entry, "input_usd_per_mtok", None)
        p_out = getattr(entry, "output_usd_per_mtok", None)
        if p_in is not None and p_out is not None:
            dec_in, dec_out = Decimal(str(p_in)), Decimal(str(p_out))
            if dec_in > 0 and dec_out > 0:
                return str(model_id), dec_in, dec_out
    pytest.fail(
        "app.models.pricing.PRICING has no entry with positive input/output prices",
        pytrace=False,
    )


def runtime_for_role(
    factory: Any, role: str, *, run_id: str | None = None, **kwargs: Any
) -> Any:
    try:
        return factory.runtime_for(role, run_id=run_id, **kwargs)
    except TypeError as exc:
        if "run_id" in str(exc) or "unexpected keyword" in str(exc):
            pytest.fail(
                f"LLMFactory.runtime_for must accept run_id= ({exc})", pytrace=False
            )
        raise


def runtime_with_client(
    client: Any,
    settings: Any,
    *,
    run_id: str | None = None,
    role: str | None = None,
    **kwargs: Any,
) -> Any:
    module = need_module("app.agents.runtime")
    runtime_cls = module.AgentRuntime
    try:
        return runtime_cls(
            client, settings=settings, role=role, run_id=run_id, **kwargs
        )
    except TypeError as exc:
        if "run_id" in str(exc) or "unexpected keyword" in str(exc):
            pytest.fail(
                f"AgentRuntime must accept run_id= ({exc})", pytrace=False
            )
        raise


def all_table_text(conn: sqlite3.Connection) -> str:
    names = [
        str(row[0])
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%\\_fts%' ESCAPE '\\'"
        ).fetchall()
    ]
    chunks: list[str] = []
    for name in names:
        try:
            rows = conn.execute(f'SELECT * FROM "{name}"').fetchall()
        except sqlite3.Error:
            continue
        for row in rows:
            chunks.append(" | ".join(str(value) for value in tuple(row)))
    return "\n".join(chunks)
