"""Wave-1 acceptance oracle for M-023/F-080 — context compression.

Every test names the F-080 acceptance criterion it grades (F-080-AC-1..AC-7).
At wave 1 the product feature is not built yet: app.agents.context_compression
does not exist and runtime.py has no pre-call compression hook, so the tests in
this file are expected to fail red until engineering-backend-developer-wave-1
lands the work order. The product module is imported lazily inside helpers so
collection always succeeds and each absence is a clean assertion rather than a
collection error.

Map: docs/modules/M-023-context-memory/qa/acceptance-map.json
Design seam: docs/modules/M-023-context-memory/design/00-design-plan.md
"""
from __future__ import annotations

import hashlib
from contextlib import contextmanager
from types import SimpleNamespace
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.security.secret_masker import mask
from app.settings.registry import DEFAULT_SETTING_KEYS
from app.storage import open_connection

MODE_KEY = "context_compression.mode"
MODES = ("off", "lossless")


def _ph(name: str) -> str:
    return "[" + "REDACTED_" + name + "]"


PH_API = _ph("API_KEY")
PH_JWT = _ph("JWT")
PH_PASS = _ph("PASSWORD")
PH_CONN = _ph("CONN_STR")
PH_PEM = _ph("PRIVATE_KEY")

_JSON_LOG_LINE = (
    '{"ts":"2026-12-19T03:00:00Z","level":"INFO","component":"runner",'
    '"msg":"step completed","case":"TC-001","duration_ms":42}\n'
)


class _Out(BaseModel):
    answer: str


class _Recorder:
    """Records every adapter payload; declares optional reasoning effort support."""

    def __init__(self, replies: list[str], *, supports: bool = False) -> None:
        self.calls: list[dict[str, Any]] = []
        self._replies = list(replies)
        if supports:
            self.supports_reasoning_effort = True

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


def _put_mode(client: TestClient, value: Any, if_revision: Any = 0) -> Any:
    return client.put(
        f"/settings/{MODE_KEY}",
        json={"scope": "global", "scope_id": "", "value": value, "if_revision": if_revision},
    )


def _set_mode(client: TestClient, value: str) -> None:
    response = _put_mode(client, value, 0)
    assert response.status_code == 200, (
        f"PUT /settings/{MODE_KEY}={value!r} refused: {response.status_code} {response.text}"
    )


def _schema(client: TestClient) -> list[dict[str, Any]]:
    response = client.get("/settings/schema")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _item(client: TestClient) -> dict[str, Any]:
    response = client.get(
        "/settings", params={"key": MODE_KEY, "scope": "global", "scope_id": ""}
    )
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [entry["key"] for entry in items] == [MODE_KEY], items
    return items[0]


def _rows(connection: Any) -> list[Any]:
    return connection.execute(
        "SELECT key, scope, scope_id, revision FROM app_settings WHERE key = ?", (MODE_KEY,)
    ).fetchall()


def _detail(response: Any) -> dict[str, Any]:
    body = response.json()
    return body["detail"] if isinstance(body, dict) and isinstance(body.get("detail"), dict) else body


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
            "AgentRuntime exposes no compression_traces trail (F-080-AC-2/AC-5)",
            pytrace=False,
        )
    return list(traces)


def _patch_attr_with_aliases(
    monkeypatch: pytest.MonkeyPatch, module: Any, name: str, replacement: Any
) -> None:
    """Patch a compressor seam in its module and in any runtime-imported alias."""
    original = getattr(module, name)
    monkeypatch.setattr(module, name, replacement)
    import app.agents.runtime as runtime_module

    for attr, value in list(vars(runtime_module).items()):
        if value is original:
            monkeypatch.setattr(runtime_module, attr, replacement)


# -- fixtures ----------------------------------------------------------------


def _repeat_fixture(repeats: int = 520) -> tuple[str, str]:
    system = "You extract a JSON answer from tool output."
    user = "Tool result log:\n" + _JSON_LOG_LINE * repeats
    return system, user


def _unique_prompt() -> str:
    lines = [hashlib.sha256(f"distinct-line-{i}".encode()).hexdigest() for i in range(24)]
    return "Distinct material:\n" + "\n".join(lines)


def _secret_block() -> tuple[str, list[str]]:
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
    pass_kv = "pass" + "word"
    text = "\n".join(
        [
            f"auth: Bearer {api}",
            f"jwt={jwt}",
            "login " + pass_kv + "=" + pwd_value,
            f"db_url={conn}",
            pem,
        ]
    )
    return text, [api, jwt, pwd_value, db_pwd, conn, pem_body]


def _secret_repeat_prompt() -> tuple[str, str, list[str]]:
    secret_text, raws = _secret_block()
    system = "You extract facts from tool logs. backup_db= " + raws[4]
    user = (
        "Tool result log:\n"
        + _JSON_LOG_LINE * 80
        + "\n"
        + secret_text
        + "\nend of log"
    )
    return system, user, raws


def _assert_off_trace(trace: Any, step_key: str, baseline: int) -> None:
    assert _field(trace, "step_key") == step_key
    assert _field(trace, "mode") == "off"
    assert _field(trace, "outcome") == "off"
    assert _field(trace, "event") != "compression.failed"
    assert _field(trace, "tokens_before") == baseline
    assert _field(trace, "tokens_after") == baseline
    assert _field(trace, "tokens_saved") == 0


# --------------------------------------------------------------------------- AC-1


def test_f080_ac1_mode_off_sends_masked_bytes_and_reports_zero_delta() -> None:
    """F-080-AC-1: explicit mode=off is byte-identical masked text and zero delta."""
    system, user, _raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "off")
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        assert call["system"] == masked_system
        assert call["user"] == masked_user
        traces = _traces(runtime)
        assert len(traces) == 1
        _assert_off_trace(traces[0], "log.summarize", baseline)
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


def test_f080_ac1_default_off_without_row_is_zero_delta() -> None:
    """F-080-AC-1: registered key with no stored row resolves to the off default."""
    system, user, _raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, connection):
        assert _rows(connection) == []
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        assert call["system"] == masked_system and call["user"] == masked_user
        traces = _traces(runtime)
        assert len(traces) == 1
        _assert_off_trace(traces[0], "log.summarize", baseline)
        assert runtime.tokens_used == baseline


def test_f080_ac1_unregistered_key_and_empty_catalog_are_zero_delta() -> None:
    """F-080-AC-1: an empty catalog or no settings object never compresses."""
    system, user, _raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(None) as (client, app, _conn):
        for settings_arg in (app.state.settings, None):
            llm = _Recorder(['{"answer": "ok"}'])
            runtime = AgentRuntime(llm, settings=settings_arg)
            runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
            call = llm.calls[0]
            assert call["system"] == masked_system and call["user"] == masked_user
            traces = _traces(runtime)
            assert len(traces) == 1
            _assert_off_trace(traces[0], "log.summarize", baseline)
            assert runtime.tokens_used == baseline


def test_f080_ac1_read_mode_bogus_value_and_raising_resolve_return_off() -> None:
    """F-080-AC-1/AC-7: a corrupt stored value or failing settings lookup means off."""
    cc = _cc()

    class _BogusSettings:
        def resolve(self, **kwargs: Any) -> Any:
            return SimpleNamespace(
                is_set=True, value="gzip", source={"scope": kwargs["scope"]}
            )

    class _RaisingSettings:
        def resolve(self, **kwargs: Any) -> Any:
            raise RuntimeError("settings storage unavailable")

    assert cc.read_mode(None) == "off"
    assert cc.read_mode(_BogusSettings()) == "off"
    assert cc.read_mode(_RaisingSettings()) == "off"


def test_f080_ac1_mode_off_retry_attempts_match_baseline_and_zero_delta() -> None:
    """F-080-AC-1: every retry attempt under mode=off matches pre-feature bytes."""
    system, user, _raws = _secret_repeat_prompt()
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "off")
        llm = _Recorder(["not json", '{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings, max_retries=1)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        baseline_llm = _Recorder(["not json", '{"answer": "ok"}'])
        baseline = AgentRuntime(baseline_llm, settings=None, max_retries=1)
        baseline.run_step("log.summarize", system=system, user=user, schema=_Out)

        assert len(llm.calls) == 2
        assert llm.calls == baseline_llm.calls
        assert runtime.tokens_used == baseline.tokens_used
        assert runtime.records == baseline.records
        traces = _traces(runtime)
        assert len(traces) == 2
        for index, (trace, call) in enumerate(zip(traces, llm.calls), start=1):
            expected = estimate_tokens(call["system"], call["user"])
            _assert_off_trace(trace, "log.summarize", expected)
            assert _field(trace, "attempt") == index


# --------------------------------------------------------------------------- AC-2


def test_f080_ac2_repeated_log_json_fixture_reduces_at_least_20_percent_with_three_metric_numbers() -> None:
    """F-080-AC-2: a >=10k-token repeated fixture saves at least 20% and records three numbers."""
    system, user = _repeat_fixture()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    assert baseline >= 10_000, f"fixture must be >=10k tokens, got {baseline}"
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        traces = _traces(runtime)
        assert len(traces) == 1
        trace = traces[0]
        assert _field(trace, "step_key") == "log.summarize"
        assert _field(trace, "mode") == "lossless"
        assert _field(trace, "outcome") == "compressed"
        assert _field(trace, "event") != "compression.failed"
        before = _field(trace, "tokens_before")
        after = _field(trace, "tokens_after")
        saved = _field(trace, "tokens_saved")
        assert before == baseline and before >= 10_000
        assert after <= 0.80 * before, (
            f"lossless compression must cut >=20% tokens: before={before} after={after}"
        )
        assert saved == before - after and saved > 0, (before, after, saved)
        assert estimate_tokens(call["system"], call["user"]) == after
        assert len(call["user"]) < len(masked_user)
        assert runtime.tokens_used == after
        assert runtime.records[-1].tokens_charged == after


def test_f080_ac2_compression_trace_type_exposes_required_fields_and_alias() -> None:
    """F-080-AC-2: the trace record exposes the three metric numbers and its alias."""
    cc = _cc()
    llm = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(llm)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    traces = _traces(runtime)
    assert len(traces) == 1
    record = traces[0]
    assert isinstance(record, cc.CompressionTrace)
    assert cc.CompressionMetrics is cc.CompressionTrace
    for name in (
        "step_key",
        "attempt",
        "mode",
        "tokens_before",
        "tokens_after",
        "tokens_saved",
        "event",
        "outcome",
    ):
        value = _field(record, name)
        if name in {"step_key", "mode", "outcome"}:
            assert isinstance(value, str), (name, value)
        elif name == "event":
            assert value is None or isinstance(value, str), (name, value)
        else:
            assert isinstance(value, int) and not isinstance(value, bool), (name, value)
    assert runtime.compression_metrics == traces
    assert runtime.compression_decisions == traces


def test_f080_ac2_retry_records_one_metric_trace_per_attempt() -> None:
    """F-080-AC-2: a retried step records metrics and compression per attempt."""
    system, user = _repeat_fixture()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        llm = _Recorder(["not json", '{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings, max_retries=1)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        calls = llm.calls
        assert len(calls) == 2
        traces = _traces(runtime)
        assert len(traces) == 2
        for index, (trace, call) in enumerate(zip(traces, calls), start=1):
            assert _field(trace, "step_key") == "log.summarize"
            assert _field(trace, "attempt") == index
            assert _field(trace, "mode") == "lossless"
            assert _field(trace, "outcome") == "compressed"
            before = _field(trace, "tokens_before")
            after = _field(trace, "tokens_after")
            saved = _field(trace, "tokens_saved")
            assert saved == before - after > 0
            assert after == estimate_tokens(call["system"], call["user"])
            assert len(call["user"]) < len(masked_user)
        assert _field(traces[0], "tokens_before") == baseline
        assert _field(traces[1], "tokens_before") > baseline


def test_f080_ac2_non_repetitive_prompt_is_not_changed_or_inflated() -> None:
    """F-080-AC-2: without repeated regions lossless mode changes nothing."""
    system = "Return a JSON answer."
    user = _unique_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("quick.answer", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        trace = _traces(runtime)[0]
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert _field(trace, "outcome") == "compressed"
        assert call["system"] == masked_system and call["user"] == masked_user


# --------------------------------------------------------------------------- AC-3


def _mixed_raw_text() -> str:
    secret_text, _raws = _secret_block()
    return "\n".join(
        [
            "Run log:",
            _JSON_LOG_LINE * 6,
            _unique_prompt(),
            _JSON_LOG_LINE * 3,
            secret_text,
            "trailing unique " + hashlib.sha256(b"tail").hexdigest(),
        ]
    )


def test_f080_ac3_roundtrip_restores_masked_text_byte_for_byte() -> None:
    """F-080-AC-3: restore(compress(masked)) equals the masked original byte for byte."""
    cc = _cc()
    raw = _mixed_raw_text()
    masked = mask(raw)
    compressed = cc.compress(masked)
    assert compressed != masked
    assert cc.restore(compressed) == masked

    system_masked = mask("System prompt. " + _secret_block()[0])
    system_compressed = cc.compress(system_masked)
    assert cc.restore(system_compressed) == system_masked
    assert cc.restore(cc.compress("")) == ""


def test_f080_ac3_compression_is_deterministic() -> None:
    """F-080-AC-3: two compressor calls on one input produce identical output."""
    cc = _cc()
    masked = mask(_mixed_raw_text())
    first = cc.compress(masked)
    second = cc.compress(masked)
    assert first == second
    assert cc.restore(first) == masked
    assert cc.restore(second) == masked


def test_f080_ac3_marker_like_literals_and_repeat_boundaries_roundtrip_unchanged() -> None:
    """F-080-AC-3: literal marker text and adjacent repeat boundaries survive a round trip."""
    cc = _cc()
    literal_marker = "[[CTX:B:0:24]]"
    literal_escape = "[[CTX:ESC]]"
    open_marker = "[[CTX:"
    text = "\n".join(
        [
            "lead " + literal_marker,
            "repeat boundary",
            "alpha beta gamma delta epsilon zeta",
            "alpha beta gamma delta epsilon zeta",
            literal_escape,
            "repeat boundary",
            open_marker,
            "[[CTX:UNKNOWN]] literal",
            "tail " + literal_escape + literal_marker,
        ]
    )
    assert cc.restore(cc.compress(text)) == text
    assert cc.restore(cc.compress(text)) == cc.restore(cc.compress(text))
    adjacent = ("x" * 30 + "y" * 30) * 4 + "mid" + "x" * 30
    assert cc.restore(cc.compress(adjacent)) == adjacent
    assert cc.restore(cc.compress("short")) == "short"


# --------------------------------------------------------------------------- AC-5


@pytest.mark.parametrize("target", ["compress_pair", "compress"])
def test_f080_ac5_compressor_exception_falls_back_to_masked_original_with_trace_and_baseline_charge(
    monkeypatch: pytest.MonkeyPatch, target: str
) -> None:
    """F-080-AC-5: a raising compressor never fails the step and bills the baseline."""
    cc = _cc()
    system, user, _raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")

        def boom(*args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("compressor exploded")

        _patch_attr_with_aliases(monkeypatch, cc, target, boom)
        llm = _Recorder(['{"answer": "fallback"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        result = runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        assert result.answer == "fallback"
        assert len(llm.calls) == 1
        assert llm.calls[0]["system"] == masked_system
        assert llm.calls[0]["user"] == masked_user
        assert runtime.records[-1].status == "SUCCEEDED"
        traces = _traces(runtime)
        assert len(traces) == 1
        trace = traces[0]
        assert _field(trace, "step_key") == "log.summarize"
        assert _field(trace, "mode") == "lossless"
        assert _field(trace, "outcome") == "fallback"
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


@pytest.mark.parametrize("variant", ["placeholder_count", "roundtrip"])
def test_f080_ac5_invalid_compressed_output_falls_back_when_placeholder_or_roundtrip_check_fails(
    monkeypatch: pytest.MonkeyPatch, variant: str
) -> None:
    """F-080-AC-5: output failing the placeholder or round-trip safety check falls back."""
    cc = _cc()
    system, user, _raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    expected_password_count = masked_user.count(PH_PASS)
    assert expected_password_count >= 1
    original_pair = cc.compress_pair

    def tampered(system_arg: str, user_arg: str) -> tuple[str, str]:
        out_system, out_user = original_pair(system_arg, user_arg)
        if variant == "placeholder_count":
            if out_user.count(PH_PASS) == expected_password_count:
                out_user = out_user.replace(PH_PASS, "[TAMPERED_PASSWORD]")
        else:
            out_user = out_user + "TAMPER"
        return out_system, out_user

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        _patch_attr_with_aliases(monkeypatch, cc, "compress_pair", tampered)
        llm = _Recorder(['{"answer": "safe"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        result = runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        assert result.answer == "safe"
        assert llm.calls[0]["system"] == masked_system
        assert llm.calls[0]["user"] == masked_user
        assert runtime.records[-1].status == "SUCCEEDED"
        trace = _traces(runtime)[0]
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "outcome") == "fallback"
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


def test_f080_ac5_verify_rejects_mask_unstable_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-080-AC-5: output that round-trips but is not SecretMasker-stable falls back."""
    cc = _cc()
    unit = " abcdefghijklmnopqrstuvwxyz0123456789"
    original_user = unit + "post" + "gres://" + unit
    original_system = "Return a JSON answer."
    candidate_user = unit + "post" + "gres://[[CTX:B:0:37]]"
    masked_system, masked_user = mask(original_system), mask(original_user)
    assert masked_system == original_system and masked_user == original_user
    baseline = estimate_tokens(masked_system, masked_user)

    # The candidate is otherwise valid — exact round-trip, equal placeholder
    # counts, shorter — yet SecretMasker would rewrite it on the wire.
    assert cc.restore(candidate_user) == original_user
    assert len(candidate_user) <= len(original_user)
    assert mask(candidate_user) != candidate_user
    assert (
        cc.verify(original_system, original_user, original_system, candidate_user)
        is False
    )

    def mask_unstable(system_arg: str, user_arg: str) -> tuple[str, str]:
        assert system_arg == masked_system and user_arg == masked_user
        return system_arg, candidate_user

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        _patch_attr_with_aliases(monkeypatch, cc, "compress_pair", mask_unstable)
        llm = _Recorder(['{"answer": "safe"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        result = runtime.run_step(
            "log.summarize", system=original_system, user=original_user, schema=_Out
        )

        assert result.answer == "safe"
        assert llm.calls[0]["system"] == masked_system
        assert llm.calls[0]["user"] == masked_user
        assert runtime.records[-1].status == "SUCCEEDED"
        trace = _traces(runtime)[0]
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "outcome") == "fallback"
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


def test_f080_ac5_restore_rejects_out_of_range_and_huge_expansion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-080-AC-5: hostile markers raise ValueError before any append and fall back."""
    cc = _cc()
    for hostile in ("a[[CTX:B:0:999999999]]", "ab[[CTX:B:0:50]]"):
        with pytest.raises(ValueError):
            cc.restore(hostile)

    original_system = "Return a JSON answer."
    original_user = "a" + "z" * 40
    hostile_user = "a[[CTX:B:0:999999999]]"
    masked_system, masked_user = mask(original_system), mask(original_user)
    assert masked_user == original_user
    baseline = estimate_tokens(masked_system, masked_user)
    for candidate_original, candidate in (
        (original_user, hostile_user),
        ("ab" + "z" * 30, "ab[[CTX:B:0:50]]"),
    ):
        assert len(candidate) <= len(candidate_original)
        assert (
            cc.verify(original_system, candidate_original, original_system, candidate)
            is False
        )

    def expanding(system_arg: str, user_arg: str) -> tuple[str, str]:
        assert system_arg == masked_system and user_arg == masked_user
        return system_arg, hostile_user

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        _patch_attr_with_aliases(monkeypatch, cc, "compress_pair", expanding)
        llm = _Recorder(['{"answer": "safe"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        result = runtime.run_step(
            "log.summarize", system=original_system, user=original_user, schema=_Out
        )

        assert result.answer == "safe"
        assert llm.calls[0]["system"] == masked_system
        assert llm.calls[0]["user"] == masked_user
        assert runtime.records[-1].status == "SUCCEEDED"
        trace = _traces(runtime)[0]
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "outcome") == "fallback"
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


def test_f080_ac5_restore_mismatch_equal_length_tamper_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-080-AC-5: equal-length, mask-stable, equal-count output that restores to a
    different text is rejected by the round-trip check and falls back to baseline."""
    cc = _cc()
    original_system = "Return a JSON answer."
    original_user = "abcdefghijklmnopqrstuvwxyz0123456789"
    candidate_user = "abcdefghijklmnopqrstuvwxyz012345678X"
    masked_system, masked_user = mask(original_system), mask(original_user)
    assert masked_user == original_user
    baseline = estimate_tokens(masked_system, masked_user)

    assert len(candidate_user) == len(original_user)
    for placeholder in (PH_API, PH_JWT, PH_PASS, PH_CONN, PH_PEM):
        assert candidate_user.count(placeholder) == original_user.count(placeholder)
    assert mask(candidate_user) == candidate_user
    assert cc.restore(candidate_user) == candidate_user
    assert (
        cc.verify(original_system, original_user, original_system, candidate_user)
        is False
    )

    def restore_mismatch(system_arg: str, user_arg: str) -> tuple[str, str]:
        assert system_arg == masked_system and user_arg == masked_user
        return system_arg, candidate_user

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        _patch_attr_with_aliases(monkeypatch, cc, "compress_pair", restore_mismatch)
        llm = _Recorder(['{"answer": "safe"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        result = runtime.run_step(
            "log.summarize", system=original_system, user=original_user, schema=_Out
        )

        assert result.answer == "safe"
        assert llm.calls[0]["system"] == masked_system
        assert llm.calls[0]["user"] == masked_user
        assert runtime.records[-1].status == "SUCCEEDED"
        trace = _traces(runtime)[0]
        assert _field(trace, "event") == "compression.failed"
        assert _field(trace, "outcome") == "fallback"
        assert _field(trace, "tokens_before") == baseline
        assert _field(trace, "tokens_after") == baseline
        assert _field(trace, "tokens_saved") == 0
        assert runtime.tokens_used == baseline
        assert runtime.records[-1].tokens_charged == baseline


# --------------------------------------------------------------------------- AC-6


def test_f080_ac6_compressor_receives_only_masked_text_never_raw_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-080-AC-6: mask runs first, so the compressor sees placeholders and no raw secret."""
    cc = _cc()
    system, user, raws = _secret_repeat_prompt()
    masked_system, masked_user = mask(system), mask(user)
    for raw in raws:
        assert raw not in masked_user and raw not in masked_system
    original_pair = cc.compress_pair
    seen: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append((args, kwargs))
        return original_pair(*args, **kwargs)

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        _patch_attr_with_aliases(monkeypatch, cc, "compress_pair", spy)
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)

        assert len(seen) == 1, seen
        args, kwargs = seen[0]
        strings = [value for value in list(args) + list(kwargs.values()) if isinstance(value, str)]
        assert len(strings) == 2
        assert set(strings) == {masked_system, masked_user}, (
            "compressor must receive the masked pair, not raw or post-budget text"
        )
        blob = "\n".join(strings)
        for raw in raws:
            assert raw not in blob
        for placeholder in (PH_API, PH_JWT, PH_PASS, PH_CONN, PH_PEM):
            assert blob.count(placeholder) == (
                masked_system.count(placeholder) + masked_user.count(placeholder)
            )
        call = llm.calls[0]
        assert call["user"] != masked_user and len(call["user"]) < len(masked_user)
        for raw in raws:
            assert raw not in call["system"] and raw not in call["user"]


def test_f080_ac6_budget_gate_and_charge_use_post_compression_tokens() -> None:
    """F-080-AC-6: a prompt over the baseline budget passes after lossless compression."""
    system, user = _repeat_fixture()
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    budget = baseline - 1

    refused_llm = _Recorder(['{"answer": "never"}'])
    with pytest.raises(StepFailed) as caught:
        AgentRuntime(refused_llm, token_budget=budget).run_step(
            "log.summarize", system=system, user=user, schema=_Out
        )
    reason = getattr(caught.value, "reason", None)
    assert reason == "budget_exceeded" or "budget_exceeded" in str(caught.value)
    assert refused_llm.calls == []

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings, token_budget=budget)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        trace = _traces(runtime)[0]
        after = _field(trace, "tokens_after")
        assert _field(trace, "tokens_saved") == _field(trace, "tokens_before") - after > 0
        assert after <= budget
        assert len(llm.calls) == 1
        assert runtime.records[-1].status == "SUCCEEDED"
        assert runtime.tokens_used == after
        assert runtime.records[-1].tokens_charged == after
        assert estimate_tokens(call["system"], call["user"]) == after
        assert runtime.attempt_charge(call["system"], call["user"], call["max_tokens"]) == after


def test_f080_ac6_adapter_receives_exact_compressed_text() -> None:
    """F-080-AC-6: the adapter payload is exactly the compressor output of the masked pair."""
    cc = _cc()
    system, user = _repeat_fixture()
    masked_system, masked_user = mask(system), mask(user)
    expected_system, expected_user = cc.compress_pair(masked_system, masked_user)
    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "lossless")
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        assert call["system"] == expected_system
        assert call["user"] == expected_user
        assert call["user"] != masked_user and len(call["user"]) < len(masked_user)
        assert cc.restore(call["user"]) == masked_user
        assert cc.restore(call["system"]) == masked_system


def test_f080_ac6_mode_off_preserves_m017_level_effort_charge_and_trail() -> None:
    """F-080-AC-6: mode=off leaves M-017 decisions, charge and trails unchanged."""
    system, user = _repeat_fixture(repeats=40)
    masked_system, masked_user = mask(system), mask(user)
    baseline_llm = _Recorder(['{"answer": "ok"}'], supports=True)
    baseline = AgentRuntime(baseline_llm, settings=None)
    baseline.run_step("analysis.design", system=system, user=user, schema=_Out)

    with _client(_shipped_keys()) as (client, app, _conn):
        _set_mode(client, "off")
        off_llm = _Recorder(['{"answer": "ok"}'], supports=True)
        off = AgentRuntime(off_llm, settings=app.state.settings)
        off.run_step("analysis.design", system=system, user=user, schema=_Out)

        assert off_llm.calls == baseline_llm.calls
        assert off.tokens_used == baseline.tokens_used == estimate_tokens(
            masked_system, masked_user
        )
        assert off.records == baseline.records
        assert off.reasoning_decisions == baseline.reasoning_decisions
        off_trace = off.reasoning_decisions[-1]
        base_trace = baseline.reasoning_decisions[-1]
        for name in ("level", "effort", "effort_sent", "token_ceiling", "reason"):
            assert _field(off_trace, name) == _field(base_trace, name), name


# --------------------------------------------------------------------------- AC-7


def test_f080_ac7_schema_declares_context_compression_mode_enum_off_lossless_default_off() -> None:
    """F-080-AC-7: create_app(settings_keys=...) installs one enum key, default off, plain."""
    cc = _cc()
    keys = cc.CONTEXT_COMPRESSION_SETTING_KEYS
    assert isinstance(keys, tuple) and len(keys) == 1, keys
    spec = keys[0]
    assert spec.key == MODE_KEY
    assert spec.type == "enum"
    assert list(spec.enum) == list(MODES), spec.enum
    assert spec.default == "off"
    assert spec.secret is False
    assert spec.restart is False
    assert spec.allowed_scopes
    assert getattr(cc, "COMPRESSION_SETTING_KEYS", None) == keys

    with _client(keys) as (client, app, connection):
        items = _schema(client)
        assert [item["key"] for item in items] == [MODE_KEY], items
        item = items[0]
        assert item["type"] == "enum"
        assert set(item["enum"]) == set(MODES) and len(item["enum"]) == 2, item
        assert item["default"] == "off"
        assert item["secret"] is False
        assert item["restart"] is False
        stored = _item(client)
        assert stored["value"] == "off"
        assert stored["source"] == "default"
        assert stored["secret"] is False
        assert _rows(connection) == []


def test_f080_ac7_put_lossless_persists_and_invalid_value_is_422_enum_violation_with_zero_rows() -> None:
    """F-080-AC-7: valid enum write persists; out-of-enum values are 422 and write no row."""
    cc = _cc()
    with _client(cc.CONTEXT_COMPRESSION_SETTING_KEYS) as (client, app, connection):
        ok = _put_mode(client, "lossless", 0)
        assert ok.status_code == 200, ok.text
        body = ok.json()
        assert body["key"] == MODE_KEY and body["revision"] == 1, body
        rows = _rows(connection)
        assert len(rows) == 1 and rows[0][3] == 1, rows
        stored = _item(client)
        assert stored["value"] == "lossless", stored
        assert stored["source"] == {"scope": "global", "scope_id": ""}, stored

        for bad in ("lossy", "", "Lossless", "lossless ", "gzip"):
            response = _put_mode(client, bad, 1)
            assert response.status_code == 422, (bad, response.text)
            detail = _detail(response)
            assert detail["code"] == "enum_violation", (bad, detail)
            assert detail["key"] == MODE_KEY, (bad, detail)
            assert set(detail["allowed"]) == set(MODES), (bad, detail)
        assert len(_rows(connection)) == 1
        assert _item(client)["value"] == "lossless"

    with _client(cc.CONTEXT_COMPRESSION_SETTING_KEYS) as (client, app, connection):
        refused = _put_mode(client, "lossy", 0)
        assert refused.status_code == 422, refused.text
        assert _detail(refused)["code"] == "enum_violation"
        assert _rows(connection) == []
        assert _item(client)["value"] == "off"


def test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression() -> None:
    """F-080-AC-7: SHIPPED_SETTING_KEYS adds the mode key without dropping module keys."""
    from app.agents.profiles import AGENT_SETTING_KEYS
    from app.agents.reasoning_settings import REASONING_SETTING_KEYS
    from app.api.server import SHIPPED_SETTING_KEYS
    from app.evaluation.settings import EVALUATION_SETTING_KEYS
    from app.evidence.video import EVIDENCE_SETTING_KEYS
    from app.learning.settings import LEARNING_SETTING_KEYS
    from app.llm.recommendation import RECOMMEND_SETTING_KEYS
    from app.llm.router import ROUTER_SETTING_KEYS
    from app.mcp.connection_keys import MCP_SETTING_KEYS
    from app.memory import MEMORY_SETTING_KEYS
    from app.models.model_keys import MODEL_SETTING_KEYS
    from app.security_scan.settings import SECURITY_SETTING_KEYS
    from app.settings.registry import (
        EXPLORER_SETTING_KEYS,
        SKILL_SETTING_KEYS,
        STORAGE_SETTING_KEYS,
        TARGET_SETTING_KEYS,
        UI_SETTING_KEYS,
        USAGE_SETTING_KEYS,
    )
    from app.vision.settings import VISION_SETTING_KEYS

    _cc()
    existing = [
        *MODEL_SETTING_KEYS,
        *REASONING_SETTING_KEYS,
        *MCP_SETTING_KEYS,
        *SKILL_SETTING_KEYS,
        *UI_SETTING_KEYS,
        *TARGET_SETTING_KEYS,
        *SECURITY_SETTING_KEYS,
        *VISION_SETTING_KEYS,
        *AGENT_SETTING_KEYS,
        *USAGE_SETTING_KEYS,
        # M-031 / F-103: storage.retention.* merged into the shipped catalog.
        *STORAGE_SETTING_KEYS,
        # M-023 / F-081: memory.* merged into the shipped catalog.
        *MEMORY_SETTING_KEYS,
        # M-030 / F-127: evaluation.cross_model.enabled merged into the shipped catalog.
        *EVALUATION_SETTING_KEYS,
        # M-035 / F-114..F-116: learning.enabled merged into the shipped catalog.
        *LEARNING_SETTING_KEYS,
        # M-013 / F-118: evidence.video.enabled merged into the shipped catalog.
        *EVIDENCE_SETTING_KEYS,
        # M-010 / F-105: explorer.context_aware.* merged into the shipped catalog.
        *EXPLORER_SETTING_KEYS,
        # M-034 / F-112: models.routing_bindings merged into the shipped catalog.
        *ROUTER_SETTING_KEYS,
        # M-034 / F-113: models.recommend.* merged into the shipped catalog.
        *RECOMMEND_SETTING_KEYS.values(),
    ]
    keys = [spec.key for spec in SHIPPED_SETTING_KEYS]
    assert keys.count(MODE_KEY) == 1, keys
    assert len(keys) == len(set(keys)), f"duplicate shipped keys: {keys}"
    assert set(keys) == {spec.key for spec in existing} | {MODE_KEY}
    with _client(SHIPPED_SETTING_KEYS) as (client, app, _conn):
        schema = {item["key"]: item for item in _schema(client)}
        assert MODE_KEY in schema
        for spec in existing:
            assert spec.key in schema, f"{spec.key} dropped from shipped schema"
        assert _put_mode(client, "lossless", 0).status_code == 200


def test_f080_ac7_default_catalog_empty_bare_app_boots_and_runs_mode_off() -> None:
    """F-080-AC-7: DEFAULT_SETTING_KEYS stays empty and a bare app boots with mode=off."""
    assert DEFAULT_SETTING_KEYS == ()
    system, user = _repeat_fixture(repeats=30)
    masked_system, masked_user = mask(system), mask(user)
    baseline = estimate_tokens(masked_system, masked_user)
    with _client(None) as (client, app, _conn):
        assert [spec.key for spec in app.state.settings_registry] == []
        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        assert _schema(client) == []
        llm = _Recorder(['{"answer": "ok"}'])
        runtime = AgentRuntime(llm, settings=app.state.settings)
        runtime.run_step("log.summarize", system=system, user=user, schema=_Out)
        call = llm.calls[0]
        assert call["system"] == masked_system and call["user"] == masked_user
        traces = _traces(runtime)
        assert len(traces) == 1
        _assert_off_trace(traces[0], "log.summarize", baseline)


def test_f080_ac7_http_write_of_lossless_takes_effect_for_next_run_step() -> None:
    """F-080-AC-7: writing lossless via HTTP changes the next step from off to compressed."""
    system, user = _repeat_fixture()
    masked_system, masked_user = mask(system), mask(user)
    with _client(_shipped_keys()) as (client, app, _conn):
        first_llm = _Recorder(['{"answer": "off"}'])
        first = AgentRuntime(first_llm, settings=app.state.settings)
        first.run_step("log.summarize", system=system, user=user, schema=_Out)
        assert first_llm.calls[0]["user"] == masked_user
        assert _field(_traces(first)[0], "tokens_saved") == 0

        ok = _put_mode(client, "lossless", 0)
        assert ok.status_code == 200, ok.text

        second_llm = _Recorder(['{"answer": "on"}'])
        second = AgentRuntime(second_llm, settings=app.state.settings)
        second.run_step("log.summarize", system=system, user=user, schema=_Out)
        assert len(second_llm.calls[0]["user"]) < len(masked_user)
        assert second_llm.calls[0]["system"] == masked_system
        trace = _traces(second)[0]
        assert _field(trace, "mode") == "lossless"
        assert _field(trace, "tokens_saved") > 0
