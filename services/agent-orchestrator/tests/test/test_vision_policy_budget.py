"""M-025 / F-086 acceptance oracles — Vision Policy & Budget (AC-1..AC-7).

Wave 1, test-first: written from ``ba/00-lean-spec.md`` and the F-086 brief
before implementation. Expected red until ``app.vision`` and the vision keys
in ``SHIPPED_SETTING_KEYS`` ship.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):
- ``app.vision.VISION_SETTING_KEYS`` (6 ``SettingKey`` rows) merged into
  ``app.api.server.SHIPPED_SETTING_KEYS``; ``DEFAULT_SETTING_KEYS == ()``.
- ``app.vision.VisionPolicy(connection, settings)`` with
  ``evaluate(project_id=..., run_id=..., case_id=..., step_no=...)`` returning
  a decision exposing ``allowed: bool`` and ``code`` in
  ``VISION_DISABLED | MODEL_UNAVAILABLE | BUDGET_EXHAUSTED | CIRCUIT_OPEN | OK``.
- ``app.vision.run_vision_fallback(connection, settings, ...)`` is the
  end-to-end attempt seam (policy -> capture/redact -> adapter -> trace).
- ``app.vision.resolve_locator(a11y_matches, vision=...)`` only invokes the
  vision callable when the a11y match list is not unique (0 or >1).
- closed outcome set ``app.vision.OUTCOMES``.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from vision_oracle_support import (
    DELETE_ELEMENT,
    EXPECTED_KEYS,
    FAILURE_GROUP,
    HEADERS,
    OUTCOMES,
    PROJECT_ID,
    RUN_ID,
    SAVE_BBOX_NORM,
    SAVE_ELEMENT,
    SettingsClient,
    decision_allowed,
    decision_code,
    eval_policy,
    fresh_conn,
    insert_trace,
    make_app,
    make_png,
    make_policy,
    raw_secret_needles,
    resolve_locator,
    rows_as_dicts,
    run_fallback,
    scalar,
    schema_items,
    secret_fixture,
    trace_rows,
    vision_modules,
    error_code,
    RaisingLLM,
)


def test_f086_ac1_settings_keys_defaults_validation_and_shipped_composition(tmp_path: Path) -> None:
    """AC-1: registry keys/defaults, 422 type/range refusal with 0 rows, composition intact."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = SettingsClient(client)

    items = {item["key"]: item for item in schema_items(client) if "key" in item}
    for key, (kind, default) in EXPECTED_KEYS.items():
        assert key in items, f"/settings/schema is missing {key}"
        spec = items[key]
        assert spec.get("type") == kind, f"{key} type"
        assert spec.get("default") == default, f"{key} default"
        assert spec.get("secret") is False, f"{key} must not be secret"

    # Valid writes persist through the M-015 store (project scope).
    settings.ok("vision.enabled", True)
    settings.ok("vision.max_calls_per_step", 2)
    settings.ok("vision.max_calls_per_run", 6)
    settings.ok("vision.max_image_bytes", 1024)
    settings.ok("vision.close_after_fail", 3)
    settings.ok("vision.model_binding", "stub:vision-model")
    resolved = {
        key: app.state.settings.resolve(key=key, scope="project", scope_id=PROJECT_ID).value
        for key in EXPECTED_KEYS
    }
    assert resolved["vision.enabled"] is True
    assert resolved["vision.max_calls_per_step"] == 2
    assert resolved["vision.max_calls_per_run"] == 6
    assert resolved["vision.max_image_bytes"] == 1024
    assert resolved["vision.close_after_fail"] == 3
    assert resolved["vision.model_binding"] == "stub:vision-model"

    # Invalid type / negative ints: 422 with the M-015 error body, zero rows written.
    rows_before = scalar(conn, "SELECT COUNT(*) FROM app_settings")
    audit_before = scalar(conn, "SELECT COUNT(*) FROM app_settings_audit")
    type_cases = [
        ("vision.enabled", "yes"),
        ("vision.max_calls_per_step", "3"),
        ("vision.max_calls_per_run", 1.5),
        ("vision.max_image_bytes", True),
        ("vision.close_after_fail", "2"),
        ("vision.model_binding", 5),
    ]
    for key, value in type_cases:
        resp = settings.put(key, value)
        assert resp.status_code == 422, f"{key}={value!r} -> {resp.status_code} {resp.text[:200]}"
        assert error_code(resp) == "invalid_type", f"{key}: {resp.text[:200]}"
    for key in (
        "vision.max_calls_per_step",
        "vision.max_calls_per_run",
        "vision.max_image_bytes",
        "vision.close_after_fail",
    ):
        resp = settings.put(key, -1)
        assert resp.status_code == 422, f"{key}=-1 -> {resp.status_code} {resp.text[:200]}"
        assert error_code(resp) == "out_of_range", f"{key}: {resp.text[:200]}"
    assert scalar(conn, "SELECT COUNT(*) FROM app_settings") == rows_before
    assert scalar(conn, "SELECT COUNT(*) FROM app_settings_audit") == audit_before
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # Composition: shipped keeps every module key and merges the vision tuple.
    from app.agents.context_compression import CONTEXT_COMPRESSION_SETTING_KEYS
    from app.agents.reasoning_settings import REASONING_SETTING_KEYS
    from app.api import server
    from app.mcp.connection_keys import MCP_SETTING_KEYS
    from app.models.model_keys import MODEL_SETTING_KEYS
    from app.security_scan.settings import SECURITY_SETTING_KEYS
    from app.settings.registry import (
        SKILL_SETTING_KEYS,
        TARGET_SETTING_KEYS,
        UI_SETTING_KEYS,
    )

    vision_mods = vision_modules()
    vision_keys = None
    for mod in vision_mods:
        vision_keys = getattr(mod, "VISION_SETTING_KEYS", None)
        if vision_keys is not None:
            break
    assert vision_keys is not None, "app.vision must export VISION_SETTING_KEYS"
    vision_key_names = {spec.key for spec in vision_keys}
    assert vision_key_names == set(EXPECTED_KEYS)

    shipped_names = [spec.key for spec in server.SHIPPED_SETTING_KEYS]
    assert len(shipped_names) == len(set(shipped_names)), "duplicate shipped keys"
    assert vision_key_names <= set(shipped_names), "vision keys not merged into SHIPPED_SETTING_KEYS"
    existing = [
        *MODEL_SETTING_KEYS,
        *REASONING_SETTING_KEYS,
        *MCP_SETTING_KEYS,
        *SKILL_SETTING_KEYS,
        *UI_SETTING_KEYS,
        *TARGET_SETTING_KEYS,
        *SECURITY_SETTING_KEYS,
        *CONTEXT_COMPRESSION_SETTING_KEYS,
    ]
    for spec in existing:
        assert spec.key in shipped_names, f"SHIPPED_SETTING_KEYS lost existing key {spec.key}"
    assert server.DEFAULT_SETTING_KEYS == ()

    # Bare create_app() boots with an empty catalog (vision fully off).
    app_bare, client_bare = make_app(conn, keys=None)
    assert client_bare.get("/healthz").status_code == 200
    assert [spec.key for spec in app_bare.state.settings_registry] == []


def test_f086_ac2_default_off_kill_switch_zero_capture_outbound_and_rows(
    tmp_path: Path, monkeypatch
) -> None:
    """AC-2: vision disabled by default/absent catalog => VISION_DISABLED, 0 side effects."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings

    captures: list[int] = []
    hits: list[int] = []

    def capture():
        captures.append(1)
        raise AssertionError("capture seam must not be called when vision is disabled")

    llm = RaisingLLM()
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("network egress must not happen")),
    )

    def hit_test(_x, _y):
        hits.append(1)
        raise AssertionError("hit-test must not be called when vision is disabled")

    result = run_fallback(
        conn,
        settings,
        capture=capture,
        client=llm,
        hit_test=hit_test,
        elements=[{"bbox": [10, 10, 80, 20], "kind": "password"}],
        text="password=hunter2-S3cret",
        expected_role="button",
        expected_name="Save",
    )
    assert str(getattr(result, "outcome", "")) == "VISION_DISABLED"
    assert captures == [] and llm.calls == 0 and hits == []
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # Explicit kill switch at project scope behaves identically.
    SettingsClient(client).ok("vision.enabled", False)
    result = run_fallback(conn, settings, capture=capture, client=llm)
    assert str(getattr(result, "outcome", "")) == "VISION_DISABLED"
    assert captures == [] and llm.calls == 0
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # Policy gate reports the typed refusal directly.
    decision = eval_policy(make_policy(conn, settings))
    assert decision_allowed(decision) is False
    assert decision_code(decision) == "VISION_DISABLED"

    # App that does not declare the keys in its catalog: still fail-closed.
    app_bare, _client_bare = make_app(conn, keys=None)
    result = run_fallback(conn, app_bare.state.settings, capture=capture, client=llm)
    assert str(getattr(result, "outcome", "")) == "VISION_DISABLED"
    assert captures == [] and llm.calls == 0
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # a11y path unchanged byte-for-byte: unique match returns the a11y candidate.
    vision_calls: list[int] = []

    def never_vision():
        vision_calls.append(1)
        raise AssertionError("vision must not run when a11y already found a unique element")

    from app.browser.self_healing import selector_matches

    resolved = resolve_locator([SAVE_ELEMENT], vision=never_vision)
    assert getattr(resolved, "source", None) == "a11y"
    assert getattr(resolved, "selector", None) == SAVE_ELEMENT["selector"]
    assert vision_calls == []
    assert selector_matches(SAVE_ELEMENT, "button", "Save") is True
    assert selector_matches(DELETE_ELEMENT, "button", "Save") is False


def test_f086_ac3_budget_step_run_and_live_ceiling_change(tmp_path: Path) -> None:
    """AC-3: counts from vision_traces; exceed step/run => BUDGET_EXHAUSTED row, 0 capture/out."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()

    seed = {"outcome": "RESOLVED", "redacted": 1, "image_hash": "a" * 64}
    # Step cap (default 1): one prior call on this exact step exhausts it.
    insert_trace(conn, "TR-1", run_id=RUN_ID, case_id="TC-VISION", step_no=1, **seed)
    captures: list[int] = []

    def capture():
        captures.append(1)
        raise AssertionError("capture must not run on BUDGET_EXHAUSTED")

    llm = RaisingLLM()
    result = run_fallback(
        conn,
        settings,
        run_id=RUN_ID,
        case_id="TC-VISION",
        step_no=1,
        capture=capture,
        client=llm,
    )
    assert str(getattr(result, "outcome", "")) == "BUDGET_EXHAUSTED"
    assert captures == [] and llm.calls == 0
    rows = trace_rows(conn, run_id=RUN_ID, case_id="TC-VISION", step_no=1)
    assert len(rows) == 2
    refusal = rows[-1]
    assert refusal["outcome"] == "BUDGET_EXHAUSTED"
    assert refusal["image_hash"] is None
    assert int(refusal["redacted"]) == 1

    # A refusal row never consumes budget: a second gate call is still refused.
    decision = eval_policy(
        make_policy(conn, settings), run_id=RUN_ID, case_id="TC-VISION", step_no=1
    )
    assert decision_code(decision) == "BUDGET_EXHAUSTED"
    assert len(trace_rows(conn, run_id=RUN_ID, case_id="TC-VISION", step_no=1)) == 3

    # Run cap (default 5): five prior calls across steps exhaust the run.
    for i in range(1, 6):
        insert_trace(conn, f"TR-R2-{i}", run_id="run-cap", case_id="TC-CAP", step_no=i, **seed)
    result = run_fallback(
        conn,
        settings,
        run_id="run-cap",
        case_id="TC-CAP",
        step_no=6,
        capture=capture,
        client=llm,
    )
    assert str(getattr(result, "outcome", "")) == "BUDGET_EXHAUSTED"
    assert captures == [] and llm.calls == 0
    cap_rows = trace_rows(conn, run_id="run-cap")
    assert len(cap_rows) == 6 and cap_rows[-1]["outcome"] == "BUDGET_EXHAUSTED"
    assert cap_rows[-1]["image_hash"] is None and int(cap_rows[-1]["redacted"]) == 1

    # Lowering the run ceiling takes effect at the very next gate (no restart).
    insert_trace(conn, "TR-R3-1", run_id="run-live", case_id="TC-LIVE", step_no=1, **seed)
    SettingsClient(client).ok("vision.max_calls_per_run", 1)
    result = run_fallback(
        conn,
        settings,
        run_id="run-live",
        case_id="TC-LIVE",
        step_no=2,
        capture=capture,
        client=llm,
    )
    assert str(getattr(result, "outcome", "")) == "BUDGET_EXHAUSTED"
    assert captures == [] and llm.calls == 0


def test_f086_ac4_circuit_breaker_consecutive_failures_reset_and_new_run(
    tmp_path: Path,
) -> None:
    """AC-4: close_after_fail consecutive failure-group rows open the circuit for the run."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()

    captures: list[int] = []

    def capture():
        captures.append(1)
        raise AssertionError("capture must not run while the circuit is open")

    llm = RaisingLLM()

    # Two consecutive failures in run R open the circuit for step 3.
    insert_trace(conn, "TR-F1", run_id=RUN_ID, case_id="TC-CIRCUIT", step_no=1,
                 outcome="CAPTURE_FAILED", redacted=0)
    insert_trace(conn, "TR-F2", run_id=RUN_ID, case_id="TC-CIRCUIT", step_no=2,
                 outcome="ADAPTER_ERROR", redacted=1)
    result = run_fallback(
        conn, settings, run_id=RUN_ID, case_id="TC-CIRCUIT", step_no=3,
        capture=capture, client=llm,
    )
    assert str(getattr(result, "outcome", "")) == "CIRCUIT_OPEN"
    assert captures == [] and llm.calls == 0
    rows = trace_rows(conn, run_id=RUN_ID, case_id="TC-CIRCUIT", step_no=3)
    assert len(rows) == 1
    assert rows[0]["outcome"] == "CIRCUIT_OPEN"
    assert rows[0]["image_hash"] is None

    # Every subsequent attempt in the same run is also CIRCUIT_OPEN.
    decision = eval_policy(
        make_policy(conn, settings), run_id=RUN_ID, case_id="TC-CIRCUIT", step_no=4
    )
    assert decision_code(decision) == "CIRCUIT_OPEN" and decision_allowed(decision) is False

    # A RESOLVED/REJECTED attempt in between resets the consecutive counter.
    insert_trace(conn, "TR-R1", run_id="run-reset", case_id="TC-RESET", step_no=1,
                 outcome="CAPTURE_FAILED", redacted=0)
    insert_trace(conn, "TR-R2", run_id="run-reset", case_id="TC-RESET", step_no=2,
                 outcome="RESOLVED", image_hash="b" * 64)
    insert_trace(conn, "TR-R3", run_id="run-reset", case_id="TC-RESET", step_no=3,
                 outcome="ADAPTER_ERROR", redacted=1)
    decision = eval_policy(
        make_policy(conn, settings), run_id="run-reset", case_id="TC-RESET", step_no=4
    )
    assert decision_code(decision) == "OK", f"one trailing failure must not open the circuit: {decision}"

    # A new run starts with a fresh counter.
    insert_trace(conn, "TR-N1", run_id="run-new", case_id="TC-NEW", step_no=1,
                 outcome="CAPTURE_FAILED", redacted=0)
    decision = eval_policy(
        make_policy(conn, settings), run_id="run-new", case_id="TC-NEW", step_no=2
    )
    assert decision_code(decision) == "OK"

    # close_after_fail is configurable: threshold 3 needs 3 consecutive failures.
    SettingsClient(client).ok("vision.close_after_fail", 3)
    for i, outcome in enumerate(["CAPTURE_FAILED", "REDACTION_FAILED", "IMAGE_TOO_LARGE"], 1):
        insert_trace(conn, f"TR-T3-{i}", run_id="run-three", case_id="TC-THREE",
                     step_no=i, outcome=outcome, redacted=0)
    decision = eval_policy(
        make_policy(conn, settings), run_id="run-three", case_id="TC-THREE", step_no=4
    )
    assert decision_code(decision) == "CIRCUIT_OPEN"
    insert_trace(conn, "TR-T2-1", run_id="run-two", case_id="TC-TWO", step_no=1,
                 outcome="CAPTURE_FAILED", redacted=0)
    insert_trace(conn, "TR-T2-2", run_id="run-two", case_id="TC-TWO", step_no=2,
                 outcome="REDACTION_FAILED", redacted=0)
    decision = eval_policy(
        make_policy(conn, settings), run_id="run-two", case_id="TC-TWO", step_no=3
    )
    assert decision_code(decision) == "OK"


def _stub_settings(values: dict[str, object]):
    class _Resolved:
        def __init__(self, value):
            self.value = value
            self.is_set = True
            self.source = "project"

    class _Stub:
        def resolve(self, *, key, scope, scope_id=""):
            if key not in values:
                raise KeyError(key)
            return _Resolved(values[key])

    return _Stub()


def test_f086_ac5_ladder_kill_switch_and_fail_closed_settings(tmp_path: Path) -> None:
    """AC-5: project > workspace > global; kill switch live; bad/absent settings = off."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    writer = SettingsClient(client)

    # global=true, workspace=false => workspace layer wins => disabled.
    writer.ok("vision.enabled", True, scope="global", scope_id="")
    writer.ok("vision.model_binding", "stub:vision-model", scope="global", scope_id="")
    writer.ok("vision.enabled", False, scope="workspace", scope_id="C:/ws/m025-vision")
    decision = eval_policy(make_policy(conn, settings))
    assert decision_code(decision) == "VISION_DISABLED"

    # project=true overrides workspace=false => allowed.
    writer.ok("vision.enabled", True, scope="project", scope_id=PROJECT_ID)
    decision = eval_policy(make_policy(conn, settings))
    assert decision_code(decision) == "OK", f"project must win over workspace: {decision}"
    assert decision_allowed(decision) is True

    # Kill switch mid-run: writing false at the winning layer applies to the next check.
    writer.ok("vision.enabled", False, scope="project", scope_id=PROJECT_ID)
    captures: list[int] = []

    def capture():
        captures.append(1)
        raise AssertionError("capture must not run after the kill switch")

    result = run_fallback(conn, settings, capture=capture, client=RaisingLLM())
    assert str(getattr(result, "outcome", "")) == "VISION_DISABLED"
    assert captures == []
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # Non-bool value in the winning layer is treated as off (fail-closed), no raise.
    bad = make_policy(conn, _stub_settings({
        "vision.enabled": "yes",
        "vision.model_binding": "stub:vision-model",
        "vision.max_calls_per_step": 1,
        "vision.max_calls_per_run": 5,
        "vision.close_after_fail": 2,
    }))
    decision = eval_policy(bad)
    assert decision_allowed(decision) is False
    assert decision_code(decision) == "VISION_DISABLED"
    assert scalar(conn, "SELECT COUNT(*) FROM vision_traces") == 0

    # Catalog without vision keys (bare app) already proven in AC-2; a key missing
    # from the stub settings reads as disabled here too.
    missing = make_policy(conn, _stub_settings({}))
    decision = eval_policy(missing)
    assert decision_allowed(decision) is False
    assert decision_code(decision) == "VISION_DISABLED"


def test_f086_ac6_trace_contract_closed_outcomes_cascade_and_frozen_schema(
    tmp_path: Path,
) -> None:
    """AC-6: v7 vision_traces columns, closed outcomes, cascade delete, frozen schema/IPC."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()

    cols = {row["name"] for row in rows_as_dicts(conn, "PRAGMA table_info(vision_traces)")}
    assert cols == {
        "id",
        "project_id",
        "run_id",
        "case_id",
        "step_no",
        "provider",
        "model",
        "image_hash",
        "redacted",
        "outcome",
        "reason",
        "created_at",
    }

    mods = vision_modules()
    declared = None
    for mod in mods:
        declared = getattr(mod, "OUTCOMES", None)
        if declared is not None:
            break
    assert declared is not None, "app.vision must export the closed OUTCOMES set"
    assert set(declared) == set(OUTCOMES)

    # One attempt that fails at capture writes exactly one row in the closed set.
    result = run_fallback(
        conn,
        settings,
        capture=lambda: b"not a png",
        client=RaisingLLM(),
        text="password=hunter2-S3cret <html><div>x</div></html>",
    )
    outcome = str(getattr(result, "outcome", ""))
    assert outcome in OUTCOMES and outcome != "RESOLVED"
    rows = trace_rows(conn)
    assert len(rows) == 1
    assert rows[0]["outcome"] in OUTCOMES
    assert rows[0]["image_hash"] is None
    cell_text = " ".join(str(v) for v in rows[0].values())
    assert "hunter2-S3cret" not in cell_text
    assert "<html" not in cell_text.lower() and "<div" not in cell_text.lower()

    # Cascade: deleting the project removes its trace rows through the FK.
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        ("proj-cascade", "proj-cascade"),
    )
    insert_trace(conn, "TR-CASCADE", project_id="proj-cascade", run_id="r", step_no=1)
    assert len(trace_rows(conn, project_id="proj-cascade")) == 1
    conn.execute("DELETE FROM projects WHERE id = ?", ("proj-cascade",))
    conn.commit()
    assert trace_rows(conn, project_id="proj-cascade") == []

    # Frozen schema ladder: no migration added by M-025.
    from app.storage import migrations

    assert migrations.SCHEMA_VERSION == 10
    assert set(migrations._LADDER) == {1, 2, 3, 4, 5, 6, 7, 8, 9, 10}

    # Frozen evidence kinds and IPC contract.
    from app.evidence.store import PROCESS_EVIDENCE_KINDS, V2_KINDS

    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)

    ipc = Path(__file__).resolve().parents[4] / "crates" / "qa-core-py" / "contracts" / "ipc.schema.json"
    raw = ipc.read_text(encoding="utf-8")
    assert json.loads(raw)["title"].startswith("M-005 IPC")
    assert "vision" not in raw.lower(), "M-025 must not change the M-005 IPC contract"


def test_f086_ac7_missing_binding_and_internal_errors_fail_closed_without_raising(
    tmp_path: Path,
) -> None:
    """AC-7: empty binding => MODEL_UNAVAILABLE; internal errors fail closed, never raise."""
    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    writer = SettingsClient(client)
    writer.ok("vision.enabled", True)  # binding deliberately left at default ""

    captures: list[int] = []

    def capture():
        captures.append(1)
        raise AssertionError("capture must not run without a model binding")

    llm = RaisingLLM()
    result = run_fallback(conn, settings, capture=capture, client=llm)
    assert str(getattr(result, "outcome", "")) == "MODEL_UNAVAILABLE"
    assert captures == [] and llm.calls == 0
    rows = trace_rows(conn)
    assert len(rows) == 1 and rows[0]["outcome"] == "MODEL_UNAVAILABLE"
    assert rows[0]["image_hash"] is None

    # Settings read raises: gate returns a typed refusal, never propagates.
    class _BrokenSettings:
        def resolve(self, **kwargs):
            raise RuntimeError("settings store exploded")

    decision = eval_policy(make_policy(conn, _BrokenSettings()))
    assert decision_allowed(decision) is False
    assert decision_code(decision) in ("VISION_DISABLED", "GUARD_ERROR")

    # Trace write failure: gate still refuses without raising, capture/outbound 0.
    writer.ok("vision.model_binding", "stub:vision-model")
    insert_trace(conn, "TR-EXHAUST-1", run_id="run-tracefail", case_id="TC-TF",
                 step_no=1, outcome="RESOLVED", image_hash="c" * 64)
    conn.execute(
        "CREATE TRIGGER vision_traces_block BEFORE INSERT ON vision_traces"
        " BEGIN SELECT RAISE(ABORT, 'trace write blocked'); END"
    )
    conn.commit()
    captures.clear()
    llm.calls = 0
    result = run_fallback(
        conn,
        settings,
        run_id="run-tracefail",
        case_id="TC-TF",
        step_no=1,  # budget is exhausted -> refusal row write is where the trigger fires
        capture=capture,
        client=llm,
    )
    assert str(getattr(result, "outcome", "")) in (
        "BUDGET_EXHAUSTED",
        "VISION_DISABLED",
        "GUARD_ERROR",
    )
    assert captures == [] and llm.calls == 0

    # The a11y path keeps working while trace writes are failing.
    resolved = resolve_locator([SAVE_ELEMENT], vision=lambda: (_ for _ in ()).throw(AssertionError("no vision")))
    assert getattr(resolved, "source", None) == "a11y"
    assert getattr(resolved, "selector", None) == SAVE_ELEMENT["selector"]
    conn.execute("DROP TRIGGER vision_traces_block")
    conn.commit()


def test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors(
    tmp_path: Path,
) -> None:
    """Supporting oracle for AC-4/AC-12: adapter errors accumulate, then circuit opens."""
    from app.llm.adapter import LLMTimeoutError

    conn = fresh_conn(tmp_path)
    app, client = make_app(conn)
    settings = app.state.settings
    SettingsClient(client).enable_vision()

    llm = RaisingLLM(LLMTimeoutError("timed out"))
    assert FAILURE_GROUP  # keep the closed error-group tuple referenced
    first = run_fallback(
        conn, settings, step_no=1, capture=lambda: make_png(), client=llm,
        viewport=(300, 200),
    )
    second = run_fallback(
        conn, settings, step_no=2, capture=lambda: make_png(), client=llm,
        viewport=(300, 200),
    )
    assert str(getattr(first, "outcome", "")) == "ADAPTER_ERROR"
    assert str(getattr(second, "outcome", "")) == "ADAPTER_ERROR"
    third = run_fallback(
        conn, settings, step_no=3, capture=lambda: make_png(), client=llm,
        viewport=(300, 200),
    )
    assert str(getattr(third, "outcome", "")) == "CIRCUIT_OPEN"
    assert llm.calls == 2
    seeds = secret_fixture()
    assert raw_secret_needles(seeds)  # fixture sanity
    assert SAVE_BBOX_NORM  # keep shared fixture import used
    assert HEADERS
