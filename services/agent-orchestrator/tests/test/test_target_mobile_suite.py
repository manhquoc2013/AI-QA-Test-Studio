"""M-021 / F-122 acceptance oracles — Mobile E2E Suite generation (AC-28, AC-29, AC-30).

Wave 1, test-first from ``ba/00-lean-spec.md`` + ``design/00-design-plan.md``
(D-3): expected red until ``app.targets.mobile_suite`` ships.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any

import pytest

from mobile_e2e_oracle_support import (
    APP_REF,
    OTHER_APP_REF,
    PROJECT_ID,
    SECRET_API_KEY,
    SECRET_PASSWORD,
    add_profile,
    count,
    expected_pages,
    flow_names,
    fresh_db,
    generate_suite,
    need_module,
    redacted,
    run_scan,
    step_action,
)


def _repository(conn: sqlite3.Connection):
    repository_module = need_module("app.repository.repository")
    return repository_module.Repository(conn)


def _prepared(tmp_path, name: str = "f122-suite.sqlite3"):
    conn = fresh_db(tmp_path, name)
    scan, _ = run_scan(conn)
    repository = _repository(conn)
    return conn, repository, scan


def _case_rows(conn: sqlite3.Connection) -> list[Any]:
    return conn.execute(
        "SELECT id, scenario_id, binding_status, review_flag, test_type, priority,"
        " payload_json, script_path FROM test_cases WHERE id LIKE 'mcase-%' ORDER BY id"
    ).fetchall()


def _binding_rows(conn: sqlite3.Connection, case_id: str) -> list[Any]:
    return conn.execute(
        "SELECT step_no, target_kind, role, name, locator_json FROM target_bindings"
        " WHERE case_id = ? ORDER BY step_no",
        (case_id,),
    ).fetchall()


def _as_count(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, (list, tuple, set, dict)):
        return len(value)
    return -1


# --------------------------------------------------------------------- AC-28
def test_ac28_suite_generation_writes_suite_cases_and_bindings_in_one_transaction(tmp_path):
    conn, repository, scan = _prepared(tmp_path)
    pages = expected_pages()
    expected_names = [f"{APP_REF}:{pages[name]['key']}" for name in ("home",)]
    assert len(flow_names(scan["flows"])) == 4

    result = generate_suite(repository, conn, site_hash=scan["site_hash"])

    for key in ("suite_id", "name", "project_id", "site_model_id", "site_hash", "flows", "cases", "created"):
        assert key in result, f"suite result misses {key!r}: {sorted(result)}"
    assert result["name"] == f"android:e2e:{APP_REF}"
    assert result["project_id"] == PROJECT_ID
    assert result["site_model_id"] == scan["site_model_id"]
    assert result["site_hash"] == scan["site_hash"]
    assert result["suite_id"].startswith("SUITE-")
    assert _as_count(result["flows"]) == 4
    assert _as_count(result["cases"]) == 4
    assert result["created"] == 4

    suites = repository.list_suites(PROJECT_ID)
    assert len(suites) == 1
    suite = suites[0]
    assert suite["id"] == result["suite_id"]
    assert suite["name"] == f"android:e2e:{APP_REF}"
    assert expected_names[0] in flow_names(scan["flows"])

    members = repository.list_suite_cases(result["suite_id"])
    assert len(members) == 4
    assert [row["order_no"] for row in members] == [0, 1, 2, 3]
    member_case_ids = {row["case_id"] for row in members}

    # Model tables written only through the repository (ids prefixed mstory-/mscn-/mcase-).
    assert count(conn, "test_stories", "id LIKE 'mstory-%'") == 1
    assert count(conn, "test_scenarios", "id LIKE 'mscn-%'") == 4
    cases = _case_rows(conn)
    assert len(cases) == 4
    assert {row[0] for row in cases} == member_case_ids
    assert count(conn, "target_bindings") == 10  # 1 launch + tap/back steps per case

    case_by_flow: dict[str, Any] = {}
    for case_id, _scenario_id, binding_status, review_flag, test_type, priority, payload_json, script_path in cases:
        assert binding_status == "BOUND", f"{case_id} binding_status={binding_status}"
        assert review_flag == "VERIFIED", f"{case_id} review_flag={review_flag}"
        assert test_type == "e2e", f"{case_id} test_type={test_type}"
        assert priority == "High", f"{case_id} priority={priority}"
        assert script_path is None
        payload = json.loads(payload_json)
        for key in (
            "machine_checks",
            "assertions",
            "steps",
            "flow_name",
            "page_url",
            "target_kind",
            "app_ref",
        ):
            assert key in payload, f"{case_id} payload misses {key!r}: {sorted(payload)}"
        assert payload["target_kind"] == "android"
        assert payload["app_ref"] == APP_REF
        assert payload["page_url"].startswith(f"android://{APP_REF}/")
        assert payload["flow_name"].startswith(f"{APP_REF}:")
        case_by_flow[payload["flow_name"]] = payload

    assert len(case_by_flow) == 4
    assert set(case_by_flow) == set(flow_names(scan["flows"]))

    # Steps: launch -> tap per hop (with the full locator ladder) -> back x depth.
    page_by_url = {info["url"]: name for name, info in pages.items()}
    for flow_name, payload in case_by_flow.items():
        screen = page_by_url[payload["page_url"]]
        depth = 0 if screen == "home" else 1
        actions = [step_action(step) for step in payload["steps"]]
        assert actions == ["launch"] + ["tap"] * depth + ["back"] * depth, (
            f"{flow_name} steps: {actions}"
        )
        for step in payload["steps"]:
            if not isinstance(step, dict):
                continue
            for banned in ("selector", "css", "xpath", "css_selector"):
                assert banned not in step, f"{flow_name} step carries web key {banned!r}"
        tap_steps = [step for step in payload["steps"] if step_action(step) == "tap"]
        for step in tap_steps:
            ladder = (
                step.get("locators")
                or step.get("locator_ladder")
                or step.get("ladder")
                or []
            )
            assert isinstance(ladder, list) and len(ladder) >= 2, (
                f"{flow_name} tap step misses the full locator ladder: {step}"
            )

    # Machine checks mirror F-077 kinds and pass against the page envelope.
    evidence = need_module("app.targets.mobile_evidence")
    for flow_name, payload in case_by_flow.items():
        checks = payload["machine_checks"]
        assert isinstance(checks, list) and checks
        kinds = [check.get("kind") for check in checks if isinstance(check, dict)]
        assert kinds[0] == "app_running"
        assert set(kinds) <= set(evidence.MACHINE_CHECK_KINDS)
        assert "ui_contains" in kinds
        app_check = next(c for c in checks if isinstance(c, dict) and c.get("kind") == "app_running")
        assert app_check.get("app_ref") == APP_REF
        screen = page_by_url[payload["page_url"]]
        envelope = dict(pages[screen]["envelope"])
        envelope["app_ref"] = APP_REF
        evaluated = evidence.evaluate_machine_checks(checks, envelope)
        assert all(item["passed"] for item in evaluated), f"{flow_name}: {evaluated}"
        assertions = payload["assertions"]
        assert isinstance(assertions, list)
        if assertions and isinstance(assertions[0], dict):
            assert any(a.get("kind") == "app_running" for a in assertions)

    # target_bindings rows mirror the steps.
    for case_id, _sid, _bs, _rf, _tt, _pr, payload_json, _sp in cases:
        payload = json.loads(payload_json)
        rows = _binding_rows(conn, case_id)
        assert len(rows) == len(payload["steps"]), (
            f"{case_id} has {len(rows)} binding rows for {len(payload['steps'])} steps"
        )
        first = rows[0]
        assert first[0] == 0 and first[1] == "android"
        assert first[2] == "app" and first[3] == APP_REF
        for step_no, target_kind, role, name, locator_json in rows:
            assert target_kind == "android"
            locator = json.loads(locator_json)
            assert locator.get("app_ref") == APP_REF, f"{case_id} step {step_no}: {locator}"
            assert locator.get("action") in {"launch", "tap", "back"}

    # Stable deterministic identifiers per design:
    expected_case_ids = {
        "mcase-" + _h([APP_REF, payload["flow_name"], payload["steps"], payload["machine_checks"]])
        for payload in case_by_flow.values()
    }
    assert {row[0] for row in cases} == expected_case_ids


def _h(parts: Any) -> str:
    import hashlib

    canonical = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def test_ac28_rerun_is_idempotent_and_converges_after_partial_failure(tmp_path, monkeypatch):
    conn, repository, scan = _prepared(tmp_path)
    first = generate_suite(repository, conn, site_hash=scan["site_hash"])
    counts_after_first = {
        "suites": count(conn, "test_suites"),
        "cases": count(conn, "test_cases", "id LIKE 'mcase-%'"),
        "bindings": count(conn, "target_bindings"),
    }

    second = generate_suite(repository, conn, site_hash=scan["site_hash"])
    assert second["suite_id"] == first["suite_id"]
    assert second["created"] == 0
    assert count(conn, "test_suites") == 1
    assert count(conn, "test_cases", "id LIKE 'mcase-%'") == counts_after_first["cases"]
    assert count(conn, "target_bindings") == counts_after_first["bindings"]

    # Simulated mid-transaction failure: at most an empty suite row survives, and a
    # rerun with the same inputs converges to the same suite.
    conn_b, repository_b, scan_b = _prepared(tmp_path, "f122-suite-failure.sqlite3")
    TargetError = _target_error()
    original_write_tx = repository_b.write_tx
    state = {"calls": 0, "sabotage": True}

    def flaky_write_tx(fn):
        state["calls"] += 1
        if state["sabotage"]:
            raise RuntimeError("simulated mid-transaction failure")
        return original_write_tx(fn)

    monkeypatch.setattr(repository_b, "write_tx", flaky_write_tx)
    with pytest.raises((RuntimeError, TargetError)):
        generate_suite(repository_b, conn_b, site_hash=scan_b["site_hash"])
    assert count(conn_b, "test_cases", "id LIKE 'mcase-%'") == 0
    assert count(conn_b, "target_bindings") == 0
    assert count(conn_b, "test_suites") <= 1

    state["sabotage"] = False
    recovered = generate_suite(repository_b, conn_b, site_hash=scan_b["site_hash"])
    assert count(conn_b, "test_cases", "id LIKE 'mcase-%'") == 4
    assert count(conn_b, "target_bindings") == 10
    assert count(conn_b, "test_suites") == 1
    assert recovered["created"] == 4


def _target_error():
    from app.targets.errors import TargetError

    return TargetError


# --------------------------------------------------------------------- AC-29
def test_ac28_site_model_id_lookup_and_mismatch_or_unknown_refusals(tmp_path):
    conn, repository, scan = _prepared(tmp_path)
    TargetError = _target_error()

    by_id = generate_suite(repository, conn, site_model_id=scan["site_model_id"])
    assert by_id["suite_id"].startswith("SUITE-")
    assert by_id["name"] == f"android:e2e:{APP_REF}"
    assert count(conn, "test_cases", "id LIKE 'mcase-%'") == 4

    with pytest.raises(TargetError) as exc:
        generate_suite(repository, conn, site_hash="no-such-site-hash")
    assert exc.value.code == "NOT_FOUND"
    assert exc.value.http_status == 404

    with pytest.raises(TargetError) as exc:
        generate_suite(repository, conn, site_model_id="no-such-model-id")
    assert exc.value.code == "NOT_FOUND"

    # Profile app_ref must equal the package in model["entry_url"].
    add_profile(
        conn,
        PROJECT_ID,
        "prof-f122-other-app",
        "android",
        {"serial": "emulator-5554", "app_ref": OTHER_APP_REF},
    )
    with pytest.raises(TargetError) as exc:
        generate_suite(
            repository,
            conn,
            profile_id="prof-f122-other-app",
            site_hash=scan["site_hash"],
        )
    assert exc.value.code == "INVALID_ARGS"
    assert exc.value.http_status == 422


def test_ac28_zero_flow_model_is_rejected_without_writing(tmp_path):
    conn = fresh_db(tmp_path)
    repository = _repository(conn)
    TargetError = _target_error()
    pages = expected_pages()
    explorer = need_module("app.explorer.store")
    store = explorer.SiteModelStore(conn)
    site_hash = store.save(
        {
            "project_id": PROJECT_ID,
            "entry_url": pages["home"]["url"],
            "pages": [{"url": pages["home"]["url"], "title": "Shop Home"}],
            "elements": [],
            "flows": [],
            "flow_edges": [],
            "api_ops": [],
        }
    )

    with pytest.raises(TargetError) as exc:
        generate_suite(repository, conn, site_hash=site_hash)

    assert exc.value.code == "INVALID_ARGS"
    assert exc.value.http_status == 422
    assert exc.value.details.get("reason") == "NO_FLOWS"
    assert count(conn, "test_suites") == 0
    assert count(conn, "test_cases") == 0
    assert count(conn, "target_bindings") == 0


# --------------------------------------------------------------------- AC-30
def test_ac30_case_payloads_and_bindings_only_carry_masked_text(tmp_path):
    conn, repository, scan = _prepared(tmp_path)
    generate_suite(repository, conn, site_hash=scan["site_hash"])

    payloads = "\n".join(row[6] for row in _case_rows(conn))
    bindings = "\n".join(row[0] for row in conn.execute("SELECT locator_json FROM target_bindings"))
    blob = payloads + "\n" + bindings
    for raw in (SECRET_API_KEY, SECRET_PASSWORD):
        assert raw not in blob, "generated case payload/binding leaked a raw secret"
    assert f"api_key={redacted('API_KEY')}" in payloads, (
        "the masked api_key element name must flow from the SiteModel into the case"
    )
