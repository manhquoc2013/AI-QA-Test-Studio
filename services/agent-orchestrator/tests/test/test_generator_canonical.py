"""M-011 acceptance oracle (QA wave 1): canonical primitives — ``app.generator.canonical``.

Authored BEFORE the implementation (WO-gen-canonical). Every node is expected-red on the
pre-development revision because the seam does not exist yet; a missing module or attribute is
converted into a per-node ``AssertionError`` by ``_module``/``_attr`` — never a skip, never a
collection error.

Covered criteria / controls
- AC-25 (support): ``write_if_changed`` is idempotent on equal bytes and leaves mtime untouched.
- S2 path containment: ``safe_segment``/``artifact_root``/``write_if_changed`` refuse traversal.
- S3 mask choke point: ``redact`` maps secret-named keys to ``SecretMasker`` placeholders only.
- AC-18 (support): ``site_signature``/``canonical_json`` are order-independent and clock-free.
"""
from __future__ import annotations

import importlib
import json

import pytest

# The SecretMasker placeholder family, spelled from parts so the literal tags never appear here.
_OPEN = "[" + "REDACTED_"
_CLOSE = "]"
PLACEHOLDERS = tuple(_OPEN + name + _CLOSE for name in (
    "API_KEY",
    "JWT",
    "PASSWORD",
    "CONN_STR",
    "PRIVATE_KEY",
))


# ---------------------------------------------------------------------------
# seam access: a missing implementation is a failing node, never a skip
# ---------------------------------------------------------------------------
def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:  # ModuleNotFoundError, SyntaxError, ImportError, ...
        raise AssertionError(
            f"missing implementation seam: {name} ({type(exc).__name__}: {exc})"
        ) from exc


def _attr(mod, name: str):
    try:
        return getattr(mod, name)
    except AttributeError as exc:
        raise AssertionError(f"seam {mod.__name__}.{name} is not implemented yet") from exc


def _canonical():
    return _module("app.generator.canonical")


def test_canonical_json_is_key_sorted_compact_and_unicode_preserving():
    canonical = _canonical()
    value = {"b": 1, "a": "\u0110\u0103ng nh\u1eadp"}
    text = _attr(canonical, "canonical_json")(value)
    assert text == '{"a":"\u0110\u0103ng nh\u1eadp","b":1}'
    # the order of the source mapping can never leak into the bytes
    assert _attr(canonical, "canonical_json")(dict(reversed(list(value.items())))) == text
    assert ": " not in text and ", " not in text


def test_sha256_hex_matches_stdlib_and_case_key_is_stable_and_order_free():
    import hashlib

    canonical = _canonical()
    sha256_hex = _attr(canonical, "sha256_hex")
    make_case_key = _attr(canonical, "make_case_key")

    assert sha256_hex("abc") == hashlib.sha256(b"abc").hexdigest()
    key_a = make_case_key("site_hash_1", "flow-login", "g w t", "trang chu")
    key_b = make_case_key("site_hash_1", "flow-login", "g w t", "trang chu")
    assert key_a == key_b
    assert len(key_a) == 64 and key_a == key_a.lower()
    assert make_case_key("site_hash_1", "flow-login", "g w t", "trang khac") != key_a
    assert make_case_key("site_hash_2", "flow-login", "g w t", "trang chu") != key_a


def test_safe_segment_keeps_a_plain_slug_and_strips_every_separator():
    canonical = _canonical()
    safe_segment = _attr(canonical, "safe_segment")

    assert safe_segment("login_otp_page") == "login_otp_page"
    for hostile in ("../../etc", "..\\..\\windows", "a/b", "c:d", "", "   ", "\u0110\u0103ng nh\u1eadp"):
        segment = safe_segment(hostile)
        assert "/" not in segment and "\\" not in segment, (hostile, segment)
        assert ".." not in segment, (hostile, segment)
        assert segment == segment.lower(), (hostile, segment)
        assert segment.strip(), hostile  # never empty
    assert safe_segment("").startswith("s_")


def test_artifact_root_and_write_refuse_to_escape_the_artifact_root(tmp_path):
    canonical = _canonical()
    artifact_root = _attr(canonical, "artifact_root")
    write_if_changed = _attr(canonical, "write_if_changed")
    path_error = _attr(canonical, "ArtifactPathError")

    root = artifact_root(str(tmp_path), "../../evil")
    assert root.resolve().is_relative_to((tmp_path / "artifacts").resolve())
    assert ".." not in root.name

    write_if_changed(root, "flow/report.json", "{}")
    assert (root / "flow" / "report.json").is_file()

    with pytest.raises(path_error):
        write_if_changed(root, "../escape.txt", "x")
    with pytest.raises(path_error):
        write_if_changed(root, "flow/../../escape.txt", "x")
    assert not (tmp_path / "escape.txt").exists()
    assert not (tmp_path / "artifacts" / "escape.txt").exists()


def test_write_if_changed_writes_utf8_lf_and_leaves_mtime_untouched(tmp_path):
    canonical = _canonical()
    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    write_if_changed = _attr(canonical, "write_if_changed")

    assert write_if_changed(root, "coverage.json", "\u0110\u0103ng nh\u1eadp\n") is True
    target = root / "coverage.json"
    raw = target.read_bytes()
    assert raw == "\u0110\u0103ng nh\u1eadp\n".encode("utf-8")
    assert b"\r\n" not in raw

    before = target.stat().st_mtime_ns
    assert write_if_changed(root, "coverage.json", "\u0110\u0103ng nh\u1eadp\n") is False
    assert target.stat().st_mtime_ns == before, "an identical regeneration must not rewrite the file"


def test_redact_masks_every_secret_named_key_with_a_frozen_placeholder():
    canonical = _canonical()
    redact = _attr(canonical, "redact")
    raw = "Bearer eyJhbGciOiJIUzI1NiJ9.secret.signature"
    payload = {
        "headers": {"Authorization": raw, "Cookie": "session=abc123", "Accept": "application/json"},
        "password": "hunter2",
        "api_key": "sk-live-123",
        "nested": [{"token": "t-0"}],
        "path": "/api/login",
    }
    redacted = redact(payload)
    dumped = json.dumps(redacted, ensure_ascii=False)
    for secret in (raw, "session=abc123", "hunter2", "sk-live-123", "t-0"):
        assert secret not in dumped, secret
    assert "application/json" in dumped  # non-secret values survive untouched
    assert any(placeholder in dumped for placeholder in PLACEHOLDERS)
    # redact never invents a label outside the SecretMasker family
    for token in dumped.split('"'):
        if "REDACTED" in token:
            assert token in PLACEHOLDERS, token


def test_site_signature_ignores_id_and_created_at_but_tracks_content():
    canonical = _canonical()
    site_signature = _attr(canonical, "site_signature")

    model = {
        "id": "sm-1",
        "project_id": "project-1",
        "entry_url": "https://example.test/",
        "schema_version": 2,
        "site_hash": "hash-1",
        "created_at": "2026-12-09T00:00:00Z",
        "pages": [{"url": "https://example.test/"}],
        "elements": [],
        "flows": [{"name": "login", "entry_url": "https://example.test/"}],
        "flow_edges": [],
        "api_ops": [],
    }
    first = site_signature(model)
    same = dict(model, id="sm-2", created_at="2026-12-10T11:22:33Z")
    assert site_signature(same) == first
    changed = json.loads(json.dumps(model))
    changed["flows"] = [{"name": "checkout", "entry_url": "https://example.test/"}]
    assert site_signature(changed) != first
