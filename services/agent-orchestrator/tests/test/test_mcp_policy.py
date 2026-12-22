"""M-018 / F-065 acceptance oracle — usage-condition policy (design v2).

Design v2 contract (``design/00-design-plan.md`` §Seams and contracts):

* the policy is one settings value ``{version: 1, rules: [...]}`` read and written
  through ``GET|PUT /mcp/policy`` (never ``/settings/mcp.policy``), revisioned by
  ``if_revision``/409 and leaving ``PRAGMA user_version`` at 6;
* ``app/mcp/policy.py::evaluate`` is the single evaluator — there is no
  ``Evaluator``/``PolicyEngine`` class, and ``simulate`` is the pure function over
  the supplied corpus, so it can neither spawn a child nor spend budget;
* ``role``/``run_id`` are bound server-side by ``runtime.begin_run(role)``: an
  unknown ``run_id`` is 403 ``unknown_run``, a disagreeing wire ``role`` is 403
  ``role_mismatch``;
* security closures: ``::test_simulate_dispatch_count_zero`` (F-3),
  ``::test_simulate_preview_masked`` (F-3), ``::test_child_error_text_not_forwarded``
  and ``::test_tool_names_validated`` (F-4).

Rule shape: ``{id, then: allow|deny, tools: ["conn:tool-glob"], when?: {role,
connection}, max_calls?: int>=1}``. Tool targeting is ``connection:tool``.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.server import create_app
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.mcp.policy import evaluate, rules_of
from app.storage import open_connection

POLICY_ROUTE = "/mcp/policy"
SIMULATE_ROUTE = "/mcp/policy/simulate"
TOOLS_ROUTE = "/mcp/tools"
CALL_ROUTE = "/mcp/tools/call"

ALLOW, DENY = "allow", "deny"
LEAK = "sk-" + "live-" + "0123456789abcdef0123456789abcdef"
MASKED = "[" + "REDACTED" + "_API_KEY]"


# -- harness -----------------------------------------------------------------


@pytest.fixture()
def client(tmp_path: Path):
    connection = open_connection(tmp_path / "mcp-policy.db")
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as test_client:
        yield test_client


def _value(rules: list[dict[str, Any]]) -> dict[str, Any]:
    return {"version": 1, "rules": rules}


def _put(client: TestClient, rules: list[dict[str, Any]], if_revision: Any = 0):
    return client.put(POLICY_ROUTE, json={"rules": rules, "if_revision": if_revision})


def _revision(client: TestClient) -> int:
    return int(client.get(POLICY_ROUTE).json()["revision"])


def _run(client: TestClient, role: str) -> str:
    return client.app.state.mcp_runs.begin_run(role)


def _simulate(client: TestClient, body: dict[str, Any]):
    return client.post(SIMULATE_ROUTE, json=body)


def _rows(response) -> dict[str, dict[str, Any]]:
    payload = response.json()
    return {f"{row['connection']}:{row['tool']}": row for row in payload.get("items") or []}


RULES = [
    {"id": "allow-all", "then": ALLOW, "tools": ["mcp-x:*"]},
    {"id": "deny-run", "then": DENY, "tools": ["mcp-x:run"]},
    {"id": "healer-only", "then": ALLOW, "tools": ["mcp-x:heal"], "when": {"role": ["runner_healer"]}},
    {"id": "budget", "then": ALLOW, "tools": ["mcp-x:lint"], "max_calls": 3},
]


# -- F-065-AC-1: one settings value, closed fields, revision -----------------


def test_policy_roundtrip_and_ladder(client: TestClient) -> None:
    from app.storage.migrations import SCHEMA_VERSION

    response = _put(client, RULES)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["value"]["version"] == 1 and len(body["value"]["rules"]) == 4, body
    assert response.headers.get("ETag") or body.get("etag"), body

    fetched = client.get(POLICY_ROUTE)
    assert fetched.status_code == 200 and fetched.json()["value"] == body["value"], fetched.text
    assert fetched.json()["revision"] == body["revision"]

    version = getattr(client.app, "state").connection.execute("PRAGMA user_version").fetchone()[0]
    assert version == SCHEMA_VERSION == 10, version


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ({"version": 2, "rules": []}, "invalid_type"),
        ({"version": 1, "rules": [{"id": "r1", "then": ALLOW, "tools": ["mcp-x:*"], "bogus": 1}]}, "unknown_field"),
        ({"version": 1, "rules": [{"id": "r1", "then": "maybe", "tools": ["mcp-x:*"]}]}, "invalid_rule"),
        ({"version": 1, "rules": [{"id": "bad id!", "then": ALLOW, "tools": ["mcp-x:*"]}]}, "invalid_rule_id"),
        ({"version": 1, "rules": [{"id": "r1", "then": ALLOW, "tools": ["nope"]}]}, "invalid_glob"),
        ({"version": 1, "rules": [{"id": "r1", "then": ALLOW, "tools": ["mcp-x:*"], "max_calls": 0}]},
         "invalid_max_calls"),
        ({"version": 1, "rules": [
            {"id": "dup", "then": ALLOW, "tools": ["mcp-x:a"]},
            {"id": "dup", "then": DENY, "tools": ["mcp-x:b"]},
        ]}, "duplicate_rule_id"),
    ],
)
def test_policy_422_codes(client: TestClient, value: dict[str, Any], code: str) -> None:
    before = client.get(POLICY_ROUTE).json()["value"]
    body = value if "rules" in value else {"value": value}
    response = client.put(POLICY_ROUTE, json={"value": body.get("value", body), "if_revision": 0})
    assert response.status_code == 422, (code, response.status_code, response.text)
    assert response.json()["code"] == code, (code, response.text)
    assert client.get(POLICY_ROUTE).json()["value"] == before, "a refusal wrote a policy"


def test_stale_revision_is_409(client: TestClient) -> None:
    assert _put(client, RULES).status_code == 200
    stale = _put(client, [{"id": "r2", "then": DENY, "tools": ["mcp-x:*"]}], if_revision=0)
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"]["code"] == "stale_revision", stale.text
    assert len(client.get(POLICY_ROUTE).json()["value"]["rules"]) == 4


# -- F-065 security F-2: identity is server-bound ----------------------------


def test_role_and_run_id_bound_server_side(client: TestClient) -> None:
    run_id = _run(client, "test_architect")
    assert isinstance(run_id, str) and run_id

    unknown = client.get(TOOLS_ROUTE, params={"run_id": "run-does-not-exist"})
    assert unknown.status_code == 403, unknown.text
    assert unknown.json()["detail"]["code"] == "unknown_run", unknown.text

    disagree = client.get(TOOLS_ROUTE, params={"run_id": run_id, "role": "runner_healer"})
    assert disagree.status_code == 403, disagree.text
    assert disagree.json()["detail"]["code"] == "role_mismatch", disagree.text

    unbound_role = client.get(TOOLS_ROUTE, params={"role": "runner_healer"})
    assert unbound_role.status_code == 403, unbound_role.text

    bound = client.get(TOOLS_ROUTE, params={"run_id": run_id})
    assert bound.status_code == 200, bound.text
    assert "items" in bound.json(), bound.text


# -- F-065-AC-2 / AC-3 / AC-6 ------------------------------------------------


def test_deny_wins_and_names_the_rule(client: TestClient) -> None:
    assert _put(client, RULES).status_code == 200
    response = _simulate(client, {"tools": ["mcp-x:run", "mcp-x:lint"]})
    assert response.status_code == 200, response.text
    rows = _rows(response)
    assert rows["mcp-x:run"]["decision"] == DENY, rows
    assert rows["mcp-x:run"]["rule_id"] == "deny-run", rows
    assert rows["mcp-x:lint"]["decision"] == ALLOW, rows


def test_when_unmet_is_absent_everywhere(client: TestClient) -> None:
    assert _put(client, RULES).status_code == 200
    run_id = _run(client, "test_architect")
    # A role outside ROLES is never satisfiable (design §risk).
    rules = [{"id": "elsewhere", "then": ALLOW, "tools": ["mcp-x:heal"], "when": {"role": ["not_a_role"]}}]
    assert _put(client, rules, if_revision=_revision(client)).status_code == 200

    response = _simulate(client, {"tools": ["mcp-x:heal"]})
    rows = _rows(response)
    assert rows["mcp-x:heal"]["decision"] != ALLOW, rows
    assert rows["mcp-x:heal"]["reason"] == "when_unmet", rows

    listing = client.get(TOOLS_ROUTE, params={"run_id": run_id}).json()
    assert "heal" not in json.dumps(listing.get("items") or []), listing


def test_no_policy_yields_zero_tools_and_its_reason(client: TestClient) -> None:
    run_id = _run(client, "test_architect")
    response = _simulate(client, {"tools": ["mcp-x:run"]})
    assert response.status_code == 200, response.text
    assert response.json()["reason"] == "no_policy", response.text
    assert _rows(response)["mcp-x:run"]["decision"] != ALLOW, response.text

    listing = client.get(TOOLS_ROUTE, params={"run_id": run_id}).json()
    assert listing.get("items") == [], listing


# -- F-065-AC-4: simulate is the same evaluator ------------------------------


def test_simulate_matches_module_evaluate(client: TestClient) -> None:
    assert _put(client, RULES).status_code == 200
    targets = ["mcp-x:run", "mcp-x:lint", "mcp-x:heal", "mcp-x:unknown"]
    response = _simulate(client, {"tools": targets})
    assert response.status_code == 200, response.text
    rows = _rows(response)

    rules = rules_of(client.get(POLICY_ROUTE).json()["value"])
    for target in targets:
        connection, tool = target.split(":", 1)
        expected = evaluate(rules, connection=connection, tool=tool, role=None, run_id=None, used=None)
        actual = rows[target]
        assert (actual["decision"], actual["reason"], actual["rule_id"]) == (
            expected["decision"],
            expected["reason"],
            expected["rule_id"],
        ), (target, actual, expected)


# -- F-065-AC-5: max_calls boundary and run scoping --------------------------


def test_max_calls_boundary_is_three(client: TestClient) -> None:
    assert _put(client, [{"id": "budget", "then": ALLOW, "tools": ["mcp-x:lint"], "max_calls": 3}]).status_code == 200
    run_id = _run(client, "test_architect")
    for used in (0, 1, 2):
        rows = _rows(_simulate(client, {"tools": ["mcp-x:lint"], "calls_used": used, "run_id": run_id}))
        assert rows["mcp-x:lint"]["decision"] == ALLOW, (used, rows)
    exhausted = _rows(_simulate(client, {"tools": ["mcp-x:lint"], "calls_used": 3, "run_id": run_id}))
    assert exhausted["mcp-x:lint"]["decision"] == DENY, exhausted
    assert exhausted["mcp-x:lint"]["reason"] == "max_calls", exhausted
    assert exhausted["mcp-x:lint"]["rule_id"] == "budget", exhausted

    # The tool stays listed; a new run starts a fresh budget.
    other = _run(client, "test_architect")
    fresh = _rows(_simulate(client, {"tools": ["mcp-x:lint"], "calls_used": 0, "run_id": other}))
    assert fresh["mcp-x:lint"]["decision"] == ALLOW, fresh


# -- F-065 security F-3 / F-4 closures ---------------------------------------


def test_simulate_dispatch_count_zero(client: TestClient, tmp_path: Path) -> None:
    assert _put(client, RULES).status_code == 200
    runtime = getattr(client.app, "state").mcp_connections
    # Boot may already hold a registry (default consent at startup); simulate
    # must neither create a new one nor replace the existing one.
    before = getattr(runtime, "registry", None)
    for _ in range(3):
        response = _simulate(client, {"tools": ["mcp-x:run"], "payloads": {"note": "plain"}})
        assert response.status_code == 200, response.text
    after = getattr(runtime, "registry", None)
    assert after is before, "simulate must not create or replace a registry"
    assert list(tmp_path.rglob("spawns.txt")) == [], "simulate spawned a child"
    # No budget spent: the same callers still see the allowance.
    rows = _rows(_simulate(client, {"tools": ["mcp-x:lint"], "calls_used": 0}))
    assert rows["mcp-x:lint"]["decision"] == ALLOW, rows


def test_simulate_preview_masked(client: TestClient, caplog: Any) -> None:
    from app.security import secret_masker

    assert MASKED in secret_masker.mask(LEAK), "the sample must be maskable"

    caplog.set_level(logging.DEBUG)
    response = _simulate(client, {"tools": ["mcp-x:run"], "payloads": {"api_key": LEAK}})
    assert response.status_code == 200, response.text
    assert LEAK not in response.text, "raw key echoed by result_preview"
    assert LEAK not in caplog.text, "raw key written to the log"
    assert MASKED in response.text, "the preview must carry the placeholder"


def test_child_error_text_not_forwarded() -> None:
    from app.extensions.mcp.client import McpRpcError
    from app.mcp import gateway

    class Broken:
        def request(self, *args: Any, **kwargs: Any) -> Any:
            raise McpRpcError(f"child said: {LEAK}")

    with pytest.raises(gateway.UpstreamFailed) as caught:
        gateway.call(Broken(), "run", {})
    payload = caught.value.as_dict()
    assert payload["code"] == "upstream_failed", payload
    assert LEAK not in json.dumps(payload), payload


def test_tool_names_validated(client: TestClient) -> None:
    assert _put(client, [{"id": "open", "then": ALLOW, "tools": ["mcp-x:*"]}]).status_code == 200
    response = _simulate(client, {"tools": ["mcp-x:ok", "mcp-x:bad name", "no-colon"]})
    assert response.status_code == 200, response.text
    names = set(_rows(response))
    assert "mcp-x:ok" in names, names
    assert not any("bad name" in name or name == "no-colon" for name in names), names


# -- closure oracles: security M18-2 / M18-4, review S2 -----------------------


def test_call_refuses_a_tool_name_outside_the_grammar(client: TestClient) -> None:
    """Security M18-4 / design L22: ``/tools/call`` refuses before ``evaluate``."""
    assert _put(client, [{"id": "open", "then": ALLOW, "tools": ["mcp-x:*"]}]).status_code == 200
    response = client.post(CALL_ROUTE, json={"connection": "mcp-x", "tool": "bad name"})
    assert response.status_code == 422, response.text
    # The refusal carries exactly the two verbatim fields; an ``evaluate`` that ran
    # first would have answered 403 (no client) or 404 (allow, then no child).
    assert response.json() == {"code": "invalid_type", "field": "tool"}, response.text


def test_call_budget_binds_without_a_run(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Security M18-2: ``max_calls`` holds on the call path with no bound run.

    Review F-1 semantics: a call that finds no live client never reaches a child,
    so its budget unit is refunded and 404 attempts do not exhaust the cap; once
    a live client exists, the fourth allowed call hits the cap.
    """
    from app.mcp import gateway

    rule = {"id": "budget", "then": ALLOW, "tools": ["mcp-x:lint"], "max_calls": 3}
    assert _put(client, [rule]).status_code == 200
    no_client = [client.post(CALL_ROUTE, json={"connection": "mcp-x", "tool": "lint"}) for _ in range(4)]
    assert [item.status_code for item in no_client] == [404, 404, 404, 404], [i.text for i in no_client]

    client.app.state.mcp_connections.clients = lambda: {"mcp-x": object()}
    monkeypatch.setattr(gateway, "call", lambda *a, **k: {"content": []})
    allowed = [client.post(CALL_ROUTE, json={"connection": "mcp-x", "tool": "lint"}) for _ in range(3)]
    assert [item.status_code for item in allowed] == [200, 200, 200], [i.text for i in allowed]
    capped = client.post(CALL_ROUTE, json={"connection": "mcp-x", "tool": "lint"})
    assert capped.status_code == 403, capped.text
    assert capped.json()["reason"] == "max_calls", capped.text
    assert capped.json()["rule_id"] == "budget", capped.text


def test_wildcard_when_connection_means_any(client: TestClient) -> None:
    """Review S2: gate and evaluator read ``when.connection: ["*"]`` the same way."""
    from app.mcp.runtime import _when_satisfiable

    rules = [{"id": "any", "then": ALLOW, "tools": ["mcp-x:*"], "when": {"connection": ["*"]}}]
    assert _put(client, rules).status_code == 200
    # Both readers of one ``when``: the spawn gate ...
    assert _when_satisfiable(rules[0]["when"], "mcp-x") is True, rules
    # ... and the evaluator behind ``/mcp/policy/simulate``.
    rows = _rows(_simulate(client, {"tools": ["mcp-x:lint"]}))
    assert rows["mcp-x:lint"]["decision"] == ALLOW, rows
    assert rows["mcp-x:lint"]["rule_id"] == "any", rows
