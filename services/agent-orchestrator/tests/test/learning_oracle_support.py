"""Shared helpers for the M-035 Self-Learning wave-1 acceptance oracles (AC-1..AC-20).

Not a test module (the name does not start with ``test_``), so pytest never
collects it. Every production import happens inside a helper: a module the
wave-1 developer has not written yet makes the individual test fail at run
time (expected red), never a pytest collection error.

Seams pinned from ``docs/modules/M-035-self-learning/design/00-design-plan.md``:
``app.learning.{settings,store,guidance,coverage_gap,misunderstanding,recurrent,hooks}``,
``app/api/learning_router.py`` + ``app/api/learning_recurrent_router.py`` mounted
in ``app/api/server.py``, ``learning.enabled`` in ``SHIPPED_SETTING_KEYS``.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import sqlite3
import urllib.request
from pathlib import Path
from typing import Any

import pytest

import usage_oracle_support as usage_support
import work_evaluation_oracle_support as we_support
from usage_oracle_support import Harness
from work_evaluation_oracle_support import (
    AUTH_HEADERS,
    SettingsPut,
    fresh_db,
    insert_execution_run,
    make_app,
    no_network,
    row_counts,
    seed_project,
    setting_spec,
    snapshot_counts,
    table_row,
    table_names,
    column_names,
    error_code,
)

PROJECT_ID = "P-035"
OTHER_PROJECT_ID = "P-035-OTHER"
ENABLED_KEY = "learning.enabled"
CROSS_MODEL_KEY = "evaluation.cross_model.enabled"

#: Frozen F-036 SiteModel fixture values (generator_fixtures.build_site_model(1)).
ENTRY_URL = "https://example.test/"
FLOW_NAME = "flow_00_checkout"
ELEMENT_NAME = "Bước 0 của flow_00_checkout"
NEXT_URL = "https://example.test/flow_00_checkout/p1"
API_PATH = "/api/flow_00_checkout/submit"


def target_ids(element_name: str = ELEMENT_NAME) -> dict[str, str]:
    """The four coverage item ids of the one-element/one-edge fixture model."""
    key = f"{ENTRY_URL}#button:{element_name}"
    return {
        "flow_rule": FLOW_NAME,
        "field_rule": f"{key}#required",
        "edge": f"{ENTRY_URL}>{NEXT_URL}|{key}",
        "api_op": f"POST {API_PATH}",
    }


FIELD_ID = target_ids()["field_rule"]
EDGE_ID = target_ids()["edge"]
API_ID = target_ids()["api_op"]
FLOW_ID = target_ids()["flow_rule"]

#: Secret sentinels, assembled from fragments so repo secret scanners stay quiet.
API_KEY_SENTINEL = "sk-" + "proj-F114SentinelAbCdEf1234567890xyz"
MASKED_API_KEY = "[REDACTED_" + "API_KEY]"

GAP_HOST = "gap.m035.test"
JUDGE_HOST = "judge.m035.test"
INSECURE_HOST = "insecure.m035.test"
FALLBACK_HOST = "fallback.m035.test"

#: Oracle fixture tables the tests seed themselves (raw sentinels live there on
#: purpose). The six SiteModelStore tables are the v2 migration shapes in
#: ``app/storage/migrations.py`` (``_SITE_MODEL_V2``).
SEEDED_INPUT_TABLES = (
    "site_models",
    "pages",
    "elements",
    "flows",
    "flow_edges",
    "api_ops",
    "document_chunks_fts",
    "document_chunks_fts_data",
    "document_chunks_fts_idx",
    "document_chunks_fts_content",
    "document_chunks_fts_docsize",
    "document_chunks_fts_config",
    "test_cases",
    "test_scenarios",
)


__all__ = [
    "API_ID",
    "API_KEY_SENTINEL",
    "API_PATH",
    "AUTH_HEADERS",
    "CROSS_MODEL_KEY",
    "EDGE_ID",
    "ELEMENT_NAME",
    "ENABLED_KEY",
    "ENTRY_URL",
    "FALLBACK_HOST",
    "FIELD_ID",
    "FLOW_ID",
    "FLOW_NAME",
    "FakeFactory",
    "GAP_HOST",
    "Harness",
    "INSECURE_HOST",
    "JUDGE_HOST",
    "MASKED_API_KEY",
    "NEXT_URL",
    "OTHER_PROJECT_ID",
    "PROJECT_ID",
    "SEEDED_INPUT_TABLES",
    "SettingsPut",
    "all_text",
    "binding_map",
    "column_names",
    "enabled_app",
    "error_code",
    "fresh_db",
    "gap_case_payload",
    "gap_reply",
    "guidance_text",
    "harness_env",
    "insert_case",
    "insert_execution_run",
    "insert_repeat_patch",
    "insert_run",
    "judge_json",
    "learning_rows",
    "make_app",
    "make_responder",
    "module",
    "need_attr",
    "need_fn",
    "no_network",
    "row_counts",
    "seed_chunk",
    "seed_evidence",
    "seed_project",
    "seed_site_model",
    "setting_spec",
    "site_model",
    "snapshot_counts",
    "table_names",
    "table_row",
    "target_ids",
]


# --------------------------------------------------------------------- imports


def module(path: str, hint: str = "") -> Any:
    """Import a not-yet-written module lazily; failure is a test failure (red)."""
    try:
        return importlib.import_module(path)
    except Exception as exc:  # noqa: BLE001 - expected red / import diagnostic
        pytest.fail(
            f"module {path!r} is not importable yet (wave-1 expected red): {exc!r}. "
            f"{hint}".strip()
        )


def need_fn(path: str, name: str, hint: str = "") -> Any:
    mod = module(path, hint)
    fn = getattr(mod, name, None)
    if fn is None or not callable(fn):
        pytest.fail(f"{path}.{name} is missing (wave-1 expected red). {hint}".strip())
    return fn


def need_attr(path: str, name: str, hint: str = "") -> Any:
    mod = module(path, hint)
    if not hasattr(mod, name):
        pytest.fail(f"{path}.{name} is missing (wave-1 expected red). {hint}".strip())
    return getattr(mod, name)


# ----------------------------------------------------------------------- LLM


def _json_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def gap_case_payload(
    item_id: str,
    *,
    case_id: str | None = None,
    title: str | None = None,
    objective: str = "Prove the missing requirement",
    assertions: list[dict[str, str]] | None = None,
    requirement_ref: str | None = None,
    test_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One valid ``TestCaseArtifact`` JSON payload covering ``item_id``."""
    return {
        "case_id": case_id or ("GAP-" + _json_sha(item_id)[:10]),
        "title": title or f"Synthesized case for {item_id}",
        "objective": objective,
        "test_type": "functional",
        "priority": "High",
        "steps": [
            {
                "step_no": 1,
                "action": "open the requirement page",
                "input_data": "",
                "expected_result": "the requirement is visible",
            }
        ],
        "requirement_ref": item_id if requirement_ref is None else requirement_ref,
        "assertions": assertions
        if assertions is not None
        else [{"kind": "text", "target": "body", "expected": "the requirement is visible"}],
        "case_key": _json_sha("gap|" + item_id),
        "test_data": test_data or {},
    }


def gap_reply(
    item_id: str,
    *,
    requirement_ref: str | None = None,
    assertions: list[dict[str, str]] | None = None,
    tests_data: dict[str, Any] | None = None,
    test_data: dict[str, Any] | None = None,
    case_id: str | None = None,
) -> str:
    """A ``GapDraftSet`` JSON reply (``{"cases": [TestCaseArtifact]}``)."""
    payload = gap_case_payload(
        item_id,
        case_id=case_id,
        requirement_ref=requirement_ref,
        assertions=assertions,
        test_data=test_data if test_data is not None else tests_data,
    )
    return json.dumps({"cases": [payload]}, ensure_ascii=False)


def gap_reply_cases(items: list[str], **kwargs: Any) -> str:
    cases = [gap_case_payload(item, **kwargs) for item in items]
    return json.dumps({"cases": cases}, ensure_ascii=False)


def judge_json(
    verdict: str = "aligned",
    confidence: float = 0.9,
    *,
    reason: str = "reason-marker-m035",
    hint: str = "",
) -> str:
    """A ``JudgeVerdict`` JSON reply for the F-127 judge schema."""
    return json.dumps(
        {
            "verdict": verdict,
            "confidence": confidence,
            "reason": reason,
            "regeneration_hint": hint,
        },
        ensure_ascii=False,
    )


def make_responder(
    default: str,
    rules: list[tuple[str, Any]] | None = None,
) -> Any:
    """Build a text responder: first matching rule wins; values may be callables/exceptions."""

    def responder(text: str) -> Any:
        for needle, value in rules or []:
            if needle in text:
                if callable(value) and not isinstance(value, type):
                    return value(text)
                return value
        return default

    return responder


class _KeyedLLM:
    """Offline LLM answering by prompt marker and recording every outbound call."""

    def __init__(self, *, provider_id: str, model: str, responder: Any, calls: list) -> None:
        self.provider_id = provider_id
        self.model = model
        self.responder = responder
        self.calls = calls

    def _reply(self, kwargs: dict[str, Any]) -> Any:
        from app.llm.adapter import LLMReply

        record = dict(kwargs)
        self.calls.append(record)
        text = json.dumps(kwargs, ensure_ascii=False, default=str)
        content = self.responder(text)
        if isinstance(content, BaseException):
            raise content
        return LLMReply(content=content)

    def complete(self, **kwargs: Any) -> Any:
        return self._reply(kwargs)

    def chat(self, **kwargs: Any) -> Any:
        return self._reply(kwargs)


class FakeFactory:
    """Pinned factory seam: resolve_binding(role) + runtime_for(role, ...)."""

    def __init__(
        self,
        settings: Any,
        models: dict[str, str],
        *,
        default_reply: str = '{"cases": []}',
        rules: list[tuple[str, Any]] | None = None,
        responder: Any = None,
    ) -> None:
        from app.llm.binding_resolver import ModelNotConfigured

        self.settings = settings
        self.models = dict(models)
        self.default_reply = default_reply
        self.rules = list(rules or [])
        self.responder = responder or make_responder(default_reply, self.rules)
        self.calls: list[dict[str, Any]] = []
        self.runtime_calls: list[dict[str, Any]] = []
        self.resolve_calls: list[str] = []
        self._not_configured = ModelNotConfigured

    def _model_for(self, role: str) -> str:
        model = self.models.get(role)
        if not isinstance(model, str) or not model:
            raise self._not_configured(
                role, "no binding is configured", code="binding_unbound"
            )
        return model

    def resolve_binding(self, role: str) -> Any:
        from types import SimpleNamespace

        self.resolve_calls.append(role)
        return SimpleNamespace(model=self._model_for(role), provider_id="fake-provider")

    def runtime_for(
        self,
        role: str,
        *,
        project_id: str | None = None,
        run_id: str | None = None,
        **kwargs: Any,
    ) -> Any:
        from app.agents.runtime import AgentRuntime

        model = self._model_for(role)
        llm = _KeyedLLM(
            provider_id="fake-provider",
            model=model,
            responder=self.responder,
            calls=self.calls,
        )
        self.runtime_calls.append({"role": role, "project_id": project_id, "run_id": run_id})
        return AgentRuntime(
            llm,
            settings=self.settings,
            project_id=project_id,
            run_id=run_id,
            role=role,
        )

    def call_texts(self) -> list[str]:
        return [json.dumps(call, ensure_ascii=False, default=str) for call in self.calls]


# ------------------------------------------------------------------- storage


def seed_chunk(
    conn: sqlite3.Connection,
    *,
    chunk_id: str,
    content: str,
    project_id: str = PROJECT_ID,
    section_path: str = "Requirements/Test",
) -> None:
    conn.execute(
        "INSERT INTO document_chunks_fts (chunk_id, project_id, section_path, content)"
        " VALUES (?, ?, ?, ?)",
        (chunk_id, project_id, section_path, content),
    )
    conn.commit()


def insert_case(
    conn: sqlite3.Connection,
    *,
    case_id: str,
    title: str,
    project_id: str = PROJECT_ID,
    objective: str = "verify the requirement",
    steps: list[dict[str, Any]] | None = None,
    review_flag: str = "VERIFIED",
    updated_at: str = "2026-12-22T00:00:00Z",
    payload_extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Insert one ``test_cases`` row with its story/scenario parents (F-127 helper)."""
    story_id = f"story-{project_id}-{case_id}"
    scenario_id = f"scn-{case_id}"
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, description,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (story_id, project_id, case_id, f"Story {case_id}", "", updated_at),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, description,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (scenario_id, story_id, scenario_id, f"Scenario {case_id}", "", updated_at),
    )
    payload: dict[str, Any] = {
        "title": title,
        "objective": objective,
        "steps": steps if steps is not None else [],
        "review_flag": review_flag,
    }
    if payload_extra:
        payload.update(payload_extra)
    payload_text = json.dumps(payload)
    conn.execute(
        "INSERT OR REPLACE INTO test_cases (id, scenario_id, code, title, objective,"
        " test_type, priority, binding_status, review_flag, payload_json, script_path,"
        " last_run_status, heal_confidence, updated_at)"
        " VALUES (?, ?, ?, ?, ?, 'ui', 'P1', 'UNBOUND', ?, ?, NULL, 'PENDING', NULL, ?)",
        (
            case_id,
            scenario_id,
            case_id,
            title,
            objective,
            review_flag,
            payload_text,
            updated_at,
        ),
    )
    conn.commit()
    return {
        "id": case_id,
        "scenario_id": scenario_id,
        "code": case_id,
        "title": title,
        "objective": objective,
        "review_flag": review_flag,
        "payload_json": payload_text,
        "updated_at": updated_at,
    }


def case_row(conn: sqlite3.Connection, case_id: str) -> dict[str, Any]:
    row = table_row(conn, "test_cases", "id = ?", (case_id,))
    assert row is not None, f"test case {case_id!r} is missing"
    return row


def site_model(project_id: str = PROJECT_ID, *, kind: str = "main", secret_name: str | None = None) -> dict[str, Any]:
    """A valid SiteModel in the ``SiteModelStore.load()`` shape.

    ``main``     : 1 element(required) + 1 flow + 1 edge + 1 api_op -> 3 MISSING rows.
    ``closed``   : 1 element(required) + 1 flow (PARTIAL)             -> 1 row to cover.
    ``no_targets``: 1 unconstrained element, no flow/edge/api_op      -> 0 rows.
    """
    from generator_fixtures import build_site_model

    model = build_site_model(1)
    model["id"] = f"site-{project_id}-{kind}"
    model["project_id"] = project_id
    model["site_hash"] = f"site-hash-{project_id}-{kind}"
    if kind == "main":
        model["elements"] = model["elements"][:1]
        model["flow_edges"] = model["flow_edges"][:1]
        model["api_ops"] = model["api_ops"][:1]
    elif kind == "closed":
        model["elements"] = model["elements"][:1]
        model["flow_edges"] = []
        model["api_ops"] = []
    elif kind == "no_targets":
        element = dict(model["elements"][0])
        element.update(
            {
                "required": False,
                "pattern": None,
                "maxlength": None,
                "input_type": None,
                "options": None,
            }
        )
        model["elements"] = [element]
        model["flows"] = []
        model["flow_edges"] = []
        model["api_ops"] = []
    else:  # pragma: no cover - oracle misuse
        raise ValueError(f"unknown site model kind {kind!r}")
    if secret_name is not None:
        model["elements"][0]["name"] = secret_name
        for edge in model["flow_edges"]:
            edge["trigger"]["name"] = secret_name
    return model


def seed_site_model(conn: sqlite3.Connection, model: dict[str, Any]) -> dict[str, Any]:
    from app.explorer.store import SiteModelStore

    SiteModelStore(conn).save(model)
    conn.commit()
    return model


def insert_run(
    conn: sqlite3.Connection,
    run_id: str,
    case_id: str,
    *,
    project_id: str = PROJECT_ID,
    created_at: str = "2026-12-22T00:01:00Z",
    evidence_dir: str = "",
    verdict: str = "FAIL",
    status: str = "failed",
) -> None:
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, exit_code,"
        " duration_ms, summary_text, evidence_dir, created_at, verdict)"
        " VALUES (?, ?, ?, 'playwright', ?, 1, 5, 'AssertionError: expected', ?, ?, ?)",
        (run_id, project_id, case_id, status, evidence_dir, created_at, verdict),
    )
    conn.commit()


def seed_evidence(directory: Path, filename: str = "runner_log.txt", text: str = "evidence log\n") -> dict[str, str]:
    """Write one evidence file and return the F-119 evidence_ref shape."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    target.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    return {"file": filename, "sha256": digest}


def insert_repeat_patch(
    conn: sqlite3.Connection,
    *,
    patch_id: str,
    run_id: str,
    case_id: str,
    kind: str,
    signature: str,
    target: str,
    evidence_refs: list[Any],
    approval_status: str = "PENDING_APPROVAL",
    confidence: float = 0.9,
) -> dict[str, Any]:
    """Insert an F-119 repeat:v1 healing patch row (same envelope keys as F-119)."""
    envelope = {
        "kind": kind,
        "signature": signature,
        "evidence_refs": evidence_refs,
    }
    selector = "repeat:v1:" + json.dumps(
        envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    conn.execute(
        "INSERT INTO healing_patches (id, run_id, case_id, confidence, loop_tier,"
        " old_selector, new_selector, unified_diff, approval_status, created_at)"
        " VALUES (?, ?, ?, ?, '1', ?, ?, ?, ?, ?)",
        (
            patch_id,
            run_id,
            case_id,
            confidence,
            target,
            selector,
            "--- a/case\n+++ b/case\n@@\n",
            approval_status,
            "2026-12-22T00:02:00Z",
        ),
    )
    conn.commit()
    return {
        "patch_id": patch_id,
        "run_id": run_id,
        "case_id": case_id,
        "patch_kind": kind,
        "failure_signature": signature,
        "target": target,
        "evidence_refs": list(evidence_refs),
    }


def learning_rows(
    conn: sqlite3.Connection,
    project_id: str | None = None,
    *,
    source_kind: str | None = None,
    active_only: bool = True,
) -> list[dict[str, Any]]:
    sql = "SELECT * FROM project_memories"
    clauses: list[str] = []
    params: list[Any] = []
    if project_id is not None:
        clauses.append("project_id = ?")
        params.append(project_id)
    if source_kind is not None:
        clauses.append("source_kind = ?")
        params.append(source_kind)
    if active_only:
        clauses.append("status = 'active'")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at ASC, id ASC"
    cursor = conn.execute(sql, tuple(params))
    keys = [desc[0] for desc in cursor.description]
    return [dict(zip(keys, tuple(row))) for row in cursor.fetchall()]


def parse_provenance(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("provenance_json")
    if isinstance(raw, (dict, list)):
        value = raw
    else:
        try:
            value = json.loads(raw or "null")
        except Exception:  # noqa: BLE001
            value = None
    return value if isinstance(value, dict) else {}


def flatten_values(obj: Any) -> list[Any]:
    out: list[Any] = []
    if isinstance(obj, dict):
        for value in obj.values():
            out.extend(flatten_values(value))
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            out.extend(flatten_values(value))
    else:
        out.append(obj)
    return out


def binding_map(
    provider_id: str,
    *,
    generator_model: str = "gpt-4o-mini",
    evaluator_model: str = "gpt-4o",
) -> dict[str, Any]:
    return {
        "test_architect": {
            "provider_id": provider_id,
            "model": generator_model,
            "max_tokens": None,
            "fallback": None,
        },
        "optimizer": {
            "provider_id": provider_id,
            "model": evaluator_model,
            "max_tokens": None,
            "fallback": None,
        },
        "analyzer": None,
        "runner_healer": None,
        "orchestrator": None,
    }


def all_text(conn: sqlite3.Connection, *, skip: tuple[str, ...] = ()) -> str:
    parts: list[str] = []
    for table in sorted(table_names(conn)):
        if table in skip:
            continue
        try:
            cursor = conn.execute(f'SELECT * FROM "{table}"')
        except sqlite3.Error:
            continue
        for row in cursor.fetchall():
            for value in tuple(row):
                if value is not None:
                    parts.append(f"{table}={value}")
    return "\n".join(parts)


def guidance_text() -> str:
    """Exact guidance header the design pins (``## Learned guidance``)."""
    return "## Learned guidance"


# ------------------------------------------------------------------- apps


def enabled_app(
    conn: sqlite3.Connection,
    *,
    cross_model: bool = False,
    enable: bool = True,
) -> tuple[Any, Any, Any]:
    """Shipped app + authenticated client + settings manager, learning enabled."""
    from fastapi.testclient import TestClient

    from app.api import server

    app = server.create_app(
        connection=conn, token=we_support.TOKEN, settings_keys=server.SHIPPED_SETTING_KEYS
    )
    client = TestClient(app, headers=AUTH_HEADERS)
    if enable:
        resp = SettingsPut(client).ok(ENABLED_KEY, True, scope="global")
        assert resp.status_code == 200, resp.text[:300]
    if enable and cross_model:
        resp = SettingsPut(client).ok(CROSS_MODEL_KEY, True, scope="global")
        assert resp.status_code == 200, resp.text[:300]
    return app, client, app.state.settings


def harness_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str = "m035.sqlite",
) -> Harness:
    """A fresh shipped-key app harness with a scripted provider network."""
    monkeypatch.setenv(usage_support.ENV_SECRET_NAME, usage_support.RAW_SECRET)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: None)
    target = tmp_path / name if name else tmp_path
    target.mkdir(parents=True, exist_ok=True)
    harness = Harness(target, keys=None)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    return harness
