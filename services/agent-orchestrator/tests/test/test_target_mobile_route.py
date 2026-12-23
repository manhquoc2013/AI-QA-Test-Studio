"""M-021 / F-122 acceptance oracles — Mobile HTTP routes (AC-31).

Wave 1, test-first from ``ba/00-lean-spec.md`` + ``design/00-design-plan.md``:
- ``POST /targets/scan`` and ``POST /targets/suites`` on the existing targets
  router, behind the single settings token (TM-1), 16 KiB body cap (413 before
  parse), additive to the existing ``/targets/*`` routes.
"""
from __future__ import annotations

from mobile_e2e_oracle_support import (
    APP_REF,
    IOS_PROFILE_ID,
    OTHER_PROJECT_ID,
    PROFILE_ID,
    PROJECT_ID,
    SECRET_API_KEY,
    FakeAndroidDevice,
    count,
    fresh_db,
    need_module,
    patch_android_adapter,
)

TOKEN = "test-token-f122"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
SCAN_PATH = "/targets/scan"
SUITES_PATH = "/targets/suites"


def _app(conn):
    server = need_module("app.api.server")
    return server.create_app(
        connection=conn,
        token=TOKEN,
        settings_keys=server.SHIPPED_SETTING_KEYS,
    )


def _enable(client, project_id: str = PROJECT_ID):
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


def _route_index(app):
    index: dict[tuple[str, str], object] = {}
    for route in app.routes:
        path = getattr(route, "path", None)
        methods = getattr(route, "methods", None) or set()
        if not path:
            continue
        for method in methods:
            index[(method.upper(), path)] = route
    return index


# --------------------------------------------------------------------- AC-31
def test_ac31_routes_registered_behind_token_and_existing_routes_survive(tmp_path):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    index = _route_index(app)

    # New routes are additive; the existing targets surface is untouched.
    assert ("POST", SCAN_PATH) in index, f"POST {SCAN_PATH} is not registered"
    assert ("POST", SUITES_PATH) in index, f"POST {SUITES_PATH} is not registered"
    assert ("GET", "/targets/profiles") in index
    assert ("POST", "/targets/profiles") in index
    assert ("POST", "/targets/snapshot") in index
    assert ("POST", "/targets/act") in index

    with TestClient(app) as client:
        # 401 before the body is read: an oversized anonymous body still gets 401.
        huge = b'{"project_id": "' + b"x" * (20 * 1024) + b'"}'
        for path in (SCAN_PATH, SUITES_PATH):
            unauth = client.post(
                path,
                content=huge,
                headers={"Content-Type": "application/json"},
            )
            assert unauth.status_code == 401
        assert count(conn, "site_models") == 0
        assert count(conn, "test_suites") == 0


def test_ac31_scan_route_returns_scan_and_typed_errors(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    conn = fresh_db(tmp_path)
    app = _app(conn)
    device = FakeAndroidDevice()
    created = patch_android_adapter(monkeypatch, device)

    with TestClient(app) as client:
        # Disabled opt-in -> 403 TARGET_DISABLED, zero adapter calls, zero writes.
        disabled = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": OTHER_PROJECT_ID, "profile_id": "prof-other-android"},
        )
        assert disabled.status_code == 403
        assert disabled.json()["detail"]["code"] == "TARGET_DISABLED"
        assert device.calls == [] and created == []

        _enable(client)

        ok = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": PROFILE_ID},
        )
        assert ok.status_code == 200, ok.text
        body = ok.json()
        scan = body.get("scan", body)
        assert scan["project_id"] == PROJECT_ID
        assert scan["profile_id"] == PROFILE_ID
        assert scan["app_ref"] == APP_REF
        assert scan["complete"] is True
        assert scan["bounds"]["max_nodes"] == 150
        assert len(scan["pages"]) == 4
        assert len(scan["flows"]) == 4
        assert SECRET_API_KEY not in ok.text
        assert created, "the route must use the Android adapter factory"
        assert count(conn, "site_models") == 1

        # Typed error statuses through the single mapping.
        missing = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": "prof-unknown"},
        )
        assert missing.status_code == 404
        assert missing.json()["detail"]["code"] == "NOT_FOUND"

        ios = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": IOS_PROFILE_ID},
        )
        assert ios.status_code == 501
        assert ios.json()["detail"]["code"] == "UNSUPPORTED_PLATFORM"

        desktop = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": "prof-f122-desktop"},
        )
        assert desktop.status_code == 422
        assert desktop.json()["detail"]["code"] == "INVALID_ARGS"

        bad_bounds = client.post(
            SCAN_PATH,
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "profile_id": PROFILE_ID, "max_screens": 0},
        )
        assert bad_bounds.status_code == 422

        # 16 KiB body cap -> 413 before parse; malformed JSON -> 422.
        oversized = client.post(
            SCAN_PATH,
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"{" + b" " * (16 * 1024 + 64) + b"}",
        )
        assert oversized.status_code == 413

        malformed = client.post(
            SCAN_PATH,
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"{not-json",
        )
        assert malformed.status_code == 422


def test_ac31_suites_route_returns_suite_and_is_idempotent(tmp_path, monkeypatch):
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

        first = client.post(
            SUITES_PATH,
            headers=HEADERS,
            json={
                "project_id": PROJECT_ID,
                "profile_id": PROFILE_ID,
                "site_hash": scan["site_hash"],
            },
        )
        assert first.status_code == 200, first.text
        suite = first.json().get("suite", first.json())
        assert suite["suite_id"].startswith("SUITE-")
        assert suite["name"] == f"android:e2e:{APP_REF}"
        assert suite["project_id"] == PROJECT_ID
        assert suite["site_model_id"] == scan["site_model_id"]
        assert suite["site_hash"] == scan["site_hash"]
        assert first.json().get("suite", first.json()).get("created", 4) == 4
        assert count(conn, "test_suites") == 1
        assert count(conn, "test_cases", "id LIKE 'mcase-%'") == 4
        assert SECRET_API_KEY not in first.text

        second = client.post(
            SUITES_PATH,
            headers=HEADERS,
            json={
                "project_id": PROJECT_ID,
                "profile_id": PROFILE_ID,
                "site_hash": scan["site_hash"],
            },
        )
        assert second.status_code == 200, second.text
        again = second.json().get("suite", second.json())
        assert again["suite_id"] == suite["suite_id"]
        assert again.get("created", 0) == 0
        assert count(conn, "test_suites") == 1
        assert count(conn, "test_cases", "id LIKE 'mcase-%'") == 4

        unknown = client.post(
            SUITES_PATH,
            headers=HEADERS,
            json={
                "project_id": PROJECT_ID,
                "profile_id": PROFILE_ID,
                "site_hash": "no-such-site-hash",
            },
        )
        assert unknown.status_code == 404
        assert unknown.json()["detail"]["code"] == "NOT_FOUND"

        injected = client.post(
            SUITES_PATH,
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"{" + b" " * (16 * 1024 + 64) + b"}",
        )
        assert injected.status_code == 413
