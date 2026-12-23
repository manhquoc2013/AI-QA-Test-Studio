"""M-021 / F-122 wave-2 independent edge probes (AC-28, AC-29, AC-31).

Additive black-box probes over the HTTP surface where the wave-1 oracle left
gaps: token gate on well-formed bodies, suites opt-in refusal, NO_FLOWS over
HTTP, typed INVALID_ARGS on out-of-range bounds, the exact 16 KiB body
boundary, and full six-table zero-delta on idempotent suite regeneration.
"""
from __future__ import annotations

import json

from mobile_e2e_oracle_support import (
    APP_REF,
    PROFILE_ID,
    PROJECT_ID,
    FakeAndroidDevice,
    count,
    expected_pages,
    fresh_db,
    need_module,
    patch_android_adapter,
    run_scan,
)

TOKEN = "test-token-f122-w2"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
SCAN_PATH = "/targets/scan"
SUITES_PATH = "/targets/suites"
BODY_CAP = 16 * 1024
MODEL_TABLES = (
    "test_suites",
    "suite_cases",
    "test_stories",
    "test_scenarios",
    "test_cases",
    "target_bindings",
)


def _app(conn):
    server = need_module("app.api.server")
    return server.create_app(
        connection=conn,
        token=TOKEN,
        settings_keys=server.SHIPPED_SETTING_KEYS,
    )


def _enable(client, project_id: str = PROJECT_ID) -> None:
    res = client.put(
        "/settings/targets.enabled",
        headers=HEADERS,
        json={
            "scope": "project",
            "scope_id": project_id,
            "value": True,
            "if_revision": 0,
        },
    )
    assert res.status_code == 200, res.text


def test_w2_token_gate_refuses_well_formed_bodies_on_both_new_routes(tmp_path):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    payload = {"project_id": PROJECT_ID, "profile_id": PROFILE_ID}
    with TestClient(app) as client:
        for path in (SCAN_PATH, SUITES_PATH):
            for headers in (
                {"Content-Type": "application/json"},
                {"Authorization": "Bearer wrong-token", "Content-Type": "application/json"},
            ):
                res = client.post(path, headers=headers, json=payload)
                assert res.status_code == 401, (
                    f"{path} {headers}: {res.status_code} {res.text}"
                )
    for table in ("site_models", "test_suites", "test_cases", "target_bindings"):
        assert count(conn, table) == 0, f"401 auth refusal wrote {table} rows"


def test_w2_suites_route_is_refused_403_when_targets_disabled(tmp_path):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    scan, _ = run_scan(conn)
    app = _app(conn)
    with TestClient(app) as client:
        res = client.post(
            SUITES_PATH,
            headers=HEADERS,
            json={
                "project_id": PROJECT_ID,
                "profile_id": PROFILE_ID,
                "site_hash": scan["site_hash"],
            },
        )
    assert res.status_code == 403, res.text
    assert res.json()["detail"]["code"] == "TARGET_DISABLED"
    for table in MODEL_TABLES:
        assert count(conn, table) == 0, f"disabled suites route wrote {table} rows"


def test_w2_suites_route_zero_flow_model_is_422_no_flows_without_rows(tmp_path):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    pages = expected_pages()
    store = need_module("app.explorer.store").SiteModelStore(conn)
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
    app = _app(conn)
    with TestClient(app) as client:
        _enable(client)
        res = client.post(
            SUITES_PATH,
            headers=HEADERS,
            json={
                "project_id": PROJECT_ID,
                "profile_id": PROFILE_ID,
                "site_hash": site_hash,
            },
        )
    assert res.status_code == 422, res.text
    detail = res.json()["detail"]
    assert detail["code"] == "INVALID_ARGS"
    assert (detail.get("details") or {}).get("reason") == "NO_FLOWS"
    for table in MODEL_TABLES:
        assert count(conn, table) == 0, f"zero-flow suite wrote {table} rows"


def test_w2_scan_route_rejects_out_of_range_bounds_with_typed_invalid_args(
    tmp_path, monkeypatch
):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    device = FakeAndroidDevice()
    created = patch_android_adapter(monkeypatch, device)
    bad_bounds = (
        {"max_screens": 51},
        {"max_screens": -1},
        {"max_screens": True},
        {"max_screens": "5"},
        {"max_steps": 301},
        {"max_steps": 0},
        {"max_steps": False},
    )
    with TestClient(app) as client:
        _enable(client)
        for bounds in bad_bounds:
            res = client.post(
                SCAN_PATH,
                headers=HEADERS,
                json={"project_id": PROJECT_ID, "profile_id": PROFILE_ID, **bounds},
            )
            assert res.status_code == 422, f"{bounds}: {res.status_code} {res.text}"
            assert res.json()["detail"]["code"] == "INVALID_ARGS", (
                f"{bounds}: {res.text}"
            )
    assert device.calls == [], f"invalid bounds reached the adapter: {device.calls}"
    assert created == [], "invalid bounds must not construct the adapter"
    assert count(conn, "site_models") == 0


def test_w2_mobile_body_cap_is_exact_16_kib_boundary(tmp_path):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    payload = json.dumps(
        {
            "project_id": PROJECT_ID,
            "profile_id": PROFILE_ID,
            "site_hash": "no-such-site-hash",
        }
    ).encode("utf-8")
    exact = payload + b" " * (BODY_CAP - len(payload))
    assert len(exact) == BODY_CAP
    over = exact + b" "
    with TestClient(app) as client:
        _enable(client)
        at_cap = client.post(
            SUITES_PATH,
            headers={**HEADERS, "Content-Type": "application/json"},
            content=exact,
        )
        above_cap = client.post(
            SUITES_PATH,
            headers={**HEADERS, "Content-Type": "application/json"},
            content=over,
        )
    assert at_cap.status_code == 404, (
        f"exact 16 KiB body must parse, not 413: {at_cap.status_code} {at_cap.text}"
    )
    assert at_cap.json()["detail"]["code"] == "NOT_FOUND"
    assert above_cap.status_code == 413, above_cap.text


def test_w2_idempotent_suite_regeneration_adds_zero_rows_across_tables(
    tmp_path, monkeypatch
):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    device = FakeAndroidDevice()
    patch_android_adapter(monkeypatch, device)
    with TestClient(app) as client:
        _enable(client)
        scanned = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": PROFILE_ID},
        )
        assert scanned.status_code == 200, scanned.text
        scan = scanned.json().get("scan", scanned.json())
        body = {
            "project_id": PROJECT_ID,
            "profile_id": PROFILE_ID,
            "site_hash": scan["site_hash"],
        }
        first = client.post(SUITES_PATH, headers=HEADERS, json=body)
        assert first.status_code == 200, first.text
        suite = first.json().get("suite", first.json())
        assert suite["name"] == f"android:e2e:{APP_REF}"
        assert suite["created"] == 4
        before = {table: count(conn, table) for table in MODEL_TABLES}
        assert before == {
            "test_suites": 1,
            "suite_cases": 4,
            "test_stories": 1,
            "test_scenarios": 4,
            "test_cases": 4,
            "target_bindings": 10,
        }, before
        second = client.post(SUITES_PATH, headers=HEADERS, json=body)
        assert second.status_code == 200, second.text
        again = second.json().get("suite", second.json())
        assert again["suite_id"] == suite["suite_id"]
        assert again["created"] == 0
        after = {table: count(conn, table) for table in MODEL_TABLES}
        assert after == before, f"idempotent regeneration changed rows: {before} -> {after}"
