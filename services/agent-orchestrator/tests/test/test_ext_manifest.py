"""M-014 / F-048+F-049 acceptance oracle (QA wave 1): manifest validation at the load edge.

Pins C1 (``app/extensions/manifest.py``): ``parse_manifest(raw: bytes) ->
PluginEnvelope`` with ``extra="forbid"``, the closed ``reason_code`` set, the
64 KiB ceiling applied BEFORE ``json.loads``, and ``ManifestInvalid`` only —
never ``RecursionError``/``KeyError``/``TypeError`` escaping to the runtime.

AC: AC-F048-4, AC-F049-4. Security: T-01, T-09 (manifest half).
"""
from __future__ import annotations

import importlib
import json

import pytest

#: C1 — the enum is closed; a reason outside it is a contract break.
REASON_CODES = {
    "schema_invalid",
    "kind_mismatch",
    "id_invalid",
    "unsupported_format",
    "file_too_large",
    "malformed_json",
    "encoding_invalid",
    "symlink_manifest",
    "absolute_scope",
    "env_literal",
    "restart_out_of_range",
    "pattern_unsafe",
    "over_capacity",
}


def _manifest():
    """The C1 module; RED until ``app/extensions`` exists (wave 1 evidence)."""
    try:
        return importlib.import_module("app.extensions.manifest")
    except ModuleNotFoundError as exc:  # expected before the dev wave lands
        pytest.fail(f"missing implementation seam app.extensions.manifest: {exc}")


def _permissions():
    return {"fs_read": [], "fs_write": [], "hosts": []}


def _rule(**over):
    payload = {
        "schema_version": 1,
        "id": "R-1",
        "kind": "rule",
        "name": "no eval",
        "version": "1.0.0",
        "requires": {},
        "permissions": _permissions(),
        "trigger": "after_generate",
        "severity": "block",
        "pattern": r"eval\(",
        "paths": ["**/*.py"],
    }
    payload.update(over)
    return payload


def _skill(**over):
    payload = {
        "schema_version": 1,
        "id": "S-1",
        "kind": "skill",
        "name": "evidence first",
        "version": "1.0.0",
        "requires": {"mcp": []},
        "permissions": _permissions(),
        "prompt": "Always attach evidence before claiming a pass.",
        "token_budget": 1000,
    }
    payload.update(over)
    return payload


def _mcp(**over):
    payload = {
        "schema_version": 1,
        "id": "M-1",
        "kind": "mcp",
        "name": "local fixture",
        "version": "1.0.0",
        "requires": {},
        "permissions": _permissions(),
        "transport": "stdio",
        "command": ["python", "stub_mcp_server.py"],
        "env": {},
        "health": {"timeout_ms": 2000, "interval_ms": 5000, "tool": "initialize"},
        "restart": {"max_restarts": 3, "backoff_ms": 500},
    }
    payload.update(over)
    return payload


def _raw(payload):
    return json.dumps(payload).encode("utf-8")


def _invalid(raw):
    """Parse bytes that must be refused; returns the ``ManifestInvalid``."""
    module = _manifest()
    with pytest.raises(module.ManifestInvalid) as caught:
        module.parse_manifest(raw)
    error = caught.value
    assert error.reason_code in REASON_CODES, f"reason_code {error.reason_code!r} is outside C1"
    detail = getattr(error, "detail", None)
    assert detail is None or len(str(detail)) <= 512  # C1: detail bounded
    return error


def test_valid_rule_skill_and_mcp_round_trip():
    module = _manifest()
    for payload, kind, ident in (
        (_rule(), "rule", "R-1"),
        (_skill(), "skill", "S-1"),
        (_mcp(), "mcp", "M-1"),
    ):
        envelope = module.parse_manifest(_raw(payload))
        assert envelope.kind == kind
        assert envelope.id == ident
        assert envelope.schema_version == 1


def test_negative_token_budget_and_bad_requires_rejected():
    """AC-F049-4: wrong type / negative budget -> rejected with a schema reason."""
    assert _invalid(_raw(_skill(token_budget=-1))).reason_code == "schema_invalid"
    assert _invalid(_raw(_skill(requires={"mcp": "qa-runner-mcp"}))).reason_code == "schema_invalid"
    broken = _skill()
    del broken["prompt"]
    assert _invalid(_raw(broken)).reason_code == "schema_invalid"


def test_extra_field_forbidden():
    assert _invalid(_raw(_rule(surprise="x"))).reason_code == "schema_invalid"


def test_unknown_kind_rejected():
    assert _invalid(_raw(_rule(kind="exec"))).reason_code in {"kind_mismatch", "schema_invalid"}


def test_file_too_large_checked_before_json_parse():
    """T-01: 64 KiB ceiling fires before ``json.loads`` (no parser memory blowup)."""
    oversized = b'{"schema_version": 1, "id": "' + b"a" * (70 * 1024) + b'"}'
    assert _invalid(oversized).reason_code == "file_too_large"


def test_malformed_recursion_and_encoding_never_escape():
    """T-01: deep nesting is ``malformed_json``, bad bytes is ``encoding_invalid``."""
    assert _invalid(b'{"schema_version": 1,') .reason_code == "malformed_json"
    assert _invalid(b"[" * 20000 + b"]" * 20000).reason_code == "malformed_json"
    assert _invalid(b"\xff\xfe{}\x00").reason_code == "encoding_invalid"


def test_env_literal_restart_range_and_unsafe_pattern():
    """T-01 + T-09: env must be a secret ref; restart bounded; ReDoS refused."""
    literal = _invalid(_raw(_mcp(env={"API_KEY": "sk-live-0123456789"})))
    assert literal.reason_code == "env_literal"
    assert "sk-live-0123456789" not in str(literal)  # never echo the value
    assert "sk-live-0123456789" not in str(getattr(literal, "detail", ""))

    assert _invalid(_raw(_mcp(restart={"max_restarts": 100000, "backoff_ms": 500}))).reason_code == (
        "restart_out_of_range"
    )
    assert _invalid(_raw(_mcp(restart={"max_restarts": 3, "backoff_ms": 10**9}))).reason_code == (
        "restart_out_of_range"
    )
    assert _invalid(_raw(_rule(pattern="(a+)+$"))).reason_code == "pattern_unsafe"
    assert _invalid(_raw(_rule(pattern=r"(a)\1"))).reason_code == "pattern_unsafe"


def test_absolute_and_traversing_scope_rejected():
    """C1 ``absolute_scope``: an absolute or ``..`` scope is refused at parse time."""
    absolute = _rule(permissions={"fs_read": [], "fs_write": ["/etc"], "hosts": []})
    assert _invalid(_raw(absolute)).reason_code == "absolute_scope"
    escaping = _rule(permissions={"fs_read": [], "fs_write": ["../outside"], "hosts": []})
    assert _invalid(_raw(escaping)).reason_code == "absolute_scope"
