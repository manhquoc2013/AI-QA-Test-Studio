"""M-022 / F-123 acceptance oracle — Desktop Accessibility Scan & Suite (AC-13..AC-19).

Pinned seam (wave 1, expected RED until the developer wave ships it):

  app.targets.desktop.scan_desktop_app(
      conn,
      project_id=..., profile_id=..., settings=...,
      max_states=15, max_depth=2, max_errors=3,
  ) -> DesktopScanResult
  DesktopScanResult fields: site_hash, page_count, element_count, flow_count,
      edge_count, case_count, suite_id, truncated_reason, error_count,
      error_code (+ the additive, keyword-only, default-off F-124
      ``vision_assist=None`` hook / optional ``vision_assist`` summary)

The scripted fixture replaces only the ``agent-desktop`` boundary
(``_run_allowlisted`` + ``shutil.which``); the real DesktopTargetAdapter,
TargetCore, explorer store, generator, v10 suite repository and settings
registry all run. No real desktop app, no network, no shared state.
"""
from __future__ import annotations

import importlib
import inspect
import json
import shutil
import socket
import subprocess
import tomllib
from pathlib import Path

import pytest

from app.explorer.store import SiteModelStore
from app.generator.canonical import artifact_root
from app.repository.repository import Repository
from app.security.secret_masker import PASSWORD
from app.settings.registry import TARGET_SETTING_KEYS, RegistryCatalog
from app.settings.store import SettingsStore
from app.storage import initialize_schema, migrations, open_connection
from app.targets.errors import ERROR_CODES, HTTP_STATUS, TargetError

PROJECT_ID = "proj-m022-scan"
PROFILE_ID = "prof-desktop-scan"
ANDROID_PROFILE_ID = "prof-android-scan"
TOOL_NAME = "agent-desktop"
APP_REF = "com.example.App"
ENVELOPE_KEYS = {
    "nodes",
    "snapshot_id",
    "target_kind",
    "truncated",
    "complete",
    "app_ref",
    "device_ref",
}
RESULT_FIELDS = (
    "site_hash",
    "page_count",
    "element_count",
    "flow_count",
    "edge_count",
    "case_count",
    "suite_id",
    "truncated_reason",
    "error_count",
    "error_code",
)
_MISSING = object()

PROFILE = {
    "id": PROFILE_ID,
    "project_id": PROJECT_ID,
    "kind": "desktop",
    "name": "desk",
    "config": {},
}

BASE_SCREENS = {
    "home": {
        "title": "Home",
        "nodes": [
            {"role": "button", "name": "Settings", "enabled": True},
            {"role": "button", "name": "Disabled", "enabled": False},
            {"role": "textbox", "name": "Search", "enabled": True},
            {"role": "combobox", "name": "Language", "enabled": True},
            {"role": "text", "name": "Welcome"},
        ],
    },
    "settings": {
        "title": "Settings",
        "nodes": [
            {"role": "button", "name": "About", "enabled": True},
            {"role": "button", "name": "Back", "enabled": True},
        ],
    },
    "about": {"title": "About", "nodes": [{"role": "text", "name": "Version 1.0"}]},
}
BASE_TRANSITIONS = {
    ("home", "Settings"): "settings",
    ("settings", "About"): "about",
    ("settings", "Back"): "home",
}


def _need(dotted: str):
    try:
        return importlib.import_module(dotted)
    except ImportError as exc:
        raise AssertionError(
            f"seam {dotted!r} is not importable yet (expected-red pre-implementation): {exc}"
        ) from exc


def _scan_fn():
    desktop = _need("app.targets.desktop")
    fn = getattr(desktop, "scan_desktop_app", None)
    if fn is None:
        raise AssertionError(
            "seam app.targets.desktop.scan_desktop_app is not implemented yet "
            "(expected-red before dev)"
        )
    return fn


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _fresh_db(tmp_path: Path, name: str = "scan.db"):
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    migrations.migrate(conn)
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    conn.execute(
        "INSERT INTO projects (id, name, workspace_path, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (
            PROJECT_ID,
            "F-123 fixture",
            str(workspace),
            "2026-01-01T00:00:00Z",
            "2026-01-01T00:00:00Z",
        ),
    )
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (PROFILE_ID, PROJECT_ID, "desktop", "desk", "{}", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (ANDROID_PROFILE_ID, PROJECT_ID, "android", "droid", "{}", "2026-01-01T00:00:00Z"),
    )
    conn.commit()
    return conn, workspace


def _settings(conn, *, enabled: bool):
    repo = Repository(conn)
    try:
        store = SettingsStore(repo, RegistryCatalog(TARGET_SETTING_KEYS))
        if enabled:
            store.put(
                key="targets.enabled",
                scope="project",
                scope_id=PROJECT_ID,
                value=True,
                if_revision=0,
            )
        return store
    finally:
        repo.close()


def _fake_tool(tmp_path: Path) -> str:
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "agent-desktop"
    path.write_text("#!/bin/sh\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


class _FakeDesktop:
    """Scripted ``agent-desktop`` CLI: screens + transition table, no subprocess."""

    def __init__(
        self,
        screens,
        transitions,
        *,
        entry="home",
        fail_snapshot_at=None,
        fail_snapshot_code="TARGET_ERROR",
    ) -> None:
        self.screens = screens
        self.transitions = transitions
        self.entry = entry
        self.state = entry
        self.app_ref = APP_REF
        self.fail_snapshot_at = fail_snapshot_at
        self.fail_snapshot_code = fail_snapshot_code
        self.calls: list[list[str]] = []
        self.tapped: list[str] = []
        self.snapshots_served = 0
        self._flat: list[dict] = []

    @staticmethod
    def _walk(node, out):
        out.append(node)
        for child in node.get("children") or []:
            _FakeDesktop._walk(child, out)

    def _payload(self):
        screen = self.screens[self.state]
        return {
            "snapshot_id": f"sid-{self.state}-{self.snapshots_served}",
            "app_ref": self.app_ref,
            "nodes": [
                {
                    "role": "window",
                    "name": screen["title"],
                    "children": [dict(node) for node in screen["nodes"]],
                }
            ],
        }

    def run(self, argv):
        self.calls.append(list(argv))
        cmd = argv[1] if len(argv) > 1 else ""
        if cmd == "snapshot":
            self.snapshots_served += 1
            if (
                self.fail_snapshot_at is not None
                and self.snapshots_served >= self.fail_snapshot_at
            ):
                raise TargetError(
                    self.fail_snapshot_code, "simulated mid-scan desktop failure"
                )
            payload = self._payload()
            flat: list[dict] = []
            for node in payload["nodes"]:
                self._walk(node, flat)
            self._flat = flat
            return json.dumps(payload)
        if cmd == "tap":
            ref = _flag(argv, "--ref")
            index = int(str(ref).rsplit(":e", 1)[1])
            node = self._flat[index - 1]
            name = str(node.get("name") or "")
            self.tapped.append(name)
            outcome = self.transitions.get((self.state, name))
            if isinstance(outcome, tuple) and outcome[0] == "error":
                return json.dumps(
                    {"error": {"code": outcome[1], "message": "simulated desktop error"}}
                )
            if outcome is not None:
                self.state = outcome
            return json.dumps({"ok": True})
        if cmd in ("key", "launch"):
            self.state = self.entry
            return json.dumps({"ok": True})
        return json.dumps({"ok": True})


def _flag(argv, name: str) -> str:
    for index, part in enumerate(argv):
        if part == name and index + 1 < len(argv):
            return argv[index + 1]
    return ""


def _guard_subprocess(monkeypatch):
    calls: list = []

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("real subprocess must not spawn in this oracle")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    return calls


def _patch_cli(monkeypatch, fake, tmp_path: Path, *, tool_present: bool = True):
    desktop = _need("app.targets.desktop")
    _guard_subprocess(monkeypatch)
    if fake is not None:
        monkeypatch.setattr(desktop, "_run_allowlisted", fake.run)
    tool = _fake_tool(tmp_path)
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: tool if (tool_present and name == TOOL_NAME) else None,
    )
    return tool


def _scan(conn, *, profile_id=PROFILE_ID, settings=None, **kwargs):
    return _scan_fn()(
        conn,
        project_id=PROJECT_ID,
        profile_id=profile_id,
        settings=settings,
        **kwargs,
    )


def _model(conn):
    return SiteModelStore(conn).latest(PROJECT_ID)


def _count(conn, table: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _suites(conn):
    return conn.execute(
        "SELECT id, project_id, name FROM test_suites WHERE project_id = ? ORDER BY id",
        (PROJECT_ID,),
    ).fetchall()


def _suite_members(conn, suite_id: str):
    return conn.execute(
        "SELECT case_id, order_no FROM suite_cases WHERE suite_id = ?"
        " ORDER BY order_no, case_id",
        (suite_id,),
    ).fetchall()


def _project_case_ids(conn):
    rows = conn.execute(
        "SELECT c.id FROM test_cases c"
        " JOIN test_scenarios s ON s.id = c.scenario_id"
        " JOIN test_stories t ON t.id = s.story_id"
        " WHERE t.project_id = ? ORDER BY t.rowid, s.rowid, c.rowid",
        (PROJECT_ID,),
    ).fetchall()
    return [row[0] for row in rows]


def _title_map(model):
    titles: dict[str, str] = {}
    for page in model.get("pages") or []:
        for key in ("url", "canonical_url"):
            url = page.get(key)
            if url:
                titles[str(url)] = str(page.get("title") or "")
    return titles


def _edge_triples(model):
    titles = _title_map(model)
    triples = set()
    for edge in model.get("flow_edges") or []:
        from_title = titles.get(str(edge.get("from_url")), edge.get("from_url"))
        to_title = titles.get(str(edge.get("to_url")), edge.get("to_url"))
        trigger = edge.get("trigger") or {}
        triples.add((from_title, to_title, trigger.get("name")))
    return triples


def _chain(n: int):
    screens, transitions = {}, {}
    for index in range(n):
        nodes = []
        if index + 1 < n:
            nodes.append({"role": "button", "name": "Next", "enabled": True})
            transitions[(f"s{index}", "Next")] = f"s{index + 1}"
        screens[f"s{index}"] = {"title": f"Screen{index}", "nodes": nodes}
    return screens, transitions


def _chain_scan(tmp_path: Path, monkeypatch, name: str, n: int, **kwargs):
    conn, _ = _fresh_db(tmp_path / name)
    fake = _FakeDesktop(*_chain(n), entry="s0")
    _patch_cli(monkeypatch, fake, tmp_path / f"tool-{name}")
    result = _scan(conn, settings=_settings(conn, enabled=True), **kwargs)
    return conn, fake, result


# ------------------------------------------------------------------- AC-13
def test_ac13_opt_in_gate_profile_errors_and_tool_unavailable_zero_side_effects(
    tmp_path, monkeypatch
):
    conn, _ = _fresh_db(tmp_path)
    fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS)
    tool = _fake_tool(tmp_path)

    # registry default stays false and exists in the shipped tuple
    key = next(k for k in TARGET_SETTING_KEYS if k.key == "targets.enabled")
    assert key.type == "bool" and key.default is False

    # (a) settings absent -> TARGET_DISABLED 403, zero spawn
    calls = _guard_subprocess(monkeypatch)
    monkeypatch.setattr(desktop_mod := _need("app.targets.desktop"), "_run_allowlisted", fake.run)
    monkeypatch.setattr(shutil, "which", lambda _name: tool)
    with pytest.raises(TargetError) as exc:
        _scan(conn, settings=None)
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403
    assert calls == [] and fake.calls == []

    # (b) settings store with no stored value (default false) -> TARGET_DISABLED 403
    disabled = _settings(conn, enabled=False)
    with pytest.raises(TargetError) as exc:
        _scan(conn, settings=disabled)
    assert exc.value.code == "TARGET_DISABLED" and exc.value.http_status == 403
    assert calls == [] and fake.calls == []
    assert _count(conn, "site_models") == 0
    assert _count(conn, "test_suites") == 0
    assert _count(conn, "suite_cases") == 0

    # (c) enabled but unknown profile -> NOT_FOUND 404
    enabled = _settings(conn, enabled=True)
    with pytest.raises(TargetError) as exc:
        _scan(conn, profile_id="prof-missing", settings=enabled)
    assert exc.value.code == "NOT_FOUND" and exc.value.http_status == 404
    assert calls == [] and fake.calls == []

    # (d) enabled but wrong kind profile -> INVALID_ARGS 422
    with pytest.raises(TargetError) as exc:
        _scan(conn, profile_id=ANDROID_PROFILE_ID, settings=enabled)
    assert exc.value.code == "INVALID_ARGS" and exc.value.http_status == 422
    assert calls == [] and fake.calls == []

    # (e) enabled, valid profile, tool missing -> TOOL_UNAVAILABLE 503
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    with pytest.raises(TargetError) as exc:
        _scan(conn, settings=enabled)
    assert exc.value.code == "TOOL_UNAVAILABLE" and exc.value.http_status == 503
    assert calls == [] and fake.calls == []

    assert _count(conn, "site_models") == 0
    assert _count(conn, "test_suites") == 0
    assert _count(conn, "suite_cases") == 0
    assert not (tmp_path / "ws" / "artifacts").exists()
    assert desktop_mod.scan_desktop_app is not None


# ------------------------------------------------------------------- AC-14
def test_ac14_three_screen_scan_builds_site_model_flows_suite_and_cases(tmp_path, monkeypatch):
    conn, workspace = _fresh_db(tmp_path)
    fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS)
    _patch_cli(monkeypatch, fake, tmp_path)
    result = _scan(conn, settings=_settings(conn, enabled=True))

    assert _get(result, "site_hash")
    assert _get(result, "page_count") == 3
    assert _get(result, "element_count") == 5
    assert _get(result, "edge_count") == 3
    assert _get(result, "flow_count") >= 1
    assert _get(result, "case_count") > 0
    assert _get(result, "suite_id")
    assert _get(result, "truncated_reason") in (None, "")

    model = _model(conn)
    assert model is not None
    assert model.get("schema_version") == 2
    assert model.get("site_hash") == _get(result, "site_hash")
    assert len(model["pages"]) == 3
    assert {p.get("title") for p in model["pages"]} == {"Home", "Settings", "About"}
    elements = model["elements"]
    assert len(elements) == 5 == _get(result, "element_count")
    names = {e.get("name") for e in elements}
    assert names == {"Settings", "Search", "Language", "About", "Back"}
    assert "Disabled" not in names and "Welcome" not in names

    triples = _edge_triples(model)
    assert triples == {
        ("Home", "Settings", "Settings"),
        ("Settings", "About", "About"),
        ("Settings", "Home", "Back"),
    }
    assert all(edge.get("trigger") for edge in model["flow_edges"])
    assert len(model["flows"]) == _get(result, "flow_count")

    suites = _suites(conn)
    assert len(suites) == 1
    suite_id, suite_project, suite_name = suites[0]
    assert suite_project == PROJECT_ID
    assert suite_name == f"desktop-scan:{PROFILE_ID}"
    assert suite_id == _get(result, "suite_id")
    members = _suite_members(conn, suite_id)
    case_ids = [row[0] for row in members]
    assert [row[1] for row in members] == list(range(len(members)))
    all_cases = _project_case_ids(conn)
    assert len(case_ids) == _get(result, "case_count") == len(all_cases)
    assert set(case_ids) == set(all_cases) and len(set(case_ids)) == len(case_ids)

    root = artifact_root(workspace, PROJECT_ID)
    assert (root / "coverage.json").is_file()
    case_set_path = root / "cases" / "case_set.json"
    assert case_set_path.is_file()
    case_set = json.loads(case_set_path.read_text(encoding="utf-8"))
    assert len(case_set["cases"]) == _get(result, "case_count")


# ------------------------------------------------------------------- AC-15
def test_ac15_bfs_edges_trigger_and_tap_role_filtering(tmp_path, monkeypatch):
    conn, _ = _fresh_db(tmp_path)
    fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS)
    _patch_cli(monkeypatch, fake, tmp_path)
    result = _scan(conn, settings=_settings(conn, enabled=True))

    model = _model(conn)
    by_title = {p.get("title"): p for p in model["pages"]}
    assert by_title["Home"].get("depth") in (0, None)
    assert by_title["Settings"].get("depth") == 1
    assert by_title["About"].get("depth") == 2

    # tap runs only on action roles; textbox/combobox/disabled are never tapped
    assert set(fake.tapped) == {"Settings", "About", "Back"}
    assert "Search" not in fake.tapped
    assert "Language" not in fake.tapped
    assert "Disabled" not in fake.tapped

    # every observed transition is an edge carrying its trigger element
    triples = _edge_triples(model)
    assert ("Home", "Settings", "Settings") in triples
    assert ("Settings", "About", "About") in triples
    assert ("Settings", "Home", "Back") in triples
    assert _get(result, "edge_count") == len(triples) == 3

    # revisiting Home creates no duplicate page
    assert len(model["pages"]) == 3
    assert _get(result, "page_count") == 3


# ------------------------------------------------------------------- AC-16
def test_ac16_budget_boundaries_truncated_reason_and_overrides(tmp_path, monkeypatch):
    # max_states boundary: exactly 15 states is not truncated
    _, _, r15 = _chain_scan(tmp_path, monkeypatch, "ms15", 15, max_depth=20)
    assert _get(r15, "page_count") == 15
    assert _get(r15, "truncated_reason") in (None, "")

    # 16th state exceeds the default max_states=15
    _, _, r16 = _chain_scan(tmp_path, monkeypatch, "ms16", 16, max_depth=20)
    assert _get(r16, "page_count") == 15
    assert _get(r16, "truncated_reason") == "max_states"

    # max_states override
    _, _, r4 = _chain_scan(tmp_path, monkeypatch, "ms4", 6, max_depth=20, max_states=4)
    assert _get(r4, "page_count") == 4
    assert _get(r4, "truncated_reason") == "max_states"

    # default max_depth=2 on a 5-state chain stops after depth 2 (3 pages)
    _, _, rd2 = _chain_scan(tmp_path, monkeypatch, "md2", 5)
    assert _get(rd2, "page_count") == 3
    assert _get(rd2, "truncated_reason") == "max_depth"

    # max_depth override reaches all 5 states
    _, _, rd4 = _chain_scan(tmp_path, monkeypatch, "md4", 5, max_depth=4)
    assert _get(rd4, "page_count") == 5
    assert _get(rd4, "truncated_reason") in (None, "")

    err_screens = {
        "home": {
            "title": "Home",
            "nodes": [
                {"role": "button", "name": "Bad", "enabled": True},
                {"role": "button", "name": "Worse", "enabled": True},
                {"role": "button", "name": "Good", "enabled": True},
            ],
        },
        "after": {"title": "After", "nodes": []},
    }
    err_transitions = {
        ("home", "Bad"): ("error", "STALE_REF"),
        ("home", "Worse"): ("error", "TARGET_ERROR"),
        ("home", "Good"): "after",
    }

    # one/two errors below max_errors=3 do not abort the scan
    conn, _ = _fresh_db(tmp_path / "err3")
    fake = _FakeDesktop(err_screens, err_transitions)
    _patch_cli(monkeypatch, fake, tmp_path / "tool-err3")
    ok = _scan(conn, settings=_settings(conn, enabled=True))
    assert _get(ok, "page_count") == 2
    assert _get(ok, "truncated_reason") in (None, "")
    model = _model(conn)
    assert _edge_triples(model) == {("Home", "After", "Good")}

    # max_errors=1 stops before Good is ever tapped
    conn, _ = _fresh_db(tmp_path / "err1")
    fake = _FakeDesktop(err_screens, err_transitions)
    _patch_cli(monkeypatch, fake, tmp_path / "tool-err1")
    limited = _scan(conn, settings=_settings(conn, enabled=True), max_errors=1)
    assert _get(limited, "page_count") == 1
    assert _get(limited, "truncated_reason") == "max_errors"
    assert "Good" not in fake.tapped

    # mid-scan snapshot failure (main loop) ⇒ typed partial, no DB write
    conn, _ = _fresh_db(tmp_path / "mid-snap")
    fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS, fail_snapshot_at=2)
    _patch_cli(monkeypatch, fake, tmp_path / "tool-mid-snap")
    partial = _scan(conn, settings=_settings(conn, enabled=True))
    assert _get(partial, "case_count") == 0
    assert _get(partial, "suite_id") is None
    assert _get(partial, "error_code") == "TARGET_ERROR"
    assert _get(partial, "error_code") in ERROR_CODES
    assert _get(partial, "truncated_reason") == "navigation_error"
    assert _count(conn, "site_models") == 0
    assert _suites(conn) == []
    assert _project_case_ids(conn) == []

    # mid-scan TOOL_UNAVAILABLE ⇒ typed partial, no DB write
    conn, _ = _fresh_db(tmp_path / "mid-tool")
    fake = _FakeDesktop(
        BASE_SCREENS,
        BASE_TRANSITIONS,
        fail_snapshot_at=2,
        fail_snapshot_code="TOOL_UNAVAILABLE",
    )
    _patch_cli(monkeypatch, fake, tmp_path / "tool-mid-tool")
    partial = _scan(conn, settings=_settings(conn, enabled=True))
    assert _get(partial, "case_count") == 0
    assert _get(partial, "suite_id") is None
    assert _get(partial, "error_code") == "TOOL_UNAVAILABLE"
    assert _get(partial, "truncated_reason") == "navigation_error"
    assert _count(conn, "site_models") == 0
    assert _suites(conn) == []
    assert _project_case_ids(conn) == []

    # relocation snapshot failure (relaunch snapshot #4) ⇒ typed partial, no DB write
    conn, _ = _fresh_db(tmp_path / "reloc-snap")
    fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS, fail_snapshot_at=4)
    _patch_cli(monkeypatch, fake, tmp_path / "tool-reloc-snap")
    partial = _scan(conn, settings=_settings(conn, enabled=True))
    assert _get(partial, "case_count") == 0
    assert _get(partial, "suite_id") is None
    assert _get(partial, "error_code") in ERROR_CODES
    assert _get(partial, "truncated_reason") == "navigation_error"
    assert _count(conn, "site_models") == 0
    assert _suites(conn) == []
    assert _project_case_ids(conn) == []


# ------------------------------------------------------------------- AC-17
def test_ac17_zero_flow_scan_creates_no_empty_suite(tmp_path, monkeypatch):
    screens = {
        "home": {
            "title": "Empty",
            "nodes": [
                {"role": "button", "name": "Disabled", "enabled": False},
                {"role": "textbox", "name": "Search", "enabled": True},
                {"role": "text", "name": "Nothing to do"},
            ],
        }
    }
    conn, _ = _fresh_db(tmp_path)
    fake = _FakeDesktop(screens, {}, entry="home")
    _patch_cli(monkeypatch, fake, tmp_path)
    result = _scan(conn, settings=_settings(conn, enabled=True))

    assert _get(result, "page_count") == 1
    assert _get(result, "edge_count") == 0
    assert _get(result, "flow_count") == 0
    assert _get(result, "case_count") == 0
    assert not _get(result, "suite_id")
    assert _suites(conn) == []
    assert _project_case_ids(conn) == []
    assert _count(conn, "suite_cases") == 0
    model = _model(conn)
    assert model is not None
    assert len(model["pages"]) == 1
    assert model["flows"] == [] and model["flow_edges"] == []


# ------------------------------------------------------------------- AC-18
def test_ac18_rescan_is_idempotent_and_failed_rescan_keeps_previous_model(
    tmp_path, monkeypatch
):
    conn, _ = _fresh_db(tmp_path)
    first_fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS)
    _patch_cli(monkeypatch, first_fake, tmp_path)
    enabled = _settings(conn, enabled=True)
    first = _scan(conn, settings=enabled)
    first_members = _suite_members(conn, _get(first, "suite_id"))
    first_cases = _project_case_ids(conn)

    second_fake = _FakeDesktop(BASE_SCREENS, BASE_TRANSITIONS)
    _patch_cli(monkeypatch, second_fake, tmp_path)
    second = _scan(conn, settings=enabled)

    assert _get(second, "site_hash") == _get(first, "site_hash")
    assert _get(second, "suite_id") == _get(first, "suite_id")
    assert _get(second, "case_count") == _get(first, "case_count")
    assert _count(conn, "site_models") == 1
    assert len(_suites(conn)) == 1
    assert _suite_members(conn, _get(second, "suite_id")) == first_members
    assert _project_case_ids(conn) == first_cases
    model = _model(conn)
    assert len(model["pages"]) == 3 and len(model["elements"]) == 5

    # a mid-scan failure (main-loop snapshot or relocation snapshot) must return
    # a typed partial without overwriting the previous complete SiteModel/suite
    for fail_at, fail_code, label in (
        (2, "TARGET_ERROR", "main-loop"),
        (4, "TARGET_ERROR", "relocation"),
        (4, "TOOL_UNAVAILABLE", "relocation-tool"),
    ):
        bad_fake = _FakeDesktop(
            BASE_SCREENS,
            BASE_TRANSITIONS,
            fail_snapshot_at=fail_at,
            fail_snapshot_code=fail_code,
        )
        _patch_cli(monkeypatch, bad_fake, tmp_path / f"tool-{label}")
        failure = _scan(conn, settings=enabled)
        assert _get(failure, "case_count") == 0, label
        assert _get(failure, "suite_id") is None, label
        assert _get(failure, "error_code") == fail_code, label
        assert _get(failure, "error_code") in ERROR_CODES, label
        assert _get(failure, "truncated_reason") == "navigation_error", label

        after = _model(conn)
        assert after is not None
        assert after.get("site_hash") == _get(first, "site_hash")
        assert len(after["pages"]) == 3
        assert _count(conn, "site_models") == 1
        assert len(_suites(conn)) == 1
        assert _suite_members(conn, _get(first, "suite_id")) == first_members
        assert _project_case_ids(conn) == first_cases


# ------------------------------------------------------------------- AC-19
def test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking(
    tmp_path, monkeypatch
):
    # DesktopScanResult exposes the frozen field set
    one_screen = {"home": {"title": "Only", "nodes": [{"role": "text", "name": "Hi"}]}}
    conn, workspace = _fresh_db(tmp_path / "shape")
    fake = _FakeDesktop(one_screen, {}, entry="home")
    _patch_cli(monkeypatch, fake, tmp_path / "tool-shape")
    shape_result = _scan(conn, settings=_settings(conn, enabled=True))
    for field in RESULT_FIELDS:
        assert _get(shape_result, field, _MISSING) is not _MISSING, f"missing {field}"
    assert _get(shape_result, "error_count") == 0
    assert _get(shape_result, "error_code") is None

    # F-078 adapter envelope + closed error-table contract unchanged
    desktop = _need("app.targets.desktop")
    adapter = desktop.DesktopTargetAdapter()
    fixture = {
        "app_ref": APP_REF,
        "nodes": [
            {
                "role": "window",
                "name": "Main Window",
                "children": [{"role": "button", "name": "Login", "enabled": True}],
            }
        ],
    }
    env = adapter.snapshot(PROFILE, fixture_json=fixture, enabled=True)
    assert set(env) == ENVELOPE_KEYS
    for code in (
        "INVALID_ARGS",
        "STALE_REF",
        "AMBIGUOUS_TARGET",
        "TARGET_DISABLED",
        "TOOL_UNAVAILABLE",
        "UNSUPPORTED_PLATFORM",
        "NOT_FOUND",
        "CONFLICT",
        "TARGET_ERROR",
    ):
        assert code in ERROR_CODES and code in HTTP_STATUS
    assert HTTP_STATUS["TARGET_DISABLED"] == 403
    assert HTTP_STATUS["TOOL_UNAVAILABLE"] == 503
    assert tuple(k.key for k in TARGET_SETTING_KEYS) == ("targets.enabled",)
    assert TARGET_SETTING_KEYS[0].default is False

    # no new runtime dependency
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    with pyproject.open("rb") as handle:
        deps = tomllib.load(handle)["project"]["dependencies"]
    assert deps == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ]
    source = inspect.getsource(desktop)
    assert "AgentRuntime" not in source
    assert "autogen" not in source.lower()
    assert "openai" not in source.lower()

    # AC-19 (amended after the F-123/F-124 settlement): the F-124 vision hook is
    # additive, keyword-only and default-off; with vision disabled (the default)
    # the scan makes zero capture/vision/LLM/client calls, writes zero vision
    # trace rows, and still completes with sockets blocked.
    vision_param = inspect.signature(desktop.scan_desktop_app).parameters.get(
        "vision_assist"
    )
    assert vision_param is not None
    assert vision_param.kind is inspect.Parameter.KEYWORD_ONLY
    assert vision_param.default is None

    from app.vision.capture import VisionCapturePipeline
    from app.vision.policy import VisionPolicy

    def _no_net(*args, **kwargs):
        raise AssertionError("scan must not open a network socket")

    monkeypatch.setattr(socket.socket, "connect", _no_net)

    decisions: list = []
    real_evaluate = VisionPolicy.evaluate

    def _spy_evaluate(self, **kwargs):
        decision = real_evaluate(self, **kwargs)
        decisions.append(decision)
        return decision

    def _forbid_capture(*args, **kwargs):
        raise AssertionError("vision capture must not run while vision is off")

    monkeypatch.setattr(VisionPolicy, "evaluate", _spy_evaluate)
    monkeypatch.setattr(VisionCapturePipeline, "capture_redacted", _forbid_capture)

    unnamed_screens = {
        "home": {
            "title": "Home",
            "nodes": [
                {
                    "role": "button",
                    "clickable": True,
                    "bounds_px": [10, 10, 80, 30],
                    "enabled": True,
                },
                {"role": "button", "name": "Next", "enabled": True},
            ],
        },
        "after": {"title": "After", "nodes": []},
    }
    unnamed_transitions = {("home", "Next"): "after"}
    conn_off, _ = _fresh_db(tmp_path / "vision-off")
    fake_off = _FakeDesktop(unnamed_screens, unnamed_transitions, entry="home")
    _patch_cli(monkeypatch, fake_off, tmp_path / "tool-vision-off")
    off_result = _scan(conn_off, settings=_settings(conn_off, enabled=True))
    assert _get(off_result, "page_count") == 2
    assert _get(off_result, "error_count") == 0
    assert decisions, "unnamed clickable node must reach the vision policy gate"
    assert all(d.allowed is False for d in decisions)
    assert all(d.refusal == "VISION_DISABLED" for d in decisions)
    assert _count(conn_off, "vision_traces") == 0
    off_assist = _get(off_result, "vision_assist")
    if off_assist is not None:
        assert int(_get(off_assist, "calls", 0) or 0) == 0

    # SecretMasker + offline: scan succeeds with sockets blocked, no raw secret stored
    secret = "S3cr3t-" + "Value-9911"
    secret_label = "password=" + secret
    secret_screens = {
        "home": {
            "title": "Home",
            "nodes": [{"role": "button", "name": secret_label, "enabled": True}],
        },
        "done": {"title": "Done", "nodes": []},
    }
    secret_transitions = {("home", secret_label): "done"}
    conn, workspace = _fresh_db(tmp_path / "secret")
    fake = _FakeDesktop(secret_screens, secret_transitions, entry="home")
    _patch_cli(monkeypatch, fake, tmp_path / "tool-secret")
    scan_result = _scan(conn, settings=_settings(conn, enabled=True))
    assert _get(scan_result, "page_count") == 2
    model = _model(conn)
    serialized = json.dumps(model, ensure_ascii=False)
    assert secret not in serialized
    assert PASSWORD in serialized
    suite_rows = [list(row) for row in _suites(conn)]
    assert secret not in json.dumps(suite_rows, ensure_ascii=False)
    for path in workspace.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert secret not in text, f"raw secret leaked into {path}"
