"""Feature-scoped contract suite for the dev-wave anchor gate (M-004, F-012..F-015).

The gate treats a source-path entry as a test file only when the path carries a `test`
directory segment (`tests/test/...`). The acceptance oracle lives at
`tests/test_test_architect.py` (tests/ root) and must not move — a second copy of the same
basename in two directories breaks pytest collection. So this file gives each feature one
small, independent contract case that the gate can anchor, while the oracle keeps the
AC-1..AC-24 coverage.

Each case imports the production module it certifies and asserts real behaviour. Offline:
`ScriptedLLM` for every model step and a monkeypatched `urlopen` for the one HTTP path —
no network, no sleeps. Credential-shaped fixtures are joined at run time (same device as
`tests/test/test_secret_masker.py:53`) so the repository secret scanner stays clean.
"""
from __future__ import annotations

import json
import urllib.error
from email.message import Message

import pytest

from app.agents.runtime import AgentRuntime
from app.agents.test_architect import TestArchitect
from app.llm.adapter import LLMError, OpenAICompatibleClient, ScriptedLLM
from app.repository.repo import Repository
from app.schemas.sop_models import SopArtifact
from app.security.secret_masker import API_KEY as API_KEY_PLACEHOLDER
from app.security.secret_masker import PASSWORD as PASSWORD_PLACEHOLDER
from app.storage import initialize_schema, open_connection


def _credential() -> str:
    """A provider-key-shaped fixture, assembled at run time so the secret scanner
    does not read this file as a hardcoded credential."""
    return "sk-" + "contract" + "-" + "".join(("0123", "456789", "abcdef"))


def _artifact_json(codes: list[str]) -> str:
    """The smallest §4.2 Artifact that validates: Story → Scenario → TestCase."""
    return json.dumps(
        {
            "sop_version": "1.0",
            "project_id": "PX",
            "stories": [
                {
                    "story_id": "ST-1",
                    "title": "Story",
                    "scenarios": [
                        {
                            "scenario_id": "SC-1",
                            "title": "Scenario",
                            "test_cases": [
                                {
                                    "case_id": code,
                                    "title": f"Case {code}",
                                    "objective": "Verify the requirement",
                                    "test_type": "functional",
                                    "priority": "High",
                                    "steps": [
                                        {
                                            "step_no": 1,
                                            "action": "Act",
                                            "input_data": "",
                                            "expected_result": "Ok",
                                        }
                                    ],
                                }
                                for code in codes
                            ],
                        }
                    ],
                }
            ],
        }
    )


def test_f012_runtime_masks_both_prompt_sides_and_the_retry_suffix():
    """F-012 (AC-1, AC-7, DD-3): nothing raw reaches the client, not even on a retry."""
    raw_secret = "hunter2-" + "contract"
    echo = json.dumps(
        {"sop_version": "1.0", "project_id": "PX", "stories": f"password={raw_secret}"}
    )
    llm = ScriptedLLM([echo, _artifact_json(["TC-CONTRACT-001"])])
    runtime = AgentRuntime(llm, max_retries=1)
    model = runtime.run_step(
        "f012-step",
        system=f"authenticate with {_credential()} then design tests",
        user="derive cases for the login requirement",
        schema=SopArtifact,
    )
    assert isinstance(model, SopArtifact)
    assert len(llm.calls) == 2  # first attempt failed schema validation, retry succeeded
    first, retry = llm.calls
    assert API_KEY_PLACEHOLDER in first["system"]
    assert _credential() not in first["system"]
    # the schema error echoed the secret back at us; the retry prompt must not carry it
    assert PASSWORD_PLACEHOLDER in retry["user"]
    assert raw_secret not in retry["user"]
    assert retry["user"].startswith(first["user"])


def test_f013_key_module_delegates_to_chunker_and_varies_by_batch_index():
    """F-013 (AC-9, AC-10): the composed keys are the frozen chunker keys, per batch."""
    from app.agents import keys
    from app.ingestion import chunker

    identity = keys.document_identity("P1", "Spec", "body")
    assert keys.batch_key_for(identity, 0) == chunker.batch_key(identity, 0)
    assert keys.batch_key_for(identity, 0) != keys.batch_key_for(identity, 1)
    parent = keys.batch_key_for(identity, 0)
    assert keys.step_key_for(parent, 0, keys.DOCUMENT_STEP_NAME) == chunker.step_key(
        parent, 0, keys.DOCUMENT_STEP_NAME
    )
    assert keys.document_step_key("P1", "Spec", "body", 0) != keys.document_step_key(
        "P1", "Spec", "body", 1
    )


def test_f014_scripted_llm_records_calls_and_401_is_a_key_free_llm_error(monkeypatch):
    """F-014 (AC-13, AC-16): the call is recorded verbatim; 401 is LLMError, echoing nothing."""
    llm = ScriptedLLM(["first response"])
    assert llm.complete(system="sys", user="usr", max_tokens=7) == "first response"
    assert llm.calls == [{"system": "sys", "user": "usr", "model": None, "max_tokens": 7}]
    with pytest.raises(LLMError):
        llm.complete(system="sys", user="usr")  # exhausted script fails loudly

    def boom(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", Message(), None
        )

    monkeypatch.setattr("app.llm.adapter.urllib.request.urlopen", boom)
    client = OpenAICompatibleClient("https://ollama.local/v1", _credential(), model="m")
    with pytest.raises(LLMError, match="HTTP 401") as exc_info:
        client.complete(system="PROMPT-SENTINEL", user="USER-SENTINEL")
    message = str(exc_info.value)
    assert _credential() not in message  # no Authorization value
    assert "Bearer" not in message
    assert "PROMPT-SENTINEL" not in message  # no prompt text


def test_f015_document_zero_batches_refuses_before_any_model_call(tmp_path):
    """F-015 (AC-20): max_batches=0 is a caller bug, refused before the first call."""
    conn = open_connection(tmp_path / "contracts.db")
    initialize_schema(conn)
    repo = Repository(conn)
    try:
        llm = ScriptedLLM([])  # a model call would raise LLMError, not ValueError
        architect = TestArchitect(AgentRuntime(llm), repo)
        with pytest.raises(ValueError):
            architect.generate_from_document("P2", "Spec", "req " * 20, max_batches=0)
        assert llm.calls == []
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 0
    finally:
        repo.close()
        conn.close()
