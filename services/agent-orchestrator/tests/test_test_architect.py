"""Phase-1 GĐ1 end-to-end: TestArchitect (chat + long-document) and AgentRuntime hooks.

Real seams only: ScriptedLLM (offline), AgentRuntime, TestArchitect, Repository
and a temp SQLite with the §4.1 schema. No network, no AutoGen.
"""
from __future__ import annotations

import json
import urllib.error
from email.message import Message

import pytest

from app.agents.runtime import AgentRuntime, StepFailed
from app.agents.test_architect import TestArchitect
from app.llm.adapter import LLMError, OpenAICompatibleClient, ScriptedLLM
from app.repository.repo import Repository
from app.schemas.sop_models import SopArtifact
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


def test_generate_from_chat_long_keeps_verified_flag(tmp_path):
    conn = _db(tmp_path)
    repo = Repository(conn)
    try:
        llm = ScriptedLLM([_artifact_json("P1", ["TC-LONG-001"])])
        architect = TestArchitect(AgentRuntime(llm), repo)
        text = (
            "Users log in with email and password; the session expires after 30 "
            "minutes of inactivity and the refresh token rotates every 15 minutes "
            "with one-time use."
        )
        assert len(text) >= 120  # non-vacuous: this is the long-chat path
        artifact = architect.generate_from_chat("P1", text)
        assert _flags(artifact) == {"VERIFIED"}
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
    llm = ScriptedLLM([_artifact_json("PX", ["TC-MASK-001"])])
    runtime = AgentRuntime(llm)
    result = runtime.run_step(
        "mask-step",
        system="authenticate with sk-abcdefghijklmnop12345678",
        user="password=hunter2 and token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        ".eyJzdWIiOiIxIn0.sig",
        schema=SopArtifact,
    )
    assert isinstance(result, SopArtifact)
    sent = llm.calls[0]
    assert "sk-abcdefghijklmnop12345678" not in sent["system"]  # raw key literal (not the placeholder asserted at :215)
    assert "[REDACTED_API_KEY]" in sent["system"]
    assert "authenticate with" in sent["system"]  # benign text survives masking
    assert "hunter2" not in sent["user"]
    assert "[REDACTED_PASSWORD]" in sent["user"]
    assert "eyJ" not in sent["user"]  # JWT fully redacted before leaving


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


@pytest.mark.xfail(
    strict=True,
    reason="AC-19 unmet: app/agents has no max_batches stop and no per-batch progress "
    "event (grep max_batches|progress = 0 hits); M-004 F-013 owns both. When it lands, "
    "this test must pass and the marker must be deleted.",
)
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


def test_runtime_step_key_replays_stored_result():
    llm = ScriptedLLM([_artifact_json("PX", ["TC-IDEM-001"])])
    runtime = AgentRuntime(llm)
    first = runtime.run_step("same-key", system="sys", user="usr", schema=SopArtifact)
    second = runtime.run_step("same-key", system="other", user="other", schema=SopArtifact)
    assert first is second
    assert len(llm.calls) == 1  # D-04: redelivered step never re-calls the LLM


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
    captured: dict = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["auth"] = request.headers.get("Authorization")
        return _FakeResponse(
            json.dumps({"choices": [{"message": {"content": "hello"}}]}).encode("utf-8")
        )

    monkeypatch.setattr("app.llm.adapter.urllib.request.urlopen", fake_urlopen)
    client = OpenAICompatibleClient("https://ollama.local/v1", "secret-key", model="llama3")
    assert client.complete(system="sys", user="usr", max_tokens=128) == "hello"
    assert captured["url"] == "https://ollama.local/v1/chat/completions"
    assert captured["payload"]["model"] == "llama3"
    assert captured["payload"]["max_tokens"] == 128
    assert captured["payload"]["messages"] == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "usr"},
    ]
    assert captured["auth"] == "Bearer secret-key"


def test_openai_compatible_client_http_error_raises_llm_error(monkeypatch):
    def boom(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", Message(), None
        )

    monkeypatch.setattr("app.llm.adapter.urllib.request.urlopen", boom)
    client = OpenAICompatibleClient("https://ollama.local/v1", "k", model="m")
    with pytest.raises(LLMError, match="HTTP 401"):
        client.complete(system="sys", user="usr")
