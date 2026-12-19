"""Pure-Python machine UI checks for mobile evidence bundles (M-021 / F-077)."""
from __future__ import annotations

from typing import Any

MACHINE_CHECK_KINDS: tuple[str, ...] = (
    "ui_contains",
    "ui_not_contains",
    "role_state",
    "app_running",
)


def _text_of(node: dict[str, Any]) -> str:
    parts = [str(node.get("name") or "")]
    value = node.get("value")
    if value is not None:
        parts.append(str(value))
    return "\n".join(parts)


def _ui_matches(nodes: list[dict[str, Any]], text: str) -> bool:
    return any(text in _text_of(node) for node in nodes)


def _role_state(nodes: list[dict[str, Any]], spec: dict[str, Any]) -> tuple[bool, str]:
    role = str(spec.get("role") or "").lower()
    name = str(spec.get("name") or "")
    state = str(spec.get("state") or "present").lower()
    matches = [
        node
        for node in nodes
        if (not role or str(node.get("role") or "").lower() == role)
        and (not name or str(node.get("name") or "") == name)
    ]
    if state == "present":
        if matches:
            return True, "ok"
        return False, f"no node matched role={role!r} name={name!r}"
    if state == "absent":
        if not matches:
            return True, "ok"
        return False, f"node with role={role!r} name={name!r} is still present"
    if state == "enabled":
        if any(node.get("enabled") is True for node in matches):
            return True, "ok"
        return False, f"node with role={role!r} name={name!r} is not enabled"
    return False, f"unsupported role_state state {state!r}"


def evaluate_machine_checks(
    specs: list[Any], envelope: dict[str, Any]
) -> list[dict[str, Any]]:
    """Evaluate each configured check against one snapshot envelope (deterministic)."""
    envelope = envelope if isinstance(envelope, dict) else {}
    raw_nodes = envelope.get("nodes")
    nodes = [n for n in raw_nodes if isinstance(n, dict)] if isinstance(raw_nodes, list) else []
    results: list[dict[str, Any]] = []
    for spec in specs:
        if not isinstance(spec, dict):
            results.append(
                {
                    "kind": None,
                    "passed": False,
                    "reason": "machine check spec must be an object",
                }
            )
            continue
        kind = spec.get("kind")
        passed = False
        reason = ""
        if kind == "ui_contains":
            text = str(spec.get("text") or "")
            passed = bool(text) and _ui_matches(nodes, text)
            reason = "ok" if passed else f"text {text!r} not found in UI tree"
        elif kind == "ui_not_contains":
            text = str(spec.get("text") or "")
            passed = bool(text) and not _ui_matches(nodes, text)
            reason = "ok" if passed else f"text {text!r} present in UI tree"
        elif kind == "role_state":
            passed, reason = _role_state(nodes, spec)
        elif kind == "app_running":
            app_ref = str(spec.get("app_ref") or "")
            actual = envelope.get("app_ref")
            passed = bool(app_ref) and actual == app_ref
            reason = (
                "ok"
                if passed
                else f"app_ref {actual!r} does not match {spec.get('app_ref')!r}"
            )
        else:
            reason = f"unknown machine check kind {kind!r}"
        results.append({"kind": kind, "passed": passed, "reason": reason})
    return results
