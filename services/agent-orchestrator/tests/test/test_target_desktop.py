"""M-022 / F-078 acceptance oracles — Desktop Target Adapter (AC-1..AC-7).

Pure-Python fixture envelopes plus stubbed ``_run_allowlisted`` / subprocess and
an injected ``tool_probe``; no real desktop app, no ``agent-desktop`` binary and
no network.
"""
from __future__ import annotations

import importlib
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path

import pytest

from app.security.secret_masker import API_KEY, PASSWORD
from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m022"
OTHER_PROJECT_ID = "proj-other"
RUN_ID = "run-d"
CASE_ID = "case-d"

PROFILE = {
    "id": "prof-desktop",
    "project_id": PROJECT_ID,
    "kind": "desktop",
    "name": "desk",
    "config": {},
}

ENVELOPE_KEYS = {
    "nodes",
    "snapshot_id",
    "target_kind",
    "truncated",
    "complete",
    "app_ref",
    "device_ref",
}

DESKTOP_FIXTURE = {
    "snapshot_id": "sid-desktop-fx",
    "truncated": False,
    "complete": True,
    "app_ref": "com.example.App",
    "device_ref": "workstation-1",
    "nodes": [
        {
            "role": "window",
            "name": "Main Window",
            "children": [
                {
                    "role": "button",
                    "name": "Login",
                    "enabled": True,
                    "bounds_px": [0, 0, 120, 40],
                },
                {
                    "role": "textbox",
                    "name": "Email",
                    "value": "a@b.c",
                    "bounds_px": [0, 50, 200, 40],
                },
            ],
        }
    ],
}


def _need(module_name: str):
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(
            f"{module_name} is not importable yet (expected-red pre-implementation): {exc}"
        )


def _fresh_db(tmp_path: Path) -> sqlite3.Connection:
    conn = open_connection(tmp_path / "m022.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_project(conn: sqlite3.Connection, project_id: str = PROJECT_ID) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, "M-022 fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.commit()


def _guard_subprocess(monkeypatch):
    calls: list = []

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("subprocess must not spawn")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    return calls


def _fake_tool(tmp_path: Path, name: str = "agent-desktop") -> str:
    """Create a real, executable placeholder for the agent-desktop binary."""
    path = tmp_path / name
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


# --------------------------------------------------------------------- AC-1
def test_ac1_opt_in_default_false_target_disabled_403_zero_spawn(tmp_path, monkeypatch):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    registry = _need("app.settings.registry")

    key = next(k for k in registry.TARGET_SETTING_KEYS if k.key == "targets.enabled")
    assert key.type == "bool" and key.default is False

    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    calls = _guard_subprocess(monkeypatch)

    core = targets.TargetCore(conn)  # default: targets.enabled missing -> false
    with pytest.raises(targets.TargetError) as exc:
        core.snapshot(PROJECT_ID, target_kind="desktop", raw_tree=json.dumps(DESKTOP_FIXTURE))
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403

    profile = core.create_profile(PROJECT_ID, "desktop", "desk", {})
    with pytest.raises(targets.TargetError) as exc:
        core.snapshot(PROJECT_ID, profile_id=profile["id"])
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403

    adapter = desktop.DesktopTargetAdapter()
    for bad in (None, False, 0, "true"):
        with pytest.raises(targets.TargetError) as exc:
            adapter.snapshot(PROFILE, fixture_json=DESKTOP_FIXTURE, enabled=bad)
        assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403

    # an entry whose opt-in was revoked refuses act before any spawn
    env = adapter.snapshot(PROFILE, fixture_json=DESKTOP_FIXTURE, enabled=True)
    sid = env["snapshot_id"]
    ref = env["nodes"][0]["ref"]
    adapter._snapshots[sid]["enabled"] = False
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403
    assert calls == [], "disabled target must spawn nothing"


# --------------------------------------------------------------------- AC-2
def test_ac2_missing_binary_tool_unavailable_503_zero_spawn(monkeypatch):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    calls = _guard_subprocess(monkeypatch)
    monkeypatch.setattr(shutil, "which", lambda _name: None)

    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_json=None, enabled=True, tool_probe=lambda _name: None
        )
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503
    assert exc.value.code in targets.ERROR_CODES

    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(PROFILE, fixture_json=None, enabled=True)
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503

    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=DESKTOP_FIXTURE,
            enabled=True,
            tool_probe=lambda _name: None,
        )
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503
    assert calls == [], "missing binary must spawn zero subprocesses"


def test_ac2_probed_missing_or_non_executable_path_tool_unavailable_503(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    calls = _guard_subprocess(monkeypatch)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    missing = str(tmp_path / "no-such-agent-desktop")

    for fixture in (DESKTOP_FIXTURE, None):
        with pytest.raises(targets.TargetError) as exc:
            adapter.snapshot(
                PROFILE,
                fixture_json=fixture,
                enabled=True,
                tool_probe=lambda _name: missing,
            )
        assert exc.value.code == "TOOL_UNAVAILABLE"
        assert exc.value.http_status == 503

    # a bare name from tool_probe counts only when shutil.which resolves it
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=DESKTOP_FIXTURE,
            enabled=True,
            tool_probe=lambda _name: "agent-desktop-not-on-path",
        )
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503

    not_exec = tmp_path / "agent-desktop-noexec"
    not_exec.write_text("x", encoding="utf-8")
    not_exec.chmod(0o644)
    if os.name != "nt":
        with pytest.raises(targets.TargetError) as exc:
            adapter.snapshot(
                PROFILE,
                fixture_json=DESKTOP_FIXTURE,
                enabled=True,
                tool_probe=lambda _name: str(not_exec),
            )
        assert exc.value.code == "TOOL_UNAVAILABLE"
        assert exc.value.http_status == 503
    assert calls == [], "invalid tool path must spawn zero subprocesses"


def test_ac2_act_missing_binary_tool_unavailable_503_zero_spawn(monkeypatch):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    env = adapter.snapshot(PROFILE, fixture_json=DESKTOP_FIXTURE, enabled=True)
    sid = env["snapshot_id"]
    ref = env["nodes"][1]["ref"]
    spawn_calls: list[list[str]] = []

    def _stub(argv):
        spawn_calls.append(list(argv))
        return json.dumps({"ok": True})

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub)
    calls = _guard_subprocess(monkeypatch)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503
    assert calls == [] and spawn_calls == [], "missing binary must spawn nothing"


def test_ac2_spawn_oserror_maps_to_tool_unavailable_503(tmp_path, monkeypatch):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    tool = _fake_tool(tmp_path)
    env = adapter.snapshot(
        PROFILE,
        fixture_json=DESKTOP_FIXTURE,
        enabled=True,
        tool_probe=lambda _name: tool,
    )
    sid = env["snapshot_id"]
    ref = env["nodes"][1]["ref"]

    def _boom(*args, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "Popen", _boom)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503


def test_ac1_core_act_refuses_when_targets_enabled_revoked_zero_spawn(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    conn = _fresh_db(tmp_path)
    _seed_project(conn, PROJECT_ID)
    _seed_project(conn, OTHER_PROJECT_ID)
    enabled = {"value": True}
    core = targets.TargetCore(conn, enabled_reader=lambda _pid: enabled["value"])
    env = core.snapshot(
        PROJECT_ID, target_kind="desktop", raw_tree=json.dumps(DESKTOP_FIXTURE)
    )
    sid = env["snapshot_id"]
    ref = env["nodes"][1]["ref"]
    spawn_calls: list[list[str]] = []

    def _stub(argv):
        spawn_calls.append(list(argv))
        return json.dumps({"ok": True})

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub)
    calls = _guard_subprocess(monkeypatch)
    monkeypatch.setattr(shutil, "which", lambda _name: _fake_tool(tmp_path))
    enabled["value"] = False
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, ref, {"type": "tap"}, project_id=PROJECT_ID)
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403
    assert spawn_calls == [] and calls == [], "revoked opt-in must spawn nothing"

    # existing check order still wins over the opt-in gate
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, ref, {"type": "tap"}, project_id=OTHER_PROJECT_ID)
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, ref, {"type": "tap"}, project_id=None)
    assert exc.value.code == "INVALID_ARGS"
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, "@deadbeefdeadbeef:e1", {"type": "tap"}, project_id=PROJECT_ID)
    assert exc.value.code == "STALE_REF"
    assert spawn_calls == []

    # re-enabling lets the same act reach the stubbed spawn exactly once
    enabled["value"] = True
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, f"@{sid}:e9999", {"type": "tap"}, project_id=PROJECT_ID)
    assert exc.value.code == "STALE_REF"
    assert spawn_calls == []
    res = core.act(sid, ref, {"type": "tap"}, project_id=PROJECT_ID)
    assert res["ok"] is True and len(spawn_calls) == 1


# --------------------------------------------------------------------- AC-3
def test_ac3_fixture_envelope_snapshot_id_flags_refs_and_150_cap(monkeypatch):
    desktop = _need("app.targets.desktop")
    calls = _guard_subprocess(monkeypatch)

    env = desktop.parse_desktop_snapshot(DESKTOP_FIXTURE)
    assert set(env.keys()) == ENVELOPE_KEYS
    assert env["target_kind"] == "desktop"
    assert env["snapshot_id"] == "sid-desktop-fx"
    assert env["truncated"] is False and env["complete"] is True
    assert [n["name"] for n in env["nodes"]] == ["Main Window", "Login", "Email"]
    assert [n["ref"] for n in env["nodes"]] == [
        "@sid-desktop-fx:e1",
        "@sid-desktop-fx:e2",
        "@sid-desktop-fx:e3",
    ]
    assert env["app_ref"] == "com.example.App" and env["device_ref"] == "workstation-1"
    assert env["nodes"][1]["parent_ref"] == "@sid-desktop-fx:e1"

    # JSON string, flat list and nested root dict are all accepted
    as_json = desktop.parse_desktop_snapshot(json.dumps(DESKTOP_FIXTURE))
    assert as_json["snapshot_id"] == "sid-desktop-fx" and len(as_json["nodes"]) == 3
    flat = desktop.parse_desktop_snapshot(
        [{"role": "button", "name": "A"}, {"role": "button", "name": "B"}], "sid-list"
    )
    assert [n["ref"] for n in flat["nodes"]] == ["@sid-list:e1", "@sid-list:e2"]
    nested = desktop.parse_desktop_snapshot(
        {
            "snapshot_id": "sid-nested",
            "role": "window",
            "name": "Root",
            "children": [{"role": "button", "name": "OK"}],
        }
    )
    assert [n["name"] for n in nested["nodes"]] == ["Root", "OK"]

    # fixture truncated/complete flags are kept when nodes fit
    declared = desktop.parse_desktop_snapshot(
        {
            "snapshot_id": "sid-trunc",
            "truncated": True,
            "complete": False,
            "nodes": [{"role": "button", "name": "A"}],
        }
    )
    assert declared["truncated"] is True and declared["complete"] is False
    complete_false = desktop.parse_desktop_snapshot(
        {"snapshot_id": "sid-cf", "complete": False, "nodes": [{"role": "button", "name": "A"}]}
    )
    assert complete_false["truncated"] is True and complete_false["complete"] is False

    # >150 nodes are capped and forced truncated/complete false
    wide = {
        "snapshot_id": "sid-wide",
        "truncated": False,
        "complete": True,
        "nodes": [{"role": "button", "name": f"B{i}"} for i in range(160)],
    }
    wide_env = desktop.parse_desktop_snapshot(wide)
    assert len(wide_env["nodes"]) == 150
    assert wide_env["truncated"] is True and wide_env["complete"] is False
    assert wide_env["nodes"][0]["ref"] == "@sid-wide:e1"
    assert wide_env["nodes"][-1]["ref"] == "@sid-wide:e150"

    # generated snapshot id when the fixture carries none
    generated = desktop.parse_desktop_snapshot([{"role": "button", "name": "X"}])
    sid = generated["snapshot_id"]
    assert isinstance(sid, str) and sid
    assert generated["nodes"][0]["ref"] == f"@{sid}:e1"

    # markup stripped and secrets masked in the envelope
    raw_api = "sk-" + "proj-" + "AbCdEf1234567890"
    marked = desktop.parse_desktop_snapshot(
        [
            {
                "role": "StaticText",
                "name": "<b>Pay</b><html>",
                "value": "api" + "_key=" + raw_api,
            }
        ],
        "sid-marked",
    )
    marked_text = json.dumps(marked)
    assert "<b>" not in marked_text and "<html" not in marked_text
    assert raw_api not in marked_text and API_KEY in marked_text
    assert marked["nodes"][0]["name"] == "Pay"

    # adapter fixture snapshot: opt-in, config app_ref/device_ref overrides, id kept
    adapter = desktop.DesktopTargetAdapter()
    profile = {
        "id": "prof-desktop",
        "project_id": PROJECT_ID,
        "kind": "desktop",
        "name": "desk",
        "config": {"app_ref": "com.example.Override", "device_ref": "dev-2"},
    }
    via_adapter = adapter.snapshot(profile, fixture_json=DESKTOP_FIXTURE, enabled=True)
    assert via_adapter["snapshot_id"] == "sid-desktop-fx"
    assert via_adapter["app_ref"] == "com.example.Override"
    assert via_adapter["device_ref"] == "dev-2"
    assert sid in adapter._snapshots or "sid-desktop-fx" in adapter._snapshots
    assert calls == [], "fixture parsing must spawn zero subprocesses"


def test_ac3_live_snapshot_runs_agent_desktop_once(tmp_path, monkeypatch):
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    calls: list[list[str]] = []
    tool = _fake_tool(tmp_path)

    def _stub(argv):
        calls.append(list(argv))
        return json.dumps(DESKTOP_FIXTURE)

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub)
    env = adapter.snapshot(
        PROFILE,
        fixture_json=None,
        enabled=True,
        tool_probe=lambda _name: tool,
    )
    assert len(calls) == 1, "live snapshot must call agent-desktop exactly once"
    assert calls[0][0] == tool
    assert calls[0][1] == "snapshot"
    assert env["target_kind"] == "desktop"
    assert len(env["nodes"]) == 3
    assert env["snapshot_id"] != "sid-desktop-fx", "live snapshot uses a fresh id"
    assert all(
        n["ref"] == f"@{env['snapshot_id']}:e{i + 1}" for i, n in enumerate(env["nodes"])
    )


# --------------------------------------------------------------------- AC-4
def test_ac4_typed_error_passthrough_single_call_no_retry_no_leak(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    tool = _fake_tool(tmp_path)
    env = adapter.snapshot(
        PROFILE,
        fixture_json=DESKTOP_FIXTURE,
        enabled=True,
        tool_probe=lambda _n: tool,
    )
    sid = env["snapshot_id"]
    ref = env["nodes"][1]["ref"]
    raw_secret = "sk-" + "proj-" + "AbCdEf1234567890"
    raw_marker = "RawSnapshotTreeMarker"

    calls: list[list[str]] = []

    def _stub_stale(argv):
        calls.append(list(argv))
        return json.dumps(
            {
                "error": {"code": "STALE_REF", "message": f"stale {raw_secret} {raw_marker}"},
                "nodes": [{"role": "button", "name": raw_marker}],
                "secret": raw_secret,
            }
        )

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub_stale)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "STALE_REF" and exc.value.http_status == 409
    assert len(calls) == 1, "no blind retry: exactly one agent-desktop call"
    leaked = str(exc.value.message) + " " + json.dumps(exc.value.details)
    assert raw_secret not in leaked and raw_marker not in leaked

    calls.clear()

    def _stub_ambiguous(argv):
        calls.append(list(argv))
        return json.dumps(
            {
                "code": "AMBIGUOUS_TARGET",
                "candidates": ["win-1", "win-2", "win-3"],
                "raw": raw_marker,
            }
        )

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub_ambiguous)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "AMBIGUOUS_TARGET" and exc.value.http_status == 409
    assert len(calls) == 1
    assert exc.value.details == {"candidates": ["win-1", "win-2", "win-3"]}
    leaked = str(exc.value.message) + " " + json.dumps(exc.value.details)
    assert raw_marker not in leaked and raw_secret not in leaked

    # success path: one call per action, typed result shape preserved
    calls.clear()

    def _stub_ok(argv):
        calls.append(list(argv))
        return json.dumps({"ok": True})

    monkeypatch.setattr(desktop, "_run_allowlisted", _stub_ok)
    res_tap = adapter.act(sid, ref, {"type": "tap"})
    res_type = adapter.act(sid, ref, {"type": "type", "text": "hello world"})
    res_key = adapter.act(sid, ref, {"type": "key", "key": "Ctrl+C"})
    res_launch = adapter.act(sid, None, {"type": "launch", "app_ref": "com.example.App"})
    assert len(calls) == 4
    for result, action_name in (
        (res_tap, "tap"),
        (res_type, "type"),
        (res_key, "key"),
        (res_launch, "launch"),
    ):
        assert result["ok"] is True
        assert result["action"] == action_name
        assert result["snapshot_id"] == sid
    assert res_tap["ref"] == ref and res_launch["ref"] is None


def test_ac4_nonzero_stderr_typed_code_passthrough_single_spawn(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    tool = _fake_tool(tmp_path)
    env = adapter.snapshot(
        PROFILE,
        fixture_json=DESKTOP_FIXTURE,
        enabled=True,
        tool_probe=lambda _n: tool,
    )
    sid = env["snapshot_id"]
    ref = env["nodes"][1]["ref"]
    spawns: list[list[str]] = []

    class _Proc:
        stderr_bytes = b'{"error":{"code":"STALE_REF","message":"stale"}}'
        code = 1

        def __init__(self, argv, *args, **kwargs):
            assert kwargs.get("shell", False) is False
            spawns.append([str(part) for part in argv])
            self.stdout = io.BytesIO(b"")
            self.stderr = io.BytesIO(self.stderr_bytes)
            self.returncode = self.code

        def wait(self, timeout=None):
            return self.code

        def terminate(self):
            pass

        def kill(self):
            pass

    monkeypatch.setattr(subprocess, "Popen", _Proc)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "STALE_REF" and exc.value.http_status == 409
    assert len(spawns) == 1

    class _PlainProc(_Proc):
        stderr_bytes = b"fatal: AMBIGUOUS_TARGET for window"
        code = 2

    spawns.clear()
    monkeypatch.setattr(subprocess, "Popen", _PlainProc)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "tap"})
    assert exc.value.code == "AMBIGUOUS_TARGET" and exc.value.http_status == 409
    assert len(spawns) == 1


# --------------------------------------------------------------------- AC-5
def test_ac5_three_windows_ambiguous_target_candidates_409(monkeypatch):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    calls = _guard_subprocess(monkeypatch)

    payload = {
        "windows": [
            {"id": "win-1", "title": "Main"},
            {"id": "win-2", "title": "Prefs"},
            {"id": "win-3", "title": "Login"},
        ]
    }
    with pytest.raises(targets.TargetError) as exc:
        desktop.parse_desktop_snapshot(payload)
    assert exc.value.code == "AMBIGUOUS_TARGET" and exc.value.http_status == 409
    assert exc.value.message == "multiple windows match; select one explicitly"
    assert exc.value.details.get("candidates") == ["win-1", "win-2", "win-3"]

    with pytest.raises(targets.TargetError) as exc:
        desktop.parse_desktop_snapshot(
            json.dumps({"candidates": ["win-a", "win-b", "win-c"]})
        )
    assert exc.value.details.get("candidates") == ["win-a", "win-b", "win-c"]

    adapter = desktop.DesktopTargetAdapter()
    raw_pw = "Hunter2" + "Pass!"
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json={"candidates": ["win-1", "pass" + "word=" + raw_pw, "win-3"]},
            enabled=True,
        )
    assert exc.value.code == "AMBIGUOUS_TARGET" and exc.value.http_status == 409
    candidates = exc.value.details.get("candidates", [])
    assert len(candidates) == 3
    assert raw_pw not in json.dumps(candidates)
    assert any(PASSWORD in item for item in candidates)

    # a single window resolves cleanly; ambiguity never auto-selects
    single = desktop.parse_desktop_snapshot(
        {
            "windows": [
                {
                    "id": "win-1",
                    "role": "window",
                    "name": "Main",
                    "children": [{"role": "button", "name": "OK"}],
                }
            ]
        }
    )
    assert len(single["nodes"]) == 2
    assert calls == []


# --------------------------------------------------------------------- AC-6
def test_ac6_ref_snapshot_project_boundaries_and_bad_args_zero_spawn(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    conn = _fresh_db(tmp_path)
    _seed_project(conn, PROJECT_ID)
    _seed_project(conn, OTHER_PROJECT_ID)
    calls = _guard_subprocess(monkeypatch)

    core = targets.TargetCore(conn, enabled_reader=lambda _pid: True)
    env = core.snapshot(
        PROJECT_ID, target_kind="desktop", raw_tree=json.dumps(DESKTOP_FIXTURE)
    )
    assert env["target_kind"] == "desktop"
    sid = env["snapshot_id"]
    ref = env["nodes"][0]["ref"]

    # ref belongs to another snapshot / snapshot unknown / ref not in nodes -> STALE_REF
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, "@deadbeefdeadbeef:e1", {"type": "tap"}, project_id=PROJECT_ID)
    assert exc.value.code == "STALE_REF" and exc.value.http_status == 409
    with pytest.raises(targets.TargetError) as exc:
        core.act(
            "0123456789abcdef", "@0123456789abcdef:e1", {"type": "tap"},
            project_id=PROJECT_ID,
        )
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, f"@{sid}:e9999", {"type": "tap"}, project_id=PROJECT_ID)
    assert exc.value.code == "STALE_REF"

    # malformed / bare ref -> INVALID_ARGS
    for bad_ref in ("e1", "not-a-ref", f"{sid}:e1"):
        with pytest.raises(targets.TargetError) as exc:
            core.act(sid, bad_ref, {"type": "tap"}, project_id=PROJECT_ID)
        assert exc.value.code == "INVALID_ARGS" and exc.value.http_status == 422

    # malformed action / dirty args -> INVALID_ARGS, zero spawn
    for action in (
        "tap",
        {"type": "explode"},
        {"type": "type", "text": "a;b"},
        {"type": "type", "text": "x|y"},
        {"type": "type", "text": 123},
        {"type": "key", "key": "Ctrl+C;rm"},
        {"type": "key", "key": "a" * 33},
        {"type": "launch", "app_ref": "bad app"},
        {"type": "launch", "app_ref": "--evil"},
        {"type": "launch", "app_ref": "com.example;id"},
    ):
        with pytest.raises(targets.TargetError) as exc:
            core.act(sid, ref, action, project_id=PROJECT_ID)
        assert exc.value.code == "INVALID_ARGS", action
        assert exc.value.http_status == 422

    for action in ({"type": "tap"}, {"type": "type", "text": "ok"}):
        with pytest.raises(targets.TargetError) as exc:
            core.act(sid, None, action, project_id=PROJECT_ID)
        assert exc.value.code == "INVALID_ARGS"
    assert calls == [], "ref/action errors must spawn zero subprocesses"

    # project boundary: another project and a missing project_id never reach the adapter
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, ref, {"type": "tap"}, project_id=OTHER_PROJECT_ID)
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        core.act(sid, ref, {"type": "tap"}, project_id=None)
    assert exc.value.code == "INVALID_ARGS"
    assert calls == []

    # adapter-level unknown snapshot / other-sid ref / disabled entry
    adapter = desktop.DesktopTargetAdapter()
    env2 = adapter.snapshot(PROFILE, fixture_json=DESKTOP_FIXTURE, enabled=True)
    sid2 = env2["snapshot_id"]
    ref2 = env2["nodes"][0]["ref"]
    with pytest.raises(targets.TargetError) as exc:
        adapter.act("nope", "@nope:e1", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid2, "@other123:e1", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    adapter._snapshots[sid2]["enabled"] = False
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid2, ref2, {"type": "tap"})
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403
    assert calls == [], "boundary/disabled failures must spawn zero subprocesses"


# --------------------------------------------------------------------- AC-7
def test_ac7_adapter_for_desktop_persistence_and_safe_logging(
    tmp_path, monkeypatch, caplog
):
    targets = _need("app.targets")
    desktop = _need("app.targets.desktop")
    conn = _fresh_db(tmp_path)
    _seed_project(conn, PROJECT_ID)

    core = targets.TargetCore(conn, enabled_reader=lambda _pid: True)
    adapter = core._adapter_for("desktop")
    assert isinstance(adapter, desktop.DesktopTargetAdapter)
    assert adapter.target_kind == "desktop"

    small = targets.TargetCore(conn, enabled_reader=lambda _pid: True, max_nodes=5)
    assert small._adapter_for("desktop")._max_nodes == 5

    with pytest.raises(targets.TargetError) as exc:
        core.snapshot(
            PROJECT_ID, target_kind="bogus", raw_tree=json.dumps(DESKTOP_FIXTURE)
        )
    assert exc.value.code == "INVALID_ARGS"

    # desktop fixture snapshot persists target_snapshots + ui_tree evidence like mobile
    class _FakeEvidence:
        def __init__(self, root: Path) -> None:
            self.root = root
            self.root.mkdir(parents=True, exist_ok=True)
            self.records: list[dict] = []

        def record_text(self, **kwargs):
            self.records.append(kwargs)
            (self.root / kwargs["filename"]).write_text(
                kwargs["text"], encoding="utf-8"
            )

            class _Rec:
                def __init__(self, relative_path: str) -> None:
                    self.relative_path = relative_path

            return _Rec(kwargs["filename"])

    evidence = _FakeEvidence(tmp_path / "evidence")
    core_ev = targets.TargetCore(
        conn, enabled_reader=lambda _pid: True, evidence_store=evidence
    )
    persisted = core_ev.snapshot(
        PROJECT_ID,
        target_kind="desktop",
        raw_tree=json.dumps(DESKTOP_FIXTURE),
        run_id=RUN_ID,
        case_id=CASE_ID,
    )
    row = conn.execute(
        "SELECT target_kind, node_count, truncated, complete, evidence_path"
        " FROM target_snapshots WHERE project_id = ? AND run_id = ? AND case_id = ?"
        " AND snapshot_id = ?",
        (PROJECT_ID, RUN_ID, CASE_ID, persisted["snapshot_id"]),
    ).fetchone()
    assert row is not None
    assert row["target_kind"] == "desktop"
    assert row["node_count"] == len(persisted["nodes"])
    assert row["truncated"] == 0 and row["complete"] == 1
    assert row["evidence_path"]
    assert evidence.records and evidence.records[0]["kind"] == "ui_tree"

    # safe logging: zero raw secrets or snapshot node text in caplog
    caplog.clear()
    raw_secret = "sk-" + "proj-" + "AbCdEf1234567890"
    marker = "UltraPrivateWindowTitleMarker"
    secret_fixture = {
        "snapshot_id": "sid-log-safe",
        "nodes": [
            {
                "role": "window",
                "name": marker,
                "children": [
                    {
                        "role": "textbox",
                        "name": "token",
                        "value": "api" + "_key=" + raw_secret,
                    }
                ],
            }
        ],
    }
    adapter2 = desktop.DesktopTargetAdapter()
    stub_calls: list[list[str]] = []
    log_tool = _fake_tool(tmp_path, "agent-desktop-log")
    with caplog.at_level(logging.DEBUG, logger="app.targets.desktop"):
        log_env = adapter2.snapshot(
            PROFILE,
            fixture_json=secret_fixture,
            enabled=True,
            tool_probe=lambda _n: log_tool,
        )
        log_sid = log_env["snapshot_id"]
        log_ref = log_env["nodes"][0]["ref"]

        def _stub_ok(argv):
            stub_calls.append(list(argv))
            return json.dumps({"ok": True})

        monkeypatch.setattr(desktop, "_run_allowlisted", _stub_ok)
        adapter2.act(log_sid, log_ref, {"type": "tap"})

        def _stub_err(argv):
            stub_calls.append(list(argv))
            return json.dumps(
                {"error": {"code": "STALE_REF", "message": "secret " + raw_secret}}
            )

        monkeypatch.setattr(desktop, "_run_allowlisted", _stub_err)
        with pytest.raises(targets.TargetError):
            adapter2.act(log_sid, log_ref, {"type": "tap"})

    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert raw_secret not in logged
    assert marker not in logged
    assert log_sid in logged
    assert "STALE_REF" in logged
    assert len(stub_calls) == 2
    assert re.search(r"@[^:]+:e\d+", log_ref)
