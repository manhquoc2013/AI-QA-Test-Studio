"""Model-requested MCP calls: what a step may offer, and how a call runs (F-065).

Two rules shape this module.

* **Per-step scope.** ``tool_definitions`` only looks at the connections the step
  named, so an idle server contributes no schema tokens. Nothing is cached
  globally: the list is built from the live clients of that step.
* **The policy is still the gate.** A definition is offered only when ``decide``
  allows it, and ``execute`` re-checks with ``evaluate`` (which also consumes the
  ``max_calls`` budget) before the call reaches ``gateway.call``. A model can ask
  for anything; a denied call already explains itself.

Tool names are flattened for the wire as ``<connection>__<tool>`` because the
OpenAI function-name alphabet is ``[A-Za-z0-9_-]``.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from app.mcp import gateway
from app.mcp.globs import is_valid_tool_name
from app.mcp.policy import DECISION_ALLOW
from app.mcp.policy import decide, evaluate

#: Separator between the connection id and the tool name on the wire.
SEPARATOR = "__"


def _encode_connection(connection: str) -> str:
    """Escape ``_`` so the connection segment never contains the separator ``__``."""
    return connection.replace("_", "_u")


def _decode_connection(encoded: str) -> str:
    """Invert :func:`_encode_connection`; every ``_`` in the encoding is ``_u``."""
    out: list[str] = []
    index = 0
    while index < len(encoded):
        char = encoded[index]
        if char == "_" and index + 1 < len(encoded) and encoded[index + 1] == "u":
            out.append("_")
            index += 2
            continue
        out.append(char)
        index += 1
    return "".join(out)


def qualified_name(connection: str, tool: str) -> str:
    return f"{_encode_connection(connection)}{SEPARATOR}{tool}"


def split_name(name: str) -> tuple[str, str]:
    """Undo :func:`qualified_name` unambiguously.

    The connection segment is escaped so it never contains ``__``; the tool
    segment may contain ``__`` and is taken verbatim after the first separator.
    """
    connection, sep, tool = str(name).partition(SEPARATOR)
    if not sep:
        return connection, tool
    return _decode_connection(connection), tool


def _listed_tools(client: Any) -> tuple[Mapping[str, Any], ...]:
    try:
        listed = client.request("tools/list", {})
    except Exception:  # a client that died mid-step offers nothing
        return ()
    tools = listed.get("tools") if isinstance(listed, Mapping) else None
    return tuple(item for item in (tools or ()) if isinstance(item, Mapping))


def tool_definitions(
    registry: Any,
    connections: Iterable[str],
    *,
    rules: Sequence[Mapping[str, Any]] = (),
    role: str | None = None,
) -> tuple[dict[str, Any], ...]:
    """OpenAI function definitions for the live, policy-allowed tools of ``connections``.

    Only the servers named here are asked for ``tools/list``; a server that is not
    running, or whose tools the policy keeps out, contributes nothing.
    """
    definitions: list[dict[str, Any]] = []
    for connection in connections:
        connection = str(connection)
        client = registry.live_client(connection)
        if client is None:
            continue
        for tool in _listed_tools(client):
            name = tool.get("name")
            if not is_valid_tool_name(name):
                continue
            tool_name = str(name)
            if (
                decide(rules, connection=connection, tool=tool_name, role=role)["decision"]
                != DECISION_ALLOW
            ):
                continue
            schema = tool.get("inputSchema")
            if not isinstance(schema, Mapping):
                alias = tool.get("input_schema")
                if isinstance(alias, Mapping):
                    schema = alias
            definitions.append(
                {
                    "type": "function",
                    "function": {
                        "name": qualified_name(connection, tool_name),
                        "description": str(tool.get("description") or "")[:512],
                        "parameters": schema
                        if isinstance(schema, Mapping)
                        else {"type": "object", "properties": {}},
                    },
                }
            )
    return tuple(definitions)


def execute(
    registry: Any,
    name: str,
    arguments: Mapping[str, Any] | None = None,
    *,
    rules: Sequence[Mapping[str, Any]] = (),
    role: str | None = None,
    run_id: str | None = None,
    ledger: Any = None,
) -> dict[str, Any]:
    """Run one model-requested call; the result is JSON-ready and never raw child text.

    ``evaluate`` is used rather than ``decide``: a step that has spent its
    ``max_calls`` budget must be told, and the ledger is the only place that knows.
    """
    connection, tool = split_name(name)
    if not connection or not is_valid_tool_name(tool):
        record_call(registry, connection=connection, tool=tool, ok=False, reason="unknown_tool")
        return {"ok": False, "reason": "unknown_tool"}
    # Policy membership first (deny/when/no_policy never depend on the budget),
    # then the live-client gate, and only then charge ``max_calls``.
    outcome = evaluate(
        rules,
        connection=connection,
        tool=tool,
        role=role,
        run_id=run_id,
        ledger=ledger,
        consume=False,
    )
    if outcome["decision"] != DECISION_ALLOW:
        record_call(
            registry,
            connection=connection,
            tool=tool,
            ok=False,
            reason=outcome["reason"],
            run_id=run_id,
        )
        return {"ok": False, "reason": outcome["reason"]}
    client = registry.live_client(connection)
    if client is None:
        record_call(
            registry,
            connection=connection,
            tool=tool,
            ok=False,
            reason="not_running",
            run_id=run_id,
        )
        return {"ok": False, "reason": "not_running"}
    outcome = evaluate(
        rules,
        connection=connection,
        tool=tool,
        role=role,
        run_id=run_id,
        ledger=ledger,
        consume=True,
    )
    if outcome["decision"] != DECISION_ALLOW:
        record_call(
            registry,
            connection=connection,
            tool=tool,
            ok=False,
            reason=outcome["reason"],
            run_id=run_id,
        )
        return {"ok": False, "reason": outcome["reason"]}
    try:
        result = gateway.call(client, tool, dict(arguments or {}))
    except gateway.UpstreamFailed:
        release_budget(
            ledger, rules, outcome, connection=connection, run_id=run_id
        )
        record_call(
            registry,
            connection=connection,
            tool=tool,
            ok=False,
            reason="upstream_failed",
            run_id=run_id,
        )
        return {"ok": False, "reason": "upstream_failed"}
    record_call(registry, connection=connection, tool=tool, ok=True, run_id=run_id)
    return {"ok": True, "result": result}


def release_budget(
    ledger: Any,
    rules: Sequence[Mapping[str, Any]],
    outcome: Mapping[str, Any],
    *,
    connection: str,
    run_id: str | None,
) -> None:
    """Refund the budget unit charged for an upstream failure (never reached child)."""
    if ledger is None:
        return
    rule = next((r for r in rules if r.get("id") == outcome.get("rule_id")), None)
    if rule is None or rule.get("max_calls") is None:
        return
    refund = getattr(ledger, "refund", None)
    if not callable(refund):
        return
    key = run_id if run_id is not None else f"connection:{connection}"
    refund(key, str(outcome["rule_id"]))


#: Kept for callers that reached the pre-H-08 private name.
_release_budget = release_budget


def record_call(
    registry: Any,
    *,
    connection: str,
    tool: str,
    ok: bool,
    reason: str | None = None,
    step_key: str | None = None,
    run_id: str | None = None,
) -> None:
    """One audit row per model-initiated call, refusals included.

    The seam is the registry's own ``_audit_row``: no second writer and no new
    event — ``loaded`` + ``allow`` for a call that ran, ``deny`` + the closed
    reason for one that did not. Arguments are never recorded; they are the part
    that carries secrets. A writer failure is swallowed so the step still gets
    its answer (the registry keeps the failure in ``audit_errors``).
    """
    row = getattr(registry, "_audit_row", None)
    if not callable(row):
        return
    detail: dict[str, Any] = {"ok": ok}
    if reason:
        detail["reason"] = reason
    if run_id:
        detail["run_id"] = run_id
    if step_key:
        detail["step_key"] = step_key
    try:
        row(
            "loaded" if ok else "deny",
            connection,
            qualified_name(connection, tool),
            "allow" if ok else (reason or "deny"),
            None,
            detail=detail,
        )
    except Exception:  # a log that cannot be written must not fail the call
        return


__all__ = [
    "SEPARATOR",
    "execute",
    "qualified_name",
    "record_call",
    "release_budget",
    "split_name",
    "tool_definitions",
]
