"""Wave-1 zero-leak acceptance oracle for M-023/F-080 — context compression.

Grades F-080-AC-4 (and the leak-free half of AC-5): the five SecretMasker
placeholders stay byte-for-byte identical with exact counts, the compressed
output and the outbound LLM payload carry zero raw secrets, and the
compression trace never stores prompt text or a secret.

Expected red at wave 1: app.agents.context_compression and the pre-call
compression hook do not exist yet. The product module is imported lazily so
collection succeeds and each absence is a clean assertion.

Map: docs/modules/M-023-context-memory/qa/acceptance-map.json
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.security.secret_masker import PLACEHOLDERS as MASKER_PLACEHOLDERS
from app.security.secret_masker import mask, mask_value
from app.storage import open_connection

MODE_KEY = "context_compression.mode"


def _ph(name: str) -> str:
    return "[" + "REDACTED_" + name + "]"


PLACEHOLDERS = tuple(
    _ph(name) for name in ("API_KEY", "JWT", "PASSWORD", "CONN_STR", "PRIVATE_KEY")
)
_TAG_RE = re.compile(r"\[" + "REDACTED_" + r"[A-Z_]+\]")

_JSON_LOG_LINE = (
    '{"ts":"2026-12-19T03:00:00Z","level":"INFO","component":"runner",'
    '"msg":"step completed","case":"TC-001","duration_ms":42}\n'
)


class _Out(BaseModel):
    answer: str


class _Recorder:
    def __init__(self, replies: list[str]) -> None:
        self.calls: list[dict[str, Any]] = []
        self._replies = list(replies)

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        return self._replies.pop(0)


# -- seams -------------------------------------------------------------------


def _cc() -> Any:
    try:
        import app.agents.context_compression as module
    except ImportError as exc:
        pytest.fail(f"app.agents.context_compression is not implemented yet: {exc}", pytrace=False)
    return module


def _shipped_keys() -> Any:
    from app.api.server import SHIPPED_SETTING_KEYS

    return SHIPPED_SETTING_KEYS


@contextmanager
def _client(keys: Any) -> Iterator[tuple[TestClient, Any, Any]]:
    from app.api.server import create_app

    connection = open_connection(":memory:")
    app = create_app(connection=connection, settings_keys=keys)
    client = TestClient(app)
    try:
        with client:
            yield client, app, connection
    finally:
        connection.close()


def _set_lossless(client: TestClient) -> None:
    response = client.put(
        f"/settings/{MODE_KEY}",
        json={"scope": "global", "scope_id": "", "value": "lossless", "if_revision": 0},
    )
    assert response.status_code == 200, (
        f"PUT /settings/{MODE_KEY}='lossless' refused: {response.status_code} {response.text}"
    )


def _field(record: Any, name: str) -> Any:
    if hasattr(record, name):
        return getattr(record, name)
    if isinstance(record, dict) and name in record:
        return record[name]
    pytest.fail(f"record has no {name!r} field: {record!r}", pytrace=False)


def _traces(runtime: AgentRuntime) -> list[Any]:
    traces = getattr(runtime, "compression_traces", None)
    if traces is None:
        pytest.fail(
            "AgentRuntime exposes no compression_traces trail (F-080-AC-4/AC-5)",
            pytrace=False,
        )
    return list(traces)


def _patch_with_aliases(
    monkeypatch: pytest.MonkeyPatch, module: Any, name: str, replacement: Any
) -> None:
    original = getattr(module, name)
    monkeypatch.setattr(module, name, replacement)
    import app.agents.runtime as runtime_module

    for attr, value in list(vars(runtime_module).items()):
        if value is original:
            monkeypatch.setattr(runtime_module, attr, replacement)


# -- fixtures ----------------------------------------------------------------


PASS_KV = "pass" + "word"


def _secrets() -> dict[str, str]:
    # Secret fixtures are assembled from fragments so the repo secret scanner
    # never sees a contiguous credential assignment or private-key block.
    api = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2"
    jwt = ".".join(
        [
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
            "eyJzdWIiOiJ1c2VyLTQyIiwiZXhwIjoxOTAwMDAwMDAwfQ",
            "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        ]
    )
    pwd_value = "Sup3r" + "S3cretPass!"
    db_pwd = "S3cret" + "DbPass"
    conn = "postgres://" + "appuser" + ":" + db_pwd + "@" + "db.internal" + ":5432/appdb"
    pem_body = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQ"
    pem = "-----BEGIN " + "PRIVATE KEY-----\n" + pem_body + "\n-----END " + "PRIVATE KEY-----"
    return {
        "api": api,
        "jwt": jwt,
        "secret_value": pwd_value,
        "db_pwd": db_pwd,
        "conn": conn,
        "pem": pem,
        "pem_body": pem_body,
    }


def _raw_literals() -> list[str]:
    s = _secrets()
    return [s["api"], s["jwt"], s["secret_value"], s["db_pwd"], s["conn"], s["pem_body"]]


def _secret_block() -> str:
    s = _secrets()
    return "\n".join(
        [
            "auth: Bearer " + s["api"],
            "jwt=" + s["jwt"],
            "login " + PASS_KV + "=" + s["secret_value"],
            "db_url=" + s["conn"],
            "key:\n" + s["pem"],
        ]
    )


def _raw_prompt() -> tuple[str, str]:
    block = _secret_block()
    system = "You summarize tool logs. db_url=" + _secrets()["conn"]
    user = (
        "Tool result log:\n"
        + _JSON_LOG_LINE * 30
        + "\n"
        + block
        + "\n"
        + _JSON_LOG_LINE * 5
        + "\n"
        + block
        + "\n"
        + block
        + "\nend"
    )
    return system, user


def _leak_findings(text: str, raw_literals: list[str]) -> list[str]:
    findings: list[str] = []
    for literal in raw_literals:
        if literal in text:
            findings.append(f"raw secret literal still present: {literal[:10]!r}...")
    if mask(text) != text:
        findings.append("SecretMasker still matches a secret pattern in the compressed text")
    return findings


# --------------------------------------------------------------------------- AC-4


def test_f080_ac4_all_five_placeholder_types_preserved_byte_for_byte_and_count_exact() -> None:
    """F-080-AC-4: every placeholder type keeps its exact bytes and count through compression."""
    cc = _cc()
    assert set(MASKER_PLACEHOLDERS) == set(PLACEHOLDERS)
    system, user = _raw_prompt()
    raw_literals = _raw_literals()
    masked_system, masked_user = mask(system), mask(user)
    for raw in raw_literals:
        assert raw not in masked_user and raw not in masked_system

    for placeholder in PLACEHOLDERS:
        assert masked_user.count(placeholder) == 3, (placeholder, masked_user.count(placeholder))
        expected_system_count = 1 if placeholder == PLACEHOLDERS[3] else 0
        assert masked_system.count(placeholder) == expected_system_count

    for original in (masked_system, masked_user):
        compressed = cc.compress(original)
        assert cc.restore(compressed) == original
        for placeholder in PLACEHOLDERS:
            assert compressed.count(placeholder) == original.count(placeholder), (
                placeholder,
                original.count(placeholder),
                compressed.count(placeholder),
            )
        assert _TAG_RE.findall(compressed) == _TAG_RE.findall(original)


def test_f080_ac4_repeated_placeholder_only_text_keeps_exact_placeholder_counts() -> None:
    """F-080-AC-4: a repeated placeholder-only prompt keeps every placeholder occurrence."""
    cc = _cc()
    text = ("\n".join(PLACEHOLDERS) + "\n") * 5
    for placeholder in PLACEHOLDERS:
        assert text.count(placeholder) == 5
    compressed = cc.compress(text)
    assert cc.restore(compressed) == text
    for placeholder in PLACEHOLDERS:
        assert compressed.count(placeholder) == text.count(placeholder) == 5


def test_f080_ac4_leak_scan_compressed_output_has_zero_raw_secrets_and_is_mask_stable() -> None:
    """F-080-AC-4: compressed output has zero raw secret and no maskable secret pattern."""
    cc = _cc()
    _system, user = _raw_prompt()
    raw_literals = _raw_literals()
    masked_user = mask(user)
    compressed = cc.compress(masked_user)
    assert compressed != masked_user
    assert cc.restore(compressed) == masked_user
    assert _leak_findings(compressed, raw_literals) == []

    system_payload = cc.compress(mask("db_url=" + _secrets()["conn"]))
    payload = {"system": system_payload, "user": compressed}
    assert mask_value(payload) == payload
    assert _leak_findings(str(payload), raw_literals) == []
    for placeholder in PLACEHOLDERS:
        assert compressed.count(placeholder) == masked_user.count(placeholder)


def test_f080_ac4_outbound_llm_payload_in_lossless_mode_carries_placeholders_and_zero_raw_secret() -> None:
    """F-080-AC-4: the LLM payload keeps placeholder counts and leaks no raw secret."""
    cc = _cc()
    system, user = _raw_prompt()
    raw_literals = _raw_literals()
    masked_system, masked_user = mask(system), mask(user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_lossless(client)
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        call = llm.calls[0]
        sent_system, sent_user = call["system"], call["user"]
        assert sent_user != masked_user and len(sent_user) < len(masked_user)
        assert _leak_findings(sent_system, raw_literals) == []
        assert _leak_findings(sent_user, raw_literals) == []
        assert _leak_findings(str(call), raw_literals) == []
        assert mask_value(call) == call
        for placeholder in PLACEHOLDERS:
            assert sent_user.count(placeholder) == masked_user.count(placeholder)
            assert sent_system.count(placeholder) == masked_system.count(placeholder)
        assert cc.restore(sent_user) == masked_user
        assert cc.restore(sent_system) == masked_system

        trace = _traces(runtime)[0]
        assert _field(trace, "outcome") == "compressed"
        assert _field(trace, "event") != "compression.failed"
        blob = "\n".join(
            [
                str(runtime.compression_traces),
                str(runtime.records),
                str(runtime.reasoning_decisions),
            ]
        )
        for raw in raw_literals:
            assert raw not in blob
        for placeholder in PLACEHOLDERS:
            assert placeholder not in blob
        assert masked_user[:40] not in blob, "compression trace must not carry prompt text"


def test_f080_ac4_fallback_payload_and_compression_trace_remain_leak_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-080-AC-4/AC-5: the fallback payload and trace are leak-free and prompt-free."""
    cc = _cc()
    system, user = _raw_prompt()
    raw_literals = _raw_literals()
    masked_system, masked_user = mask(system), mask(user)

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("compressor failed")

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_lossless(client)
        _patch_with_aliases(monkeypatch, cc, "compress_pair", boom)
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        call = llm.calls[0]
        assert call["system"] == masked_system and call["user"] == masked_user
        assert _leak_findings(call["system"], raw_literals) == []
        assert _leak_findings(call["user"], raw_literals) == []
        for placeholder in PLACEHOLDERS:
            assert call["user"].count(placeholder) == masked_user.count(placeholder)
        trace = _traces(runtime)[0]
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "outcome") == "fallback"
        blob = "\n".join(
            [
                str(runtime.compression_traces),
                str(runtime.records),
                str(runtime.reasoning_decisions),
            ]
        )
        for raw in raw_literals:
            assert raw not in blob
        for placeholder in PLACEHOLDERS:
            assert placeholder not in blob
        assert masked_user[:40] not in blob, "compression trace must not carry prompt text"
