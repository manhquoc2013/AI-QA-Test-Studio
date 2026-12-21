"""Shared helpers for the M-030 Work Evaluation & Reasoning Policy oracles (wave 1).

Not a test module (its name does not start with ``test_``). Everything here is
stdlib + pytest at import time: every production import happens inside a helper
so an unfinished module fails the calling test (expected-red) instead of
breaking collection of the whole file.

Pinned oracle seams (documented in ``qa/07-qa-report-w1.md``):

* F-099: CLI ``python -m app.cli eval run --suite <suite> --variant <variant>
  [--json]`` reading ``QA_DB_PATH`` and honouring ``QA_EVAL_FIXTURES_DIR``;
  routes ``POST /eval/run`` and ``GET /eval/scorecards?suite=<suite>``;
  ``app.evaluation.compare_scorecards(left, right)`` returning
  ``{"score", "passed", "total"}`` deltas (right - left).
* F-100: route ``GET /campaigns/{id}/scorecard`` + one upserted row in
  ``campaign_scorecards``; summary keys ``verdict``, ``counts`` (pass/fail/
  blocked/indeterminate/unknown/missing), ``total``, ``pass_rate``, ``heal``,
  ``retry_escalation``, ``tokens``, ``cost_usd``, ``latency_ms``,
  ``evidence_completeness``; ``campaign_report.write`` copies an optional
  ``summary["scorecard"]`` block verbatim into ``campaign-summary.json``.
* F-101: ``AgentRuntime.run_step(..., context_items=, required_tools=,
  ambiguity_markers=, artifact_kind=)`` explicit signal intake, the trace record
  carrying ``policy_version``/``signals``, ``profile_clamp`` reason and the
  ``reasoning.calibrated`` boolean setting.
"""
from __future__ import annotations

import copy
import importlib
import json
import shutil
import sqlite3
import sys
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple

import pytest

TOKEN = "qa-m030-oracle-token"
AUTH_HEADERS = {"Authorization": f"Bearer {TOKEN}"}
PROJECT_ID = "PRJ-M030"
OTHER_PROJECT_ID = "PRJ-M030-OTHER"

SERVICE_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = Path(__file__).resolve().parents[4]

SIGNAL_NAMES: tuple[str, ...] = (
    "prompt_chars",
    "context_items",
    "required_tools",
    "ambiguity_markers",
    "task_class",
    "retry_count",
    "artifact_kind",
)

#: Session fixture names reused by the four oracle modules.
__all__ = [
    "AUTH_HEADERS",
    "CliResult",
    "OTHER_PROJECT_ID",
    "PROJECT_ID",
    "SERVICE_ROOT",
    "SIGNAL_NAMES",
    "SettingsPut",
    "ScriptedLLM",
    "TOKEN",
    "WORKSPACE_ROOT",
    "baseline_suite_info",
    "broken_fixture_dir",
    "column_names",
    "copy_fixtures_mutating_one_expected",
    "error_code",
    "eval_fixtures_root",
    "extract_cases",
    "find_dict_with_keys",
    "fresh_db",
    "make_app",
    "need_attr",
    "need_module",
    "no_network",
    "parse_cli_json",
    "row_counts",
    "run_cli",
    "seed_campaign_fixture",
    "seed_project",
    "seed_usage_row",
    "setting_spec",
    "snapshot_counts",
    "table_names",
    "table_row",
    "insert_healing_patch",
    "insert_execution_run",
    "signal_value",
]


def need_module(name: str) -> Any:
    """Import a production module; wave-1 expected-red turns a miss into a test failure."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"expected module {name!r} is not implemented yet (wave-1 expected red): {exc}")
    except ImportError as exc:
        pytest.fail(f"expected module {name!r} failed to import (wave-1 expected red): {exc}")


def need_attr(module: Any, name: str, *, hint: str = "") -> Any:
    if not hasattr(module, name):
        pytest.fail(
            f"{getattr(module, '__name__', module)!r} has no attribute {name!r} yet "
            f"(wave-1 expected red). {hint}".strip()
        )
    return getattr(module, name)


# --------------------------------------------------------------------- storage


def fresh_db(tmp_path: Path, name: str = "m030.db") -> sqlite3.Connection:
    from app.storage import initialize_schema, migrations, open_connection

    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    reached = migrations.migrate(conn)
    assert reached == migrations.SCHEMA_VERSION, (
        f"fresh DB migrated to {reached}, expected {migrations.SCHEMA_VERSION}"
    )
    return conn


def table_names(conn: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }


def column_names(conn: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]


def snapshot_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Row count per user table — the 'nothing was written' oracle."""
    conn.commit()
    counts: dict[str, int] = {}
    for name in sorted(table_names(conn)):
        try:
            counts[name] = int(conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])
        except sqlite3.Error:
            continue
    return counts


def row_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(app_settings rows, app_settings_audit rows)."""
    settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
    audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
    return int(settings), int(audit)


def table_row(conn: sqlite3.Connection, table: str, where: str = "", params: tuple = ()) -> dict[str, Any] | None:
    sql = f'SELECT * FROM "{table}"' + (f" WHERE {where}" if where else "")
    cursor = conn.execute(sql, params)
    row = cursor.fetchone()
    if row is None:
        return None
    keys = [desc[0] for desc in cursor.description]
    return dict(zip(keys, tuple(row)))


def seed_project(conn: sqlite3.Connection, project_id: str = PROJECT_ID) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, ?, ?)",
        (project_id, f"Oracle project {project_id}", "2026-12-21T00:00:00Z", "2026-12-21T00:00:00Z"),
    )
    conn.commit()


# ----------------------------------------------------------------------- app


def make_app(conn: sqlite3.Connection, *, keys: str = "shipped"):
    """Build the shipped app (or the bare DEFAULT_SETTING_KEYS == () app)."""
    from fastapi.testclient import TestClient

    from app.api import server

    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else None
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app, headers=AUTH_HEADERS)


def error_code(resp: Any) -> str | None:
    try:
        body = resp.json()
    except Exception:
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        code = detail.get("code")
        return code if isinstance(code, str) and code else None
    if isinstance(body, dict):
        code = body.get("code")
        return code if isinstance(code, str) and code else None
    return None


def setting_spec(key: str) -> Any:
    from app.api.server import SHIPPED_SETTING_KEYS

    for spec in SHIPPED_SETTING_KEYS:
        if getattr(spec, "key", None) == key:
            return spec
    pytest.fail(
        f"{key!r} is not in SHIPPED_SETTING_KEYS (wave-1 expected red); present: "
        + ", ".join(sorted(str(getattr(s, 'key', s)) for s in SHIPPED_SETTING_KEYS))
    )


class SettingsPut:
    """PUT /settings/{key} wrapper carrying the CAS revision of its own writes."""

    def __init__(self, client: Any) -> None:
        self.client = client
        self.rev: dict[tuple[str, str, str], int] = {}

    def put(
        self,
        key: str,
        value: Any,
        *,
        scope: str = "global",
        scope_id: str = "",
        if_revision: int | None = None,
    ):
        rev = self.rev.get((key, scope, scope_id), 0) if if_revision is None else if_revision
        resp = self.client.put(
            f"/settings/{key}",
            json={"scope": scope, "scope_id": scope_id, "value": value, "if_revision": rev},
        )
        if resp.status_code == 200:
            self.rev[(key, scope, scope_id)] = rev + 1
        return resp

    def ok(self, key: str, value: Any, *, scope: str = "global", scope_id: str = ""):
        resp = self.put(key, value, scope=scope, scope_id=scope_id)
        assert resp.status_code == 200, f"PUT /settings/{key} -> {resp.status_code}: {resp.text[:400]}"
        return resp

    def delete(self, key: str, *, scope: str = "global", scope_id: str = ""):
        rev = self.rev.get((key, scope, scope_id), 0)
        resp = self.client.delete(
            f"/settings/{key}",
            params={"scope": scope, "scope_id": scope_id},
            headers={"If-Match": f'"{rev}"'},
        )
        if resp.status_code == 204:
            self.rev.pop((key, scope, scope_id), None)
        return resp


# -------------------------------------------------------------------- network


def _is_loopback(address: Any) -> bool:
    """True for the local socketpair TestClient's asyncio event loop opens."""
    try:
        host = address[0]
    except Exception:  # noqa: BLE001 - non-tuple addresses (AF_UNIX) are local
        return True
    return host in ("127.0.0.1", "::1", "localhost")


def no_network(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Forbid external socket/urllib egress for the rest of the test; returns attempts.

    Loopback sockets are left alone: ``fastapi.testclient.TestClient`` builds its
    asyncio event loop with a local ``socketpair`` on Windows.
    """
    import socket

    attempts: list[str] = []
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create = socket.create_connection

    def guarded_connect(sock: Any, address: Any) -> Any:
        if _is_loopback(address):
            return real_connect(sock, address)
        attempts.append(f"connect {address!r}")
        raise AssertionError("network access is forbidden in the M-030 offline oracle")

    def guarded_connect_ex(sock: Any, address: Any) -> Any:
        if _is_loopback(address):
            return real_connect_ex(sock, address)
        attempts.append(f"connect_ex {address!r}")
        raise AssertionError("network access is forbidden in the M-030 offline oracle")

    def guarded_create(address: Any, *args: Any, **kwargs: Any) -> Any:
        host = address[0] if isinstance(address, tuple) and address else address
        if host in ("127.0.0.1", "::1", "localhost"):
            return real_create(address, *args, **kwargs)
        attempts.append(f"create_connection {address!r}")
        raise AssertionError("network access is forbidden in the M-030 offline oracle")

    def deny_urlopen(*args: Any, **kwargs: Any) -> Any:
        attempts.append(f"urlopen {args[:1]!r}")
        raise AssertionError("network access is forbidden in the M-030 offline oracle")

    monkeypatch.setattr(socket, "create_connection", guarded_create)
    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    monkeypatch.setattr(urllib.request, "urlopen", deny_urlopen)
    return attempts


# ------------------------------------------------------------------------ CLI


class CliResult(NamedTuple):
    code: int
    out: str
    err: str


def run_cli(
    argv: list[str],
    capsys: Any,
    monkeypatch: pytest.MonkeyPatch,
    *,
    db_path: Path,
    fixtures_dir: Path | None = None,
) -> CliResult:
    """Run ``python -m app.cli`` in-process with QA_DB_PATH pointed at a temp DB."""
    import runpy

    monkeypatch.setenv("QA_DB_PATH", str(db_path))
    if fixtures_dir is not None:
        monkeypatch.setenv("QA_EVAL_FIXTURES_DIR", str(fixtures_dir))
    else:
        monkeypatch.delenv("QA_EVAL_FIXTURES_DIR", raising=False)
    monkeypatch.setattr(sys, "argv", ["qa-studio", *argv])
    code = 0
    try:
        runpy.run_module("app.cli.__main__", run_name="__main__", alter_sys=True)
    except SystemExit as exc:
        raw = exc.code
        code = raw if isinstance(raw, int) else (0 if raw is None else 1)
    out, err = capsys.readouterr()
    return CliResult(code, out, err)


def parse_cli_json(text: str) -> Any:
    """Parse the single JSON document the CLI's ``--json`` mode emits."""
    stripped = (text or "").strip()
    if not stripped:
        return None
    try:
        return json.loads(stripped)
    except ValueError:
        pass
    for line in reversed(stripped.splitlines()):
        candidate = line.strip()
        if candidate.startswith("{"):
            try:
                return json.loads(candidate)
            except ValueError:
                continue
    return None


def find_dict_with_keys(node: Any, keys: tuple[str, ...]) -> dict[str, Any] | None:
    """First (shallowest) dict carrying every key — tolerates nesting under 'scorecard'."""
    if isinstance(node, dict):
        if all(k in node for k in keys):
            return node
        for value in node.values():
            found = find_dict_with_keys(value, keys)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_dict_with_keys(item, keys)
            if found is not None:
                return found
    return None


# --------------------------------------------------------------- eval fixtures


def extract_cases(data: Any) -> list[Any]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("cases", "items", "examples", "samples"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def eval_fixtures_root() -> Path:
    module = need_module("app.evaluation")
    for attr in ("FIXTURES_DIR", "FIXTURE_DIR"):
        value = getattr(module, attr, None)
        if isinstance(value, (str, Path)) and str(value):
            return Path(value)
    return Path(module.__file__).resolve().parent / "fixtures"


def _suite_candidates() -> list[dict[str, Any]]:
    root = eval_fixtures_root()
    if not root.exists():
        return []
    found: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cases = extract_cases(data)
        if not cases:
            continue
        declared = data.get("suite") if isinstance(data, dict) else None
        stem = path.parent.name if path.stem.lower() in ("cases", "suite", "index") else path.stem
        name = str(declared or stem)
        raw_agents = " ".join(
            str(case.get("agent") or case.get("role") or case.get("target") or "")
            for case in cases
            if isinstance(case, dict)
        ).lower().replace("_", "").replace("-", "")
        found.append(
            {
                "root": root,
                "path": path,
                "data": data,
                "cases": cases,
                "suite": name,
                "agents": raw_agents,
            }
        )
    return found


def baseline_suite_info() -> dict[str, Any]:
    """Locate the shipped 10-case fixture suite across the three agents."""
    candidates = _suite_candidates()
    assert candidates, (
        f"no eval fixture suite found under {eval_fixtures_root()} "
        "(expected 10 static cases under app/evaluation/fixtures on v8)"
    )

    def covers_three(info: dict[str, Any]) -> bool:
        raw = info["agents"]
        return all(token in raw for token in ("testarchitect", "browsercoder", "analyzer"))

    ten = [info for info in candidates if len(info["cases"]) == 10 and covers_three(info)]
    if not ten:
        summary = [(c["suite"], len(c["cases"]), c["agents"][:80]) for c in candidates]
        pytest.fail(
            "expected a 10-case fixture suite covering TestArchitect/BrowserCoder/Analyzer; "
            f"found: {summary}"
        )
    module = need_module("app.evaluation")
    preferred = [
        getattr(module, attr, None)
        for attr in ("BASELINE_SUITE", "DEFAULT_SUITE", "SUITE_NAME", "SUITE")
    ]
    for info in ten:
        if info["suite"] in preferred:
            return info
    return ten[0]


def copy_fixtures_mutating_one_expected(tmp_path: Path, info: dict[str, Any]) -> Path:
    """Copy the fixture tree to tmp and break exactly one case's ``expected``."""
    root: Path = info["root"]
    destination = tmp_path / "mutated-fixtures"
    shutil.copytree(root, destination)
    relative = info["path"].relative_to(root)
    target = destination / relative
    data = json.loads(target.read_text(encoding="utf-8"))
    cases = extract_cases(data)
    case = next((c for c in cases if isinstance(c, dict) and "expected" in c), None)
    assert case is not None, f"no case with an 'expected' field in {info['path']}"
    expected = case["expected"]
    sentinel = "__M030_NEGATIVE_CONTROL_NEVER_MATCHES__"
    if isinstance(expected, dict):
        mutated = copy.deepcopy(expected)
        mutated["__m030_negative_control__"] = sentinel
        case["expected"] = mutated
    else:
        case["expected"] = sentinel
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return destination


def broken_fixture_dir(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """A fixtures dir with one missing-field suite and one malformed-JSON suite."""
    directory = tmp_path / "broken-fixtures"
    directory.mkdir(parents=True, exist_ok=True)
    missing_name = "m030-broken-missing"
    invalid_name = "m030-broken-invalid"
    (directory / f"{missing_name}.json").write_text(
        json.dumps(
            {
                "suite": missing_name,
                "cases": [{"case_id": "BROKEN-1", "agent": "Analyzer", "input": "x"}],
            }
        ),
        encoding="utf-8",
    )
    (directory / f"{invalid_name}.json").write_text("{not valid json", encoding="utf-8")
    return directory, {"missing": missing_name, "invalid": invalid_name}


# ------------------------------------------------------------- scorecard seed


def seed_campaign_fixture(
    conn: sqlite3.Connection,
    *,
    project_id: str = PROJECT_ID,
    verdicts: tuple[str, ...] = ("PASS",) * 10
    + ("FAIL",) * 5
    + ("UNKNOWN",) * 3
    + ("BLOCKED",) * 2,
    failure_branches: dict[int, str] | None = None,
    evidence_absent: tuple[int, ...] = (),
    evidence_root: Path | None = None,
) -> dict[str, Any]:
    """20-case campaign wired through CampaignService.design + raw execution_runs rows.

    Returns ``{"campaign_id", "case_ids", "run_ids", "evidence_root"}``; run i
    (1-based) belongs to case i and carries ``verdicts[i - 1]``.
    """
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    seed_project(conn, project_id)
    count = len(verdicts)
    story = f"ST-{project_id}"
    scenario = f"SC-{project_id}"
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (story, project_id, "ST-1", "Oracle story", "2026-12-21T00:00:00Z"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (scenario, story, "SC-1", "Oracle scenario", "2026-12-21T00:00:00Z"),
    )
    case_ids: list[str] = []
    for index in range(1, count + 1):
        case_id = f"TC-{index:02d}"
        case_ids.append(case_id)
        conn.execute(
            "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type,"
            " priority, payload_json, script_path, last_run_status, updated_at)"
            " VALUES (?, ?, ?, ?, 'e2e', 'P1', ?, ?, 'PENDING', ?)",
            (
                case_id,
                scenario,
                case_id,
                f"Case {case_id}",
                json.dumps({"steps": []}),
                str(WORKSPACE_ROOT / "pom" / f"{case_id}.py"),
                "2026-12-21T00:00:00Z",
            ),
        )
    conn.commit()
    service = CampaignService(Repository(conn))
    campaign_id = service.design(project_id, case_ids)
    root = evidence_root or None
    branches = failure_branches or {}
    run_ids: list[str] = []
    for index, (case_id, verdict) in enumerate(zip(case_ids, verdicts), start=1):
        run_id = f"RUN-{campaign_id}-{index:02d}"
        run_ids.append(run_id)
        evidence_dir: str | None = None
        if index not in evidence_absent and root is not None:
            directory = Path(root) / project_id / campaign_id / run_id
            directory.mkdir(parents=True, exist_ok=True)
            evidence_dir = str(directory)
        conn.execute(
            "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status,"
            " exit_code, duration_ms, summary_text, evidence_dir, created_at,"
            " campaign_id, build_sha, verdict, check_results_json, failure_branch)"
            " VALUES (?, ?, ?, 'ui', ?, ?, 1000, '', ?, ?, ?, NULL, ?, '{}', ?)",
            (
                run_id,
                project_id,
                case_id,
                "complete" if verdict == "PASS" else "failed",
                0 if verdict == "PASS" else 1,
                evidence_dir,
                f"2026-12-21T00:0{index // 10}:{index % 10:02d}0Z" if index < 60 else "2026-12-21T00:59:00Z",
                campaign_id,
                verdict,
                branches.get(index),
            ),
        )
    conn.commit()
    return {
        "campaign_id": campaign_id,
        "case_ids": case_ids,
        "run_ids": run_ids,
        "evidence_root": root,
    }


def insert_execution_run(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    project_id: str,
    case_id: str,
    campaign_id: str,
    verdict: str,
    created_at: str,
    evidence_dir: str | None = None,
    failure_branch: str | None = None,
) -> None:
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status,"
        " exit_code, duration_ms, summary_text, evidence_dir, created_at,"
        " campaign_id, build_sha, verdict, check_results_json, failure_branch)"
        " VALUES (?, ?, ?, 'ui', ?, ?, 1000, '', ?, ?, ?, NULL, ?, '{}', ?)",
        (
            run_id,
            project_id,
            case_id,
            "complete" if verdict == "PASS" else "failed",
            0 if verdict == "PASS" else 1,
            evidence_dir,
            created_at,
            campaign_id,
            verdict,
            failure_branch,
        ),
    )


def insert_healing_patch(
    conn: sqlite3.Connection,
    *,
    patch_id: str,
    run_id: str,
    case_id: str,
    confidence: float,
    loop_tier: str = "1",
    approval_status: str = "PENDING_APPROVAL",
) -> None:
    conn.execute(
        "INSERT INTO healing_patches (id, run_id, case_id, confidence, loop_tier,"
        " old_selector, new_selector, unified_diff, approval_status, created_at)"
        " VALUES (?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?)",
        (
            patch_id,
            run_id,
            case_id,
            confidence,
            loop_tier,
            "--- a\n+++ b\n@@\n",
            approval_status,
            "2026-12-21T00:00:00Z",
        ),
    )
    conn.commit()


def seed_usage_row(
    conn: sqlite3.Connection,
    *,
    usage_id: str,
    run_id: str,
    model: str = "gpt-4o-mini",
    tokens_in: int = 1000,
    tokens_out: int = 500,
    latency_ms: int | None = 100,
    created_at: str = "2026-12-21T00:00:00Z",
) -> None:
    conn.execute(
        "INSERT INTO llm_usage (id, run_id, step_key, role, provider_id, model,"
        " prompt_id, prompt_version, tokens_in, tokens_out, tokens_estimated,"
        " latency_ms, fallback_used, status, created_at)"
        " VALUES (?, ?, 'analysis.design', 'test_architect', 'p1', ?, NULL, NULL,"
        " ?, ?, 0, ?, 0, 'OK', ?)",
        (usage_id, run_id, model, tokens_in, tokens_out, latency_ms, created_at),
    )
    conn.commit()


# --------------------------------------------------------------- runtime/LLM


class ScriptedLLM:
    """Minimal offline LLM double for AgentRuntime steps (records every call)."""

    def __init__(
        self,
        replies: list[str] | None = None,
        *,
        supports: bool = True,
        declared: set[str] | frozenset[str] | None = None,
    ) -> None:
        self.replies = list(replies) if replies else ['{"answer": "ok"}']
        self.calls: list[dict[str, Any]] = []
        self.supports_reasoning_effort = supports
        if declared is not None:
            self.supported_efforts = frozenset(declared)

    def _next(self, kwargs: dict[str, Any]) -> Any:
        from app.llm.adapter import LLMReply

        self.calls.append(dict(kwargs))
        content = self.replies[0] if len(self.replies) == 1 else self.replies.pop(0)
        return LLMReply(content=content)

    def complete(self, **kwargs: Any) -> Any:
        return self._next(kwargs)

    def chat(self, **kwargs: Any) -> Any:
        return self._next(kwargs)


def signal_value(record: Any, name: str) -> Any:
    """Read one of the seven signals off a trace record (``record.signals`` or mapping)."""
    signals = getattr(record, "signals", None)
    if signals is None and isinstance(record, dict):
        signals = record.get("signals")
    if signals is None:
        pytest.fail(
            f"reasoning trace record carries no `signals` (wave-1 expected seam); got {record!r}"
        )
    if isinstance(signals, dict):
        if name not in signals:
            pytest.fail(f"trace signals mapping misses {name!r}: {sorted(signals)}")
        return signals[name]
    if hasattr(signals, name):
        return getattr(signals, name)
    pytest.fail(f"trace signals object misses {name!r}: {signals!r}")
