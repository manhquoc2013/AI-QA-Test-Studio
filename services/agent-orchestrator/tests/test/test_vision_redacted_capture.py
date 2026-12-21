"""M-025 / F-087 acceptance oracles — Redacted Capture & Multimodal Adapter.

Covers AC-8 (adapter content-list), AC-10 (bytes cap/downscale/hash),
AC-12 (adapter error) and AC-13 (ADR-020 pre-call order). AC-9/AC-11 live in
``test_vision_zero_leak.py``.

Wave 1, test-first. Oracle contract pinned here:
- ``app.llm.adapter.build_vision_messages(text=..., image=..., system="",
  mime="image/png")`` returns OpenAI-style messages whose user content is the
  content-list ``[{"type": "text", "text": <masked>},
  {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}]``.
- ``app.vision.capture_redacted(capture, *, elements=(), text="",
  max_image_bytes=262144, viewport=(w, h))`` returns a ``CapturedImage`` with
  ``.data`` (bytes), ``.mime``, ``.width``, ``.height``, ``.sha256``,
  ``.redacted``.
- ``app.vision.run_vision_fallback(connection, settings, *, ..., compressor=None,
  budget_gate=None)``: text is masked, then compressed (text part only), then
  the optional ``budget_gate(messages) -> bool`` sees the exact payload, then
  the client's ``chat(messages=..., model=...)`` is called.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vision_oracle_support import (
    SAVE_ELEMENT,
    SAVE_BBOX_NORM,
    SettingsClient,
    build_vision_messages,
    capture_redacted,
    decode_data_uri,
    fresh_conn,
    image_part,
    make_app,
    make_noise_png,
    make_png,
    png_decode,
    run_fallback,
    secret_fixture,
    text_part,
    trace_rows,
    user_content,
    CapturingOpener,
    RaisingLLM,
)


def test_f087_ac8_adapter_content_list_masks_text_keeps_image_and_text_only_unchanged() -> None:
    """AC-8: [text,image_url] content-list, 5 secret groups masked, data URI intact."""
    from app.llm.adapter import LLMReply, OpenAICompatibleClient, ScriptedLLM
    from app.security.secret_masker import (
        API_KEY,
        CONN_STR,
        JWT,
        PASSWORD,
        PLACEHOLDERS,
        PRIVATE_KEY,
        mask_value,
    )

    fix = secret_fixture()
    png = make_png(40, 30)
    messages = build_vision_messages(text=fix["text"], image=png, mime="image/png")
    assert isinstance(messages, list) and messages
    content = user_content(messages)
    assert [part.get("type") for part in content] == ["text", "image_url"], content
    text = text_part(content)
    for placeholder in (API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY):
        assert placeholder in text, f"text part lost {placeholder}"
    assert len(PLACEHOLDERS) == 5
    for needle in (fix["api"], fix["bearer"], fix["jwt"], fix["conn"], fix["password"]):
        assert needle not in text, "raw secret leaked into text part"
    assert fix["pem"].splitlines()[1] not in text

    url = image_part(content)["image_url"]["url"]
    mime, decoded = decode_data_uri(url)
    assert mime == "image/png" and decoded == png

    # mask_value must never alter the image data URI or the placeholders.
    masked = mask_value(messages)
    masked_content = user_content(masked)
    assert image_part(masked_content)["image_url"]["url"] == url
    masked_text = text_part(masked_content)
    for placeholder in (API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY):
        assert masked_text.count(placeholder) == text.count(placeholder)
    _, decoded_masked = decode_data_uri(image_part(masked_content)["image_url"]["url"])
    assert decoded_masked == png

    # Raw HTML/DOM must never be carried in a part: either refused or stripped.
    from app.llm.adapter import LLMError

    dirty = "<!DOCTYPE html><html><body><div id='x'>Save</div></body></html>"
    try:
        dirty_messages = build_vision_messages(text=dirty, image=png)
    except LLMError:
        dirty_messages = None
    if dirty_messages is not None:
        blob = json.dumps(dirty_messages).lower()
        for marker in ("<!doctype", "<html", "<div"):
            assert marker not in blob, f"raw DOM marker {marker!r} leaked into payload"

    # ScriptedLLM records the exact content-list.
    llm = ScriptedLLM([LLMReply(content=json.dumps({"bbox_norm": SAVE_BBOX_NORM}))])
    reply = llm.chat(messages=messages, model="vision-model")
    assert reply.content
    assert len(llm.chat_calls) == 1
    recorded = llm.chat_calls[0]["messages"]
    assert recorded[-1]["content"] == content
    assert [p.get("type") for p in recorded[-1]["content"]] == ["text", "image_url"]

    # Text-only callers keep their shape byte-for-byte.
    opener = CapturingOpener()
    client = OpenAICompatibleClient(
        base_url="http://127.0.0.1:9/v1", api_key="k", model="m", opener=opener
    )
    assert client.complete(system="sys", user="usr", model="m") == '{"bbox_norm":[0.18,0.42,0.1,0.1]}'
    payload = opener.payloads[0]
    assert payload["model"] == "m" and payload["temperature"] == 0.0
    assert payload["messages"] == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "usr"},
    ]

    # Chat with the vision content-list sends the data URI and masked text verbatim.
    opener2 = CapturingOpener()
    client2 = OpenAICompatibleClient(
        base_url="http://127.0.0.1:9/v1", api_key="k", model="m", opener=opener2
    )
    client2.chat(messages=messages, model="m")
    sent = opener2.payloads[0]["messages"]
    sent_content = user_content(sent)
    sent_url = image_part(sent_content)["image_url"]["url"]
    assert hashlib.sha256(decode_data_uri(sent_url)[1]).digest() == hashlib.sha256(png).digest()
    sent_text = text_part(sent_content)
    for needle in (fix["api"], fix["password"]):
        assert needle not in sent_text

    scripted = ScriptedLLM([LLMReply(content="ok")])
    assert scripted.complete(system="s", user="u", model="mm", max_tokens=7) == "ok"
    assert set(scripted.calls[0]) == {"system", "user", "model", "max_tokens"}
    assert scripted.calls[0]["system"] == "s" and scripted.calls[0]["user"] == "u"


def test_f087_ac10_bytes_cap_downscale_determinism_hash_and_impossible_cap(
    tmp_path: Path,
) -> None:
    """AC-10: deterministic downscale to <= max_image_bytes, sha256 trace, cap failures."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()

    noise = make_noise_png(600, 600)
    assert len(noise) > 262144, "fixture must exceed the default bytes cap"

    captured = capture_redacted(noise, elements=[], text="", max_image_bytes=262144)
    data = getattr(captured, "data")
    assert len(data) <= 262144, f"image still {len(data)} bytes"
    assert getattr(captured, "sha256") == hashlib.sha256(data).hexdigest()
    assert getattr(captured, "mime") == "image/png"
    png_decode(data)  # still a decodable PNG

    again = capture_redacted(noise, elements=[], text="", max_image_bytes=262144)
    assert getattr(again, "data") == data
    assert getattr(again, "sha256") == getattr(captured, "sha256")

    # Pipeline records the hash of the exact bytes attached to the payload.
    from app.llm.adapter import LLMReply, ScriptedLLM

    llm = ScriptedLLM([LLMReply(content=json.dumps({"bbox_norm": SAVE_BBOX_NORM}))])
    result = run_fallback(
        conn,
        settings,
        capture=lambda: noise,
        elements=[SAVE_ELEMENT],
        text="Save",
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
        hit_test=lambda x, y: SAVE_ELEMENT,
        client=llm,
    )
    assert str(getattr(result, "outcome", "")) == "RESOLVED"
    messages = getattr(result, "payload")
    sent_url = image_part(user_content(messages))["image_url"]["url"]
    sent_bytes = decode_data_uri(sent_url)[1]
    assert len(sent_bytes) <= 262144
    sent_hash = hashlib.sha256(sent_bytes).hexdigest()
    rows = trace_rows(conn)
    assert len(rows) == 1 and rows[0]["outcome"] == "RESOLVED"
    assert rows[0]["image_hash"] == sent_hash
    assert int(rows[0]["redacted"]) == 1

    # Impossible cap: smallest valid PNG header is bigger than 10 bytes.
    SettingsClient(client).ok("vision.max_image_bytes", 10)
    llm2 = RaisingLLM()
    result = run_fallback(
        conn,
        settings,
        run_id="run-cap",
        step_no=1,
        capture=lambda: make_png(40, 30),
        elements=[],
        text="Save",
        client=llm2,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "IMAGE_TOO_LARGE"
    assert llm2.calls == 0
    cap_rows = trace_rows(conn, run_id="run-cap")
    assert len(cap_rows) == 1
    assert cap_rows[0]["outcome"] == "IMAGE_TOO_LARGE"
    assert cap_rows[0]["image_hash"] is None

    # Corrupt image bytes => CAPTURE_FAILED, 0 outbound.
    result = run_fallback(
        conn,
        settings,
        run_id="run-corrupt",
        step_no=1,
        capture=lambda: b"this is not an image",
        elements=[],
        text="Save",
        client=llm2,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "CAPTURE_FAILED"
    assert llm2.calls == 0
    corrupt_rows = trace_rows(conn, run_id="run-corrupt")
    assert len(corrupt_rows) == 1 and corrupt_rows[0]["image_hash"] is None


def test_f087_ac12_adapter_error_row_no_retry_storm_and_a11y_fallback_intact(
    tmp_path: Path,
) -> None:
    """AC-12: adapter error => ADAPTER_ERROR row with provider/model/hash, 1 call, a11y intact."""
    from app.llm.adapter import LLMTimeoutError

    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()
    fix = secret_fixture()

    llm = RaisingLLM(LLMTimeoutError("vision endpoint timed out"))
    result = run_fallback(
        conn,
        settings,
        run_id="run-adapt",
        step_no=1,
        capture=lambda: make_png(300, 200),
        elements=[],
        text=fix["text"],
        client=llm,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "ADAPTER_ERROR"
    assert llm.calls == 1, "vision must not retry in a storm (max_calls_per_step=1)"
    rows = trace_rows(conn, run_id="run-adapt")
    assert len(rows) == 1
    row = rows[0]
    assert row["outcome"] == "ADAPTER_ERROR"
    assert row["provider"] and row["model"] == "vision-model"
    expected_hash = hashlib.sha256(make_png(300, 200)).hexdigest()
    assert row["image_hash"] == expected_hash
    assert row["reason"]
    cell_text = " ".join(str(v) for v in row.values())
    for needle in (fix["api"], fix["password"], fix["jwt"]):
        assert needle not in cell_text

    # The caller keeps the a11y-failure behaviour: no locator, source none.
    from vision_oracle_support import resolve_locator

    resolved = resolve_locator([], vision=lambda: result)
    assert getattr(resolved, "source", None) == "none"
    assert getattr(resolved, "selector", None) in (None, "")

    # Adapter failure counts toward the circuit breaker: a second failure opens it.
    llm2 = RaisingLLM(LLMTimeoutError("second timeout"))
    second = run_fallback(
        conn,
        settings,
        run_id="run-adapt",
        case_id="TC-VISION",
        step_no=2,
        capture=lambda: make_png(300, 200),
        elements=[],
        text="Save",
        client=llm2,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(second, "outcome", "")) == "ADAPTER_ERROR"
    third = run_fallback(
        conn,
        settings,
        run_id="run-adapt",
        case_id="TC-VISION",
        step_no=3,
        capture=lambda: make_png(300, 200),
        elements=[],
        text="Save",
        client=RaisingLLM(LLMTimeoutError("must not be called")),
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(third, "outcome", "")) == "CIRCUIT_OPEN"
    assert trace_rows(conn, run_id="run-adapt", step_no=3)[0]["outcome"] == "CIRCUIT_OPEN"


def test_f087_ac13_pre_call_order_mask_compress_budget_gate_then_adapter(tmp_path: Path) -> None:
    """AC-13: mask -> compress text parts -> budget gate -> adapter; image untouched."""
    from app.agents.context_compression import compress
    from app.llm.adapter import LLMReply, ScriptedLLM
    from app.security.secret_masker import PASSWORD, PLACEHOLDERS

    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()
    fix = secret_fixture()

    events: list[tuple[str, object]] = []
    compressor_inputs: list[str] = []

    def compressor(text: str) -> str:
        assert isinstance(text, str), "compressor only ever sees the text part"
        compressor_inputs.append(text)
        events.append(("compress", len(text)))
        return compress(text)

    seen_by_gate: list[object] = []

    def budget_gate(messages):
        seen_by_gate.append(messages)
        events.append(("budget", messages))
        return True

    class RecordingLLM(ScriptedLLM):
        def chat(self, **kwargs):
            events.append(("adapter", kwargs.get("messages")))
            return super().chat(**kwargs)

    llm = RecordingLLM([LLMReply(content=json.dumps({"bbox_norm": SAVE_BBOX_NORM}))])
    result = run_fallback(
        conn,
        settings,
        run_id="run-order",
        step_no=1,
        capture=lambda: make_png(300, 200),
        elements=[],
        text=fix["text"] + " repeated block repeated block repeated block repeated block",
        client=llm,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
        compressor=compressor,
        budget_gate=budget_gate,
    )
    assert str(getattr(result, "outcome", "")) == "RESOLVED", trace_rows(conn, run_id="run-order")

    kinds = [kind for kind, _ in events]
    assert kinds == ["compress", "budget", "adapter"], events

    # Mask happens before compression: compressor input already carries placeholders.
    assert compressor_inputs, "compressor was not invoked"
    comp_in = compressor_inputs[0]
    assert PASSWORD in comp_in
    for needle in (fix["api"], fix["password"], fix["jwt"], fix["conn"]):
        assert needle not in comp_in, "raw secret reached the compressor (mask must come first)"
    assert len(PLACEHOLDERS) == 5

    # Budget gate sees exactly the payload handed to the adapter, post-compression.
    gate_payload = seen_by_gate[0]
    adapter_payload = events[-1][1]
    assert gate_payload == adapter_payload
    assert getattr(result, "payload") == adapter_payload

    content = user_content(adapter_payload)
    sent_text = text_part(content)
    sent_url = image_part(content)["image_url"]["url"]
    for placeholder in PLACEHOLDERS:
        assert sent_text.count(placeholder) == comp_in.count(placeholder), (
            "compression must not alter [REDACTED_*] placeholders"
        )
    # The image data URI is preserved byte-for-byte through mask + compression.
    _, sent_bytes = decode_data_uri(sent_url)
    assert sent_bytes == make_png(300, 200)
    assert llm.chat_calls[0]["messages"] == adapter_payload

    # A failing budget gate blocks the adapter and writes a refused trace row.
    events2: list[str] = []

    def deny_gate(messages):
        events2.append("budget")
        return False

    class DenyLLM(ScriptedLLM):
        def chat(self, **kwargs):
            events2.append("adapter")
            return super().chat(**kwargs)

    llm2 = DenyLLM([LLMReply(content="must not be used")])
    result2 = run_fallback(
        conn,
        settings,
        run_id="run-budget-gate",
        step_no=1,
        capture=lambda: make_png(300, 200),
        elements=[],
        text="Save " + "repeated * 8 " * 8,
        client=llm2,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
        compressor=compress,
        budget_gate=deny_gate,
    )
    assert str(getattr(result2, "outcome", "")) == "BUDGET_EXHAUSTED"
    assert events2 == ["budget"]
    assert llm2.chat_calls == []
    rows = trace_rows(conn, run_id="run-budget-gate")
    assert len(rows) == 1 and rows[0]["outcome"] == "BUDGET_EXHAUSTED"
    assert rows[0]["image_hash"] is None
