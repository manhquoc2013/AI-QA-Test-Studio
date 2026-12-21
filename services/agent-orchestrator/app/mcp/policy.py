"""The one usage-condition evaluator (F-065-AC-2..AC-6).

Precedence, in this order: a matching ``deny`` rule wins; no matching ``allow``
rule is default-deny (``no_policy``); an ``allow`` whose ``when`` never holds
leaves the tool *absent* (``when_unmet``); the call budget (``max_calls``) is
consumed only when the call itself is allowed. Budget never hides a tool from
``visible_tools`` (F-065-AC-5).
"""
from __future__ import annotations

import threading
from typing import Any, Iterable, Mapping, Sequence

from app.agents.catalog import normalize_role
from app.mcp.connection_keys import McpRefusal
from app.mcp.globs import is_valid_glob, is_valid_rule_id, is_valid_tool_name, join_target, match

DECISION_ALLOW = "allow"
DECISION_DENY = "deny"
REASON_DENIED = "denied_by_rule"
REASON_NO_POLICY = "no_policy"
REASON_WHEN_UNMET = "when_unmet"
REASON_MAX_CALLS = "max_calls"
POLICY_FIELDS: frozenset[str] = frozenset({"version", "rules"})
#: ``tool``/``tools`` are two spellings of the same closed field set (QA corpus
#: writes ``tool``; the design table says ``tools``) — one normalized list.
RULE_FIELDS: frozenset[str] = frozenset({"id", "then", "tool", "tools", "when", "max_calls"})
WHEN_FIELDS: frozenset[str] = frozenset({"role", "connection"})
DECISIONS: tuple[str, ...] = (DECISION_ALLOW, DECISION_DENY)


def _refuse(code: str, field: str, expected: Any = None) -> McpRefusal:
    return McpRefusal(code, field=field, expected=expected)


def _canonical_role(value: Any) -> Any:
    """A declared alias (``browser_coder``) as its catalog role; anything else stays."""
    return (normalize_role(value) or value) if isinstance(value, str) else value


def _canonical_role_list(values: Iterable[Any]) -> list[Any]:
    out: list[Any] = []
    for value in values:
        name = _canonical_role(value)
        if name not in out:
            out.append(name)
    return out


def _string_list(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise _refuse("invalid_type", field, expected="non-empty list of strings")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise _refuse("invalid_type", field, expected="non-empty list of strings")
        out.append(item)
    return out


def _validate_rule(rule: Any, index: int, seen: set[str]) -> dict[str, Any]:
    label = f"value.rules[{index}]"
    if not isinstance(rule, dict):
        raise _refuse("invalid_rule", label, expected="object")
    unknown = sorted(set(rule) - RULE_FIELDS)
    if unknown:
        raise _refuse("unknown_field", f"{label}.{unknown[0]}")
    rule_id = rule.get("id")
    if not is_valid_rule_id(rule_id):
        raise _refuse("invalid_rule_id", f"{label}.id", expected="[A-Za-z0-9_.-]{1,64}")
    rule_id = str(rule_id)
    if rule_id in seen:
        raise _refuse("duplicate_rule_id", f"{label}.id", expected="unique rule id")
    seen.add(rule_id)
    then = rule.get("then")
    if then not in DECISIONS:
        raise _refuse("invalid_rule", f"{label}.then", expected=list(DECISIONS))
    tools = rule.get("tools")
    if tools is None and "tool" in rule:
        single = rule.get("tool")
        tools = single if isinstance(single, list) else [single]
    if not isinstance(tools, list) or not tools:
        raise _refuse("invalid_rule", f"{label}.tools", expected="non-empty list of globs")
    for position, pattern in enumerate(tools):
        if not is_valid_glob(pattern):
            raise _refuse("invalid_glob", f"{label}.tools[{position}]", expected="connection:tool with '*' only")
    when = rule.get("when")
    if when is not None:
        if not isinstance(when, dict):
            raise _refuse("invalid_type", f"{label}.when", expected="object")
        extra = sorted(set(when) - WHEN_FIELDS)
        if extra:
            raise _refuse("unknown_field", f"{label}.when.{extra[0]}")
        for name in ("role", "connection"):
            if name in when:
                _string_list(when[name], f"{label}.when.{name}")
    max_calls = rule.get("max_calls")
    if max_calls is not None:
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or max_calls < 1:
            raise _refuse("invalid_max_calls", f"{label}.max_calls", expected="integer >= 1")
    stored_when = dict(when) if when else {}
    if "role" in stored_when:
        # M-028 / F-094: a legacy alias (``browser_coder``) is stored as its
        # canonical role (``optimizer``); an unknown name is kept as-is so it
        # can only ever match nothing, never be silently widened.
        stored_when["role"] = _canonical_role_list(stored_when["role"])
    return {
        "id": rule_id,
        "then": then,
        "tools": list(tools),
        "when": stored_when,
        "max_calls": max_calls,
    }


def validate_policy(value: Any) -> dict[str, Any]:
    """The closed policy value: ``{version: 1, rules: [...]}`` or one 422 code."""
    if not isinstance(value, dict):
        raise _refuse("invalid_type", "value", expected="object")
    unknown = sorted(set(value) - POLICY_FIELDS)
    if unknown:
        raise _refuse("unknown_field", f"value.{unknown[0]}")
    version = value.get("version")
    if isinstance(version, bool) or version != 1:
        raise _refuse("invalid_type", "value.version", expected=1)
    rules = value.get("rules")
    if not isinstance(rules, list):
        raise _refuse("invalid_type", "value.rules", expected="list")
    seen: set[str] = set()
    return {"version": 1, "rules": [_validate_rule(rule, i, seen) for i, rule in enumerate(rules)]}


class Ledger:
    """In-memory call budget per ``(run_id, rule_id)`` — a new run resets it."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._used: dict[tuple[str, str], int] = {}

    def used(self, run_id: str, rule_id: str) -> int:
        with self._lock:
            return self._used.get((run_id, rule_id), 0)

    def consume(self, run_id: str, rule_id: str, max_calls: int) -> bool:
        with self._lock:
            key = (run_id, rule_id)
            used = self._used.get(key, 0)
            if used >= max_calls:
                return False
            self._used[key] = used + 1
            return True

    def refund(self, run_id: str, rule_id: str) -> None:
        """Undo one consume when the call never reached the upstream server."""
        with self._lock:
            key = (run_id, rule_id)
            used = self._used.get(key, 0)
            if used > 0:
                self._used[key] = used - 1

    def reset(self, run_id: str | None = None) -> None:
        with self._lock:
            if run_id is None:
                self._used.clear()
                return
            for key in [k for k in self._used if k[0] == run_id]:
                self._used.pop(key, None)


def rules_of(policy: Any) -> list[dict[str, Any]]:
    """Validated rule list of a stored policy value; a degraded value is empty."""
    try:
        return validate_policy(policy)["rules"]
    except McpRefusal:
        return []


def _when_holds(rule: Mapping[str, Any], *, connection: str, role: str | None) -> bool:
    when = rule.get("when") or {}
    allowed_roles = when.get("role")
    if allowed_roles is not None:
        # M-028 / F-094: both sides resolve through the catalog, so an alias
        # (``browser_coder``) and its canonical role (``optimizer``) match the
        # same rule — including rules stored before the catalog existed.
        actor = _canonical_role(role) if role is not None else None
        if actor is None or actor not in _canonical_role_list(allowed_roles):
            return False
    allowed_connections = when.get("connection")
    # One reader for "may cover": the spawn gate treats ``*`` as "any connection"
    # (``runtime._when_satisfiable``); a stored rule must not mean two things, or a
    # spawned child is hidden from every tool (review S2).
    if (
        allowed_connections is not None
        and "*" not in allowed_connections
        and connection not in allowed_connections
    ):
        return False
    return True


def _matches(rule: Mapping[str, Any], target: str) -> bool:
    return any(match(pattern, target) for pattern in rule.get("tools") or ())


def decide(
    rules: Sequence[Mapping[str, Any]],
    *,
    connection: str,
    tool: str,
    role: str | None,
) -> dict[str, Any]:
    """Membership without budget: allow ∧ ¬deny ∧ ``when``."""
    target = join_target(connection, tool)
    for rule in rules:
        if rule.get("then") == "deny" and _matches(rule, target) and _when_holds(
            rule, connection=connection, role=role
        ):
            return {"decision": DECISION_DENY, "reason": REASON_DENIED, "rule_id": rule["id"]}
    allows = [r for r in rules if r.get("then") == "allow" and _matches(r, target)]
    if not allows:
        return {"decision": DECISION_DENY, "reason": REASON_NO_POLICY, "rule_id": None}
    for rule in allows:
        if _when_holds(rule, connection=connection, role=role):
            return {"decision": DECISION_ALLOW, "reason": None, "rule_id": rule["id"]}
    return {"decision": DECISION_DENY, "reason": REASON_WHEN_UNMET, "rule_id": allows[0]["id"]}


def evaluate(
    rules: Sequence[Mapping[str, Any]],
    *,
    connection: str,
    tool: str,
    role: str | None,
    run_id: str | None = None,
    ledger: Ledger | None = None,
    consume: bool = True,
    used: int | None = None,
) -> dict[str, Any]:
    """The gate on the call path: :func:`decide` plus the ``max_calls`` budget."""
    outcome = decide(rules, connection=connection, tool=tool, role=role)
    if outcome["decision"] != DECISION_ALLOW:
        return outcome
    rule = next((r for r in rules if r.get("id") == outcome["rule_id"]), None)
    max_calls = rule.get("max_calls") if rule else None
    if max_calls is None:
        return outcome
    if used is not None:
        if used >= int(max_calls):
            return {"decision": DECISION_DENY, "reason": REASON_MAX_CALLS, "rule_id": outcome["rule_id"]}
        return outcome
    if ledger is None or not consume:
        return outcome
    # Security M18-2: with no bound run the budget must still bind to something or
    # ``max_calls`` is inert on the only call path. The connection is the natural
    # business key — one operator-visible stream of calls per server.
    key = run_id if run_id is not None else f"connection:{connection}"
    if not ledger.consume(key, str(outcome["rule_id"]), int(max_calls)):
        return {"decision": DECISION_DENY, "reason": REASON_MAX_CALLS, "rule_id": outcome["rule_id"]}
    return outcome


def visible_tools(
    rules: Sequence[Mapping[str, Any]],
    targets: Iterable[tuple[str, str]],
    *,
    role: str | None,
) -> list[dict[str, Any]]:
    """The decision rows the runtime list and ``simulate`` both report."""
    rows: list[dict[str, Any]] = []
    for connection, tool in targets:
        if not is_valid_rule_id(connection) or not is_valid_tool_name(tool):
            # F-4: a name outside the closed grammar is not a tool at all.
            continue
        outcome = decide(rules, connection=connection, tool=tool, role=role)
        rows.append(
            {
                "connection": connection,
                "tool": tool,
                "decision": outcome["decision"],
                "reason": outcome["reason"],
                "rule_id": outcome["rule_id"],
            }
        )
    return rows
