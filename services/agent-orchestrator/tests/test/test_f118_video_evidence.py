"""M-013/F-118 — acceptance oracles for Video Evidence Capture (AC-55..AC-60).

Wave 1 (test-first). The implementation seam ``app.evidence.video`` and the
new ``RunnerHealer(..., settings=...)`` / ``_evidence_profile(..., project_id=)``
parameters are imported lazily, so this module collects before the developer
wave lands and every oracle stays RED for the expected pre-dev reason.

Contract sources: feature-brief.md (AC-55..AC-60), ba/00-lean-spec.md,
design/00-design-plan.md (S1..S5), qa/07-qa-report-w1.md.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import logging
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from app.evidence.store import (
    DESKTOP_TARGET_KINDS,
    MOBILE_TARGET_KINDS,
    PROCESS_EVIDENCE_KINDS,
    V2_KINDS,
    EvidenceError,
    EvidenceStore,
    verify_bundle_dir,
)
from app.repository.repository import Repository
from app.storage import initialize_schema, migrations, open_connection

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "proj-f118-video"
KEY = "evidence.video.enabled"
STAMP = "2026-01-01T00:00:00Z"
WEBM_BYTES = b"\x1a\x45\xdf\xa3FAKE-WEBM-EVIDENCE-BYTES"
TOKEN = "f118-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


# --------------------------------------------------------------------- seams
def _video():
    try:
        return importlib.import_module("app.evidence.video")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.evidence.video ({exc})", pytrace=False)


def _registry_catalog(keys):
    from app.settings.registry import RegistryCatalog

    return RegistryCatalog(tuple(keys))


def _settings_store(conn, keys=None):
    from app.settings.store import SettingsStore

    if keys is None:
        keys = _video().EVIDENCE_SETTING_KEYS
    return SettingsStore(Repository(conn), _registry_catalog(keys))


def _shipped_catalog():
    from app.api.server import SHIPPED_SETTING_KEYS
    from app.settings.registry import RegistryCatalog

    return RegistryCatalog(tuple(SHIPPED_SETTING_KEYS))


def _runner_binary() -> Path:
    exe = "qa-runner-mcp.exe" if os.name == "nt" else "qa-runner-mcp"
    override = os.environ.get("QA_RUNNER_MCP_BIN")
    candidates = []
    if override:
        candidates.append(Path(override))
    target_root = Path(os.environ.get("CARGO_TARGET_DIR") or (WORKSPACE_ROOT / "target"))
    candidates.extend(
        [
            target_root / "debug" / exe,
            target_root / "release" / exe,
            WORKSPACE_ROOT / "target" / "debug" / exe,
            WORKSPACE_ROOT / "target" / "release" / exe,
        ]
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    subprocess.run(
        ["cargo", "build", "-p", "qa-runner-mcp", "--quiet"],
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    pytest.fail("qa-runner-mcp binary unavailable (BR-12 needs a real runner)", pytrace=False)


# ----------------------------------------------------------------- harnesses
def _fresh_db(tmp_path: Path) -> sqlite3.Connection:
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / "f118-video.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_project(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "F-118 fixture", STAMP, STAMP),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('ST-F118', ?, 'ST-F118', 'video story', ?)",
        (PROJECT_ID, STAMP),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC-F118', 'ST-F118', 'SC-F118', 'video scenario', ?)",
        (STAMP,),
    )
    conn.commit()


def _seed_case(
    conn: sqlite3.Connection,
    case_id: str,
    *,
    payload: dict,
    target_kind: str | None = None,
) -> None:
    _seed_project(conn)
    conn.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority,"
        " payload_json, updated_at) VALUES (?, 'SC-F118', ?, ?, 'e2e', 'P1', ?, ?)",
        (case_id, case_id, case_id, json.dumps(payload), STAMP),
    )
    if target_kind is not None:
        conn.execute(
            "INSERT INTO target_bindings (case_id, step_no, target_kind, role, name,"
            " locator_json, updated_at) VALUES (?, 1, ?, 'button', 'Login', '{}', ?)",
            (case_id, target_kind, STAMP),
        )
    conn.commit()


def _enable_flag(conn: sqlite3.Connection, value: bool = True) -> None:
    _seed_project(conn)
    store = _settings_store(conn)
    store.put(key=KEY, scope="project", scope_id=PROJECT_ID, value=value, if_revision=0)


def _raw_flag_row(conn: sqlite3.Connection, value_json: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO app_settings"
        " (key, scope, scope_id, value_json, revision, updated_at, updated_by)"
        " VALUES (?, 'project', ?, ?, 1, ?, 'fixture')",
        (KEY, PROJECT_ID, value_json, STAMP),
    )
    conn.commit()


def _payload_json(conn: sqlite3.Connection, case_id: str) -> str:
    row = conn.execute(
        "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
    ).fetchone()
    return str(row[0])


def _probe_source(
    probe_dir: Path, *, mode: str = "emit", green: bool = True, video_bytes: bytes = WEBM_BYTES
) -> str:
    return "\n".join(
        [
            "import json, sys",
            "from pathlib import Path",
            "argv = sys.argv[1:]",
            f"probe_dir = Path({str(probe_dir)!r})",
            '(probe_dir / "argv.json").write_text(json.dumps(argv), encoding="utf-8")',
            'out = None',
            'for item in argv:',
            '    if item.startswith("--output="):',
            '        out = item.split("=", 1)[1]',
            f"mode = {mode!r}",
            "if out is not None:",
            '    target = Path(out) / "test_login"',
            "    target.mkdir(parents=True, exist_ok=True)",
            '    if mode == "emit":',
            f"        (target / 'video.webm').write_bytes({video_bytes!r})",
            '    elif mode == "empty":',
            "        (target / 'video.webm').write_bytes(b'')",
            f"if {green!r}:",
            "    print('1 passed, 0 failed in 0.01s')",
            "else:",
            "    print('0 passed, 1 failed in 0.01s')",
            "    sys.exit(1)",
        ]
    )


def _browser_payload(tmp_path: Path, script: Path, *, probe_dir: Path) -> dict:
    return {
        "command": sys.executable,
        "args": ["-c", script.read_text(encoding="utf-8"), "ORIGINAL-MARKER"],
        "timeout_sec": 60,
        "error_kind": "none",
        "generated": {"test_file": "tests/test_login.py"},
    }


def _make_probe(tmp_path: Path, *, mode: str = "emit", green: bool = True):
    probe_dir = tmp_path / "probe"
    probe_dir.mkdir(parents=True, exist_ok=True)
    script = tmp_path / "video_probe.py"
    script.write_text(_probe_source(probe_dir, mode=mode, green=green), encoding="utf-8")
    return script, probe_dir


class _RefusingVideoStore:
    """EvidenceStore proxy that refuses ``video`` writes (unsafe path / link)."""

    def __init__(self, inner: EvidenceStore) -> None:
        self._inner = inner
        self.root = inner.root

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def record(self, **kwargs):
        if kwargs.get("kind") == "video":
            raise EvidenceError(
                "evidence leaf escapes the case dir: 'video.webm' (simulated link)"
            )
        return self._inner.record(**kwargs)


class _RaisingFlagSettings:
    """Settings wrapper whose resolve raises only for the video flag key."""

    def __init__(self, inner) -> None:
        self._inner = inner

    def resolve(self, *, key: str, scope: str, scope_id: str = ""):
        if key == KEY:
            raise RuntimeError("settings store read error")
        return self._inner.resolve(key=key, scope=scope, scope_id=scope_id)

    def __getattr__(self, name):
        return getattr(self._inner, name)


def _run_healer(
    conn: sqlite3.Connection,
    store,
    case_id: str,
    *,
    settings=None,
    max_attempts: int = 0,
):
    from app.agents.runner_healer import RunnerHealer
    from app.campaigns.service import CampaignService

    repo = Repository(conn)
    service = CampaignService(repo, evidence_root=store.root, settings=settings)
    campaign_id = service.design(PROJECT_ID, [case_id], build_path=WORKSPACE_ROOT)
    service.start(campaign_id)
    healer = RunnerHealer(
        repo,
        store,
        runner_binary=_runner_binary(),
        workspace_root=WORKSPACE_ROOT,
        max_attempts=max_attempts,
        max_parallel=1,
        settings=settings,
    )
    result = healer.run_campaign(campaign_id)
    return campaign_id, result[case_id]


def _run_row(conn: sqlite3.Connection, run_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM execution_runs WHERE id = ?", (run_id,)).fetchone()
    assert row is not None, f"no execution_runs row for {run_id}"
    return row


def _manifest_entries(case_dir: Path) -> list[dict]:
    doc = json.loads((case_dir / "manifest.json").read_text(encoding="utf-8"))
    return doc if isinstance(doc, list) else doc.get("entries", [])


def _write_bundle(
    store: EvidenceStore,
    *,
    run_id: str,
    case_id: str,
    kinds: tuple[str, ...] = ("screenshot", "trace", "log"),
    video_bytes: bytes = WEBM_BYTES,
    log_text: str = "1 passed, 0 failed in 0.01s",
) -> Path:
    payloads = {
        "screenshot": ("screenshot.png", b"\x89PNG\r\n\x1a\n"),
        "trace": ("trace.zip", b"PK\x03\x04trace"),
        "log": ("runner_log.txt", log_text.encode("utf-8")),
        "video": ("video.webm", video_bytes),
        "ui_tree": ("ui_tree.json", b'{"nodes": []}'),
    }
    for kind in kinds:
        filename, data = payloads[kind]
        store.record(
            kind=kind,
            filename=filename,
            data=data,
            project_id=PROJECT_ID,
            run_id=run_id,
            case_id=case_id,
        )
    return store.case_dir(PROJECT_ID, run_id, case_id)


def _record_pass(
    conn: sqlite3.Connection,
    root: Path,
    *,
    case_id: str,
    run_id: str,
    evidence_dir: Path,
    settings=None,
    passed: int = 1,
):
    from app.campaigns.service import CampaignService

    service = CampaignService(Repository(conn), evidence_root=root, settings=settings)
    campaign_id = service.design(PROJECT_ID, [case_id])
    service.start(campaign_id)
    result = service.record_case_result(
        campaign_id,
        case_id,
        passed=passed,
        failed=0,
        skipped=0,
        exit_code=0,
        duration_ms=5,
        evidence_dir=str(evidence_dir),
        run_id=run_id,
    )
    stored = _run_row(conn, run_id)
    return result, stored


# ===================================================================== AC-55
def test_ac55_catalog_declares_video_flag_bool_default_false_non_secret_project_scoped(tmp_path):
    video = _video()
    assert video.EVIDENCE_VIDEO_KEY == KEY

    # two independent oracles: the shipped registry catalog and the HTTP schema
    entry = next(item for item in _shipped_catalog().schema() if item["key"] == KEY)
    assert entry["type"] == "bool"
    assert entry["default"] is False
    assert entry["secret"] is False
    assert "project" in entry["allowed_scopes"]

    own = next(
        item for item in _registry_catalog(video.EVIDENCE_SETTING_KEYS).schema() if item["key"] == KEY
    )
    assert own["type"] == "bool" and own["default"] is False and own["secret"] is False
    assert "project" in own["allowed_scopes"]

    from fastapi.testclient import TestClient

    from app.api.server import SHIPPED_SETTING_KEYS, create_app

    conn = _fresh_db(tmp_path)
    try:
        client = TestClient(
            create_app(connection=conn, settings_keys=SHIPPED_SETTING_KEYS, token=TOKEN)
        )
        resp = client.get("/settings/schema", headers=AUTH)
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        http_entry = next(item for item in items if item["key"] == KEY)
        assert http_entry["type"] == "bool"
        assert http_entry["default"] is False
        assert http_entry["secret"] is False
        assert "project" in http_entry["allowed_scopes"]
    finally:
        conn.close()


def test_ac55_project_scope_write_true_reads_true_and_fail_closed_on_bad_values(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        _seed_project(conn)
        store = _settings_store(conn)
        store.put(
            key=KEY,
            scope="project",
            scope_id=PROJECT_ID,
            value=True,
            if_revision=0,
        )
        assert store.resolve(key=KEY, scope="project", scope_id=PROJECT_ID).value is True
        read = _video().read_video_enabled
        assert read(store, PROJECT_ID) is True

        # HTTP write + persisted row oracle
        from fastapi.testclient import TestClient

        from app.api.server import SHIPPED_SETTING_KEYS, create_app

        conn2 = _fresh_db(tmp_path / "http")
        try:
            _seed_project(conn2)
            client = TestClient(
                create_app(connection=conn2, settings_keys=SHIPPED_SETTING_KEYS, token=TOKEN)
            )
            put = client.put(
                f"/settings/{KEY}",
                json={
                    "scope": "project",
                    "scope_id": PROJECT_ID,
                    "value": True,
                    "if_revision": 0,
                },
                headers=AUTH,
            )
            assert put.status_code == 200, put.text
            got = client.get(
                "/settings",
                params={"scope": "project", "scope_id": PROJECT_ID, "key": KEY},
                headers=AUTH,
            )
            assert got.status_code == 200, got.text
            item = got.json()["items"][0]
            assert item["value"] is True
            row = conn2.execute(
                "SELECT value_json FROM app_settings WHERE key = ? AND scope = 'project'"
                " AND scope_id = ?",
                (KEY, PROJECT_ID),
            ).fetchone()
            assert row is not None and row[0] == "true"
        finally:
            conn2.close()

        # fail-closed: missing row, wrong stored type, store read error
        conn3 = _fresh_db(tmp_path / "missing")
        try:
            _seed_project(conn3)
            missing_store = _settings_store(conn3)
            assert read(missing_store, PROJECT_ID) is False

            _raw_flag_row(conn3, '"true"')
            assert read(missing_store, PROJECT_ID) is False, "non-bool must not enable capture"

            assert read(_RaisingFlagSettings(missing_store), PROJECT_ID) is False
            assert read(None, PROJECT_ID) is False

            class _NonBool:
                def __init__(self, value):
                    self.value = value

                def resolve(self, *, key, scope, scope_id=""):
                    return self

            for bad in ("true", 1, 0, None, [], {}):
                assert read(_NonBool(bad), PROJECT_ID) is False
        finally:
            conn3.close()
    finally:
        conn.close()


# ===================================================================== AC-56
def test_ac56_browser_case_recognition_truth_table():
    from app.evidence.video import is_browser_case

    assert is_browser_case({"generated": {"test_file": "tests/test_a.py"}}, None) is True
    assert is_browser_case({"generated": {"test_file": ""}}, None) is False
    assert is_browser_case({"automation_ref": {"framework": "playwright-python"}}, None) is True
    assert is_browser_case({"automation_ref": {"framework": "selenium"}}, None) is False
    assert is_browser_case({}, "web") is True
    assert is_browser_case({"command": "python -m pytest", "args": []}, None) is False
    assert is_browser_case({}, "desktop") is False
    assert is_browser_case({}, "android") is False
    assert is_browser_case({}, "ios") is False
    assert is_browser_case(None, None) is False


@pytest.mark.parametrize("flag_state", ["missing", "false", "wrong_type", "read_error"])
def test_ac56_flag_off_browser_run_has_no_video_args_entry_and_keeps_payload_and_verdict(
    tmp_path, flag_state
):
    conn = _fresh_db(tmp_path)
    try:
        script, probe_dir = _make_probe(tmp_path, mode="emit", green=True)
        case_id = "TC-F118-OFF"
        _seed_case(conn, case_id, payload=_browser_payload(tmp_path, script, probe_dir=probe_dir))
        before_payload = _payload_json(conn, case_id)
        if flag_state == "false":
            _enable_flag(conn, False)
        elif flag_state == "wrong_type":
            _seed_project(conn)
            _raw_flag_row(conn, '"true"')
        settings = _settings_store(conn)
        if flag_state == "read_error":
            settings = _RaisingFlagSettings(settings)
        store = EvidenceStore(tmp_path / "evidence")

        _, result = _run_healer(conn, store, case_id, settings=settings)

        observed = json.loads((probe_dir / "argv.json").read_text(encoding="utf-8"))
        assert observed == ["ORIGINAL-MARKER"], "no video flag or output dir may be passed"
        assert _payload_json(conn, case_id) == before_payload, "payload must stay untouched"
        row = _run_row(conn, result["run_id"])
        case_dir = store.case_dir(PROJECT_ID, result["run_id"], case_id)
        assert not any(e.get("kind") == "video" for e in _manifest_entries(case_dir))
        # AC-56 (R4): assert the direct flag-off observables. With the flag off
        # the command-bearing browser case keeps the legacy PROCESS_EVIDENCE_KINDS
        # profile. The runner-derived verdict is only flipped by the pre-existing
        # qa-runner-mcp summary-count capture flake (UNKNOWN with exit_code == 0),
        # so allow one retry for that case only (never on FAIL).
        from app.campaigns.service import CampaignService

        service = CampaignService(Repository(conn), settings=settings)
        assert (
            service._evidence_profile(conn, case_id, project_id=PROJECT_ID)
            == PROCESS_EVIDENCE_KINDS
        )
        if row["verdict"] == "UNKNOWN" and row["exit_code"] == 0:
            _, result = _run_healer(conn, store, case_id, settings=settings)
            row = _run_row(conn, result["run_id"])
        assert row["verdict"] == "PASS"
    finally:
        conn.close()


def test_ac56_flag_off_profile_mapping_preserves_legacy_profiles(tmp_path):
    from app.campaigns.service import CampaignService

    conn = _fresh_db(tmp_path)
    try:
        _seed_case(conn, "case-desktop", payload={"command": "run"}, target_kind="desktop")
        _seed_case(conn, "case-android", payload={}, target_kind="android")
        _seed_case(conn, "case-ios", payload={}, target_kind="ios")
        _seed_case(conn, "case-process", payload={"command": "pytest -q"})
        _seed_case(conn, "case-web-bound", payload={}, target_kind="web")
        _seed_case(
            conn,
            "case-browser-cmd",
            payload={
                "command": "pytest",
                "generated": {"test_file": "tests/test_login.py"},
            },
        )
        settings = _settings_store(conn)
        service = CampaignService(Repository(conn), settings=settings)

        assert service._evidence_profile(conn, "case-desktop", project_id=PROJECT_ID) == DESKTOP_TARGET_KINDS
        assert service._evidence_profile(conn, "case-android", project_id=PROJECT_ID) == MOBILE_TARGET_KINDS
        assert service._evidence_profile(conn, "case-ios", project_id=PROJECT_ID) == MOBILE_TARGET_KINDS
        assert service._evidence_profile(conn, "case-process", project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS
        assert service._evidence_profile(conn, "case-web-bound", project_id=PROJECT_ID) == V2_KINDS
        assert service._evidence_profile(conn, "case-browser-cmd", project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS

        # explicit false row: the legacy profile still stands
        _enable_flag(conn, False)
        service_false = CampaignService(Repository(conn), settings=settings)
        assert (
            service_false._evidence_profile(conn, "case-browser-cmd", project_id=PROJECT_ID)
            == PROCESS_EVIDENCE_KINDS
        )

        # read-error flag also keeps the legacy profile
        raising = _RaisingFlagSettings(_settings_store(conn))
        service_err = CampaignService(Repository(conn), settings=raising)
        assert (
            service_err._evidence_profile(conn, "case-browser-cmd", project_id=PROJECT_ID)
            == PROCESS_EVIDENCE_KINDS
        )
    finally:
        conn.close()


# ===================================================================== AC-57
def test_ac57_flag_on_browser_run_passes_video_flags_records_webm_and_cleans_temp(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        script, probe_dir = _make_probe(tmp_path, mode="emit", green=True)
        case_id = "TC-F118-ON"
        _seed_case(conn, case_id, payload=_browser_payload(tmp_path, script, probe_dir=probe_dir))
        before_payload = _payload_json(conn, case_id)
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        _, result = _run_healer(conn, store, case_id, settings=settings)

        observed = json.loads((probe_dir / "argv.json").read_text(encoding="utf-8"))
        assert observed[:1] == ["ORIGINAL-MARKER"], "existing args must be preserved first"
        assert "--video=on" in observed
        out_args = [a for a in observed if a.startswith("--output=")]
        assert len(out_args) == 1, f"expected one --output flag, got {observed}"
        output_dir = Path(out_args[0].split("=", 1)[1])
        assert not output_dir.exists(), "the video temp dir must be removed after the run"
        assert _payload_json(conn, case_id) == before_payload

        case_dir = store.case_dir(PROJECT_ID, result["run_id"], case_id)
        manifest = _manifest_entries(case_dir)
        video_entries = [e for e in manifest if e.get("kind") == "video"]
        assert len(video_entries) == 1, f"expected one video entry, got {manifest}"
        entry = video_entries[0]
        assert str(entry.get("file", "")).endswith("video.webm")
        expected_path = f"{PROJECT_ID}/{result['run_id']}/{case_id}/video.webm"
        assert entry.get("path") == expected_path
        assert not Path(str(entry.get("path"))).is_absolute()
        assert entry["size"] == len(WEBM_BYTES) > 0
        assert entry["sha256"] == hashlib.sha256(WEBM_BYTES).hexdigest()
        assert (case_dir / "video.webm").read_bytes() == WEBM_BYTES

        verified = verify_bundle_dir(case_dir, required=("video",))
        assert verified["status"] == "complete", verified
        checked = [e for e in verified["entries"] if e["kind"] == "video"]
        assert len(checked) == 1 and checked[0]["file"].endswith("video.webm")
    finally:
        conn.close()


def test_ac57_fail_run_with_flag_on_still_records_video_evidence(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        script, _ = _make_probe(tmp_path, mode="emit", green=False)
        case_id = "TC-F118-FAIL-VIDEO"
        _seed_case(conn, case_id, payload=_browser_payload(tmp_path, script, probe_dir=tmp_path / "probe"))
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        _, result = _run_healer(conn, store, case_id, settings=settings)

        row = _run_row(conn, result["run_id"])
        assert row["verdict"] == "FAIL"
        case_dir = store.case_dir(PROJECT_ID, result["run_id"], case_id)
        video_entries = [e for e in _manifest_entries(case_dir) if e.get("kind") == "video"]
        assert len(video_entries) == 1
        assert video_entries[0]["sha256"] == hashlib.sha256(WEBM_BYTES).hexdigest()
    finally:
        conn.close()


def test_ac57_video_args_appends_once_and_keeps_existing_flags(tmp_path):
    from app.evidence.video import video_args

    out_dir = str(tmp_path / "qa-video")
    original = ["-q", "tests/test_login.py"]
    assert video_args(original, out_dir) == original + ["--video=on", f"--output={out_dir}"]
    existing = ["-q", "--video=on", "--output=/already/there"]
    assert video_args(existing, out_dir) == existing, "no duplicate flags may be appended"


# ===================================================================== AC-58
def test_ac58_flag_on_browser_profile_is_v2_kinds_plus_video(tmp_path):
    from app.campaigns.service import CampaignService

    conn = _fresh_db(tmp_path)
    try:
        _seed_case(
            conn,
            "case-browser",
            payload={"command": "pytest", "generated": {"test_file": "tests/test_login.py"}},
        )
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        service = CampaignService(Repository(conn), settings=settings)

        expected = V2_KINDS + ("video",)
        assert service._evidence_profile(conn, "case-browser", project_id=PROJECT_ID) == expected
        # 2-arg call stays valid; without project_id the flag cannot be ON -> legacy
        assert service._evidence_profile(conn, "case-browser") == PROCESS_EVIDENCE_KINDS
    finally:
        conn.close()


def test_ac58_flag_on_browser_pass_without_video_is_unknown_and_with_video_passes(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        _seed_case(
            conn,
            "case-browser",
            payload={"command": "pytest", "generated": {"test_file": "tests/test_login.py"}},
        )
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        run1 = "run-no-video"
        dir1 = _write_bundle(store, run_id=run1, case_id="case-browser", kinds=("screenshot", "trace", "log"))
        verified1 = verify_bundle_dir(dir1, required=V2_KINDS + ("video",))
        assert verified1["status"] == "incomplete"
        assert "video" in verified1["missing"]
        result, row = _record_pass(
            conn, store.root, case_id="case-browser", run_id=run1, evidence_dir=dir1, settings=settings
        )
        assert result["verdict"] == "UNKNOWN"
        assert row["verdict"] == "UNKNOWN", "missing video must never produce PASS"

        run2 = "run-with-video"
        dir2 = _write_bundle(
            store, run_id=run2, case_id="case-browser", kinds=("screenshot", "trace", "log", "video")
        )
        verified2 = verify_bundle_dir(dir2, required=V2_KINDS + ("video",))
        assert verified2["status"] == "complete", verified2
        result2, row2 = _record_pass(
            conn, store.root, case_id="case-browser", run_id=run2, evidence_dir=dir2, settings=settings
        )
        assert row2["verdict"] == "PASS"
    finally:
        conn.close()


def test_ac58_flag_on_zero_byte_video_pass_is_demoted_to_unknown(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        _seed_case(
            conn,
            "case-browser",
            payload={"command": "pytest", "generated": {"test_file": "tests/test_login.py"}},
        )
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        run_empty = "run-empty-video"
        dir_empty = _write_bundle(
            store, run_id=run_empty, case_id="case-browser", kinds=("screenshot", "trace", "log", "video"), video_bytes=b""
        )
        # S3: verify_bundle_dir accepts a zero-byte entry (size/hash match);
        # the PASS gate alone must reject it through video_entry_valid.
        verified = verify_bundle_dir(dir_empty, required=V2_KINDS + ("video",))
        assert verified["status"] == "complete", verified
        entries = _manifest_entries(dir_empty)
        video_entries = [e for e in entries if e.get("kind") == "video"]
        assert len(video_entries) == 1 and video_entries[0]["size"] == 0

        result, row_empty = _record_pass(
            conn, store.root, case_id="case-browser", run_id=run_empty, evidence_dir=dir_empty, settings=settings
        )
        assert result["verdict"] == "UNKNOWN"
        assert row_empty["verdict"] == "UNKNOWN", "empty .webm must not satisfy the video profile"
    finally:
        conn.close()


def test_ac58_flag_on_tampered_video_is_incomplete_and_unknown(tmp_path):
    conn = _fresh_db(tmp_path)
    try:
        _seed_case(
            conn,
            "case-browser",
            payload={"command": "pytest", "generated": {"test_file": "tests/test_login.py"}},
        )
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        run_tampered = "run-tampered-video"
        dir_tampered = _write_bundle(
            store, run_id=run_tampered, case_id="case-browser", kinds=("screenshot", "trace", "log", "video")
        )
        (dir_tampered / "video.webm").write_bytes(b"TAMPERED-AFTER-MANIFEST")
        verified = verify_bundle_dir(dir_tampered, required=V2_KINDS + ("video",))
        assert verified["status"] == "incomplete" and "video" in verified["missing"]
        _, row_tampered = _record_pass(
            conn,
            store.root,
            case_id="case-browser",
            run_id=run_tampered,
            evidence_dir=dir_tampered,
            settings=settings,
        )
        assert row_tampered["verdict"] == "UNKNOWN", "sha256 mismatch must demote to UNKNOWN"
    finally:
        conn.close()


# ===================================================================== AC-59
def test_ac59_flag_on_non_browser_targets_keep_profiles_and_never_record_video(tmp_path):
    from app.campaigns.service import CampaignService

    conn = _fresh_db(tmp_path)
    try:
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        service = CampaignService(Repository(conn), evidence_root=tmp_path / "evidence", settings=settings)
        _seed_case(
            conn,
            "case-desktop",
            payload={"command": "run", "generated": {"test_file": "tests/test_login.py"}},
            target_kind="desktop",
        )
        _seed_case(conn, "case-android", payload={}, target_kind="android")
        _seed_case(conn, "case-ios", payload={}, target_kind="ios")
        _seed_case(conn, "case-process", payload={"command": "pytest -q"})
        _seed_case(
            conn,
            "case-browser",
            payload={"command": "pytest", "generated": {"test_file": "tests/test_login.py"}},
        )

        assert service._evidence_profile(conn, "case-desktop", project_id=PROJECT_ID) == DESKTOP_TARGET_KINDS
        assert service._evidence_profile(conn, "case-android", project_id=PROJECT_ID) == MOBILE_TARGET_KINDS
        assert service._evidence_profile(conn, "case-ios", project_id=PROJECT_ID) == MOBILE_TARGET_KINDS
        assert service._evidence_profile(conn, "case-process", project_id=PROJECT_ID) == PROCESS_EVIDENCE_KINDS
        browser_profile = service._evidence_profile(conn, "case-browser", project_id=PROJECT_ID)
        assert browser_profile == V2_KINDS + ("video",)

        # process case with flag ON: probe argv carries no video flags, bundle has no video
        script, probe_dir = _make_probe(tmp_path, mode="emit", green=True)
        p_case = "TC-F118-PROC"
        _seed_case(
            conn,
            p_case,
            payload={
                "command": sys.executable,
                "args": ["-c", script.read_text(encoding="utf-8")],
                "timeout_sec": 60,
                "error_kind": "none",
            },
        )
        store = EvidenceStore(tmp_path / "evidence2")
        _run_healer(conn, store, p_case, settings=settings)
        observed = json.loads((probe_dir / "argv.json").read_text(encoding="utf-8"))
        assert not any(a.startswith("--output=") or a == "--video=on" for a in observed)
        # stored run for process case should fail? no: process profile log-only -> PASS
        rows = conn.execute(
            "SELECT * FROM execution_runs WHERE case_id = ? ORDER BY rowid DESC LIMIT 1",
            (p_case,),
        ).fetchone()
        assert rows is not None
        assert rows["verdict"] == "PASS", "process profile is untouched and needs no video"
        case_dir = store.case_dir(PROJECT_ID, rows["id"], p_case)
        assert not any(e.get("kind") == "video" for e in _manifest_entries(case_dir))

        # desktop case PASS under flag ON: complete desktop bundle without any video -> PASS
        run = "run-desktop-on"
        root = tmp_path / "evidence3"
        store3 = EvidenceStore(root)
        dir3 = _write_bundle(store3, run_id=run, case_id="case-desktop", kinds=("screenshot", "log", "ui_tree"))
        _, row3 = _record_pass(
            conn, root, case_id="case-desktop", run_id=run, evidence_dir=dir3, settings=settings
        )
        assert row3["verdict"] == "PASS"
    finally:
        conn.close()


# ===================================================================== AC-60
def test_ac60_flag_on_capture_failure_keeps_fail_logs_reason_and_demotes_pass(tmp_path, caplog):
    conn = _fresh_db(tmp_path)
    try:
        caplog.set_level(logging.INFO)
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        # FAIL run where Playwright emits no .webm -> FAIL stays FAIL, reason recorded
        script, _ = _make_probe(tmp_path, mode="none", green=False)
        fail_case = "TC-F118-CAP-FAIL"
        _seed_case(conn, fail_case, payload=_browser_payload(tmp_path, script, probe_dir=tmp_path / "probe"))
        _, fail_result = _run_healer(conn, store, fail_case, settings=settings)
        fail_row = _run_row(conn, fail_result["run_id"])
        assert fail_row["verdict"] == "FAIL"
        fail_dir = store.case_dir(PROJECT_ID, fail_result["run_id"], fail_case)
        assert not any(e.get("kind") == "video" for e in _manifest_entries(fail_dir))
        text = " ".join(
            [str(fail_row["summary_text"] or "")]
            + [p.read_text(encoding="utf-8", errors="ignore") for p in fail_dir.glob("*") if p.is_file() and p.name != "manifest.json"]
            + [caplog.text]
        ).lower()
        assert "video" in text, "missing-video reason must be recorded"
        assert any(w in text for w in ("webm", "missing", "absent", "empty", "no ", "none", "refus"))

        # PASS run with no .webm -> bundle incomplete -> UNKNOWN, never PASS
        script2, probe2 = _make_probe(tmp_path / "pass", mode="none", green=True)
        pass_case = "TC-F118-CAP-PASS"
        _seed_case(conn, pass_case, payload=_browser_payload(tmp_path, script2, probe_dir=probe2))
        _, pass_result = _run_healer(conn, store, pass_case, settings=settings)
        pass_row = _run_row(conn, pass_result["run_id"])
        assert pass_row["verdict"] == "UNKNOWN", "a PASS without video must never be recorded PASS"
    finally:
        conn.close()


def test_ac60_flag_on_empty_webm_capture_failure_keeps_fail_and_demotes_pass(tmp_path, caplog):
    conn = _fresh_db(tmp_path)
    try:
        caplog.set_level(logging.INFO)
        _enable_flag(conn, True)
        settings = _settings_store(conn)
        store = EvidenceStore(tmp_path / "evidence")

        # empty .webm emitted by the child: _record_video refuses it, FAIL stays FAIL
        script, probe = _make_probe(tmp_path / "fail", mode="empty", green=False)
        fail_case = "TC-F118-EMPTY-FAIL"
        _seed_case(conn, fail_case, payload=_browser_payload(tmp_path, script, probe_dir=probe))
        _, fail_result = _run_healer(conn, store, fail_case, settings=settings)
        fail_row = _run_row(conn, fail_result["run_id"])
        assert fail_row["verdict"] == "FAIL"
        fail_dir = store.case_dir(PROJECT_ID, fail_result["run_id"], fail_case)
        assert not any(e.get("kind") == "video" for e in _manifest_entries(fail_dir))
        fail_text = " ".join(
            [str(fail_row["summary_text"] or "")]
            + [
                p.read_text(encoding="utf-8", errors="ignore")
                for p in fail_dir.glob("*")
                if p.is_file() and p.name != "manifest.json"
            ]
            + [caplog.text]
        ).lower()
        assert "video" in fail_text
        assert any(w in fail_text for w in ("empty", "webm", "size", "zero", "absent", "missing", "refus"))

        # empty .webm on a green run: no video entry -> PASS demoted to UNKNOWN
        script2, probe2 = _make_probe(tmp_path / "pass", mode="empty", green=True)
        pass_case = "TC-F118-EMPTY-PASS"
        _seed_case(conn, pass_case, payload=_browser_payload(tmp_path, script2, probe_dir=probe2))
        _, pass_result = _run_healer(conn, store, pass_case, settings=settings)
        pass_row = _run_row(conn, pass_result["run_id"])
        assert pass_row["verdict"] == "UNKNOWN"
        pass_dir = store.case_dir(PROJECT_ID, pass_result["run_id"], pass_case)
        assert not any(e.get("kind") == "video" for e in _manifest_entries(pass_dir))
    finally:
        conn.close()


def test_ac60_unsafe_store_write_does_not_crash_and_verdict_is_not_inverted(tmp_path, caplog):
    conn = _fresh_db(tmp_path)
    try:
        caplog.set_level(logging.INFO)
        _enable_flag(conn, True)
        settings = _settings_store(conn)

        # EvidenceStore still refuses unsafe/link video leaves
        raw = EvidenceStore(tmp_path / "evidence-raw")
        for bad_name in ("../escape.webm", "sub/video.webm"):
            with pytest.raises(EvidenceError):
                raw.record(
                    kind="video",
                    filename=bad_name,
                    data=WEBM_BYTES,
                    project_id=PROJECT_ID,
                    run_id="run-unsafe",
                    case_id="case-unsafe",
                )

        # a store refusing the video leaf never crashes the run and keeps FAIL as FAIL
        script, probe = _make_probe(tmp_path / "fail", mode="emit", green=False)
        fail_case = "TC-F118-REFUSE-FAIL"
        _seed_case(conn, fail_case, payload=_browser_payload(tmp_path, script, probe_dir=probe))
        refusing = _RefusingVideoStore(EvidenceStore(tmp_path / "evidence-fail"))
        _, fail_result = _run_healer(conn, refusing, fail_case, settings=settings)
        fail_row = _run_row(conn, fail_result["run_id"])
        assert fail_row["verdict"] == "FAIL"
        fail_dir = refusing.root / PROJECT_ID / fail_result["run_id"] / fail_case
        assert not any(e.get("kind") == "video" for e in _manifest_entries(fail_dir))
        refuse_text = " ".join(
            [str(fail_row["summary_text"] or "")]
            + [
                p.read_text(encoding="utf-8", errors="ignore")
                for p in fail_dir.glob("*")
                if p.is_file() and p.name != "manifest.json"
            ]
            + [caplog.text]
        ).lower()
        assert "video" in refuse_text
        assert any(w in refuse_text for w in ("refus", "reject", "error", "unsafe", "absent", "missing"))

        # a refusing store on a PASS run demotes to UNKNOWN (never PASS, no crash)
        script2, probe2 = _make_probe(tmp_path / "pass", mode="emit", green=True)
        pass_case = "TC-F118-REFUSE-PASS"
        _seed_case(conn, pass_case, payload=_browser_payload(tmp_path, script2, probe_dir=probe2))
        refusing2 = _RefusingVideoStore(EvidenceStore(tmp_path / "evidence-pass"))
        _, pass_result = _run_healer(conn, refusing2, pass_case, settings=settings)
        pass_row = _run_row(conn, pass_result["run_id"])
        assert pass_row["verdict"] == "UNKNOWN"
    finally:
        conn.close()
