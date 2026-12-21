"""Shared fixtures/helpers for the M-028 Agent Profiles & Role Catalog oracles (wave 1).

Not a test module (its name does not start with ``test_``). Everything here is
stdlib + pytest only: a temp SQLite workspace on the shipped v7 schema, an
auth'd FastAPI client, a CAS-carrying settings PUT wrapper, a recording LLM
client and a fake ``urlopen`` transport that records outbound request bodies.

Oracle contract pinned from ``ba/00-lean-spec.md`` and
``design/00-design-plan.md`` (Seams & contracts):

- modules: ``app.agents.catalog``, ``app.agents.profiles``, ``app.agents.prompts``,
  ``app.api.agents_router`` (all shipped through ``SHIPPED_SETTING_KEYS``);
- settings keys: ``agents.profiles`` and ``agents.prompts`` (object, default ``{}``,
  non-secret);
- routes: ``GET /agents/roles``, ``GET|PUT /agents/profiles`` behind the single
  settings token gate (401 before any read/write).
"""
from __future__ import annotations

import json
import sqlite3
import urllib.request
from pathlib import Path
from typing import Any

import pytest

TOKEN = "m028-oracle-token-7c1f"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
PROJECT_ID = "P-M028"
WORKSPACE_PATH = "d:/ws/M028"
OTHER_PROJECT_ID = "P-M028-B"
OTHER_WORKSPACE_PATH = "d:/ws/M028-b"
SAME_WORKSPACE_PROJECT_ID = "P-M028-C"

ENV_REF = "env://QA_STUDIO_M028"
RAW_SECRET = "sk-qaoracle-m028-6e1f0c2a"

LLM_ROLES = ("test_architect", "optimizer")
ALL_ROLES = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")
DETERMINISTIC_ROLES = ("analyzer", "runner_healer", "orchestrator")
ALIAS_ROLE = "browser_coder"

PROFILES_KEY = "agents.profiles"
PROMPTS_KEY = "agents.prompts"

#: Byte-identical goldens of the two shipped system prompts, copied verbatim from
#: ``app/agents/test_architect.py::_SYSTEM_PROMPT`` and
#: ``app/browser/browser_coder.py::SYSTEM_PROMPT`` before M-028 extracted them.
GOLDEN_TEST_ARCHITECT_PROMPT = (
    "You are TestArchitectAgent: an ISO/IEEE 29119 test designer. Respond with "
    "ONLY one JSON object matching the SOP artifact schema: "
    '{"sop_version": str, "project_id": str, "stories": [{"story_id": str, '
    '"title": str, "description": str|null, "scenarios": [{"scenario_id": str, '
    '"title": str, "description": str|null, "test_cases": [{"case_id": str, '
    '"title": str, "objective": str, "test_type": "functional"|"negative"|'
    '"boundary"|"security"|"integration"|"regression", "priority": '
    '"Critical"|"High"|"Medium"|"Low", "preconditions": [str], "test_data": {}, '
    '"steps": [{"step_no": int, "action": str, "input_data": any, '
    '"expected_result": str}], "postconditions": [str]}]}]}]}. Every case_id '
    "must be unique. No prose outside the JSON."
)

GOLDEN_OPTIMIZER_PROMPT = (
    "You are the BrowserCoder of an AI test studio. You receive the accessibility "
    "tree of one page (compact form, stable refs like [e1]) and the steps of one "
    "test case. Return JSON only: for every step, the ref of the element it acts "
    "on, that element's role and name copied from the tree, and the locator to "
    "use, chosen by priority role > test_id > label > placeholder. Put a step in "
    "\"missing\" when no element in the tree can carry it. Never invent a ref that "
    "is not in the tree, never write HTML."
)

GOLDEN_BY_ROLE: dict[str, str] = {
    "test_architect": GOLDEN_TEST_ARCHITECT_PROMPT,
    "optimizer": GOLDEN_OPTIMIZER_PROMPT,
}

BUILTIN = Path(__file__).resolve().parents[2] / "app" / "extensions" / "builtin"


# ------------------------------------------------------------------ seams


def need_module(name: str) -> Any:
    """Import an M-028 module; fail clearly (expected red) while it is absent."""
    import importlib

    try:
        return importlib.import_module(name)
    except ModuleNotFoundError:
        pytest.fail(f"{name} is not implemented yet (M-028 wave-1 red oracle)", pytrace=False)


def fresh_db(
    tmp_path: Path,
    *,
    projects: tuple[tuple[str, str], ...] = ((PROJECT_ID, WORKSPACE_PATH),),
) -> sqlite3.Connection:
    from app.storage import initialize_schema, migrations, open_connection

    conn = open_connection(tmp_path / "m028.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    for pid, workspace in projects:
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
            " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', ?)",
            (pid, pid, workspace),
        )
    conn.commit()
    return conn


def make_app(conn: sqlite3.Connection, *, keys: str = "shipped"):
    """Build the shipped app (or the bare ``DEFAULT_SETTING_KEYS == ()`` app)."""
    from fastapi.testclient import TestClient

    from app.api import server

    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else None
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app, headers=HEADERS)


def error_code(resp: Any) -> str | None:
    try:
        body = resp.json()
    except Exception:
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        return detail.get("code")
    if isinstance(body, dict):
        return body.get("code")
    return None


def row_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(app_settings rows, app_settings_audit rows) — the no-write oracle."""
    settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
    audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
    return int(settings), int(audit)


# ------------------------------------------------------------------ settings / models clients


class SettingsPut:
    """PUT /settings/{key} wrapper that carries the CAS revision of its own writes."""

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

    def ok(self, key: str, value: Any, *, scope: str = "global", scope_id: str = "") -> Any:
        resp = self.put(key, value, scope=scope, scope_id=scope_id)
        assert resp.status_code == 200, f"PUT /settings/{key} -> {resp.status_code}: {resp.text[:400]}"
        return resp


def provider_record(*, enabled: bool = True, base_url: str = "https://api.example.com/v1") -> dict[str, Any]:
    return {
        "kind": "openai",
        "name": "Oracle provider",
        "base_url": base_url,
        "model": "gpt-4o-mini",
        "secret_ref": ENV_REF,
        "timeout": 60,
        "retry": 0,
        "headers": {},
        "enabled": enabled,
    }


def put_provider(client: Any, ident: str = "p1", *, enabled: bool = True, if_revision: int = 0):
    return client.put(
        f"/models/providers/{ident}",
        json={**provider_record(enabled=enabled), "if_revision": if_revision},
    )


def binding_record(
    provider_id: str = "p1",
    *,
    model: str = "gpt-4o-mini",
    max_tokens: int | None = None,
    fallback: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {"provider_id": provider_id, "model": model}
    if max_tokens is not None:
        entry["max_tokens"] = max_tokens
    if fallback is not None:
        entry["fallback"] = fallback
    return entry


def put_bindings(client: Any, bindings: dict[str, Any], *, if_revision: int = 0):
    return client.put("/models/bindings", json={"bindings": bindings, "if_revision": if_revision})


def seed_llm(client: Any, *, roles: tuple[str, ...] = LLM_ROLES, max_tokens: int = 2048) -> None:
    """One enabled provider + bindings for ``roles`` (fresh models keys start at rev 0)."""
    ok = put_provider(client, "p1", if_revision=0)
    assert ok.status_code == 200, f"PUT provider -> {ok.status_code}: {ok.text[:400]}"
    bindings = {role: binding_record("p1", max_tokens=max_tokens) for role in roles}
    resp = put_bindings(client, bindings, if_revision=0)
    assert resp.status_code == 200, f"PUT /models/bindings -> {resp.status_code}: {resp.text[:400]}"


# ------------------------------------------------------------------ profiles routes


def profile_entry(role: str, **fields: Any) -> dict[str, Any]:
    base = {"prompt_id": role, "prompt_version": "1"}
    base.update(fields)
    return base


def get_profiles(client: Any, *, scope: str = "global", scope_id: str = ""):
    return client.get("/agents/profiles", params={"scope": scope, "scope_id": scope_id})


def put_profiles(
    client: Any,
    profiles: dict[str, Any],
    *,
    scope: str = "global",
    scope_id: str = "",
    if_revision: int | None = None,
    extra: dict[str, Any] | None = None,
):
    body: dict[str, Any] = {"profiles": profiles, "scope": scope, "scope_id": scope_id}
    if if_revision is not None:
        body["if_revision"] = if_revision
    if extra:
        body.update(extra)
    return client.put("/agents/profiles", json=body)


def revision_of(body: Any, default: int = 0) -> int:
    if isinstance(body, dict) and isinstance(body.get("revision"), int) and not isinstance(body.get("revision"), bool):
        return int(body["revision"])
    return default


# ------------------------------------------------------------------ runtime / LLM doubles


def skill_prompt(filename: str) -> str:
    data = json.loads((BUILTIN / "skills" / filename).read_text(encoding="utf-8"))
    return str(data["prompt"])


def builtin_report() -> Any:
    from app.extensions.loader import load_extensions

    return load_extensions(BUILTIN)


class RecordingLLM:
    """Scripted LLM client: records every complete()/chat() kwargs and returns fixed JSON."""

    supports_reasoning_effort = False

    def __init__(self, reply: str = '{"ok": true}', *, replies: list[Any] | None = None) -> None:
        self.reply = reply
        self.replies = list(replies or [])
        self.calls: list[dict[str, Any]] = []

    def complete(self, **kwargs: Any) -> Any:
        from app.llm.adapter import LLMReply

        self.calls.append(dict(kwargs))
        if self.replies:
            nxt = self.replies.pop(0)
            return nxt if isinstance(nxt, LLMReply) else LLMReply(content=str(nxt))
        return LLMReply(content=self.reply)

    def chat(self, **kwargs: Any) -> Any:
        return self.complete(**kwargs)


def temperature_of(call: dict[str, Any]) -> float:
    """The temperature the step sent; an absent optional value means the 0.0 default."""
    raw = call.get("temperature")
    return 0.0 if raw is None else float(raw)


class _FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


def capture_wire(monkeypatch: pytest.MonkeyPatch, content: str = '{"ok": true}'):
    """Replace ``urllib.request.urlopen`` (the M-004 transport seam) and record bodies."""
    calls: list[dict[str, Any]] = []

    def fake_urlopen(request: Any, timeout: float | None = None) -> _FakeResponse:
        raw = request.data if hasattr(request, "data") else None
        if raw:
            try:
                calls.append(json.loads(raw.decode("utf-8")))
            except Exception:
                calls.append({"raw": raw.decode("utf-8", "replace")})
        return _FakeResponse({"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return calls


def system_text_of(payload: dict[str, Any]) -> str:
    for message in payload.get("messages") or []:
        if isinstance(message, dict) and message.get("role") == "system":
            return str(message.get("content") or "")
    return ""


def find_nested_keys(obj: Any, names: set[str]) -> dict[str, Any]:
    """Collect the first value found for each key name anywhere inside a JSON tree."""
    found: dict[str, Any] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in names and key not in found and not isinstance(value, (dict, list)):
                    found[key] = value
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    return found
