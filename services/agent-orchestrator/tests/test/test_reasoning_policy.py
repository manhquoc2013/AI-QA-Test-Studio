"""Wave-1 acceptance oracle for M-017/F-062 — the effort policy layer.

Every test names the criterion it grades (F-062-AC-1..AC-6). No test carries a
skip or xfail marker: the developer landed the behaviour, so each one executes
for real. Map: ``docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md``.

The override is observed through the two surfaces the specification fixes by
name — the M-015 settings API (``reasoning.override``) and
``POST /reasoning/preview`` — so the tests do not depend on the designer's
internal function names. The one exception (F-062-AC-2 "every retry keeps the
pinned level") needs the runtime's override seam; the helper below accepts any
of the conventional keyword names and fails loudly when none exists.
"""
from __future__ import annotations

import importlib
import inspect
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.api.server import create_app
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.models.model_keys import MODEL_SETTING_KEYS
from app.settings.registry import DEFAULT_SETTING_KEYS
from app.storage import open_connection

STAMP = "2026-01-01T00:00:00.000Z"
WORKSPACE = "d:/ws/P1"
OVERRIDE = "reasoning.override"
LEVELS = {"minimal", "low", "medium", "high"}
REASONS = {
    "auto_complexity",
    "retry_escalation",
    "override_global",
    "override_workspace",
    "override_project",
    "kill_switch",
}

_REASONING_MODULES = (
    "app.agents.reasoning_settings",
    "app.agents.reasoning",
    "app.agents.policy",
    "app.agents.effort_policy",
    "app.reasoning.keys",
    "app.models.reasoning_keys",
    "app.settings.reasoning_keys",
)


class _Out(BaseModel):
    answer: str


class _Recorder:
    """Records every payload; rewrites a fixed reply list."""

    def __init__(self, replies: list[str]) -> None:
        self.calls: list[dict[str, Any]] = []
        self._replies = list(replies)

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        return self._replies.pop(0)


def _reasoning_keys() -> tuple[Any, ...]:
    """``REASONING_SETTING_KEYS`` under whichever module the developer chose."""
    for name in _REASONING_MODULES:
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue
        keys = getattr(module, "REASONING_SETTING_KEYS", None)
        if keys is not None:
            return tuple(keys)
    pytest.fail(
        "no module exposes REASONING_SETTING_KEYS (looked in "
        f"{_REASONING_MODULES}); F-062-AC-6 names that constant",
        pytrace=False,
    )


def _merged_keys() -> tuple[Any, ...]:
    return tuple(MODEL_SETTING_KEYS) + tuple(MCP_SETTING_KEYS) + _reasoning_keys()


def _connection() -> Any:
    return open_connection(":memory:")


def _seed_project(conn: Any, project_id: str = "P1") -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, STAMP, STAMP, WORKSPACE),
    )
    conn.commit()


def _client(keys: tuple[Any, ...], conn: Any) -> TestClient:
    return TestClient(create_app(connection=conn, settings_keys=keys))


def _put(
    client: TestClient,
    value: Any,
    *,
    scope: str = "global",
    scope_id: str = "",
    if_revision: int = 0,
) -> Any:
    return client.put(
        f"/settings/{OVERRIDE}",
        json={"value": value, "scope": scope, "scope_id": scope_id, "if_revision": if_revision},
    )


def _effective(client: TestClient, scope: str = "global", scope_id: str = "") -> Any:
    return client.get(
        "/settings", params={"key": OVERRIDE, "scope": scope, "scope_id": scope_id}
    ).json()["items"][0]


def _preview(client: TestClient, text: str = "hello", task_type: str = "quick") -> Any:
    return client.post("/reasoning/preview", json={"text": text, "task_type": task_type})


def _counts(conn: Any) -> tuple[int, int]:
    rows = conn.execute("SELECT COUNT(*) FROM app_settings WHERE key = ?", (OVERRIDE,)).fetchone()[0]
    audit = conn.execute(
        "SELECT COUNT(*) FROM app_settings_audit WHERE key = ?", (OVERRIDE,)
    ).fetchone()[0]
    return int(rows), int(audit)


# --------------------------------------------------------------------------- AC-1


def test_f062_ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit() -> None:
    """F-062-AC-1: 422 invalid_effort_value, 0 row, 0 audit, prior value kept."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)

    # first write on a clean store: nothing may be persisted or audited
    first = _put(client, "extreme", scope="project", scope_id="P1")
    assert first.status_code == 422, first.text
    assert first.json()["detail"]["code"] == "invalid_effort_value", first.text
    assert _counts(conn) == (0, 0)

    # after a valid write the refused value must not disturb the effective one
    assert _put(client, "low", scope="project", scope_id="P1").status_code == 200
    assert _counts(conn) == (1, 1)
    refused = _put(client, "ultra", scope="project", scope_id="P1", if_revision=1)
    assert refused.status_code == 422, refused.text
    assert refused.json()["detail"]["code"] == "invalid_effort_value", refused.text
    assert _counts(conn) == (1, 1)
    assert _effective(client, "project", "P1")["value"] == "low"


# --------------------------------------------------------------------------- AC-2


def test_f062_ac2_override_beats_auto_decision() -> None:
    """F-062-AC-2: a project override pins level/effort to high with its reason."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)

    automatic = _preview(client, text="hi", task_type="quick")
    assert automatic.status_code == 200, automatic.text
    assert automatic.json()["level"] == "minimal", "counterfactual: auto picks minimal"

    assert _put(client, "high", scope="project", scope_id="P1").status_code == 200
    body = _preview(client, text="hi", task_type="quick").json()
    assert body["level"] == "high"
    assert body["effort"] == "high"
    assert body["reason"] == "override_project"
    # BR-7 fixes the preview at exactly eight keys: the scope is carried by `reason`
    # (`override_project`), not by a separate `override_scope` field.
    assert set(body) == {
        "level",
        "score",
        "reason",
        "effort",
        "effort_sent",
        "max_tokens_multiplier",
        "factors",
        "policy_version",
    }, body
    assert body["reason"] in REASONS


def test_f062_ac2_override_pins_every_retry() -> None:
    """F-062-AC-2: all three attempts of a step keep the pinned high level."""
    conn = _connection()
    app = create_app(connection=conn, settings_keys=_merged_keys())
    client = TestClient(app)
    _seed_project(conn)
    assert _put(client, "high", scope="project", scope_id="P1").status_code == 200
    store = app.state.settings

    llm = _Recorder(replies=["not json", "not json", '{"answer": "ok"}'])
    runtime = _runtime_with_store(llm, store)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)

    trail = runtime.reasoning_decisions
    assert len(trail) == 3
    assert [_field(record, "level") for record in trail] == ["high", "high", "high"]
    assert {_field(record, "reason") for record in trail} == {"override_project"}


# --------------------------------------------------------------------------- AC-3


def test_f062_ac3_project_beats_workspace_beats_global() -> None:
    """F-062-AC-3: the ladder picks the deepest layer and names it in ``reason``."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)

    assert _put(client, "low", scope="global").status_code == 200
    assert _put(client, "medium", scope="workspace", scope_id=WORKSPACE).status_code == 200
    assert _put(client, "high", scope="project", scope_id="P1").status_code == 200

    explain = client.get(
        "/settings/explain/reasoning.override", params={"scope": "project", "scope_id": "P1"}
    )
    assert explain.status_code == 200, explain.text
    body = explain.json()
    winning = [entry for entry in body["items"] if entry["effective"]]
    assert len(winning) == 1 and winning[0]["scope"] == "project", body["items"]
    assert body["is_set"] is True, body

    project = _preview(client).json()
    assert (project["level"], project["reason"]) == ("high", "override_project")

    assert client.delete(
        f"/settings/{OVERRIDE}",
        params={"scope": "project", "scope_id": "P1"},
        headers={"If-Match": '"1"'},
    ).status_code == 204
    workspace = _preview(client).json()
    assert (workspace["level"], workspace["reason"]) == ("medium", "override_workspace")


def test_f062_ac3_deleting_every_layer_returns_to_auto() -> None:
    """F-062-AC-3: delete all three layers -> auto_complexity, no override in the read model."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)

    assert _put(client, "low", scope="global").status_code == 200
    assert _put(client, "medium", scope="workspace", scope_id=WORKSPACE).status_code == 200
    for scope, scope_id in (
        ("workspace", WORKSPACE),
        ("global", ""),
    ):
        assert (
            client.delete(
                f"/settings/{OVERRIDE}", params={"scope": scope, "scope_id": scope_id},
                headers={"If-Match": "*"},
            ).status_code
            == 204
        )

    body = _preview(client).json()
    assert body["reason"] == "auto_complexity", body
    assert body.get("override_scope") in (None, "")
    resolved = _effective(client)
    assert resolved["is_set"] is False, resolved


# --------------------------------------------------------------------------- AC-4


def test_f062_ac4_second_attempt_escalates_one_band() -> None:
    """F-062-AC-4: attempt 1 minimal, attempt 2 (retry_count 1) exactly low."""
    llm = _Recorder(replies=["not json", "not json", '{"answer": "ok"}'])
    runtime = AgentRuntime(llm, max_retries=2)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)

    trail = runtime.reasoning_decisions
    assert len(trail) == 3
    assert trail[0][1] == "minimal" and trail[0][2] < 15
    assert trail[1][1] == "low" and 15 <= trail[1][2] < 35


def test_f062_ac4_third_attempt_is_clamped_to_low() -> None:
    """F-062-AC-4: attempt 3 would score 44 (medium) but stays at attempt-1 + 1 band."""
    llm = _Recorder(replies=["not json", "not json", '{"answer": "ok"}'])
    runtime = AgentRuntime(llm, max_retries=2)
    # healing weights 14, +30 for retry_count 2 -> raw 44 (medium) on attempt 3,
    # one band above attempt 1 (minimal) -> must be clamped back to low.
    runtime.run_step("healing.plan", system="s", user="u", schema=_Out)

    levels = [record[1] for record in runtime.reasoning_decisions]
    assert levels == ["minimal", "low", "low"], f"clamp violated: {levels}"
    reasons = [_field(record, "reason") for record in runtime.reasoning_decisions]
    assert reasons[2] == "retry_escalation", reasons


# --------------------------------------------------------------------------- AC-5


def test_f062_ac5_no_user_mode_key_is_registered() -> None:
    """F-062-AC-5: ``/settings/schema`` never exposes a reasoning mode selector."""
    conn = _connection()
    client = _client(tuple(MODEL_SETTING_KEYS) + tuple(MCP_SETTING_KEYS), conn)
    items = client.get("/settings/schema").json()["items"]
    keys = [item["key"] for item in items]
    assert "reasoning.mode" not in keys, keys
    assert not [key for key in keys if key.startswith("reasoning.level")], keys


# --------------------------------------------------------------------------- AC-6


def test_f062_ac6_registry_merge_keeps_every_key() -> None:
    """F-062-AC-6: merged registry keeps the M-016/M-018 keys and adds reasoning.override."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    items = client.get("/settings/schema").json()["items"]
    by_key = {item["key"]: item for item in items}

    expected = {spec.key for spec in MODEL_SETTING_KEYS} | {spec.key for spec in MCP_SETTING_KEYS}
    expected.add(OVERRIDE)
    assert expected <= set(by_key), f"missing keys: {sorted(expected - set(by_key))}"

    override = by_key[OVERRIDE]
    assert override["type"] == "enum", override
    assert set(override["enum"]) == LEVELS, override
    assert set(override["allowed_scopes"]) == {"global", "workspace", "project"}, override


def test_f062_ac6_default_registry_stays_empty_and_bare_app_boots() -> None:
    """F-062-AC-6: DEFAULT_SETTING_KEYS is () and a default app still serves the schema."""
    assert DEFAULT_SETTING_KEYS == ()
    app = create_app(db_path=":memory:", token="t")
    with TestClient(app) as client:
        response = client.get("/settings/schema", headers={"Authorization": "Bearer t"})
    assert response.status_code == 200, response.text
    assert response.json()["items"] == []


def test_f062_ac6_bare_app_decision_falls_back_to_auto() -> None:
    """F-062-AC-6: with no reasoning key registered the decision is auto, not a 500."""
    app = create_app(db_path=":memory:", token="t")
    with TestClient(app) as client:
        response = client.post(
            "/reasoning/preview",
            json={"text": "hello", "task_type": "quick"},
            headers={"Authorization": "Bearer t"},
        )
    assert response.status_code == 200, response.text
    assert response.json()["reason"] == "auto_complexity", response.text


# --------------------------------------------------------------------------- helpers


def _runtime_with_store(llm: Any, store: Any) -> AgentRuntime:
    """Build a runtime wired to the settings store, whatever the designer names it."""
    params = inspect.signature(AgentRuntime.__init__).parameters
    for name in ("settings", "settings_store", "store", "override_resolver", "overrides"):
        if name in params:
            return AgentRuntime(llm, **{name: store})
    pytest.fail(
        "AgentRuntime exposes no seam (settings/store/override_resolver) to read "
        "reasoning.override; F-062-AC-2 requires the runtime to honour the override",
        pytrace=False,
    )


def _field(record: Any, name: str) -> Any:
    """Read one explanation field off a trail record (namedtuple, object or dict)."""
    if hasattr(record, name):
        return getattr(record, name)
    if isinstance(record, dict) and name in record:
        return record[name]
    pytest.fail(
        f"trail record has no {name!r} field (F-063-AC-4 explanation contract): {record!r}",
        pytrace=False,
    )


# ---------------------------------------------------------- AC-5 (end-to-end)
#
# Case (a) of the pair the criterion needs, landed verbatim from the wave-2
# candidate run (022b9f51a). The scratch module defined its own private helpers
# (_client/_merged_keys/_connection/_put), which collide with this module's
# definitions (`_client` has a different arity here), so a byte-identical append
# would silently rebind `_client` and redden all 11 cases above. Every assertion
# and every observed request is unchanged; only the helper call sites reuse the
# local definitions.


def test_f062_ac5_status_route_names_the_project_override_the_line_shows() -> None:
    """F-062-AC-5: project-scope PUT -> ``GET /reasoning/status`` names level + scope."""
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)

    automatic = client.get("/reasoning/status")
    assert automatic.status_code == 200, automatic.text
    assert automatic.json()["is_set"] is False, automatic.json()
    assert automatic.json()["level"] is None, automatic.json()

    written = _put(client, "high", scope="project", scope_id="P1")
    assert written.status_code == 200, written.text

    status = client.get("/reasoning/status")
    assert status.status_code == 200, status.text
    body = status.json()
    assert body["is_set"] is True, body
    assert body["level"] == "high", body
    assert body["scope"] == "project", body
    assert body["scope_id"] == "P1", body
    assert body["reason"] == "override_project", body

    # second, independent oracle: the row the line names is the row the runtime uses
    decision = client.post("/reasoning/preview", json={"text": "hi", "task_type": "quick"}).json()
    assert (decision["level"], decision["reason"]) == ("high", "override_project"), decision

    # dropping the project row puts the line back on the automatic copy
    deleted = client.delete(
        f"/settings/{OVERRIDE}",
        params={"scope": "project", "scope_id": "P1"},
        headers={"If-Match": '"1"'},
    )
    assert deleted.status_code == 204, deleted.text
    back = client.get("/reasoning/status").json()
    assert back["is_set"] is False, back
    assert back["level"] is None, back


def test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row() -> None:
    """The defect this pair pins: the old dialog read the global layer, which is blind here.

    Same state as the case above (one project-scope row), two surfaces: the global
    ``/settings`` read the dialog used to perform reports no effective row, while
    ``/reasoning/status`` reports the project row. This is the differential that
    makes case (a) a measurement of the fix rather than a tautology.
    """
    conn = _connection()
    client = _client(_merged_keys(), conn)
    _seed_project(conn)
    assert _put(client, "high", scope="project", scope_id="P1").status_code == 200

    old_row = _effective(client)
    assert old_row["is_set"] is False, old_row

    new_surface = client.get("/reasoning/status").json()
    assert new_surface["is_set"] is True and new_surface["scope"] == "project", new_surface
