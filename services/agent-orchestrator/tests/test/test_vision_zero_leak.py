"""M-025 / F-087 acceptance oracles — Redaction & Zero-Leak (AC-9, AC-11).

Wave 1, test-first. The pixel oracle decodes the PNG that actually left the
process (from the outbound payload data URI) and asserts every sensitive region
is a single uniform colour, so an unredacted screenshot cannot pass. The
leak-scan covers the text part, metadata and the whole SQLite database.

Oracle contract pinned here:
- ``elements`` entries are ``{"bbox": [x, y, w, h] (pixels), "kind": ...}``
  with ``kind`` in ``password | sensitive_input | pii_text``; an element whose
  bbox is outside the image (or malformed) makes redaction unverifiable =>
  fail-closed ``REDACTION_FAILED``, 0 outbound bytes, trace ``redacted=0``.
- Text PII (email / phone / card) plus the five SecretMasker groups are
  masked before the payload leaves; raw PII/secret never appears in payload,
  metadata or trace.
- Redacted image bytes are never persisted in DB or evidence; only
  ``vision_traces.image_hash`` (sha256) is.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vision_oracle_support import (
    SAVE_BBOX_NORM,
    SAVE_ELEMENT,
    SettingsClient,
    decode_data_uri,
    fresh_conn,
    image_part,
    make_app,
    make_pattern_png,
    png_decode,
    raw_secret_needles,
    region_pixels,
    run_fallback,
    scan_conn_for,
    secret_fixture,
    text_part,
    trace_rows,
    user_content,
    RaisingLLM,
)

PASSWORD_BBOX = [20, 10, 90, 24]
PII_BBOX = [140, 10, 100, 24]
SENSITIVE_BBOX = [140, 50, 100, 24]
PATTERN_REGIONS = [
    (PASSWORD_BBOX, (0, 0, 255), (255, 0, 0)),
    (PII_BBOX, (0, 180, 0), (255, 140, 0)),
    (SENSITIVE_BBOX, (128, 0, 128), (0, 128, 128)),
]
FIXTURE_ELEMENTS = [
    {"bbox": PASSWORD_BBOX, "kind": "password"},
    {"bbox": PII_BBOX, "kind": "pii_text"},
    {"bbox": SENSITIVE_BBOX, "kind": "sensitive_input"},
    dict(SAVE_ELEMENT),  # non-sensitive element used for hit-test / expected match
]


def test_f087_ac9_redaction_pixels_text_mask_leak_scan_and_fail_closed(tmp_path: Path) -> None:
    """AC-9: sensitive regions blacked out, text masked, 0 raw secret/PII in payload+trace."""
    from app.llm.adapter import LLMReply, ScriptedLLM
    from app.security.secret_masker import PLACEHOLDERS

    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()
    fix = secret_fixture()
    fixture_png = make_pattern_png(300, 200, PATTERN_REGIONS)

    llm = ScriptedLLM([LLMReply(content=json.dumps({"bbox_norm": SAVE_BBOX_NORM}))])
    result = run_fallback(
        conn,
        settings,
        run_id="run-redact",
        step_no=1,
        capture=lambda: fixture_png,
        elements=FIXTURE_ELEMENTS,
        text=fix["text"],
        client=llm,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "RESOLVED", trace_rows(conn, run_id="run-redact")

    payload = getattr(result, "payload")
    content = user_content(payload)
    url = image_part(content)["image_url"]["url"]
    _mime, sent_bytes = decode_data_uri(url)
    assert sent_bytes != fixture_png, "payload image is the raw unredacted fixture"
    w, h, rows = png_decode(sent_bytes)
    assert (w, h) == (300, 200) or (w > 0 and h > 0)

    # Every sensitive region must be a single uniform (black) colour after redaction.
    for bbox, _a, _b in PATTERN_REGIONS:
        pixels = region_pixels(rows, bbox)
        colors = set(pixels)
        assert len(colors) == 1, f"region {bbox} still carries pattern pixels: {len(colors)} colours"
        assert colors != {(0, 0, 255), (255, 0, 0)}, "original password pattern survived"
        assert colors != {(0, 180, 0), (255, 140, 0)}, "original PII pattern survived"
    # The non-sensitive Save button area outside the regions must survive redaction.
    save_pixels = region_pixels(rows, SAVE_ELEMENT["bbox"])
    assert all(px == (255, 255, 255) for px in save_pixels), "redaction touched non-sensitive area"

    # Text part: all 5 SecretMasker placeholders, no raw secret, no raw PII.
    sent_text = text_part(content)
    for placeholder in PLACEHOLDERS:
        assert placeholder in sent_text, f"text part missing {placeholder}"
    for needle in raw_secret_needles(fix):
        assert needle not in sent_text, f"raw secret/PII leaked in text part: {needle[:20]}"

    # Leak-scan the whole payload (metadata included; image base64 decoded bytes excluded).
    scan_blob = json.dumps({k: v for k, v in content if k != "image_url"}).lower()
    scan_blob += " " + json.dumps([{k: v for k, v in m.items() if k != "content"} for m in payload]).lower()
    for needle in raw_secret_needles(fix):
        assert needle.lower() not in scan_blob, f"leak-scan hit in payload metadata: {needle[:20]}"

    # Trace row carries no raw secret/PII and no raw image bytes.
    rows_trace = trace_rows(conn, run_id="run-redact")
    assert len(rows_trace) == 1
    row = rows_trace[0]
    assert int(row["redacted"]) == 1
    assert row["image_hash"] == hashlib.sha256(sent_bytes).hexdigest()
    trace_blob = " ".join(str(v) for v in row.values()).lower()
    for needle in raw_secret_needles(fix):
        assert needle.lower() not in trace_blob, f"leak-scan hit in trace row: {needle[:20]}"
    assert "base64" not in trace_blob

    # Whole database scan: no raw secret/PII and no slice of the outbound image.
    b64_slice = __import__("base64").b64encode(sent_bytes)[:64].decode("ascii")
    db_hits = scan_conn_for(conn, raw_secret_needles(fix) + [b64_slice])
    assert db_hits == [], f"database persisted raw secret/image material: {db_hits}"

    # Fail-closed: a sensitive region outside the image cannot be redacted/verified.
    llm_fail = RaisingLLM()
    before = len(trace_rows(conn))
    failed = run_fallback(
        conn,
        settings,
        run_id="run-badredact",
        step_no=1,
        capture=lambda: fixture_png,
        elements=[{"bbox": [400, 300, 50, 20], "kind": "password"}],
        text=fix["text"],
        client=llm_fail,
        hit_test=lambda x, y: SAVE_ELEMENT,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(failed, "outcome", "")) == "REDACTION_FAILED"
    assert llm_fail.calls == 0, "unverified redaction must not send bytes"
    assert getattr(failed, "payload", None) in (None, [])
    after_rows = trace_rows(conn, run_id="run-badredact")
    assert len(after_rows) == 1
    assert after_rows[0]["outcome"] == "REDACTION_FAILED"
    assert int(after_rows[0]["redacted"]) == 0
    assert after_rows[0]["image_hash"] is None
    assert len(trace_rows(conn)) == before + 1
    bad_blob = " ".join(str(v) for v in after_rows[0].values()).lower()
    for needle in raw_secret_needles(fix):
        assert needle.lower() not in bad_blob


def test_f087_ac11_no_dom_no_image_persistence_and_frozen_artifacts(tmp_path: Path) -> None:
    """AC-11: only redacted image + masked text leave; no image in DB/evidence; no new deps."""
    from app.llm.adapter import LLMReply, ScriptedLLM

    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()
    fix = secret_fixture()
    raw_dom = "<!DOCTYPE html><html><body><div id='password-field'>hunter2-S3cret</div></body></html>"
    element_with_dom = dict(SAVE_ELEMENT)
    element_with_dom["html"] = raw_dom
    llm = ScriptedLLM([LLMReply(content=json.dumps({"bbox_norm": SAVE_BBOX_NORM}))])

    result = run_fallback(
        conn,
        settings,
        run_id="run-dom",
        step_no=1,
        capture=lambda: make_pattern_png(300, 200, PATTERN_REGIONS),
        elements=[*FIXTURE_ELEMENTS, element_with_dom],
        text=fix["text"],
        client=llm,
        hit_test=lambda x, y: element_with_dom,
        viewport=(300, 200),
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "RESOLVED"
    payload = getattr(result, "payload")
    content = user_content(payload)
    payload_blob = json.dumps(content).lower()
    for marker in ("<!doctype", "<html", "<div"):
        assert marker not in payload_blob, f"raw DOM marker {marker} in outbound message"

    sent_url = image_part(content)["image_url"]["url"]
    _, sent_bytes = decode_data_uri(sent_url)
    image_b64 = __import__("base64").b64encode(sent_bytes).decode("ascii")
    # The full data URI (or a large slice of its base64) must not be stored anywhere.
    hits = scan_conn_for(conn, [image_b64[:64], "data:image/", "<html", "<div"])
    assert hits == [], f"image/DOM persisted in database: {hits}"

    # Only metadata (hash) survives in vision_traces.
    row = trace_rows(conn, run_id="run-dom")[0]
    assert row["image_hash"] == hashlib.sha256(sent_bytes).hexdigest()
    assert row["image_hash"] != hashlib.sha256(
        make_pattern_png(300, 200, PATTERN_REGIONS)
    ).hexdigest(), "hash must be over the redacted bytes, not the raw screenshot"

    # No evidence bundle was written in the workspace checkout.
    evidence_root = Path(__file__).resolve().parents[2] / ".ai-qa-test-studio"
    assert not evidence_root.exists() or not any(evidence_root.rglob("*"))

    # Frozen kinds: no new evidence kind, no a11y_snapshot change of behaviour.
    from app.browser.a11y_snapshot import flatten_snapshot
    from app.evidence.store import PROCESS_EVIDENCE_KINDS, V2_KINDS

    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)
    snapshot = {
        "url": "https://example.test/",
        "nodes": [{"role": "button", "name": "Save", "value": ""}],
    }
    flat = flatten_snapshot(snapshot)
    assert isinstance(flat, dict) and flat.get("nodes"), flat
    assert flat["nodes"][0]["role"] == "button"
    assert flat["nodes"][0]["name"] == "Save"

    # No new runtime dependency beyond pydantic/fastapi/uvicorn.
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    deps_block = text.split("dependencies = [", 1)[1].split("\n]", 1)[0]
    deps = [line.strip().strip(",").strip('"') for line in deps_block.splitlines() if line.strip()]
    assert deps == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ], f"runtime dependencies changed: {deps}"
