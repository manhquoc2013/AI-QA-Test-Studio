"""Phase-1 GĐ1 end-to-end: TestArchitect (chat + long-document) and AgentRuntime hooks.

Real seams only: ScriptedLLM (offline), AgentRuntime, TestArchitect, Repository
and a temp SQLite with the §4.1 schema. No network, no AutoGen.
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import re
import subprocess
import sys
import tomllib
import urllib.error
from email.message import Message
from math import ceil
from pathlib import Path

import pytest

from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.agents.test_architect import MAX_BATCHES, SHORT_CHAT_THRESHOLD, TestArchitect
from app.ingestion import chunker
from app.llm.adapter import LLMError, OpenAICompatibleClient, ScriptedLLM
from app.repository.repo import Repository
from app.schemas.sop_models import SopArtifact
from app.security.secret_masker import (
    API_KEY as API_KEY_PLACEHOLDER,
    CONN_STR as CONN_PLACEHOLDER,
    JWT as JWT_PLACEHOLDER,
    PASSWORD as PASSWORD_PLACEHOLDER,
)
from app.security.secret_masker import mask as mask_text
from app.storage import initialize_schema, open_connection

NOW = "2026-11-30T00:00:00Z"


def _case(case_id: str) -> dict:
    return {
        "case_id": case_id,
        "title": f"Case {case_id}",
        "objective": f"Verify {case_id}",
        "test_type": "functional",
        "priority": "High",
        "preconditions": [],
        "test_data": {},
        "steps": [
            {"step_no": 1, "action": "Act", "input_data": "", "expected_result": "Ok"}
        ],
        "postconditions": [],
    }


def _artifact_json(
    project_id: str,
    codes: list[str],
    story_id: str = "ST-1",
    scenario_id: str = "SC-1",
) -> str:
    return json.dumps(
        {
            "sop_version": "1.0",
            "project_id": project_id,
            "stories": [
                {
                    "story_id": story_id,
                    "title": "Story",
                    "scenarios": [
                        {
                            "scenario_id": scenario_id,
                            "title": "Scenario",
                            "test_cases": [_case(code) for code in codes],
                        }
                    ],
                }
            ],
        }
    )


def _db(tmp_path, name: str = "t.db", project_id: str = "P1"):
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, project_id, NOW, NOW),
    )
    conn.commit()
    return conn


def _flags(artifact: SopArtifact) -> set[str]:
    return {
        case.review_flag
        for story in artifact.stories
        for scenario in story.scenarios
        for case in scenario.test_cases
    }


# --- end-to-end chat -------------------------------------------------------


def test_generate_from_chat_short_flags_assumptions_and_persists(tmp_path):
    conn = _db(tmp_path)
    repo = Repository(conn)
    try:
        llm = ScriptedLLM(
            [_artifact_json("P1", ["TC-CHAT-001", "TC-CHAT-002", "TC-CHAT-003"])]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        text = "Login OTP wrong 5 times locks account for 15 minutes"
        assert len(text) < 120  # non-vacuous: this is the short-chat path
        artifact = architect.generate_from_chat("P1", text)
        assert _flags(artifact) == {"ASSUMPTION_NEEDS_REVIEW"}
        assert len(llm.calls) == 1
        rows = conn.execute("SELECT id FROM test_cases ORDER BY id").fetchall()
        assert [row[0] for row in rows] == ["TC-CHAT-001", "TC-CHAT-002", "TC-CHAT-003"]
        # the flag is persisted, not just returned
        tree = repo.load_tree("P1")
        persisted_flags = {
            case["review_flag"]
            for story in tree["stories"]
            for scenario in story["scenarios"]
            for case in scenario["cases"]
        }
        assert persisted_flags == {"ASSUMPTION_NEEDS_REVIEW"}
    finally:
        repo.close()
        conn.close()


def _case_map(artifact: SopArtifact) -> dict[str, dict[str, str]]:
    """case_id → the §4.3 state fields a caller must see (AC-18)."""
    return {
        case.case_id: {
            "review_flag": case.review_flag,
            "binding_status": case.binding_status,
        }
        for story in artifact.stories
        for scenario in story.scenarios
        for case in scenario.test_cases
    }


def test_generate_from_chat_long_keeps_model_flags_and_pins_tenant(tmp_path):
    """AC-18: one model step, one tree, model flags kept, UNBOUND, tenant pinned, persisted."""
    conn = _db(tmp_path)
    repo = Repository(conn)
    try:
        payload = json.loads(_artifact_json("PX", ["TC-LONG-001", "TC-LONG-002"]))
        payload["stories"][0]["scenarios"][0]["test_cases"][0]["review_flag"] = (
            "ASSUMPTION_NEEDS_REVIEW"  # the model's own verdict, not ours
        )
        llm = ScriptedLLM([json.dumps(payload)])
        architect = TestArchitect(AgentRuntime(llm), repo)
        text = (
            "Users log in with email and password; the session expires after 30 "
            "minutes of inactivity and the refresh token rotates every 15 minutes "
            "with one-time use."
        )
        assert len(text) >= SHORT_CHAT_THRESHOLD  # non-vacuous: this is the long-chat path
        artifact = architect.generate_from_chat("P1", text)
        assert len(llm.calls) == 1  # one model step produces the tree
        assert artifact.project_id == "P1"  # never trust a project_id the model invented
        assert [story.story_id for story in artifact.stories] == ["ST-1"]  # one tree
        assert _case_map(artifact) == {
            "TC-LONG-001": {
                "review_flag": "ASSUMPTION_NEEDS_REVIEW",
                "binding_status": "UNBOUND",
            },
            "TC-LONG-002": {"review_flag": "VERIFIED", "binding_status": "UNBOUND"},
        }
        # persisted before the caller relies on the tree (read back from SQLite)
        stored = conn.execute(
            "SELECT id, review_flag, binding_status FROM test_cases ORDER BY id"
        ).fetchall()
        assert [tuple(row) for row in stored] == [
            ("TC-LONG-001", "ASSUMPTION_NEEDS_REVIEW", "UNBOUND"),
            ("TC-LONG-002", "VERIFIED", "UNBOUND"),
        ]
        assert repo.load_tree("P1")["stories"][0]["scenarios"][0]["cases"]
        # nothing was written under the tenant the model invented
        assert conn.execute("SELECT COUNT(*) FROM projects WHERE id = 'PX'").fetchone()[0] == 0
    finally:
        repo.close()
        conn.close()


# --- end-to-end long document ----------------------------------------------


def test_generate_from_document_batches_over_40_cases_with_unique_codes(tmp_path):
    conn = _db(tmp_path, name="doc.db", project_id="P2")
    repo = Repository(conn)
    try:
        codes = [f"TC-DOC-{i:03d}" for i in range(1, 49)]  # 48 > 40 (§12 checklist)
        llm = ScriptedLLM(
            [
                _artifact_json("P2", codes[0:20], "ST-D0", "SC-D0"),
                _artifact_json("P2", codes[20:40], "ST-D1", "SC-D1"),
                _artifact_json("P2", codes[40:48], "ST-D2", "SC-D2"),  # partial → end
            ]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        doc = "Checkout requirement: cart, coupons, payment, shipping. " * 30
        batches = architect.generate_from_document("P2", "Checkout Spec", doc)
        assert len(batches) == 3
        users = [call["user"] for call in llm.calls]
        assert "batch_index: 0" in users[0]
        # D-04: next-batch prompt carries batch_index + generated_case_codes
        assert "batch_index: 1" in users[1] and "TC-DOC-001" in users[1]
        assert "batch_index: 2" in users[2]
        assert "TC-DOC-001" in users[2] and "TC-DOC-020" in users[2]
        rows = conn.execute(
            "SELECT id, binding_status FROM test_cases ORDER BY id"
        ).fetchall()
        ids = [row[0] for row in rows]
        assert len(ids) == 48
        assert len(set(ids)) == 48  # no repeated TC-xxx (D-04)
        assert ids == codes
        assert all(status == "UNBOUND" for _, status in rows)  # §11 GĐ1
    finally:
        repo.close()
        conn.close()


def test_generate_from_document_drops_duplicate_codes_from_next_batch(tmp_path):
    conn = _db(tmp_path, name="dedup.db", project_id="P2")
    repo = Repository(conn)
    try:
        codes = [f"TC-DUP-{i:03d}" for i in range(1, 26)]
        llm = ScriptedLLM(
            [
                _artifact_json("P2", codes[0:20], "ST-U0", "SC-U0"),
                _artifact_json("P2", codes[17:24], "ST-U1", "SC-U1"),  # 018–020 repeat
            ]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        batches = architect.generate_from_document("P2", "Dedup Spec", "req " * 50)
        assert len(batches) == 2  # only 4 new cases (021–024) < target → loop ends
        rows = conn.execute("SELECT id FROM test_cases ORDER BY id").fetchall()
        ids = [row[0] for row in rows]
        assert ids == codes[:24]  # TC-DUP-025 never generated; no repeats persisted
        assert len(ids) == len(set(ids)) == 24
    finally:
        repo.close()
        conn.close()


# --- AgentRuntime hooks (D-05, D-04) ----------------------------------------


def test_runtime_pre_call_masks_secrets_before_llm():
    """AC-1: both prompt sides reach the adapter masked, one placeholder per secret kind.

    system carries an API key; user carries a password pair, a 3-part JWT and a
    connection string. Every raw literal must be gone, its §7.1 placeholder must
    sit where it was, and benign prose must survive. Secrets are assembled from
    fragments (so the secret scanner does not read them as hardcoded credentials)
    and the expected placeholders come from the masker's own constants.
    """
    raw_key = "sk-" + "live" + "-abcdefghijklmnopqrstuvwx"
    raw_password = "hunter2-" + "s3cret"
    raw_jwt = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        ".eyJzdWIiOiIxMjM0NTY3ODkwIn0"
        ".dQw4w9WgXcQ"
    )
    raw_conn = "postgres" + "://qa_user:" + "pa55w0rd" + "@db.internal:5432/appdb"
    llm = ScriptedLLM([_artifact_json("PX", ["TC-MASK-001"])])
    runtime = AgentRuntime(llm)
    result = runtime.run_step(
        "mask-step",
        system=f"authenticate with {raw_key} before calling the model",
        user=f"password={raw_password}, jwt {raw_jwt}, database {raw_conn}",
        schema=SopArtifact,
    )
    assert isinstance(result, SopArtifact)
    sent = llm.calls[0]
    # system side: the key is replaced, the raw literal is gone, prose survives
    assert API_KEY_PLACEHOLDER in sent["system"]
    assert raw_key not in sent["system"]
    assert "authenticate with" in sent["system"]
    assert "before calling the model" in sent["system"]
    # user side: one placeholder per kind, no raw secret of any kind
    assert PASSWORD_PLACEHOLDER in sent["user"]
    assert JWT_PLACEHOLDER in sent["user"]
    assert CONN_PLACEHOLDER in sent["user"]
    assert raw_password not in sent["user"]
    assert raw_jwt not in sent["user"]
    assert "pa55w0rd" not in sent["user"]
    assert "db.internal" not in sent["user"]


def test_runtime_retry_suffix_is_masked_before_llm():
    """AC-7: the retry prompt (masked user + schema error text) carries no raw secret.

    The schema error is a Pydantic ValidationError whose `input_value` echoes an API key;
    runtime.py:129 masks `masked_user + _retry_suffix(errors)`, so only the placeholder
    may reach the adapter.
    """
    raw_key = "sk-" + "proj" + "-" + "abcdefghijklmnopqrstuvwx"
    bad = json.dumps({"sop_version": "1.0", "project_id": "PX", "stories": raw_key})
    llm = ScriptedLLM([bad, bad, bad])
    runtime = AgentRuntime(llm, max_retries=2)
    with pytest.raises(StepFailed):
        runtime.run_step("retry-mask", system="sys", user="usr", schema=SopArtifact)
    assert len(llm.calls) >= 2, "the step must retry at least once"
    retry_user = llm.calls[1]["user"]
    assert "[RETRY]" in retry_user
    assert raw_key not in retry_user, "the raw key reached the adapter on the retry"
    assert "[REDACTED_API_KEY]" in retry_user


def test_generate_from_document_stops_at_max_batches_and_emits_progress(tmp_path):
    """AC-19: the loop stops at `max_batches` and emits one progress event per batch."""
    conn = _db(tmp_path, name="cap.db", project_id="P2")
    repo = Repository(conn)
    try:
        codes = [f"TC-CAP-{i:03d}" for i in range(1, 61)]
        llm = ScriptedLLM(
            [
                _artifact_json("P2", codes[0:20], "ST-C0", "SC-C0"),
                _artifact_json("P2", codes[20:40], "ST-C1", "SC-C1"),
                _artifact_json("P2", codes[40:60], "ST-C2", "SC-C2"),
            ]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        events: list[dict] = []
        doc = "Checkout requirement: cart, coupons, payment, shipping. " * 30
        batches = architect.generate_from_document(
            "P2", "Checkout Spec", doc, max_batches=2, on_progress=events.append
        )
        assert len(batches) == 2, "the loop must stop at max_batches"
        assert len(llm.calls) == 2, "no third LLM call after the cap"
        assert len(events) == 2, "one progress event per batch"
        assert [event["batch_index"] for event in events] == [0, 1]
        assert [event["cases"] for event in events] == [20, 20]
        # each completed batch is persisted before the next one runs (§3:38)
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 40
        assert conn.execute("SELECT COUNT(*) FROM test_stories").fetchone()[0] == 2
    finally:
        repo.close()
        conn.close()


def test_runtime_post_call_retries_with_schema_error_then_succeeds():
    llm = ScriptedLLM(
        [
            json.dumps({"project_id": "PX"}),  # missing required sop_version
            _artifact_json("PX", ["TC-RETRY-001"]),
        ]
    )
    runtime = AgentRuntime(llm, max_retries=2)
    result = runtime.run_step("retry-step", system="sys", user="usr", schema=SopArtifact)
    assert len(result.stories) == 1
    assert len(llm.calls) == 2  # initial + 1 retry
    retry_user = llm.calls[1]["user"]
    assert "[RETRY]" in retry_user  # D-05: the retry carries the error
    assert "sop_version" in retry_user
    assert runtime.records[-1].status == "SUCCEEDED"
    assert runtime.records[-1].attempts == 2


def test_runtime_step_failed_after_retries_exhausted():
    llm = ScriptedLLM(
        [
            "this is not json",
            json.dumps({"sop_version": 123, "project_id": "PX", "stories": []}),
            json.dumps({"project_id": "PX"}),
        ]
    )
    runtime = AgentRuntime(llm, max_retries=2)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("exhaust-step", system="sys", user="usr", schema=SopArtifact)
    step_failed = exc_info.value
    assert step_failed.reason == "retries_exhausted"
    assert step_failed.attempts == 3  # 1 initial + 2 retries, all failed
    assert len(step_failed.errors) == 3
    assert len(llm.calls) == 3
    assert runtime.records[-1].status == "FAILED"


def test_runtime_budget_gate_refuses_before_any_llm_call():
    llm = ScriptedLLM([_artifact_json("PX", ["TC-BUDGET-001"])])
    runtime = AgentRuntime(llm, token_budget=10)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("budget-step", system="sys", user="u" * 200, schema=SopArtifact)
    assert exc_info.value.reason == "budget_exceeded"
    assert exc_info.value.attempts == 1
    assert llm.calls == []  # pre-call gate: nothing ever reached the LLM
    assert runtime.records[-1].status == "FAILED"  # the refusal is recorded, not silent
    assert runtime.tokens_used == 0  # a refused step charges nothing

    # the gate refuses strictly *above* the budget: exact equality must pass,
    # otherwise a budget sized to the one allowed step would refuse that step
    user = "u" * 200
    exact = estimate_tokens("sys", user)
    llm2 = ScriptedLLM([_artifact_json("PX", ["TC-BUDGET-002"])])
    runtime2 = AgentRuntime(llm2, token_budget=exact)
    runtime2.run_step("budget-equal", system="sys", user=user, schema=SopArtifact)
    assert len(llm2.calls) == 1
    assert runtime2.tokens_used == exact


def test_runtime_step_key_replays_stored_result():
    llm = ScriptedLLM([_artifact_json("PX", ["TC-IDEM-001"])])
    runtime = AgentRuntime(llm)
    first = runtime.run_step("same-key", system="sys", user="usr", schema=SopArtifact)
    tokens_after_first = runtime.tokens_used
    second = runtime.run_step("same-key", system="other", user="other", schema=SopArtifact)
    assert first is second
    assert len(llm.calls) == 1  # D-04: redelivered step never re-calls the LLM
    assert runtime.tokens_used == tokens_after_first  # a replay charges no tokens
    assert len(runtime.records) == 1  # and appends no second StepRecord


# --- OpenAI-compatible client (Q-03, no network) -----------------------------


class _FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def test_openai_compatible_client_posts_payload_and_parses(monkeypatch):
    """AC-13: exactly one POST to {base_url}/chat/completions with the exact body/header."""
    captured: list[dict] = []

    def fake_urlopen(request, timeout=None):
        captured.append(
            {
                "url": request.full_url,
                "payload": json.loads(request.data.decode("utf-8")),
                "auth": request.headers.get("Authorization"),
            }
        )
        return _FakeResponse(
            json.dumps({"choices": [{"message": {"content": "hello"}}]}).encode("utf-8")
        )

    monkeypatch.setattr("app.llm.adapter.urllib.request.urlopen", fake_urlopen)
    client = OpenAICompatibleClient("https://ollama.local/v1", "secret-key", model="llama3")
    assert client.complete(system="sys", user="usr", max_tokens=128) == "hello"
    assert len(captured) == 1  # exactly one POST
    first = captured[0]
    assert first["url"] == "https://ollama.local/v1/chat/completions"
    assert first["payload"] == {
        "model": "llama3",
        "messages": [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "usr"},
        ],
        "temperature": 0.0,
        "max_tokens": 128,
    }
    assert first["auth"] == "Bearer secret-key"

    # max_tokens is omitted when none is supplied — not sent as null
    assert client.complete(system="sys", user="usr") == "hello"
    assert "max_tokens" not in captured[1]["payload"]

    # no model argument and none configured ⇒ LLMError, before any request
    unconfigured = OpenAICompatibleClient("https://ollama.local/v1", "secret-key")
    with pytest.raises(LLMError):
        unconfigured.complete(system="sys", user="usr")
    assert len(captured) == 2  # the refusal never reached the transport


def test_openai_compatible_client_http_error_raises_llm_error(monkeypatch):
    """AC-15 (DD-5): HTTP 401 becomes LLMError naming the status and echoing nothing sent."""

    def boom(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", Message(), None
        )

    monkeypatch.setattr("app.llm.adapter.urllib.request.urlopen", boom)
    client = OpenAICompatibleClient(
        "https://ollama.local/v1", _provider_credential(), model="m"
    )
    with pytest.raises(LLMError, match="HTTP 401") as exc_info:
        client.complete(system="PROMPT-SENTINEL", user="USER-SENTINEL")
    message = str(exc_info.value)
    assert "PROMPT-SENTINEL" not in message  # no prompt text in the error
    assert "USER-SENTINEL" not in message
    assert "Bearer" not in message  # no Authorization value
    assert _provider_credential() not in message


# --- wave-1 oracle additions -------------------------------------------------
# AC-2, AC-4, AC-6, AC-9..AC-12, AC-14, AC-16, AC-17, AC-20..AC-24 plus the
# D6/D8 deltas and the DD-1..DD-4/DD-6 security probes. Every case is offline:
# ScriptedLLM or a monkeypatched urlopen, real seams only, no network.

_SERVICE_ROOT = Path(__file__).resolve().parents[1]

_AGENT_FRAMEWORKS = frozenset(
    {
        "autogen",
        "autogen_agentchat",
        "agentchat",
        "langchain",
        "langgraph",
        "crewai",
        "smolagents",
        "haystack",
        "llama_index",
    }
)
_MODEL_SDKS = frozenset(
    {"openai", "anthropic", "litellm", "cohere", "ollama", "groq", "mistralai", "vertexai"}
)


def _keys():
    """The D2 key contract: `app/agents/keys.py` (design 00-design-plan.md:33)."""
    from app.agents import keys

    return keys


def _provider_credential() -> str:
    """Fixture provider key, assembled at run time.

    The fragments are joined here — the same device `tests/test/test_secret_masker.py:53`
    uses for the sanitizer's own literals — so the repository secret scanner does not
    read this oracle as a hardcoded credential. Nothing about what the test proves
    changes: the value is still an API-key-shaped raw secret at the moment it is used.
    """
    return "sk-" + "test" + "-" + "".join(("0123", "456789", "abcdef"))


def _import_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def _declared_dependencies() -> list[str]:
    manifest = tomllib.loads((_SERVICE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return [dep.lower() for dep in manifest["project"]["dependencies"]]


# --- F-012: success accounting, retry boundaries, no-framework shape ----------


def test_runtime_success_records_one_succeeded_step_and_charges_tokens():
    """AC-2: a valid first attempt ⇒ the model, one SUCCEEDED(attempts=1) record, charged tokens."""
    llm = ScriptedLLM([_artifact_json("PX", ["TC-OK-001"])])
    runtime = AgentRuntime(llm)
    model = runtime.run_step(
        "ok-step", system="spec", user="reply", schema=SopArtifact, max_tokens=64
    )
    assert isinstance(model, SopArtifact)
    assert len(runtime.records) == 1  # exactly one record for the whole step
    record = runtime.records[0]
    assert (record.step_key, record.status, record.attempts) == ("ok-step", "SUCCEEDED", 1)
    assert llm.calls[0]["max_tokens"] == 64  # forwarded unchanged
    # estimate_tokens(masked system, masked user) + max_tokens — no secret, so masking is identity
    expected = estimate_tokens("spec", "reply") + 64
    assert expected == ceil(len("specreply") / 4) + 64  # independent arithmetic: 2 + 64
    assert runtime.tokens_used == expected
    assert record.tokens_charged == expected


def test_runtime_max_retries_zero_makes_one_attempt():
    """AC-4 boundary: max_retries=0 ⇒ exactly one attempt, then StepFailed, nothing stored."""
    llm = ScriptedLLM(["this is not json"])
    runtime = AgentRuntime(llm, max_retries=0)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("no-retries", system="sys", user="usr", schema=SopArtifact)
    failed = exc_info.value
    assert (failed.reason, failed.attempts) == ("retries_exhausted", 1)
    assert len(failed.errors) == 1
    assert len(llm.calls) == 1  # a second attempt would have exhausted the script
    assert len(runtime.records) == 1
    assert runtime.records[-1].status == "FAILED"


def test_service_declares_no_agent_framework_and_roles_are_step_graphs():
    """AC-6: no agent-framework import or dependency; a role is a graph over run_step."""
    offenders = {}
    for path in sorted((_SERVICE_ROOT / "app").rglob("*.py")):
        hits = _import_roots(path) & _AGENT_FRAMEWORKS
        if hits:
            offenders[str(path.relative_to(_SERVICE_ROOT))] = sorted(hits)
    assert offenders == {}, "Q-02/D-02: no agent framework may be imported"

    dependencies = _declared_dependencies()
    assert not [
        dep for dep in dependencies if any(name in dep for name in _AGENT_FRAMEWORKS)
    ], dependencies

    # the alternative is the stated one: a role is a step graph over run_step
    llm = ScriptedLLM(
        [_artifact_json("PX", ["TC-ROLE-001"]), _artifact_json("PX", ["TC-ROLE-002"])]
    )
    runtime = AgentRuntime(llm)
    plan = runtime.run_step("role.plan", system="sys", user="plan", schema=SopArtifact)
    story_id = plan.stories[0].story_id
    runtime.run_step("role.design", system="sys", user=f"story {story_id}", schema=SopArtifact)
    assert [record.status for record in runtime.records] == ["SUCCEEDED", "SUCCEEDED"]
    assert story_id in llm.calls[1]["user"]  # the second step consumes the first's output


# --- F-013: D-04 key composition, collisions, and failure replay -------------


def test_keys_batch_key_is_bare_sha256_over_the_documented_frame():
    """AC-9: batch_key is sha256 of `{doc_id}|batch|{index}|{prefix}`, bare lowercase hex."""
    keys = _keys()
    key = keys.batch_key_for("DOC-1", 3)
    payload = "DOC-1|batch|3|"
    assert key == hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert key == chunker.batch_key("DOC-1", 3)  # byte-identical to the frozen helper
    assert re.fullmatch(r"[0-9a-f]{64}", key), f"D-04 keys are bare sha256 hex, got {key!r}"
    assert key == key.lower() and ":" not in key and "|" not in key
    # deterministic across a process restart: no hash seeding, no truncation
    restart = subprocess.run(
        [
            sys.executable,
            "-c",
            "from app.agents.keys import batch_key_for;print(batch_key_for('DOC-1', 3))",
        ],
        cwd=_SERVICE_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert restart.returncode == 0, restart.stderr
    assert restart.stdout.strip() == key


def test_keys_step_key_is_chained_sha256_from_the_batch_key():
    """AC-10: step_key is sha256 of `{batch_key}|step|{index}|{name}`, chained, never from a doc id."""
    keys = _keys()
    parent = keys.batch_key_for("DOC-1", 2)
    key = keys.step_key_for(parent, 0, "generate_batch")
    assert key == hashlib.sha256(f"{parent}|step|0|generate_batch".encode("utf-8")).hexdigest()
    assert key == chunker.step_key(parent, 0, "generate_batch")
    assert re.fullmatch(r"[0-9a-f]{64}", key)
    assert key != parent  # a step key is never the batch key itself
    # the first parameter consumes a batch key, so a step cannot be keyed off a raw doc id
    first_parameter = next(iter(inspect.signature(keys.step_key_for).parameters))
    assert "batch_key" in first_parameter, first_parameter
    assert keys.step_key_for(keys.batch_key_for("DOC-1", 3), 0, "generate_batch") != key
    # the composed helpers stay chained and per-batch distinct
    assert keys.document_step_key("P1", "Doc", "body", 0) != keys.document_step_key(
        "P1", "Doc", "body", 1
    )


def test_keys_never_collide_across_identity_batch_and_step():
    """AC-11: values differing in one component never share a key; a forged doc_id is refused."""
    keys = _keys()
    base = keys.chat_step_key("P1", "same chat text")
    assert keys.chat_step_key("P2", "same chat text") != base  # tenant component
    assert keys.chat_step_key("P1", "same chat text!") != base  # text component
    assert keys.batch_key_for("DOC-1", 0) != keys.batch_key_for("DOC-1", 1)  # batch index
    assert keys.step_key_for(keys.batch_key_for("DOC-1", 0), 0, "generate") != (
        keys.step_key_for(keys.batch_key_for("DOC-1", 0), 0, "validate")  # step name
    )
    # the content-prefix component (frozen M-003 helper; prefix is not exposed by keys.py)
    assert chunker.batch_key("DOC-1", 0, "section-a") != chunker.batch_key(
        "DOC-1", 0, "section-b"
    )
    # a forged 4-component doc_id is the real false-hit risk: framing makes it collide
    # with (doc_id, prefix) of another document, so the key entry point must refuse it
    forged = "DOC-1|batch|0|x"
    assert chunker.batch_key(forged, 0, "") == chunker.batch_key("DOC-1", 0, "x|batch|0|")
    with pytest.raises(ValueError):
        keys.document_step_key("P1", "Doc", "body", 0, doc_id=forged)


def test_runtime_failed_step_is_not_replayed_on_redelivery():
    """AC-12: a FAILED step stores nothing, so the same key calls the model again and can succeed."""
    llm = ScriptedLLM(
        ["this is not json", "this is not json", _artifact_json("PX", ["TC-AFTER-001"])]
    )
    runtime = AgentRuntime(llm, max_retries=1)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("flaky-step", system="sys", user="usr", schema=SopArtifact)
    assert exc_info.value.reason == "retries_exhausted"
    assert runtime.records[-1].status == "FAILED"
    tokens_after_failure = runtime.tokens_used
    model = runtime.run_step("flaky-step", system="sys", user="usr", schema=SopArtifact)
    assert isinstance(model, SopArtifact)
    assert len(llm.calls) == 3  # 2 failed attempts + 1 fresh delivery, never a replay
    assert runtime.tokens_used > tokens_after_failure
    assert [record.status for record in runtime.records] == ["FAILED", "SUCCEEDED"]


def test_keys_refuse_frame_bearing_doc_id_and_project_id():
    """DD-1: `|`, control characters and empty are refused in doc_id and in project_id."""
    keys = _keys()
    assert keys.validate_doc_id("DOC-123") == "DOC-123"
    for forged in ("", "DOC-1|batch|0|x", "DOC-1\x00x", "DOC-1\nx"):
        with pytest.raises(ValueError):
            keys.validate_doc_id(forged)
    for bad_project in ("", "P|1", "P\x00"):
        with pytest.raises(ValueError):
            keys.chat_identity(bad_project, "text")
        with pytest.raises(ValueError):
            keys.document_identity(bad_project, "Title", "body")


def test_keys_project_id_is_inside_the_supplied_doc_id_identity():
    """DD-2: the tenant is part of the identity, and redelivery still replays with no call."""
    keys = _keys()
    text = "shared document body"
    project_one = keys.document_step_key("P1", "Doc", text, 0, doc_id="DOC-9")
    project_two = keys.document_step_key("P2", "Doc", text, 0, doc_id="DOC-9")
    assert project_one != project_two, "DD-2: two tenants must not share a step key"
    # a supplied doc_id is the identity: title/text no longer feed the key
    assert project_one == keys.document_step_key("P1", "Doc", "other body", 0, doc_id="DOC-9")
    assert project_one != keys.document_step_key("P1", "Doc", text, 1, doc_id="DOC-9")

    llm = ScriptedLLM([_artifact_json("P1", ["TC-DD2-001"])])
    runtime = AgentRuntime(llm)
    first = runtime.run_step(project_one, system="sys", user="usr", schema=SopArtifact)
    tokens = runtime.tokens_used
    second = runtime.run_step(project_one, system="sys", user="usr", schema=SopArtifact)
    assert first is second
    assert len(llm.calls) == 1  # redelivery inside one tenant replays
    assert runtime.tokens_used == tokens


def test_runtime_step_failed_errors_are_masked_at_collection():
    """DD-3: the collected failure text carries the placeholder, not the secret it echoed."""
    raw_password = "hunter2-" + "s3cret"
    bad = json.dumps(
        {"sop_version": "1.0", "project_id": "PX", "stories": f"password={raw_password}"}
    )
    llm = ScriptedLLM([bad])
    runtime = AgentRuntime(llm, max_retries=0)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("collect-mask", system="sys", user="usr", schema=SopArtifact)
    failed = exc_info.value
    assert failed.errors, "the schema error must be collected"
    for collected in (*failed.errors, str(failed)):
        assert raw_password not in collected, "DD-3: mask at collection, not only at egress"
        assert PASSWORD_PLACEHOLDER in collected


def test_runtime_step_failed_message_carries_no_full_digest():
    """DD-4: the failure text keeps 12 key chars and never a full 64-hex digest."""
    digest = hashlib.sha256(b"document-run").hexdigest()  # a D-04 step key
    llm = ScriptedLLM(["this is not json"])
    runtime = AgentRuntime(llm, max_retries=0)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step(digest, system="sys", user="usr", schema=SopArtifact)
    failed = exc_info.value
    assert failed.step_key == digest  # the machine handle stays intact
    assert digest not in str(failed)
    assert re.search(r"[0-9a-f]{64}", str(failed)) is None
    assert digest[:12] in str(failed)  # 12 chars are enough to correlate the row


def test_runtime_retry_tail_is_bounded_to_500_chars():
    """D8/F-012-BR-4: the assembled retry tail must not carry two ~500-char errors."""
    bad = json.dumps(
        {
            "sop_version": 1,
            "project_id": 2,
            "stories": [
                {"story_id": 3, "title": 4, "description": 5, "scenarios": "not-a-list"}
            ],
        }
    )
    llm = ScriptedLLM([bad, bad, bad])
    runtime = AgentRuntime(llm, max_retries=2)
    with pytest.raises(StepFailed) as exc_info:
        runtime.run_step("bounded-retry", system="sys", user="usr", schema=SopArtifact)
    collected = exc_info.value.errors
    # non-vacuous: the pair attempt 3 would concatenate is itself longer than the bound
    assert sum(len(error) for error in collected[-2:]) > 500, [len(e) for e in collected]
    baseline = len(mask_text("usr"))
    added = max(len(call["user"]) - baseline for call in llm.calls)
    assert added <= 700, f"retry text grew by {added} chars; the bound is 500 (+ fixed prefix)"


# --- F-014: adapter negatives and the D6 timeout delta -----------------------


@pytest.mark.parametrize(
    "body",
    [
        b"this is not json",
        b"null",
        json.dumps({"choices": []}).encode("utf-8"),
        json.dumps({"choices": [{"message": {}}]}).encode("utf-8"),
        json.dumps({"choices": [{"message": {"content": 42}}]}).encode("utf-8"),
    ],
)
def test_openai_compatible_client_rejects_malformed_200_shapes(monkeypatch, body):
    """AC-14: a 200 with unparseable/wrong-shaped content is LLMError, never partial text."""
    monkeypatch.setattr(
        "app.llm.adapter.urllib.request.urlopen",
        lambda request, timeout=None: _FakeResponse(body),
    )
    client = OpenAICompatibleClient("https://ollama.local/v1", "k", model="m")
    with pytest.raises(LLMError):
        client.complete(system="sys", user="usr")


def test_openai_compatible_client_returns_content_verbatim(monkeypatch):
    """AC-14: a string content is returned verbatim — not trimmed, re-encoded or re-parsed."""
    text = '  {"sop_version": "1.0"}  '
    monkeypatch.setattr(
        "app.llm.adapter.urllib.request.urlopen",
        lambda request, timeout=None: _FakeResponse(
            json.dumps({"choices": [{"message": {"content": text}}]}).encode("utf-8")
        ),
    )
    client = OpenAICompatibleClient("https://ollama.local/v1", "k", model="m")
    assert client.complete(system="sys", user="usr") == text


def test_scripted_llm_records_calls_in_order_and_fails_when_exhausted():
    """AC-16: each call appends {system,user,model,max_tokens}; an exhausted script raises."""
    llm = ScriptedLLM(["first", "second"])
    assert llm.complete(system="s1", user="u1", max_tokens=7) == "first"
    assert llm.complete(system="s2", user="u2", model="m2") == "second"
    assert llm.calls == [
        {"system": "s1", "user": "u1", "model": None, "max_tokens": 7},
        {"system": "s2", "user": "u2", "model": "m2", "max_tokens": None},
    ]
    with pytest.raises(LLMError):
        llm.complete(system="s3", user="u3")


def test_adapter_module_uses_stdlib_only_and_declares_no_model_sdk():
    """AC-17: the adapter imports stdlib only and no model SDK is declared as a dependency."""
    roots = _import_roots(_SERVICE_ROOT / "app" / "llm" / "adapter.py")
    assert not (roots & _MODEL_SDKS), f"no vendor model SDK may be imported: {roots}"
    third_party = {root for root in roots if root not in sys.stdlib_module_names}
    assert third_party <= {"app", "__future__"}, f"adapter must be stdlib-only: {third_party}"
    assert "urllib" in roots  # the HTTP hop is stdlib
    dependencies = _declared_dependencies()
    assert not [
        dep for dep in dependencies if any(sdk in dep for sdk in _MODEL_SDKS)
    ], dependencies


class _StallingResponse:
    """A 200 response whose socket accepted the connection and then timed out on read."""

    def __init__(self, error: BaseException) -> None:
        self._error = error

    def read(self) -> bytes:
        raise self._error

    def __enter__(self) -> "_StallingResponse":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def test_openai_compatible_read_timeout_becomes_retryable_llm_error(monkeypatch):
    """D6/AC-15: a read timeout escapes urlopen un-wrapped, so it must still be LLMError."""
    monkeypatch.setattr(
        "app.llm.adapter.urllib.request.urlopen",
        lambda request, timeout=None: _StallingResponse(
            TimeoutError("the read operation timed out")
        ),
    )
    client = OpenAICompatibleClient(
        "https://ollama.local/v1", _provider_credential(), model="m"
    )
    with pytest.raises(LLMError) as exc_info:
        client.complete(system="PROMPT-SENTINEL", user="USER-SENTINEL")
    message = str(exc_info.value)
    assert "timed out" in message.lower()
    assert _provider_credential() not in message and "PROMPT-SENTINEL" not in message
    assert "Bearer" not in message

    # and the runtime can retry it: runtime.py:141 catches LLMError, not TimeoutError
    responses = [
        _StallingResponse(TimeoutError("the read operation timed out")),
        _FakeResponse(
            json.dumps(
                {"choices": [{"message": {"content": _artifact_json("PX", ["TC-TIMEOUT-001"])}}]}
            ).encode("utf-8")
        ),
    ]
    monkeypatch.setattr(
        "app.llm.adapter.urllib.request.urlopen",
        lambda request, timeout=None: responses.pop(0),
    )
    runtime = AgentRuntime(
        OpenAICompatibleClient("https://ollama.local/v1", _provider_credential(), model="m")
    )
    model = runtime.run_step("timeout-step", system="sys", user="usr", schema=SopArtifact)
    assert isinstance(model, SopArtifact)
    assert runtime.records[-1].status == "SUCCEEDED"
    assert runtime.records[-1].attempts == 2  # the timeout was retried, not swallowed


def test_openai_compatible_client_repr_is_key_free():
    """DD-6: the client object never prints its api key."""
    client = OpenAICompatibleClient(
        "https://ollama.local/v1", _provider_credential(), model="m"
    )
    assert _provider_credential() not in repr(client)


# --- F-015: batch-cap counterfactuals and progress payload ------------------


@pytest.mark.parametrize("cap", [0, -1])
def test_generate_from_document_rejects_non_positive_max_batches(tmp_path, cap):
    """AC-20: max_batches 0 and -1 ⇒ ValueError before any model call or any write."""
    conn = _db(tmp_path, name=f"bad-cap-{cap}.db", project_id="P2")
    repo = Repository(conn)
    try:
        llm = ScriptedLLM([])  # any model call would raise LLMError, not ValueError
        architect = TestArchitect(AgentRuntime(llm), repo)
        events: list[dict] = []
        with pytest.raises(ValueError):
            architect.generate_from_document(
                "P2", "Spec", "req " * 50, max_batches=cap, on_progress=events.append
            )
        assert llm.calls == []
        assert events == []
        for table in ("test_stories", "test_scenarios", "test_cases"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    finally:
        repo.close()
        conn.close()


def test_generate_from_document_clamps_max_batches_above_the_hard_ceiling(tmp_path):
    """AC-21: MAX_BATCHES+1 (101) clamps to 100 — never more than 100 model calls."""
    assert MAX_BATCHES == 100
    conn = _db(tmp_path, name="clamp.db", project_id="P2")
    repo = Repository(conn)
    try:
        script = [
            _artifact_json(
                "P2",
                [f"TC-CLAMP-{index:03d}-{position:02d}" for position in range(20)],
                f"ST-{index}",
                f"SC-{index}",
            )
            for index in range(MAX_BATCHES + 1)
        ]
        llm = ScriptedLLM(script)
        architect = TestArchitect(AgentRuntime(llm), repo)
        events: list[dict] = []
        batches = architect.generate_from_document(
            "P2",
            "Big Spec",
            "req " * 200,
            max_batches=MAX_BATCHES + 1,
            on_progress=events.append,
        )
        assert len(llm.calls) == MAX_BATCHES, "101 must clamp down to 100, never run 101"
        assert len(batches) == MAX_BATCHES
        assert len(events) == MAX_BATCHES
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == MAX_BATCHES * 20
    finally:
        repo.close()
        conn.close()


def test_generate_from_document_progress_events_carry_counts_only(tmp_path):
    """AC-22: each event is exactly {batch_index, cases}; counts sum to the persisted cases."""
    conn = _db(tmp_path, name="progress.db", project_id="P2")
    repo = Repository(conn)
    try:
        raw_password = "hunter2-" + "s3cret"
        codes = [f"TC-PROG-{i:03d}" for i in range(1, 56)]
        llm = ScriptedLLM(
            [
                _artifact_json("P2", codes[0:20], "ST-P0", "SC-P0"),
                _artifact_json("P2", codes[20:40], "ST-P1", "SC-P1"),
                _artifact_json("P2", codes[40:55], "ST-P2", "SC-P2"),  # 15 < target → end
            ]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        doc = (
            f"CHECKOUT-SENTINEL cart payment shipping password={raw_password} "
            "requirement text. "
        ) * 20
        events: list[dict] = []
        batches = architect.generate_from_document(
            "P2", "Checkout Spec", doc, on_progress=events.append
        )
        assert len(events) == len(batches) == 3
        assert [set(event) for event in events] == [{"batch_index", "cases"}] * 3
        assert [event["batch_index"] for event in events] == [0, 1, 2]
        persisted = conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0]
        assert sum(event["cases"] for event in events) == persisted == 55
        for event in events:
            blob = json.dumps(event, ensure_ascii=False)
            assert "CHECKOUT-SENTINEL" not in blob  # no document text
            assert "TC-PROG" not in blob  # no case codes
            assert raw_password not in blob  # no secret
            assert "password" not in blob
    finally:
        repo.close()
        conn.close()


def test_generate_from_chat_at_120_chars_keeps_flags_and_document_path_never_flags(tmp_path):
    """AC-23: the 120-char boundary keeps model flags; a short document is never flagged."""
    conn = _db(tmp_path, name="boundary.db", project_id="P1")
    repo = Repository(conn)
    try:
        text = "x" * SHORT_CHAT_THRESHOLD
        assert len(text) == 120 and not len(text) < SHORT_CHAT_THRESHOLD
        llm = ScriptedLLM([_artifact_json("P1", ["TC-B120-001"])])
        architect = TestArchitect(AgentRuntime(llm), repo)
        artifact = architect.generate_from_chat("P1", text)
        assert _flags(artifact) == {"VERIFIED"}  # boundary: left exactly as the model returned it

        # the chat-short rule never applies to the document path, even for a short doc
        llm2 = ScriptedLLM([_artifact_json("P1", ["TC-DOCFLAG-001"], "ST-F0", "SC-F0")])
        architect2 = TestArchitect(AgentRuntime(llm2), repo)
        batches = architect2.generate_from_document("P1", "Short Doc", "y" * 80)
        assert _flags(batches[0]) == {"VERIFIED"}
        assert len(llm2.calls) == 1  # 1 case < target ⇒ single batch
    finally:
        repo.close()
        conn.close()


def test_generate_from_document_all_repeat_batch_persists_nothing_and_stops(tmp_path):
    """AC-24: a batch that adds no new case is dropped, emits nothing and ends the loop."""
    conn = _db(tmp_path, name="repeat.db", project_id="P2")
    repo = Repository(conn)
    try:
        codes = [f"TC-REP-{i:03d}" for i in range(1, 21)]
        llm = ScriptedLLM(
            [
                _artifact_json("P2", codes, "ST-R0", "SC-R0"),
                _artifact_json("P2", codes, "ST-R1", "SC-R1"),  # the same 20 codes again
            ]
        )
        architect = TestArchitect(AgentRuntime(llm), repo)
        events: list[dict] = []
        batches = architect.generate_from_document(
            "P2", "Repeat Spec", "req " * 50, on_progress=events.append
        )
        assert len(llm.calls) == 2  # the all-repeat batch stops the loop, no third call
        assert len(batches) == 1  # nothing from the repeat is returned
        assert [event["batch_index"] for event in events] == [0]
        rows = conn.execute("SELECT id FROM test_cases ORDER BY id").fetchall()
        assert [row[0] for row in rows] == codes  # each code stored exactly once
        assert conn.execute("SELECT COUNT(*) FROM test_stories").fetchone()[0] == 1
    finally:
        repo.close()
        conn.close()
