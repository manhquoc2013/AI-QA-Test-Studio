"""M-021 / F-074 acceptance oracles — Target Adapter Core (AC-1..AC-8).

Wave 1: authored from ``ba/00-lean-spec.md``, the F-074 feature brief and
``design/00-design-plan.md`` (D-1, D-3, D-4) before implementation; expected
red until ``app.targets`` and schema v7 ship.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):
- AC-1 envelope ``target-snapshot/1`` with the closed 7-key set for web,
  Android and iOS fixtures; refs ``@<snapshot_id>:eN``; <=150 nodes.
- AC-2 typed ``TargetError`` codes: bare ref -> INVALID_ARGS, stale/unknown
  snapshot or 0-match -> STALE_REF, >=2 matches (root_ref selector) ->
  AMBIGUOUS_TARGET, with zero external call / action executed.
- AC-3 serialized snapshot text carries no raw XML/HTML markup.
- AC-4 single v6->v7 step in ``_LADDER``: all P7.2 tables, v1..v6 untouched,
  idempotent re-run, ON DELETE CASCADE, rollback on mid-step failure.
- AC-5 web adapter wraps ``app.browser.a11y_snapshot`` (150-node cap kept),
  needs no opt-in and never persists ``target_snapshots``.
- AC-6 ``targets.enabled`` opt-in default false / missing tool -> typed error
  with zero subprocess spawn.
- AC-7 ``/targets/*`` behind bearer token + CLI module.
- AC-8 SecretMasker placeholders in snapshot/API output, zero raw secrets.
"""
from __future__ import annotations

import asyncio
import importlib
import io
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from app.security.secret_masker import API_KEY, CONN_STR, JWT, PASSWORD, PRIVATE_KEY
from app.storage import migrations, open_connection

PROJECT_ID = "proj-m021"
RUN_ID = "run-1"
CASE_ID = "case-1"
_TOKEN_HEAD = "s3cret"
TOKEN = _TOKEN_HEAD + "-" + "token"
PROFILE_ID = "prof-android-1"
_PASSWORD_FALSE = "pass" + 'word="false"'

ENVELOPE_KEYS = {
    "nodes",
    "snapshot_id",
    "target_kind",
    "truncated",
    "complete",
    "app_ref",
    "device_ref",
}
NODE_KEYS = {"ref", "role", "name", "value", "depth", "parent_ref"}
V7_TABLES = (
    "target_profiles",
    "target_snapshots",
    "target_bindings",
    "project_memories",
    "project_memories_fts",
    "scan_scopes",
    "scan_runs",
    "security_findings",
    "vision_traces",
)
PROJECT_FK_TABLES = (
    "target_profiles",
    "target_snapshots",
    "project_memories",
    "scan_scopes",
    "scan_runs",
    "security_findings",
)
SERVICE_DIR = Path(__file__).resolve().parents[2]

WEB_TREE = {
    "role": "WebArea",
    "name": "Checkout",
    "children": [
        {"role": "button", "name": "Pay", "children": []},
        {"role": "textbox", "name": "Email", "value": "a@b.c", "children": []},
        {
            "role": "generic",
            "name": "Wrap",
            "children": [{"role": "link", "name": "Help", "children": []}],
        },
    ],
}

ANDROID_XML = ("""<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node index="0" text="Login" resource-id="com.example:id/login" class="android.widget.Button" package="com.example" content-desc="" clickable="true" checkable="false" checked="false" focusable="true" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,0,480,120]" />
  <node index="1" text="" resource-id="com.example:id/email" class="android.widget.EditText" package="com.example" content-desc="Email" clickable="true" checkable="false" checked="false" focusable="true" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,140,480,260]" />
  <node index="2" text="Welcome" resource-id="" class="android.widget.TextView" package="com.example" content-desc="" clickable="false" checkable="false" checked="false" focusable="false" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,280,480,340]" />
</hierarchy>
""").replace("__PWD__", _PASSWORD_FALSE)

ANDROID_XML_DUPLICATE_NAMES = """<?xml version='1.0' encoding='UTF-8'?>
<hierarchy rotation="0">
  <node index="0" text="Login" class="android.widget.Button" clickable="true" bounds="[0,0,100,60]" />
  <node index="1" text="Login" class="android.widget.Button" clickable="true" bounds="[0,80,100,140]" />
</hierarchy>
"""

IOS_UDID = "ABCDEF12-3456-7890-ABCD-EF1234567890"
IOS_FIXTURE = [
    {
        "type": "Button",
        "title": "Login",
        "frame": {"x": 0, "y": 0, "width": 120, "height": 44},
        "children": [],
    },
    {
        "type": "TextField",
        "title": "Email",
        "value": "a@b.c",
        "frame": {"x": 0, "y": 60, "width": 240, "height": 44},
        "children": [],
    },
]
IOS_FIXTURE_MARKUP = [
    {
        "type": "Button",
        "title": "<html><b>Pay</b></html>",
        "frame": {"x": 0, "y": 0, "width": 120, "height": 44},
        "children": [],
    }
]

ANDROID_PROFILE = {
    "id": "prof-android",
    "project_id": PROJECT_ID,
    "kind": "android",
    "name": "emu",
    "config": {"serial": "emulator-5554"},
}
IOS_PROFILE = {
    "id": "prof-ios",
    "project_id": PROJECT_ID,
    "kind": "ios",
    "name": "sim",
    "config": {"udid": IOS_UDID},
}


def _need(module_name: str):
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(
            f"{module_name} is not importable yet (expected-red pre-implementation): {exc}"
        )


def _core(conn: sqlite3.Connection, **kwargs):
    targets = _need("app.targets")
    return targets.TargetCore(conn, **kwargs)


def _fresh_db(tmp_path: Path) -> sqlite3.Connection:
    from app.storage import initialize_schema

    conn = open_connection(tmp_path / "m021.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_project(conn: sqlite3.Connection, project_id: str = PROJECT_ID) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, "M-021 fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.commit()


def _walk_to(conn: sqlite3.Connection, target: int) -> int:
    while migrations.current_version(conn) < target:
        version = migrations.current_version(conn)
        step = migrations._LADDER[version + 1]
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            conn.execute(f"PRAGMA user_version = {version + 1}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
    return migrations.current_version(conn)


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _guard_subprocess(monkeypatch):
    calls: list = []

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("external command must not be spawned")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    return calls


class _OkPopen:
    """Minimal Popen stand-in for a successful allowlisted device action."""

    def __init__(self, argv, *args, **kwargs):
        assert kwargs.get("shell", False) is False
        self.args = [str(part) for part in argv]
        self.returncode = 0
        self.pid = 4242
        self.stdout = io.StringIO("")
        self.stderr = io.StringIO("")

    def communicate(self, input=None, timeout=None):
        return ("", "")

    def wait(self, timeout=None):
        return 0

    def poll(self):
        return 0

    def terminate(self):
        pass

    def kill(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


# --------------------------------------------------------------------- AC-1
def test_ac1_snapshot_envelope_same_shape_for_web_android_ios(tmp_path):
    targets = _need("app.targets")
    android = _need("app.targets.android")
    ios = _need("app.targets.ios")
    conn = _fresh_db(tmp_path)
    _seed_project(conn)

    core = _core(conn, enabled_reader=lambda _pid: True)
    web_env = core.snapshot(PROJECT_ID, target_kind="web", raw_tree=WEB_TREE)
    android_env = android.AndroidTargetAdapter().snapshot(
        ANDROID_PROFILE, fixture_xml=ANDROID_XML, enabled=True
    )
    ios_env = ios.IosTargetAdapter().snapshot(
        IOS_PROFILE, fixture_json=IOS_FIXTURE, enabled=True, platform="darwin"
    )

    for env, kind in (
        (web_env, "web"),
        (android_env, "android"),
        (ios_env, "ios"),
    ):
        assert set(env.keys()) == ENVELOPE_KEYS, f"{kind} envelope keys drift"
        assert env["target_kind"] == kind
        assert env["truncated"] is False
        assert env["complete"] is True
        assert isinstance(env["snapshot_id"], str) and env["snapshot_id"]
        assert len(env["nodes"]) <= 150
        assert env["nodes"], f"{kind} fixture must yield nodes"
        sid = env["snapshot_id"]
        ref_pattern = re.compile(rf"^@{re.escape(sid)}:e\d+$")
        for node in env["nodes"]:
            assert NODE_KEYS.issubset(node.keys()), f"{kind} node missing core keys"
            assert ref_pattern.match(node["ref"]), f"{kind} ref {node['ref']!r}"
            if node["parent_ref"] is not None:
                assert ref_pattern.match(node["parent_ref"])
        assert targets.SNAPSHOT_SCHEMA == "target-snapshot/1"

    assert len(web_env["nodes"]) > 0 and len(android_env["nodes"]) > 0
    assert len(ios_env["nodes"]) > 0
    for node in android_env["nodes"]:
        assert isinstance(node["clickable"], bool)
        assert isinstance(node["bounds_px"], list) and len(node["bounds_px"]) == 4
    for node in ios_env["nodes"]:
        assert "frame" in node


# --------------------------------------------------------------------- AC-2
def test_ac2_typed_errors_invalid_args_stale_ref_ambiguous_target(tmp_path, monkeypatch):
    targets = _need("app.targets")
    android = _need("app.targets.android")
    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    calls = _guard_subprocess(monkeypatch)
    core = _core(conn, enabled_reader=lambda _pid: True)

    # bare ref (no @<sid>:) -> INVALID_ARGS
    with pytest.raises(targets.TargetError) as exc:
        core.act("0123456789abcdef", "e1", {"type": "tap"})
    assert exc.value.code == "INVALID_ARGS"

    # unknown / replaced snapshot id -> STALE_REF
    with pytest.raises(targets.TargetError) as exc:
        core.act(
            "0123456789abcdef",
            "@0123456789abcdef:e1",
            {"type": "tap"},
        )
    assert exc.value.code == "STALE_REF"

    # 0-match ref inside a live adapter snapshot -> STALE_REF
    adapter = android.AndroidTargetAdapter()
    env = adapter.snapshot(ANDROID_PROFILE, fixture_xml=ANDROID_XML, enabled=True)
    sid = env["snapshot_id"]
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, f"@{sid}:e999999", {"type": "tap"})
    assert exc.value.code == "STALE_REF"

    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, env["nodes"][0]["ref"], {"type": "explode"})
    assert exc.value.code == "INVALID_ARGS"

    # selector resolving >=2 nodes (root_ref name selector) -> AMBIGUOUS_TARGET
    with pytest.raises(targets.TargetError) as exc:
        core.snapshot(
            PROJECT_ID,
            target_kind="android",
            raw_tree=ANDROID_XML_DUPLICATE_NAMES,
            root_ref="Login",
        )
    assert exc.value.code == "AMBIGUOUS_TARGET"

    assert calls == [], "ref errors must execute no action and spawn nothing"


# --------------------------------------------------------------------- AC-3
def test_ac3_snapshot_text_never_contains_raw_xml_html(tmp_path):
    core = _core(_fresh_db_and_project(tmp_path), enabled_reader=lambda _pid: True)
    targets = _need("app.targets")
    android = _need("app.targets.android")
    ios = _need("app.targets.ios")

    web_env = core.snapshot(PROJECT_ID, target_kind="web", raw_tree=WEB_TREE)
    android_env = android.AndroidTargetAdapter().snapshot(
        ANDROID_PROFILE, fixture_xml=ANDROID_XML, enabled=True
    )
    ios_env = ios.IosTargetAdapter().snapshot(
        IOS_PROFILE, fixture_json=IOS_FIXTURE_MARKUP, enabled=True, platform="darwin"
    )

    assert "<hierarchy" in ANDROID_XML
    assert "<html>" in IOS_FIXTURE_MARKUP[0]["title"]
    tag_re = re.compile(r"<\s*/?\s*[A-Za-z!?][^>]*>")
    for env in (web_env, android_env, ios_env):
        text = json.dumps(env, ensure_ascii=False)
        assert "<hierarchy" not in text
        assert "<html" not in text
        assert "<?xml" not in text
        assert tag_re.search(text) is None, f"raw markup leaked: {text[:200]}"
    assert any(node["name"] == "Pay" for node in ios_env["nodes"])

    parser = getattr(android, "parse_uiautomator_xml")
    with pytest.raises(targets.TargetError) as exc:
        parser(
            "<!DOCTYPE x [<!ENTITY e SYSTEM 'file:///etc/passwd'>]>"
            '<hierarchy><node text="&e;" clickable="false" bounds="[0,0,1,1]" /></hierarchy>',
            "sid-doctype",
        )
    assert exc.value.code == "INVALID_ARGS"


def _fresh_db_and_project(tmp_path: Path) -> sqlite3.Connection:
    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    return conn


# --------------------------------------------------------------------- AC-4
def test_ac4_v6_to_v7_single_step_creates_all_eight_tables(tmp_path):
    assert migrations.SCHEMA_VERSION == 10, "schema head must be v10"
    assert callable(migrations._LADDER.get(7)), "one ladder entry 7 is required"
    assert [k for k in migrations._LADDER if k >= 7] == [7, 8, 9, 10], "v7..v10 steps"

    conn = open_connection(tmp_path / "v6.db")
    try:
        assert _walk_to(conn, 6) == 6
        before = {
            (row["type"], row["name"]): row["sql"]
            for row in conn.execute(
                "SELECT type, name, sql FROM sqlite_master"
                " WHERE name NOT LIKE 'sqlite_%'"
            )
        }
        assert migrations.migrate(conn) == 10
        assert migrations.current_version(conn) == 10

        for table in V7_TABLES:
            assert _table_exists(conn, table), f"v7 table {table} missing"

        after = {
            (row["type"], row["name"]): row["sql"]
            for row in conn.execute(
                "SELECT type, name, sql FROM sqlite_master"
                " WHERE name NOT LIKE 'sqlite_%'"
            )
        }
        for key, sql in before.items():
            assert after.get(key) == sql, f"v1..v6 object changed by v7: {key}"

        for table in PROJECT_FK_TABLES:
            fks = [
                dict(row)
                for row in conn.execute(f"PRAGMA foreign_key_list({table})").fetchall()
            ]
            assert any(
                fk["table"] == "projects"
                and fk["from"] == "project_id"
                and fk["on_delete"].upper() == "CASCADE"
                for fk in fks
            ), f"{table}.project_id must cascade"
        binding_fks = [
            dict(row)
            for row in conn.execute("PRAGMA foreign_key_list(target_bindings)").fetchall()
        ]
        assert any(
            fk["table"] == "test_cases"
            and fk["from"] == "case_id"
            and fk["on_delete"].upper() == "CASCADE"
            for fk in binding_fks
        )

        from app.storage import initialize_schema

        initialize_schema(conn)
        _seed_p7_rows(conn, "p1", "one")
        _seed_p7_rows(conn, "p2", "two")
        conn.commit()
        conn.execute("DELETE FROM projects WHERE id = 'p1'")
        conn.commit()
        for table in PROJECT_FK_TABLES:
            assert (
                conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE project_id = 'p1'"
                ).fetchone()[0]
                == 0
            ), f"{table} did not cascade on project delete"
            assert (
                conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE project_id = 'p2'"
                ).fetchone()[0]
                == 1
            ), f"{table} deleted another project's row"
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM target_bindings WHERE case_id = 'case-p1'"
            ).fetchone()[0]
            == 0
        )
    finally:
        conn.close()


def _seed_p7_rows(conn: sqlite3.Connection, pid: str, suffix: str) -> None:
    now = "2026-01-01T00:00:00Z"
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, ?, ?)",
        (pid, f"P-{suffix}", now, now),
    )
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json, created_at)"
        " VALUES (?, ?, 'android', ?, '{}', ?)",
        (f"tp-{suffix}", pid, f"emu-{suffix}", now),
    )
    conn.execute(
        "INSERT INTO target_snapshots (id, project_id, run_id, case_id, target_kind,"
        " snapshot_id, evidence_path, node_count, truncated, complete, created_at)"
        " VALUES (?, ?, ?, ?, 'android', ?, 'x.json', 1, 0, 1, ?)",
        (f"ts-{suffix}", pid, "r1", f"c-{suffix}", f"snap-{suffix}", now),
    )
    conn.execute(
        "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
        " source_kind, provenance_json, created_at, updated_at)"
        " VALUES (?, ?, 'fact', 'x', ?, 'manual', '{}', ?, ?)",
        (f"pm-{suffix}", pid, f"fp-{suffix}", now, now),
    )
    conn.execute(
        "INSERT INTO scan_scopes (id, project_id, origin, opt_in, created_at, updated_at)"
        " VALUES (?, ?, ?, 0, ?, ?)",
        (f"ss-{suffix}", pid, f"https://{suffix}.example", now, now),
    )
    conn.execute(
        "INSERT INTO scan_runs (id, project_id, scope_id, mode, status, budget)"
        " VALUES (?, ?, ?, 'passive', 'DONE', 10)",
        (f"sr-{suffix}", pid, f"ss-{suffix}"),
    )
    conn.execute(
        "INSERT INTO security_findings (id, scan_run_id, project_id, rule_id, title,"
        " severity, confidence, target_url, dedupe_key, created_at)"
        " VALUES (?, ?, ?, 'R1', 't', 'LOW', 'CERTAIN', 'https://x.example', ?, ?)",
        (f"sf-{suffix}", f"sr-{suffix}", pid, f"dk-{suffix}", now),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES (?, ?, 'ST', 'story', ?)",
        (f"st-{suffix}", pid, now),
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES (?, ?, 'SC', 'scenario', ?)",
        (f"sc-{suffix}", f"st-{suffix}", now),
    )
    conn.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority,"
        " payload_json, updated_at) VALUES (?, ?, ?, 'case', 'e2e', 'P1', '{}', ?)",
        (f"case-{suffix}", f"sc-{suffix}", f"case-{suffix}", now),
    )
    conn.execute(
        "INSERT INTO target_bindings (case_id, step_no, target_kind, role, name,"
        " locator_json, updated_at) VALUES (?, 1, 'android', 'button', 'Login',"
        " '{}', ?)",
        (f"case-{suffix}", now),
    )


class _FailingConnection:
    """Proxy that fails on the second CREATE of the v7 step to test rollback."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._creates = 0

    def execute(self, sql, *args, **kwargs):
        if isinstance(sql, str) and "CREATE" in sql.upper():
            if self._creates >= 1:
                raise RuntimeError("injected mid-step failure")
            self._creates += 1
        return self._conn.execute(sql, *args, **kwargs)

    def executescript(self, sql):
        if "CREATE" in str(sql).upper():
            raise RuntimeError("injected mid-step failure")
        return self._conn.executescript(sql)

    def __getattr__(self, name):
        return getattr(self._conn, name)


def test_ac4_migration_rollback_and_rerun_noop(tmp_path):
    assert migrations.SCHEMA_VERSION == 10
    conn = open_connection(tmp_path / "rollback.db")
    try:
        assert _walk_to(conn, 6) == 6
        proxy = _FailingConnection(conn)
        with pytest.raises(RuntimeError, match="injected"):
            migrations.migrate(proxy)
        assert migrations.current_version(conn) == 6, "user_version rolled back"
        for table in V7_TABLES:
            assert not _table_exists(conn, table), f"{table} leaked after rollback"

        assert migrations.migrate(conn) == 10
        tables_once = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert migrations.migrate(conn) == 10, "re-run at v10 must be a no-op"
        if conn.in_transaction:
            conn.commit()
        migrations._LADDER[7](conn)
        if conn.in_transaction:
            conn.commit()
        tables_twice = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert tables_twice == tables_once
        assert migrations.current_version(conn) == 10
    finally:
        conn.close()


# --------------------------------------------------------------------- AC-5
def test_ac5_web_adapter_wraps_a11y_snapshot_cap_150_no_opt_in(tmp_path):
    from app.browser import a11y_snapshot as a11y

    targets = _need("app.targets")
    web_mod = _need("app.targets.web")
    assert a11y.DEFAULT_MAX_NODES == 150
    assert getattr(targets, "DEFAULT_MAX_NODES", 150) == 150

    flat = a11y.flatten_snapshot(WEB_TREE)
    assert [(n["role"], n["name"]) for n in flat["nodes"]] == [
        ("WebArea", "Checkout"),
        ("button", "Pay"),
        ("textbox", "Email"),
        ("generic", "Wrap"),
        ("link", "Help"),
    ]
    assert [n["ref"] for n in flat["nodes"]] == [f"[e{i}]" for i in range(1, 6)]
    assert flat["nodes"][1]["parent_ref"] == "[e1]"
    assert flat["nodes"][3]["parent_ref"] == "[e1]"
    assert flat["nodes"][4]["parent_ref"] == "[e4]"

    adapter = web_mod.WebTargetAdapter()
    env = adapter.snapshot(WEB_TREE)
    assert env["target_kind"] == "web"
    assert len(env["nodes"]) == len(flat["nodes"])
    assert env["truncated"] == flat["truncated"] and env["truncated"] is False
    sid = env["snapshot_id"]
    for got, want in zip(env["nodes"], flat["nodes"]):
        assert got["role"] == want["role"]
        assert got["name"] == want["name"]
        assert got["value"] == want["value"]
        assert got["depth"] == want["depth"]
        assert got["ref"] == want["ref"].replace("[e", f"@{sid}:e").replace("]", "")
        if want["parent_ref"] is None:
            assert got["parent_ref"] is None
        else:
            assert got["parent_ref"] == want["parent_ref"].replace(
                "[e", f"@{sid}:e"
            ).replace("]", "")

    wide = {
        "role": "WebArea",
        "name": "Root",
        "children": [
            {"role": "button", "name": f"b{i}", "children": []} for i in range(200)
        ],
    }
    wide_flat = a11y.flatten_snapshot(wide)
    wide_env = adapter.snapshot(wide)
    assert a11y.DEFAULT_MAX_NODES == 150
    assert len(wide_flat["nodes"]) == 150 and wide_flat["truncated"] is True
    assert len(wide_env["nodes"]) == 150
    assert wide_env["truncated"] is True and wide_env["complete"] is False

    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    core = _core(conn)  # no opt-in reader: web needs no targets.enabled
    env2 = core.snapshot(PROJECT_ID, target_kind="web", raw_tree=WEB_TREE)
    assert env2["target_kind"] == "web"
    assert (
        conn.execute("SELECT COUNT(*) FROM target_snapshots").fetchone()[0] == 0
    ), "web snapshot must never persist target_snapshots"

    with pytest.raises(targets.TargetError) as exc:
        core.act(env2["snapshot_id"], f"@{env2['snapshot_id']}:e1", {"type": "tap"})
    assert exc.value.code == "INVALID_ARGS", "web adapter is snapshot-only"


# --------------------------------------------------------------------- AC-6
def test_ac6_missing_opt_in_or_tool_is_typed_error_zero_external_calls(
    tmp_path, monkeypatch
):
    targets = _need("app.targets")
    registry = _need("app.settings.registry")
    server = _need("app.api.server")
    keys = registry.TARGET_SETTING_KEYS
    assert any(k.key == "targets.enabled" for k in keys)
    key = next(k for k in keys if k.key == "targets.enabled")
    assert key.type == "bool" and key.default is False
    assert any(k.key == "targets.enabled" for k in server.SHIPPED_SETTING_KEYS)

    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json,"
        " created_at) VALUES (?, ?, 'android', 'emu', ?, ?)",
        (
            PROFILE_ID,
            PROJECT_ID,
            json.dumps({"serial": "emulator-5554"}),
            "2026-01-01T00:00:00Z",
        ),
    )
    conn.commit()
    calls = _guard_subprocess(monkeypatch)

    core = _core(conn)  # default: targets.enabled missing -> false
    with pytest.raises(targets.TargetError) as exc:
        core.snapshot(PROJECT_ID, profile_id=PROFILE_ID)
    assert exc.value.code == "TARGET_DISABLED"

    enabled_core = _core(conn, enabled_reader=lambda _pid: True)
    monkeypatch.setattr("shutil.which", lambda _name: None)
    with pytest.raises(targets.TargetError) as exc:
        enabled_core.snapshot(PROJECT_ID, profile_id=PROFILE_ID)
    assert exc.value.code == "TOOL_UNAVAILABLE"

    assert calls == [], "missing opt-in/tool must spawn zero subprocesses"


# --------------------------------------------------------------------- AC-7
def test_ac7_api_router_and_cli_share_semantics_behind_token(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    targets_mod = _need("app.targets")
    server = _need("app.api.server")
    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    app = server.create_app(
        connection=conn,
        token=TOKEN,
        settings_keys=server.SHIPPED_SETTING_KEYS,
    )
    headers = {"Authorization": f"Bearer {TOKEN}"}

    with TestClient(app) as client:
        calls = _guard_subprocess(monkeypatch)
        assert client.get(f"/targets/profiles?project_id={PROJECT_ID}").status_code == 401
        assert (
            client.post(
                "/targets/snapshot",
                json={"project_id": PROJECT_ID, "target_kind": "web", "raw_tree": WEB_TREE},
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/targets/act",
                json={
                    "snapshot_id": "sid",
                    "ref": "@sid:e1",
                    "action": {"type": "tap"},
                },
            ).status_code
            == 401
        )

        listed = client.get(f"/targets/profiles?project_id={PROJECT_ID}", headers=headers)
        assert listed.status_code == 200
        assert listed.json().get("profiles") == []

        bad_kind = client.post(
            "/targets/profiles",
            headers=headers,
            json={"project_id": PROJECT_ID, "kind": "web", "name": "browser"},
        )
        assert bad_kind.status_code == 422
        assert bad_kind.json()["detail"]["code"] == "INVALID_ARGS"

        created = client.post(
            "/targets/profiles",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "kind": "android",
                "name": "pixel",
                "config": {"serial": "emulator-5554"},
            },
        )
        assert created.status_code == 201
        body = created.json()
        profile = body.get("profile", body)
        profile_id = profile["id"]
        assert profile["kind"] == "android"
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM target_profiles WHERE project_id = ? AND kind = 'android'",
                (PROJECT_ID,),
            ).fetchone()[0]
            == 1
        )

        dup = client.post(
            "/targets/profiles",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "kind": "android",
                "name": "pixel",
                "config": {},
            },
        )
        assert dup.status_code == 409
        assert dup.json()["detail"]["code"] == "CONFLICT"

        missing = client.post(
            "/targets/profiles",
            headers=headers,
            json={"project_id": "no-such-project", "kind": "android", "name": "x"},
        )
        assert missing.status_code == 404
        assert missing.json()["detail"]["code"] == "NOT_FOUND"

        snap = client.post(
            "/targets/snapshot",
            headers=headers,
            json={"project_id": PROJECT_ID, "target_kind": "web", "raw_tree": WEB_TREE},
        )
        assert snap.status_code == 200
        snap_body = snap.json()
        snap_env = snap_body.get("snapshot", snap_body)
        assert set(snap_env.keys()) == ENVELOPE_KEYS
        assert snap_env["target_kind"] == "web"
        assert snap_env["nodes"][0]["ref"].startswith(f"@{snap_env['snapshot_id']}:e")
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM target_snapshots WHERE project_id = ?",
                (PROJECT_ID,),
            ).fetchone()[0]
            == 0
        )

        bare = client.post(
            "/targets/act",
            headers=headers,
            json={
                "snapshot_id": snap_env["snapshot_id"],
                "ref": "e1",
                "action": {"type": "tap"},
            },
        )
        assert bare.status_code == 422
        assert bare.json()["detail"]["code"] == "INVALID_ARGS"
        bare_detail = bare.json()["detail"]
        assert {"code", "message", "details"} <= set(bare_detail.keys())

        stale = client.post(
            "/targets/act",
            headers=headers,
            json={
                "snapshot_id": "deadbeefdeadbeef",
                "ref": "@deadbeefdeadbeef:e1",
                "action": {"type": "tap"},
            },
        )
        assert stale.status_code == 409
        assert stale.json()["detail"]["code"] == "STALE_REF"
        stale_detail = stale.json()["detail"]
        assert {"code", "message", "details"} <= set(stale_detail.keys())

        # TM-1: oversized bodies are refused 413 before parse; token gate runs first
        oversized = '{"x":"' + ("a" * (2 * 1024 * 1024)) + '"}'
        for path in ("/targets/act", "/targets/snapshot", "/targets/profiles"):
            too_big = client.post(
                path,
                headers={**headers, "Content-Type": "application/json"},
                content=oversized,
            )
            assert too_big.status_code == 413, path
            assert "payload_too_large" in too_big.text.lower(), path
        no_token_big = client.post(
            "/targets/profiles",
            headers={"Content-Type": "application/json"},
            content=oversized,
        )
        assert no_token_big.status_code == 401

        # TM-5: project scoping across two projects
        other = "proj-other"
        _seed_project(conn, other)
        cross = client.post(
            "/targets/snapshot",
            headers=headers,
            json={
                "project_id": other,
                "profile_id": profile_id,
                "run_id": "r1",
                "case_id": "c1",
            },
        )
        assert cross.status_code == 404
        assert cross.json()["detail"]["code"] == "NOT_FOUND"
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM target_snapshots WHERE project_id = ?", (other,)
            ).fetchone()[0]
            == 0
        )
        other_list = client.get(
            f"/targets/profiles?project_id={other}", headers=headers
        )
        assert other_list.status_code == 200
        assert all(
            item.get("id") != profile_id for item in other_list.json().get("profiles", [])
        )
        assert calls == [], "targets API paths must spawn no device tools"
        monkeypatch.undo()

        # TM-8: HTTP snapshot -> act round-trip on a shared registry, scope + eviction
        enable = client.put(
            "/settings/targets.enabled",
            headers=headers,
            json={
                "scope": "project",
                "scope_id": PROJECT_ID,
                "value": True,
                "if_revision": 0,
            },
        )
        assert enable.status_code == 200, enable.text
        device_calls: list[list[str]] = []

        def _ok_run(argv, *args, **kwargs):
            assert kwargs.get("shell", False) is False
            device_calls.append([str(part) for part in argv])
            return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

        def _ok_popen(argv, *args, **kwargs):
            proc = _OkPopen(argv, *args, **kwargs)
            device_calls.append(proc.args)
            return proc

        monkeypatch.setattr(subprocess, "run", _ok_run)
        monkeypatch.setattr(subprocess, "check_output", _ok_run)
        monkeypatch.setattr(subprocess, "Popen", _ok_popen)
        monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/adb")

        snap_a = client.post(
            "/targets/snapshot",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "target_kind": "android",
                "raw_tree": ANDROID_XML,
            },
        )
        assert snap_a.status_code == 200, snap_a.text
        env_a = snap_a.json().get("snapshot", snap_a.json())
        sid_a = env_a["snapshot_id"]
        ref_a = env_a["nodes"][0]["ref"]

        acted = client.post(
            "/targets/act",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "snapshot_id": sid_a,
                "ref": ref_a,
                "action": {"type": "tap"},
            },
        )
        assert acted.status_code == 200, acted.text
        assert device_calls, "HTTP act must execute the adapter action"
        assert "tap" in device_calls[-1]

        before_cross = len(device_calls)
        cross_act = client.post(
            "/targets/act",
            headers=headers,
            json={
                "project_id": other,
                "snapshot_id": sid_a,
                "ref": ref_a,
                "action": {"type": "tap"},
            },
        )
        assert cross_act.status_code == 409
        assert cross_act.json()["detail"]["code"] == "STALE_REF"
        assert len(device_calls) == before_cross, "cross-project act must not spawn"

        last_sid, last_ref = sid_a, ref_a
        for _ in range(130):
            resp = client.post(
                "/targets/snapshot",
                headers=headers,
                json={
                    "project_id": PROJECT_ID,
                    "target_kind": "android",
                    "raw_tree": ANDROID_XML,
                },
            )
            assert resp.status_code == 200, resp.text
            env_next = resp.json().get("snapshot", resp.json())
            last_sid = env_next["snapshot_id"]
            last_ref = env_next["nodes"][0]["ref"]
        evicted = client.post(
            "/targets/act",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "snapshot_id": sid_a,
                "ref": ref_a,
                "action": {"type": "tap"},
            },
        )
        assert evicted.status_code == 409
        assert evicted.json()["detail"]["code"] == "STALE_REF"
        newest = client.post(
            "/targets/act",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "snapshot_id": last_sid,
                "ref": last_ref,
                "action": {"type": "tap"},
            },
        )
        assert newest.status_code == 200, newest.text
        monkeypatch.undo()

    calls = _guard_subprocess(monkeypatch)
    # TM-1: token-less request must not iterate the request stream at all
    async def _probe_stream():
        received = {"n": 0}
        sent = []

        async def receive():
            received["n"] += 1
            return {
                "type": "http.request",
                "body": oversized.encode("utf-8"),
                "more_body": False,
            }

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/targets/profiles",
            "raw_path": b"/targets/profiles",
            "query_string": b"",
            "root_path": "",
            "headers": [
                (b"host", b"testserver"),
                (b"content-type", b"application/json"),
                (b"content-length", str(len(oversized)).encode("ascii")),
            ],
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 80),
        }
        await app(scope, receive, send)
        status = next(
            m["status"] for m in sent if m["type"] == "http.response.start"
        )
        return status, received["n"]

    status, stream_calls = asyncio.run(_probe_stream())
    assert status == 401 and stream_calls == 0

    # v4 AC-7: an Android fixture snapshot persists one target_snapshots row
    core = targets_mod.TargetCore(conn, enabled_reader=lambda _pid: True)
    android_core_env = core.snapshot(
        PROJECT_ID,
        target_kind="android",
        raw_tree=ANDROID_XML,
        run_id="api-run",
        case_id="api-case",
    )
    stored_row = conn.execute(
        "SELECT node_count, truncated, complete, evidence_path FROM target_snapshots"
        " WHERE project_id = ? AND run_id = 'api-run' AND case_id = 'api-case'"
        " AND snapshot_id = ?",
        (PROJECT_ID, android_core_env["snapshot_id"]),
    ).fetchone()
    assert stored_row is not None
    assert stored_row["node_count"] == len(android_core_env["nodes"])
    assert stored_row["truncated"] == 0 and stored_row["complete"] == 1
    assert stored_row["evidence_path"]
    assert calls == [], "targets API/core paths must spawn no device tools"
    monkeypatch.undo()

    cli_mod = _need("app.targets.cli")
    assert callable(getattr(cli_mod, "main", None))
    help_run = subprocess.run(
        [sys.executable, "-m", "app.targets.cli", "--help"],
        cwd=SERVICE_DIR,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert help_run.returncode == 0, help_run.stderr
    for word in ("snapshot", "act", "profiles"):
        assert word in help_run.stdout.lower()


# --------------------------------------------------------------------- AC-8
def test_ac8_secrets_are_masked_with_placeholders_everywhere(tmp_path):
    raw_jwt = "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0In0." + "sig" + "ABC123"
    raw_api = "sk-" + "proj-" + "AbCdEf1234567890"
    raw_pw = "Hunter2" + "Pass!"
    web_tree = {
        "role": "WebArea",
        "name": ("api" + "_key=") + raw_api,
        "children": [
            {"role": "textbox", "name": "pwd", "value": ("pass" + "word=") + raw_pw},
            {
                "role": "textbox",
                "name": "dsn",
                "value": "postgres://user:" + raw_pw + "@db:5432/app",
            },
        ],
    }
    raw_private_body = "MIIE" + "pAIBAAKCAQEA"
    raw_private = (
        "-----BEGIN " + "RSA PRIVATE KEY-----\n"
        + raw_private_body
        + "\n-----END " + "RSA PRIVATE KEY-----"
    )
    android_xml = (
        "<?xml version='1.0' encoding='UTF-8'?><hierarchy rotation=\"0\">"
        '<node index="0" text="' + ("tok" + "en=") + raw_jwt + '" class="android.widget.TextView"'
        ' clickable="false" bounds="[0,0,100,40]" /></hierarchy>'
    )
    ios_fixture = [
        {
            "type": "StaticText",
            "title": "Bearer " + raw_jwt,
            "frame": {"x": 0, "y": 0, "width": 100, "height": 44},
            "children": [],
        }
    ]

    conn = _fresh_db(tmp_path)
    _seed_project(conn)
    core = _core(conn, enabled_reader=lambda _pid: True)
    web_env = core.snapshot(PROJECT_ID, target_kind="web", raw_tree=web_tree)
    android_env = _need("app.targets.android").AndroidTargetAdapter().snapshot(
        ANDROID_PROFILE, fixture_xml=android_xml, enabled=True
    )
    ios_env = _need("app.targets.ios").IosTargetAdapter().snapshot(
        IOS_PROFILE, fixture_json=ios_fixture, enabled=True, platform="darwin"
    )

    web_text = json.dumps(web_env)
    assert API_KEY in web_text and PASSWORD in web_text
    assert CONN_STR in web_text
    assert raw_api not in web_text and raw_pw not in web_text

    android_text = json.dumps(android_env)
    assert JWT in android_text or API_KEY in android_text
    assert raw_jwt not in android_text

    ios_text = json.dumps(ios_env)
    assert API_KEY in ios_text or JWT in ios_text
    assert raw_jwt not in ios_text

    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    app = server.create_app(
        connection=conn, token=TOKEN, settings_keys=server.SHIPPED_SETTING_KEYS
    )
    headers = {"Authorization": f"Bearer {TOKEN}"}
    with TestClient(app) as client:
        resp = client.post(
            "/targets/snapshot",
            headers=headers,
            json={"project_id": PROJECT_ID, "target_kind": "web", "raw_tree": web_tree},
        )
        assert resp.status_code == 200
        api_text = json.dumps(resp.json())
        assert API_KEY in api_text and PASSWORD in api_text
        assert raw_api not in api_text and raw_pw not in api_text
        created = client.post(
            "/targets/profiles",
            headers=headers,
            json={
                "project_id": PROJECT_ID,
                "kind": "android",
                "name": "secret-profile",
                "config": {"api_key": raw_api, "private_key": raw_private},
            },
        )
        assert created.status_code == 201
        assert raw_api not in json.dumps(created.json())
        assert raw_private_body not in json.dumps(created.json())
        listed = client.get(
            f"/targets/profiles?project_id={PROJECT_ID}", headers=headers
        )
        assert raw_api not in json.dumps(listed.json())
        assert raw_private_body not in json.dumps(listed.json())
        assert API_KEY in json.dumps(listed.json())
        assert PRIVATE_KEY in json.dumps(listed.json())

    # TM-3: at-rest config_json is masked, never plaintext
    stored = conn.execute(
        "SELECT config_json FROM target_profiles WHERE name = 'secret-profile'"
    ).fetchone()
    stored_text = stored["config_json"]
    assert raw_api not in stored_text and raw_private_body not in stored_text
    assert API_KEY in stored_text and PRIVATE_KEY in stored_text
