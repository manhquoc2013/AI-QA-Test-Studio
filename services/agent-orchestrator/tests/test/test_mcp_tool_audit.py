"""The audit rule for model-initiated MCP calls: one row per call, refusals included.

``app.mcp.tool_calling.execute`` has five terminal branches — ``unknown_tool``,
policy deny, ``not_running``, ``upstream_failed`` and allow — and a model *asked*
for every one of them. So each leaves exactly one ``plugin_audit`` row through the
existing registry seam (``McpRegistry._audit_row``, ``kind="mcp"``): ``loaded`` +
``allow`` for a call that ran, ``deny`` + the closed reason for one that did not.
A refused call is the interesting case — a log that only records successes cannot
answer "what did the model try?".

Two invariants ride along: the argument payload never reaches a row (the audit log
is not a data channel, and ``_render_detail`` masks values but keeps fields), and a
writer failure fails **open for the step** — the model still gets its result dict,
while the seam keeps the failure in ``registry.audit_errors``.
"""
from __future__ import annotations

import json
from typing import Any

from app.extensions.mcp.registry import McpRegistry
from app.mcp.tool_calling import execute, qualified_name

ALLOW_PLAYWRIGHT = {"id": "allow-browser", "then": "allow", "tools": ["MCP-PLAYWRIGHT:*"]}
DENY_NAVIGATE = {"id": "deny-nav", "then": "deny", "tools": ["MCP-PLAYWRIGHT:browser_navigate"]}
NAVIGATE = qualified_name("MCP-PLAYWRIGHT", "browser_navigate")


class _StubClient:
    """One live child: answers ``tools/call`` and records the traffic."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        self.calls.append((method, params))
        return {"content": [{"type": "text", "text": "navigated"}]}


class _BrokenClient:
    """A child that dies mid-call; the gateway folds it into one closed reason."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        self.calls.append((method, params))
        raise RuntimeError("child died")


class _AuditRegistry:
    """Registry double with the two seams ``execute`` uses, recording every row.

    ``_audit_row`` mirrors ``McpRegistry._audit_row``'s signature, so a change to
    how ``record_call`` calls the seam shows up here rather than in production.
    """

    def __init__(self, clients: dict[str, Any] | None = None, *, fail: bool = False) -> None:
        self._clients = dict(clients or {})
        self.fail = fail
        self.rows: list[dict[str, Any]] = []
        self.audit_errors: list[str] = []

    def live_client(self, ident: str) -> Any:
        return self._clients.get(ident)

    def _audit_row(
        self,
        event: str,
        plugin_id: str | None,
        target: str | None,
        decision: str,
        level: str | None = None,
        *,
        detail: Any = None,
    ) -> None:
        if self.fail:
            self.audit_errors.append("AuditWriteFailed: plugin_audit write failed")
            raise RuntimeError("plugin_audit write failed")
        self.rows.append(
            {
                "event": event,
                "plugin_id": plugin_id,
                "target": target,
                "decision": decision,
                "level": level,
                "detail": dict(detail or {}),
            }
        )


class _Registry:
    """The plain double from ``test_mcp_tool_calling``: no audit seam at all."""

    def __init__(self, clients: dict[str, Any]) -> None:
        self._clients = dict(clients)

    def live_client(self, ident: str) -> Any:
        return self._clients.get(ident)


class _RecordingSink:
    """A stand-in for ``PluginAuditWriter``: keeps the append arguments."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def append(
        self,
        event: str,
        level: str | None,
        kind: str | None,
        plugin_id: str | None,
        target: str | None,
        decision: str | None,
        **kwargs: Any,
    ) -> None:
        self.rows.append(
            {
                "event": event,
                "level": level,
                "kind": kind,
                "plugin_id": plugin_id,
                "target": target,
                "decision": decision,
                "detail": kwargs.get("detail"),
            }
        )


# -- one row per branch ------------------------------------------------------


def test_an_allowed_call_writes_exactly_one_row() -> None:
    registry = _AuditRegistry({"MCP-PLAYWRIGHT": _StubClient()})

    outcome = execute(
        registry,
        NAVIGATE,
        {"url": "https://example.test"},
        rules=[ALLOW_PLAYWRIGHT],
        run_id="run-7",
    )

    assert outcome["ok"] is True, outcome
    assert len(registry.rows) == 1, registry.rows
    row = registry.rows[0]
    assert (row["event"], row["decision"]) == ("loaded", "allow")
    assert row["target"] == NAVIGATE
    assert row["plugin_id"] == "MCP-PLAYWRIGHT"
    assert row["level"] is None
    assert row["detail"] == {"ok": True, "run_id": "run-7"}


def test_a_policy_denied_call_writes_one_deny_row_and_reaches_no_child() -> None:
    playwright = _StubClient()
    registry = _AuditRegistry({"MCP-PLAYWRIGHT": playwright})

    outcome = execute(
        registry,
        NAVIGATE,
        {"url": "https://example.test"},
        rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE],
    )

    assert outcome == {"ok": False, "reason": "denied_by_rule"}
    assert len(registry.rows) == 1, registry.rows
    row = registry.rows[0]
    assert (row["event"], row["decision"]) == ("deny", "denied_by_rule")
    assert row["detail"]["ok"] is False
    assert row["detail"]["reason"] == "denied_by_rule"
    # The refusal is the whole point: the call never left the process.
    assert playwright.calls == []


def test_an_unknown_tool_writes_one_row_with_its_reason() -> None:
    registry = _AuditRegistry({"MCP-PLAYWRIGHT": _StubClient()})

    assert execute(registry, "not-a-tool", {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "unknown_tool",
    }

    assert len(registry.rows) == 1, registry.rows
    assert registry.rows[0]["event"] == "deny"
    assert registry.rows[0]["decision"] == "unknown_tool"
    assert registry.rows[0]["detail"]["reason"] == "unknown_tool"


def test_a_server_that_is_not_running_writes_one_row_with_its_reason() -> None:
    registry = _AuditRegistry({})

    assert execute(registry, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "not_running",
    }

    assert len(registry.rows) == 1, registry.rows
    assert registry.rows[0]["event"] == "deny"
    assert registry.rows[0]["decision"] == "not_running"
    assert registry.rows[0]["target"] == NAVIGATE
    assert registry.rows[0]["detail"]["reason"] == "not_running"


def test_an_upstream_failure_writes_one_row_with_its_reason() -> None:
    registry = _AuditRegistry({"MCP-PLAYWRIGHT": _BrokenClient()})

    assert execute(registry, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "upstream_failed",
    }

    assert len(registry.rows) == 1, registry.rows
    assert registry.rows[0]["event"] == "deny"
    assert registry.rows[0]["decision"] == "upstream_failed"


# -- the writer never changes the answer -------------------------------------


def test_an_audit_failure_returns_the_same_dict_as_a_written_row() -> None:
    healthy = _AuditRegistry({"MCP-PLAYWRIGHT": _StubClient()})
    broken = _AuditRegistry({"MCP-PLAYWRIGHT": _StubClient()}, fail=True)

    allowed_healthy = execute(healthy, NAVIGATE, {"url": "u"}, rules=[ALLOW_PLAYWRIGHT])
    allowed_broken = execute(broken, NAVIGATE, {"url": "u"}, rules=[ALLOW_PLAYWRIGHT])
    denied_healthy = execute(healthy, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE])
    denied_broken = execute(broken, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE])

    # Fail-open for the step: the model gets its answer either way.
    assert allowed_broken == allowed_healthy
    assert denied_broken == denied_healthy
    assert allowed_broken["ok"] is True
    assert denied_broken["reason"] == "denied_by_rule"
    # The seam still knows two rows went missing.
    assert broken.audit_errors == [
        "AuditWriteFailed: plugin_audit write failed",
        "AuditWriteFailed: plugin_audit write failed",
    ]


def test_a_registry_without_the_audit_seam_keeps_working() -> None:
    playwright = _StubClient()
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})

    assert execute(registry, NAVIGATE, {"url": "u"}, rules=[ALLOW_PLAYWRIGHT])["ok"] is True
    assert execute(registry, "not-a-tool", {}, rules=[ALLOW_PLAYWRIGHT])["ok"] is False
    assert playwright.calls[-1][0] == "tools/call"


def test_the_real_registry_forwards_the_detail_and_the_mcp_kind() -> None:
    sink = _RecordingSink()
    registry = McpRegistry(audit=sink)  # nothing spawned: the call finds no child

    assert execute(registry, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "not_running",
    }

    assert len(sink.rows) == 1, sink.rows
    row = sink.rows[0]
    assert (row["event"], row["kind"], row["decision"]) == ("deny", "mcp", "not_running")
    assert row["plugin_id"] == "MCP-PLAYWRIGHT"
    assert row["target"] == NAVIGATE
    assert row["detail"] == {"ok": False, "reason": "not_running"}
    assert registry.audit_errors == []


def test_a_registry_built_with_audit_none_is_still_served() -> None:
    registry = McpRegistry()  # no writer at all

    assert execute(registry, NAVIGATE, {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "not_running",
    }
    assert registry.audit_errors == []


# -- the row is not a data channel -------------------------------------------


def test_the_argument_payload_never_reaches_the_row() -> None:
    sentinel = "SENTINEL-ARG-VALUE"
    registry = _AuditRegistry({"MCP-PLAYWRIGHT": _StubClient()})

    execute(
        registry,
        NAVIGATE,
        {"url": sentinel, "token": sentinel},
        rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE],
    )
    execute(registry, NAVIGATE, {"url": sentinel}, rules=[ALLOW_PLAYWRIGHT])
    execute(registry, "not-a-tool", {"url": sentinel}, rules=[ALLOW_PLAYWRIGHT])

    assert len(registry.rows) == 3, registry.rows
    for row in registry.rows:
        rendered = json.dumps(row, sort_keys=True, default=str)
        assert sentinel not in rendered, row
        assert "arguments" not in row
        assert "arguments" not in row["detail"]
