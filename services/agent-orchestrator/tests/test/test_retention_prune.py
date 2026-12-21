"""F-103 acceptance oracles — evidence/DB retention prune CLI (AC-5..AC-9).

Wave 1, authored from ``ba/00-lean-spec.md`` (AC-5..AC-9, OD-2/OD-3/OD-4, BR-4)
and the F-103 feature brief before the implementation lands.

Pinned seams (OD-2/OD-3, to be aligned by the design plan):
- CLI: ``qa-studio maintenance prune [--dry-run|--apply] [--vacuum] [--json]``
  invoked in-process through ``app.cli.__main__``;
- env: ``QA_DB_PATH`` (database) and ``QA_EVIDENCE_ROOT`` / ``AI_QA_EVIDENCE_ROOT``
  (evidence root; layout ``<root>/<project_id>/<run_id>/...``);
- settings keys: ``storage.retention.days`` and
  ``storage.retention.max_bundles_per_project`` (int, default 0 = off, minimum 0,
  non-secret) exported as ``STORAGE_SETTING_KEYS`` and merged into the shipped catalog;
- JSON keys: ``mode``, ``days``, ``max_bundles_per_project``, ``candidates``,
  ``deleted`` (int count), ``bytes_freed`` (int), ``skipped`` (list of
  ``{project_id, run_id, reason}``); reasons ``running_campaign``,
  ``latest_pass``, ``no_run_record``, ``invalid_layout``, ``invalid_timestamp``;
  usage errors typed as ``{"error": {"code", "message"}}`` with exit 2, and a
  campaigns read error other than "no such table" refuses prune (exit 2
  ``maintenance_error``) before any deletion (fail-closed, R1/B1);
- opt-in ``--vacuum`` runs ``VACUUM`` then ``ANALYZE`` only with ``--apply``.

Deterministic and offline: temp SQLite + temp evidence trees, stdlib + pytest,
no network, no sleeps.
"""
from __future__ import annotations

import importlib
import json
import os
import re
import runpy
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

PROJECT_ID = "P-M031"
DAYS_KEY = "storage.retention.days"
MAX_KEY = "storage.retention.max_bundles_per_project"
STAMP = "2026-01-01T00:00:00Z"
EXPECTED_JSON_KEYS = {
    "mode",
    "days",
    "max_bundles_per_project",
    "candidates",
    "deleted",
    "bytes_freed",
    "skipped",
}
REAL_SQLITE_CONNECT = sqlite3.connect


# ---------------------------------------------------------------- key discovery

_KEY_MODULE_CANDIDATES = (
    "app.settings.registry",
    "app.storage.retention",
    "app.evidence.retention",
    "app.evidence.store",
)


def _storage_keys() -> tuple[Any, ...]:
    for module_name in _KEY_MODULE_CANDIDATES:
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        keys = getattr(module, "STORAGE_SETTING_KEYS", None)
        if keys is not None:
            return tuple(keys)
    pytest.fail(
        "no module exposes STORAGE_SETTING_KEYS (looked in "
        f"{_KEY_MODULE_CANDIDATES}); F-103 names that constant for {DAYS_KEY!r} and {MAX_KEY!r}",
        pytrace=False,
    )


def _storage_key_specs() -> dict[str, Any]:
    return {spec.key: spec for spec in _storage_keys()}


def _shipped_keys() -> dict[str, Any] | None:
    for module_name in ("app.api.server", "app.settings.registry", "app.settings.shipped"):
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        shipped = getattr(module, "SHIPPED_SETTING_KEYS", None)
        if shipped is not None:
            return {spec.key: spec for spec in shipped}
    return None


# ---------------------------------------------------------------- DB helpers


def _make_db(tmp_path: Path, name: str = "qa.sqlite") -> Path:
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    path = tmp_path / name
    conn = open_connection(path)
    initialize_schema(conn)
    migrate(conn)
    conn.close()
    return path


def _connect(path: Path) -> sqlite3.Connection:
    # app.api.create_app(connection=...) drives the Repository single-writer
    # thread, so a fixture connection shared with TestClient must allow that.
    conn = REAL_SQLITE_CONNECT(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _seed_project(conn: sqlite3.Connection, project_id: str = PROJECT_ID) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at) VALUES (?,?,?,?)",
        (project_id, project_id, STAMP, STAMP),
    )


def _seed_case(conn: sqlite3.Connection, case_id: str) -> None:
    story_id = f"ST-{case_id}"
    scenario_id = f"SC-{case_id}"
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES (?,?,?,?,?)",
        (story_id, PROJECT_ID, story_id, case_id, STAMP),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES (?,?,?,?,?)",
        (scenario_id, story_id, scenario_id, case_id, STAMP),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type,"
        " priority, payload_json, updated_at) VALUES (?,?,?,?,?,?,?,?)",
        (case_id, scenario_id, case_id, case_id, "functional", "Medium", "{}", STAMP),
    )


def _seed_campaign(conn: sqlite3.Connection, campaign_id: str, status: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO campaigns (id, project_id, build_identity, case_set_hash,"
        " status, created_at) VALUES (?,?,?,?,?,?)",
        (campaign_id, PROJECT_ID, "caller_supplied", f"hash-{campaign_id}", status, STAMP),
    )


def _seed_run(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    case_id: str,
    ago_days: float,
    verdict: str = "FAIL",
    campaign_id: str | None = None,
) -> None:
    _seed_case(conn, case_id)
    created_at = (datetime.now(timezone.utc) - timedelta(days=ago_days)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status,"
        " exit_code, duration_ms, created_at, campaign_id, verdict)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            run_id,
            PROJECT_ID,
            case_id,
            "playwright",
            "PASS" if verdict == "PASS" else "FAIL",
            0 if verdict == "PASS" else 1,
            10,
            created_at,
            campaign_id,
            verdict,
        ),
    )


def _seed(conn: sqlite3.Connection, *statements: Any) -> None:
    conn.commit()


# ---------------------------------------------------------------- evidence helpers


def _write_evidence(root: Path, run_id: str, files: dict[str, bytes], project_id: str = PROJECT_ID) -> Path:
    base = root / project_id / run_id
    for relative, data in files.items():
        target = base / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return base


def _dir_bytes(path: Path) -> int:
    return sum(child.stat().st_size for child in path.rglob("*") if child.is_file())


# ---------------------------------------------------------------- CLI / settings helpers


def _run_cli(
    argv: list[str],
    *,
    db_path: Path,
    evidence_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> tuple[int, str, str]:
    monkeypatch.setenv("QA_DB_PATH", str(db_path))
    monkeypatch.setenv("QA_EVIDENCE_ROOT", str(evidence_root))
    monkeypatch.delenv("AI_QA_EVIDENCE_ROOT", raising=False)
    monkeypatch.setattr(sys, "argv", ["qa-studio", *argv])
    code = 0
    try:
        runpy.run_module("app.cli.__main__", run_name="__main__", alter_sys=True)
    except SystemExit as exc:
        raw = exc.code
        code = raw if isinstance(raw, int) else (0 if raw is None else 1)
    out, err = capsys.readouterr()
    return code, out, err


def _json_stdout(out: str) -> dict[str, Any]:
    text = out.strip()
    assert text, "CLI printed nothing on stdout"
    assert "Traceback" not in text, f"CLI printed a traceback: {text[:300]!r}"
    try:
        payload = json.loads(text)
    except ValueError as exc:
        raise AssertionError(
            f"stdout must be exactly one JSON object: {text[:400]!r} ({exc})"
        ) from None
    assert isinstance(payload, dict), f"stdout JSON is not an object: {payload!r}"
    return payload


def _app_client(conn: sqlite3.Connection) -> Any:
    from fastapi.testclient import TestClient

    from app.api.server import create_app

    app = create_app(connection=conn, settings_keys=_storage_keys())
    return TestClient(app)


def _put_setting(client: Any, revisions: dict[str, int], key: str, value: Any) -> Any:
    response = client.put(
        f"/settings/{key}",
        json={
            "value": value,
            "scope": "global",
            "scope_id": "",
            "if_revision": revisions.get(key, 0),
        },
    )
    if response.status_code == 200:
        revision = _read_revision(client, response)
        assert revision is not None, f"PUT /settings/{key} returned no revision: {response.text}"
        revisions[key] = revision
    return response


def _read_revision(client: Any, response: Any) -> int | None:
    try:
        body = response.json()
    except ValueError:
        return None
    if isinstance(body, dict) and "revision" in body:
        return int(body["revision"])
    item = client.get(
        "/settings", params={"key": response.request.url.path.rsplit("/", 1)[-1], "scope": "global", "scope_id": ""}
    ).json()["items"][0]
    if "revision" in item:
        return int(item["revision"])
    return None


def _set_retention(conn: sqlite3.Connection, days: int | None, max_bundles: int | None) -> None:
    client = _app_client(conn)
    revisions: dict[str, int] = {}
    if days is not None:
        response = _put_setting(client, revisions, DAYS_KEY, days)
        assert response.status_code == 200, f"PUT {DAYS_KEY}={days} -> {response.status_code}: {response.text}"
    if max_bundles is not None:
        response = _put_setting(client, revisions, MAX_KEY, max_bundles)
        assert response.status_code == 200, (
            f"PUT {MAX_KEY}={max_bundles} -> {response.status_code}: {response.text}"
        )


def _candidate_ids(payload: dict[str, Any]) -> list[str]:
    items = payload.get("candidates")
    assert isinstance(items, list), f"candidates must be a list: {payload!r}"
    ids: list[str] = []
    for item in items:
        if isinstance(item, str):
            ids.append(item)
        elif isinstance(item, dict):
            value = item.get("run_id") or item.get("id")
            assert value, f"candidate lacks run_id: {item!r}"
            ids.append(str(value))
        else:
            raise AssertionError(f"unexpected candidate item: {item!r}")
    return ids


def _skipped_reasons(payload: dict[str, Any], run_id: str) -> list[str]:
    skipped = payload.get("skipped", [])
    assert isinstance(skipped, list), f"skipped must be a list: {payload!r}"
    reasons: list[str] = []
    for item in skipped:
        if isinstance(item, dict):
            ident = item.get("run_id") or item.get("id")
            if ident == run_id:
                reasons.append(str(item.get("reason", "")).strip().lower())
    return reasons


def _assert_payload_shape(payload: dict[str, Any]) -> None:
    missing = sorted(EXPECTED_JSON_KEYS - set(payload))
    assert not missing, f"prune JSON misses keys {missing}; got {sorted(payload)}"
    assert isinstance(payload["candidates"], list)
    assert isinstance(payload["skipped"], list)
    assert isinstance(payload["deleted"], int), (
        f"deleted must be an integer count (0 on dry-run); got {payload['deleted']!r}"
    )
    assert isinstance(payload["bytes_freed"], int)
    assert isinstance(payload["days"], int)
    assert isinstance(payload["max_bundles_per_project"], int)


def _run_ids(db_path: Path) -> list[str]:
    conn = _connect(db_path)
    try:
        return [row["id"] for row in conn.execute("SELECT id FROM execution_runs ORDER BY id")]
    finally:
        conn.close()


# ------------------------------------------------------------------- AC-5


def test_f103_ac5_dry_run_reports_old_runs_and_apply_deletes_only_them_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_run(conn, "RUN-OLD-1", case_id="TC-O1", ago_days=10)
        _seed_run(conn, "RUN-OLD-2", case_id="TC-O2", ago_days=11)
        _seed_run(conn, "RUN-OLD-3", case_id="TC-O3", ago_days=12)
        _seed_run(conn, "RUN-NEW-1", case_id="TC-N1", ago_days=1)
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()

    old_dirs = {
        run_id: _write_evidence(
            evidence_root, run_id, {"manifest.json": b"{}", f"{run_id}.log": b"x" * (100 + index * 100)}
        )
        for index, run_id in enumerate(("RUN-OLD-1", "RUN-OLD-2", "RUN-OLD-3"))
    }
    new_dir = _write_evidence(evidence_root, "RUN-NEW-1", {"manifest.json": b"{}"})
    expected_bytes = sum(_dir_bytes(path) for path in old_dirs.values())

    code, out, err = _run_cli(
        ["maintenance", "prune", "--dry-run", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"dry-run must exit 0; rc={code} stdout={out!r} stderr={err!r}"
    dry = _json_stdout(out)
    _assert_payload_shape(dry)
    assert dry["mode"] == "dry-run"
    assert dry["days"] == 7 and dry["max_bundles_per_project"] == 0
    assert sorted(_candidate_ids(dry)) == ["RUN-OLD-1", "RUN-OLD-2", "RUN-OLD-3"]
    assert dry["deleted"] == 0, dry
    assert dry["bytes_freed"] == expected_bytes, (
        f"dry-run bytes_freed must equal the real candidate bytes {expected_bytes}; got {dry['bytes_freed']}"
    )
    for run_id, path in old_dirs.items():
        assert path.exists(), f"dry-run deleted {run_id}"
    assert new_dir.exists()
    assert _run_ids(db_path) == ["RUN-NEW-1", "RUN-OLD-1", "RUN-OLD-2", "RUN-OLD-3"]

    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"apply must exit 0; rc={code} stdout={out!r} stderr={err!r}"
    applied = _json_stdout(out)
    _assert_payload_shape(applied)
    assert applied["mode"] == "apply"
    assert sorted(_candidate_ids(applied)) == ["RUN-OLD-1", "RUN-OLD-2", "RUN-OLD-3"]
    assert applied["deleted"] == 3, applied
    assert applied["bytes_freed"] == expected_bytes, applied
    for run_id, path in old_dirs.items():
        assert not path.exists(), f"apply left old evidence dir {run_id}"
    assert new_dir.exists(), "apply deleted the recent run"
    assert _run_ids(db_path) == ["RUN-NEW-1", "RUN-OLD-1", "RUN-OLD-2", "RUN-OLD-3"], (
        "prune must not delete execution_runs rows"
    )

    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0
    again = _json_stdout(out)
    _assert_payload_shape(again)
    assert again["deleted"] == 0 and again["bytes_freed"] == 0, again
    assert _candidate_ids(again) == [], again
    assert new_dir.exists()


# ------------------------------------------------------------------- AC-6


def test_f103_ac6_protects_running_campaign_latest_pass_and_skips_orphan_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_campaign(conn, "CAMP-RUNNING", "running")
        _seed_campaign(conn, "CAMP-DONE", "completed")

        # case TC-A: old FAIL (deletable), latest PASS (protected), recent FAIL (kept by age)
        _seed_run(conn, "RUN-A-OLD-FAIL", case_id="TC-A", ago_days=30, verdict="FAIL")
        _seed_run(conn, "RUN-A-LATEST-PASS", case_id="TC-A", ago_days=12, verdict="PASS")
        _seed_run(conn, "RUN-A-NEWER-FAIL", case_id="TC-A", ago_days=2, verdict="FAIL")
        # case TC-B: older PASS is not latest (deletable); newer PASS is latest (protected)
        _seed_run(conn, "RUN-B-OLDEST-PASS", case_id="TC-B", ago_days=25, verdict="PASS")
        _seed_run(conn, "RUN-B-NEWER-PASS", case_id="TC-B", ago_days=15, verdict="PASS")
        # case TC-C: run inside a running campaign (protected); completed campaign (deletable)
        _seed_run(
            conn, "RUN-C-RUNNING", case_id="TC-C", ago_days=20, verdict="FAIL",
            campaign_id="CAMP-RUNNING",
        )
        _seed_run(
            conn, "RUN-C-OLD-COMPLETED", case_id="TC-C", ago_days=18, verdict="FAIL",
            campaign_id="CAMP-DONE",
        )
        # case TC-D: plain old FAIL without a PASS anywhere -> deletable
        _seed_run(conn, "RUN-D-FAIL", case_id="TC-D", ago_days=15, verdict="FAIL")
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()

    all_runs = (
        "RUN-A-OLD-FAIL",
        "RUN-A-LATEST-PASS",
        "RUN-A-NEWER-FAIL",
        "RUN-B-OLDEST-PASS",
        "RUN-B-NEWER-PASS",
        "RUN-C-RUNNING",
        "RUN-C-OLD-COMPLETED",
        "RUN-D-FAIL",
    )
    dirs = {
        run_id: _write_evidence(evidence_root, run_id, {"manifest.json": f'{{"run":"{run_id}"}}'.encode()})
        for run_id in all_runs
    }
    orphan_dir = _write_evidence(evidence_root, "RUN-ORPHAN", {"manifest.json": b"{}"})
    before_rows = _run_ids(db_path)

    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"apply must exit 0; rc={code} stdout={out!r} stderr={err!r}"
    payload = _json_stdout(out)
    _assert_payload_shape(payload)

    kept = (
        "RUN-A-LATEST-PASS",
        "RUN-A-NEWER-FAIL",
        "RUN-B-NEWER-PASS",
        "RUN-C-RUNNING",
    )
    deleted = (
        "RUN-A-OLD-FAIL",
        "RUN-B-OLDEST-PASS",
        "RUN-C-OLD-COMPLETED",
        "RUN-D-FAIL",
    )
    for run_id in kept:
        assert dirs[run_id].exists(), f"prune deleted protected/young run {run_id}"
    assert orphan_dir.exists(), "prune deleted an evidence dir with no execution_runs row"
    for run_id in deleted:
        assert not dirs[run_id].exists(), f"prune failed to delete expired run {run_id}"
    assert sorted(_candidate_ids(payload)) == sorted(deleted), payload
    assert payload["deleted"] == len(deleted), payload

    assert "latest_pass" in _skipped_reasons(payload, "RUN-A-LATEST-PASS"), payload
    assert "latest_pass" in _skipped_reasons(payload, "RUN-B-NEWER-PASS"), payload
    assert "running_campaign" in _skipped_reasons(payload, "RUN-C-RUNNING"), payload
    assert "no_run_record" in _skipped_reasons(payload, "RUN-ORPHAN"), payload

    assert _run_ids(db_path) == before_rows, "prune must never delete execution_runs rows"


# ------------------------------------------------------------------- AC-7


def test_f103_ac7_zero_or_missing_settings_noop_and_invalid_values_are_422(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    specs = _storage_key_specs()
    assert set(specs) >= {DAYS_KEY, MAX_KEY}, (
        f"STORAGE_SETTING_KEYS must declare {DAYS_KEY!r} and {MAX_KEY!r}; got {sorted(specs)}"
    )
    for key in (DAYS_KEY, MAX_KEY):
        spec = specs[key]
        assert spec.type == "int", f"{key} must be type int; got {spec.type!r}"
        assert spec.default == 0, f"{key} default must be 0 (off); got {spec.default!r}"
        assert spec.secret is False, f"{key} must be non-secret"
    shipped = _shipped_keys()
    if shipped is not None:
        assert {DAYS_KEY, MAX_KEY} <= set(shipped), (
            f"storage keys must be merged into SHIPPED_SETTING_KEYS; missing "
            f"{sorted({DAYS_KEY, MAX_KEY} - set(shipped))}"
        )

    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_run(conn, "RUN-OLD", case_id="TC-1", ago_days=15)
        conn.commit()
    finally:
        conn.close()
    old_dir = _write_evidence(evidence_root, "RUN-OLD", {"a.log": b"z" * 64})

    # (a) no settings row at all -> both thresholds default to 0/off -> no-op.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"no-settings prune must exit 0; rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    _assert_payload_shape(payload)
    assert payload["days"] == 0 and payload["max_bundles_per_project"] == 0, payload
    assert payload["deleted"] == 0 and payload["bytes_freed"] == 0, payload
    assert _candidate_ids(payload) == [], payload
    assert old_dir.exists()

    # (b) explicit 0/0 settings -> still a no-op.
    conn = _connect(db_path)
    try:
        _set_retention(conn, 0, 0)
    finally:
        conn.close()
    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0
    payload = _json_stdout(out)
    assert payload["deleted"] == 0 and payload["bytes_freed"] == 0, payload
    assert old_dir.exists()

    # (c) invalid writes: negative / wrong type -> 422, zero rows + zero audit rows.
    conn = _connect(db_path)
    try:
        client = _app_client(conn)
        revisions: dict[str, int] = {}
        for key, bad_value in ((DAYS_KEY, -1), (DAYS_KEY, "seven"), (MAX_KEY, -5), (MAX_KEY, "lots")):
            before_settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
            before_audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
            response = _put_setting(client, revisions, key, bad_value)
            assert response.status_code == 422, (
                f"PUT {key}={bad_value!r} must be rejected with 422; got "
                f"{response.status_code}: {response.text}"
            )
            after_settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
            after_audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
            assert (after_settings, after_audit) == (before_settings, before_audit), (
                f"invalid PUT {key}={bad_value!r} wrote rows/audit"
            )
    finally:
        conn.close()

    # after rejected writes the CLI still deletes nothing.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0
    assert _json_stdout(out)["deleted"] == 0
    assert old_dir.exists()

    # (d) bare app (default keys) still boots and answers /healthz.
    from fastapi.testclient import TestClient

    from app.api.server import create_app

    bare = _make_db(tmp_path, "bare.sqlite")
    bare_conn = _connect(bare)
    try:
        bare_client = TestClient(create_app(connection=bare_conn))
        health = bare_client.get("/healthz")
        assert health.status_code == 200, health.text
    finally:
        bare_conn.close()


def test_f103_ac7_max_bundles_keeps_newest_per_project_and_protection_wins_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_campaign(conn, "CAMP-RUN", "running")
        _seed_run(conn, "RUN-PROTECTED", case_id="TC-P1", ago_days=3, campaign_id="CAMP-RUN")
        _seed_run(conn, "RUN-MID", case_id="TC-P2", ago_days=2)
        _seed_run(conn, "RUN-NEWEST", case_id="TC-P3", ago_days=1)
        conn.commit()
        _set_retention(conn, 0, 1)
    finally:
        conn.close()
    dirs = {
        run_id: _write_evidence(evidence_root, run_id, {"manifest.json": b"{}"})
        for run_id in ("RUN-PROTECTED", "RUN-MID", "RUN-NEWEST")
    }

    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"max-bundles apply must exit 0; rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    _assert_payload_shape(payload)
    assert payload["max_bundles_per_project"] == 1
    assert sorted(_candidate_ids(payload)) == ["RUN-MID"], payload
    assert payload["deleted"] == 1, payload
    assert dirs["RUN-NEWEST"].exists(), "cap must keep the newest run"
    assert dirs["RUN-PROTECTED"].exists(), "protection must win over the cap"
    assert not dirs["RUN-MID"].exists(), "cap must delete the run beyond the newest N"
    assert "running_campaign" in _skipped_reasons(payload, "RUN-PROTECTED"), payload


# ------------------------------------------------------------------- AC-8


def test_f103_ac8_cli_json_contract_exit_codes_and_human_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_run(conn, "RUN-1", case_id="TC-1", ago_days=15)
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()
    old_dir = _write_evidence(evidence_root, "RUN-1", {"a.log": b"y" * 32})
    before_rows = _run_ids(db_path)

    invalid_invocations = (
        ["maintenance", "prune", "--json"],  # exactly one mode required
        ["maintenance", "prune", "--dry-run", "--apply", "--json"],
        ["maintenance", "bogus", "--json"],
        ["maintenance", "prune", "--dry-run", "--bogus", "--json"],
    )
    for argv in invalid_invocations:
        code, out, err = _run_cli(
            argv,
            db_path=db_path,
            evidence_root=evidence_root,
            monkeypatch=monkeypatch,
            capsys=capsys,
        )
        assert code == 2, f"{argv} must exit 2 (usage error); rc={code} out={out!r} err={err!r}"
        assert "Traceback" not in out + err, f"{argv} printed a traceback"
        payload = _json_stdout(out)
        error = payload.get("error")
        assert isinstance(error, dict) and error.get("code"), (
            f"{argv} must emit a typed error object with code/message; got {payload!r}"
        )
        assert error.get("message"), f"{argv} typed error lacks message: {error!r}"
        assert old_dir.exists(), f"{argv} deleted files on a usage error"
        assert _run_ids(db_path) == before_rows

    # valid dry-run --json: exit 0, one JSON object, full key set.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--dry-run", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"dry-run --json must exit 0; rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    _assert_payload_shape(payload)
    assert set(payload) >= EXPECTED_JSON_KEYS

    # valid dry-run without --json: human-readable summary table/summary line.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--dry-run"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"human dry-run must exit 0; rc={code} out={out!r} err={err!r}"
    text = out.strip()
    assert text, "human dry-run printed nothing"
    assert not text.startswith("{"), f"human mode must not print JSON: {text[:120]!r}"
    lowered = text.lower()
    assert any(token in lowered for token in ("candidate", "deleted", "bytes", "dry", "prune", "xoá")), (
        f"human summary does not describe the prune result: {text[:300]!r}"
    )
    assert old_dir.exists()


# ------------------------------------------------------------------- AC-9


class _RecordingConnection:
    """Transparent sqlite3 connection proxy that records every executed SQL."""

    def __init__(self, inner: Any, sink: list[str]) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_sink", sink)

    def __setattr__(self, name: str, value: Any) -> None:
        if name in ("_inner", "_sink"):
            object.__setattr__(self, name, value)
        else:
            setattr(self._inner, name, value)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def execute(self, sql: str, *args: Any, **kwargs: Any) -> Any:
        self._sink.append(str(sql))
        return self._inner.execute(sql, *args, **kwargs)

    def executemany(self, sql: str, *args: Any, **kwargs: Any) -> Any:
        self._sink.append(str(sql))
        return self._inner.executemany(sql, *args, **kwargs)

    def executescript(self, sql: str, *args: Any, **kwargs: Any) -> Any:
        self._sink.append(str(sql))
        return self._inner.executescript(sql, *args, **kwargs)

    def __enter__(self) -> "_RecordingConnection":
        self._inner.__enter__()
        return self

    def __exit__(self, *exc: Any) -> Any:
        return self._inner.__exit__(*exc)


def _traced_cli(
    argv: list[str],
    *,
    db_path: Path,
    evidence_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> tuple[int, str, str, list[str]]:
    from app.storage import db as db_module

    trace: list[str] = []
    original_connect = db_module.sqlite3.connect

    def factory(*args: Any, **kwargs: Any) -> _RecordingConnection:
        return _RecordingConnection(original_connect(*args, **kwargs), trace)

    monkeypatch.setattr(db_module.sqlite3, "connect", factory)
    try:
        code, out, err = _run_cli(
            argv,
            db_path=db_path,
            evidence_root=evidence_root,
            monkeypatch=monkeypatch,
            capsys=capsys,
        )
    finally:
        monkeypatch.setattr(db_module.sqlite3, "connect", original_connect)
    return code, out, err, trace


def _snapshot(db_path: Path) -> tuple[list[str], int, int, list[str]]:
    conn = REAL_SQLITE_CONNECT(str(db_path))
    try:
        runs = [row[0] for row in conn.execute("SELECT id FROM execution_runs ORDER BY id")]
        settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
        audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
        stats = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE name LIKE 'sqlite_stat%' ORDER BY name"
            )
        ]
        return runs, int(settings), int(audit), stats
    finally:
        conn.close()


def _write_dml(trace: list[str]) -> list[str]:
    pattern = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE|VACUUM|ANALYZE)\b", re.IGNORECASE)
    return [sql for sql in trace if pattern.match(sql)]


def _vacuum_analyze_positions(trace: list[str]) -> tuple[list[int], list[int]]:
    vacuum = [
        index for index, sql in enumerate(trace) if re.match(r"^\s*VACUUM\b", sql, re.IGNORECASE)
    ]
    analyze = [
        index for index, sql in enumerate(trace) if re.match(r"^\s*ANALYZE\b", sql, re.IGNORECASE)
    ]
    return vacuum, analyze


def test_f103_ac9_vacuum_analyze_only_with_apply_flag_and_dry_run_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        for index, run_id in enumerate(("RUN-1", "RUN-2", "RUN-3", "RUN-4")):
            _seed_run(conn, run_id, case_id=f"TC-{index}", ago_days=15)
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()
    dirs = {
        run_id: _write_evidence(evidence_root, run_id, {"manifest.json": b"{}", "a.log": b"q" * 80})
        for run_id in ("RUN-1", "RUN-2", "RUN-3", "RUN-4")
    }
    baseline = _snapshot(db_path)
    assert baseline[3] == [], "fresh DB must not carry sqlite_stat tables"

    # (a) --dry-run: read-only, no VACUUM/ANALYZE, DB rows unchanged.
    code, out, err, trace = _traced_cli(
        ["maintenance", "prune", "--dry-run", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"dry-run must exit 0; rc={code} out={out!r} err={err!r}"
    _assert_payload_shape(_json_stdout(out))
    assert _vacuum_analyze_positions(trace) == ([], []), f"dry-run ran VACUUM/ANALYZE: {trace}"
    assert _write_dml(trace) == [], f"dry-run wrote to the DB: {_write_dml(trace)}"
    assert _snapshot(db_path) == baseline, "dry-run changed DB state"
    assert all(path.exists() for path in dirs.values())

    # (b) --dry-run --vacuum: --vacuum is only valid with --apply (OD-2: typed
    # usage_error, exit 2, zero maintenance).
    code, out, err, trace = _traced_cli(
        ["maintenance", "prune", "--dry-run", "--vacuum", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 2, f"--dry-run --vacuum must exit 2 (usage_error); rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    error = payload.get("error")
    assert isinstance(error, dict) and error.get("code"), (
        f"--dry-run --vacuum must emit a typed error object; got {payload!r}"
    )
    assert _vacuum_analyze_positions(trace) == ([], []), (
        f"--dry-run --vacuum must not run VACUUM/ANALYZE: {trace}"
    )
    assert _write_dml(trace) == []
    assert _snapshot(db_path) == baseline
    assert all(path.exists() for path in dirs.values())

    # (c) --apply without --vacuum: deletes evidence, never VACUUMs.
    code, out, err, trace = _traced_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"apply must exit 0; rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    _assert_payload_shape(payload)
    assert payload["deleted"] == 4, payload
    assert _vacuum_analyze_positions(trace) == ([], []), (
        f"apply without --vacuum must not run VACUUM/ANALYZE: {trace}"
    )
    assert _snapshot(db_path)[3] == [], "apply without --vacuum must not create sqlite_stat tables"
    assert all(not path.exists() for path in dirs.values())

    # (d) --apply --vacuum: VACUUM then ANALYZE after deletions; sqlite_stat1 appears.
    conn = _connect(db_path)
    try:
        _seed_run(conn, "RUN-5", case_id="TC-5", ago_days=15)
        conn.commit()
    finally:
        conn.close()
    run5_dir = _write_evidence(evidence_root, "RUN-5", {"manifest.json": b"{}"})
    code, out, err, trace = _traced_cli(
        ["maintenance", "prune", "--apply", "--vacuum", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"apply --vacuum must exit 0; rc={code} out={out!r} err={err!r}"
    payload = _json_stdout(out)
    assert payload["deleted"] == 1, payload
    assert not run5_dir.exists()
    vacuum, analyze = _vacuum_analyze_positions(trace)
    assert vacuum, f"apply --vacuum did not execute VACUUM; trace={trace[-20:]}"
    assert analyze, f"apply --vacuum did not execute ANALYZE; trace={trace[-20:]}"
    assert min(vacuum) < min(analyze), (
        f"VACUUM must run before ANALYZE; positions vacuum={vacuum} analyze={analyze}"
    )
    stats = _snapshot(db_path)[3]
    assert any(name.startswith("sqlite_stat") for name in stats), (
        f"ANALYZE left no sqlite_stat table; sqlite_master stats={stats}"
    )


# ------------------------------------------ AC-6 R1: fail-closed + safe skips


def _make_dir_link(link: Path, target: Path) -> bool:
    """Create a directory link (symlink or NTFS junction); True on success."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi

            create_junction = getattr(_winapi, "CreateJunction", None)
            if create_junction is not None:
                create_junction(str(target), str(link))
                return True
        except (ImportError, AttributeError, OSError):
            pass
    return False


def _remove_dir_link(link: Path) -> None:
    if not os.path.lexists(link):
        return
    try:
        if os.name == "nt":
            os.rmdir(link)
        else:
            os.unlink(link)
    except OSError:
        pass


def _seed_run_raw_timestamp(
    conn: sqlite3.Connection, run_id: str, *, created_at: str, case_id: str, verdict: str = "FAIL"
) -> None:
    _seed_case(conn, case_id)
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, exit_code,"
        " duration_ms, created_at, campaign_id, verdict) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (run_id, PROJECT_ID, case_id, "playwright", verdict, 1, 10, created_at, None, verdict),
    )
    conn.commit()


def test_f103_ac6_campaigns_read_error_fails_closed_before_deletion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """B1: a campaigns read error other than 'no such table' must refuse prune (exit 2)."""
    from app.evidence.store import EvidenceError, prune_evidence

    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_campaign(conn, "CAMP-RUNNING", "running")
        _seed_run(
            conn, "RUN-CAMP", case_id="TC-FC1", ago_days=30, verdict="FAIL",
            campaign_id="CAMP-RUNNING",
        )
        _seed_run(conn, "RUN-FREE", case_id="TC-FC2", ago_days=30, verdict="FAIL")
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()

    camp_dir = _write_evidence(evidence_root, "RUN-CAMP", {"manifest.json": b"{}"})
    free_dir = _write_evidence(evidence_root, "RUN-FREE", {"manifest.json": b"{}"})
    before_rows = _run_ids(db_path)

    # Healthy schema baseline: RUN-CAMP is protected, RUN-FREE is the only candidate.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--dry-run", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 0, f"dry-run must exit 0; rc={code} out={out!r} err={err!r}"
    baseline = _json_stdout(out)
    assert _candidate_ids(baseline) == ["RUN-FREE"], baseline
    assert "running_campaign" in _skipped_reasons(baseline, "RUN-CAMP"), baseline

    # Break the schema: campaigns exists but has no status column -> OperationalError
    # "no such column: status" (not the tolerated "no such table").
    broken = _connect(db_path)
    try:
        broken.execute("PRAGMA foreign_keys = OFF")
        broken.execute("DROP TABLE campaigns")
        broken.execute("CREATE TABLE campaigns (id TEXT PRIMARY KEY)")
        broken.commit()
    finally:
        broken.close()

    # Direct seam: prune_evidence refuses with EvidenceError and deletes nothing.
    direct = _connect(db_path)
    try:
        with pytest.raises(EvidenceError):
            prune_evidence(direct, evidence_root, days=7, apply=True)
    finally:
        direct.close()
    assert camp_dir.exists() and free_dir.exists(), (
        "prune deleted evidence despite a campaigns read error"
    )

    # CLI seam: typed maintenance_error, exit 2, directories and DB rows intact.
    code, out, err = _run_cli(
        ["maintenance", "prune", "--apply", "--json"],
        db_path=db_path,
        evidence_root=evidence_root,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )
    assert code == 2, (
        f"campaigns read error must exit 2 (fail closed); rc={code} out={out!r} err={err!r}"
    )
    payload = _json_stdout(out)
    error = payload.get("error")
    assert isinstance(error, dict), f"exit-2 payload must carry a typed error: {payload!r}"
    assert error.get("code") == "maintenance_error", f"expected maintenance_error; got {error!r}"
    assert str(error.get("message", "")).strip(), f"typed error lacks a message: {error!r}"
    assert "Traceback" not in out + err
    assert camp_dir.exists() and free_dir.exists(), (
        "prune deleted evidence despite a campaigns read error"
    )
    assert _run_ids(db_path) == before_rows, "prune must never delete execution_runs rows"


def test_f103_ac6_skips_link_layouts_and_invalid_timestamps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """R1: link-like layouts and unparsable created_at are skipped without deletion."""
    db_path = _make_db(tmp_path)
    evidence_root = tmp_path / "evidence"
    conn = _connect(db_path)
    try:
        _seed_project(conn)
        _seed_run(conn, "RUN-CONTROL", case_id="TC-L0", ago_days=20, verdict="FAIL")
        _seed_run(conn, "RUN-NESTED-LINK", case_id="TC-L1", ago_days=20, verdict="FAIL")
        _seed_run(conn, "RUN-DIR-LINK", case_id="TC-L2", ago_days=20, verdict="FAIL")
        _seed_run_raw_timestamp(
            conn, "RUN-INVALID-TS", created_at="not-a-timestamp", case_id="TC-L3"
        )
        _seed_run_raw_timestamp(conn, "RUN-EMPTY-TS", created_at="", case_id="TC-L4")
        conn.commit()
        _set_retention(conn, 7, 0)
    finally:
        conn.close()

    control_dir = _write_evidence(evidence_root, "RUN-CONTROL", {"manifest.json": b"{}"})
    nested_dir = _write_evidence(evidence_root, "RUN-NESTED-LINK", {"manifest.json": b"{}"})
    outside_target = tmp_path / "outside-target"
    outside_target.mkdir()
    (outside_target / "precious.txt").write_bytes(b"keep")
    nested_link = nested_dir / "linked"
    if not _make_dir_link(nested_link, outside_target):
        pytest.skip("platform cannot create directory links")

    run_link_target = tmp_path / "outside-run"
    run_link_target.mkdir()
    (run_link_target / "manifest.json").write_bytes(b"keep")
    run_dir_link = evidence_root / PROJECT_ID / "RUN-DIR-LINK"
    (evidence_root / PROJECT_ID).mkdir(parents=True, exist_ok=True)
    if not _make_dir_link(run_dir_link, run_link_target):
        _remove_dir_link(nested_link)
        pytest.skip("platform cannot create directory links")

    invalid_ts_dir = _write_evidence(evidence_root, "RUN-INVALID-TS", {"manifest.json": b"{}"})
    empty_ts_dir = _write_evidence(evidence_root, "RUN-EMPTY-TS", {"manifest.json": b"{}"})
    before_rows = _run_ids(db_path)
    try:
        code, out, err = _run_cli(
            ["maintenance", "prune", "--apply", "--json"],
            db_path=db_path,
            evidence_root=evidence_root,
            monkeypatch=monkeypatch,
            capsys=capsys,
        )
        assert code == 0, f"apply must exit 0; rc={code} out={out!r} err={err!r}"
        payload = _json_stdout(out)
        _assert_payload_shape(payload)

        # Control: a normal expired run is still deleted, so prune really ran.
        assert not control_dir.exists(), "prune failed to delete the eligible control run"
        assert _candidate_ids(payload) == ["RUN-CONTROL"], payload
        assert payload["deleted"] == 1, payload

        # Nested link-like entry: whole run dir skipped invalid_layout, target intact.
        assert nested_dir.exists(), "prune touched a run dir containing a link-like entry"
        assert os.path.lexists(nested_link), "prune removed the nested link entry"
        assert (outside_target / "precious.txt").read_bytes() == b"keep"
        assert "RUN-NESTED-LINK" not in _candidate_ids(payload), payload
        assert "invalid_layout" in _skipped_reasons(payload, "RUN-NESTED-LINK"), payload

        # Link-like run dir itself: never followed, never a candidate, never deleted.
        assert os.path.lexists(run_dir_link), "prune removed a link-like run dir"
        assert (run_link_target / "manifest.json").read_bytes() == b"keep"
        assert "RUN-DIR-LINK" not in _candidate_ids(payload), payload

        # Unparsable / empty created_at: skipped invalid_timestamp, dirs intact.
        for run_id, directory in (
            ("RUN-INVALID-TS", invalid_ts_dir),
            ("RUN-EMPTY-TS", empty_ts_dir),
        ):
            assert directory.exists(), f"prune deleted run dir with invalid timestamp {run_id}"
            assert run_id not in _candidate_ids(payload), payload
            assert "invalid_timestamp" in _skipped_reasons(payload, run_id), payload

        assert _run_ids(db_path) == before_rows, "prune must never delete execution_runs rows"
    finally:
        _remove_dir_link(nested_link)
        _remove_dir_link(run_dir_link)
