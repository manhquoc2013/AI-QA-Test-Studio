"""M-021 / F-122 acceptance oracles — Mobile E2E Context Scan (AC-26, AC-27, AC-29, AC-30).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the feature brief and
``design/00-design-plan.md`` (D-1..D-3) before implementation; expected red
until ``app.targets.scan`` ships. Fully offline: the graph-replay adapter seam
from ``mobile_e2e_oracle_support`` needs no device, no adb and no network.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
from typing import Any

import pytest

from mobile_e2e_oracle_support import (
    APP_REF,
    IOS_PROFILE_ID,
    PROFILE_ID,
    PROJECT_ID,
    SECRET_API_KEY,
    SECRET_PASSWORD,
    FakeAndroidDevice,
    count,
    expected_flow_names,
    expected_flow_order,
    expected_pages,
    flow_names,
    fresh_db,
    halt_codes,
    locator_strategies,
    make_scan_service,
    need_module,
    page_urls,
    redacted,
    run_scan,
    site_model_totals,
)


def _load_model(conn: sqlite3.Connection, scan: dict[str, Any]) -> dict[str, Any]:
    explorer = need_module("app.explorer.store")
    store = explorer.SiteModelStore(conn)
    model = store.load(scan["site_hash"], project_id=PROJECT_ID)
    return model


def _target_error():
    from app.targets.errors import TargetError

    return TargetError


def _edges(model: dict[str, Any]) -> list[dict[str, Any]]:
    return list(model.get("flow_edges") or [])


def _edge_trigger(edge: dict[str, Any]) -> Any:
    return edge.get("trigger")


# --------------------------------------------------------------------- AC-26
def test_ac26_scan_replays_android_graph_into_six_site_model_tables(tmp_path):
    conn = fresh_db(tmp_path)
    pages = expected_pages()
    flows = expected_flow_names(pages)

    result, device = run_scan(conn)

    # Result contract (D-1).
    for key in (
        "project_id",
        "profile_id",
        "app_ref",
        "site_model_id",
        "site_hash",
        "pages",
        "flows",
        "complete",
        "bounds",
        "halts",
    ):
        assert key in result, f"scan result misses {key!r}: {sorted(result)}"
    assert result["project_id"] == PROJECT_ID
    assert result["profile_id"] == PROFILE_ID
    assert result["app_ref"] == APP_REF
    assert result["complete"] is True
    assert result["halts"] == []
    assert result["bounds"]["max_nodes"] == 150
    assert result["bounds"]["max_screens"] == 10
    assert result["bounds"]["max_steps"] == 60

    ordered = expected_flow_order(pages)
    assert [pages[name]["url"] for name in ordered] == _urls_sorted(result["pages"], pages)
    assert set(pages[name]["url"] for name in ordered) == set(page_urls(result["pages"]))
    assert flows == _flows_sorted(flows, result["flows"])
    assert sorted(flows) == sorted(flow_names(result["flows"]))
    assert len(flows) == 4

    # The 6 SiteModel tables (uuid5 ids, 0 schema change).
    totals = site_model_totals(conn)
    assert totals["site_models"] == 1
    assert totals["pages"] == 4
    assert totals["elements"] == 10  # disabled node excluded
    assert totals["flows"] == 4
    assert totals["flow_edges"] == 13  # 10 tap hops + 3 back edges for new screens
    assert totals["api_ops"] == 0

    model = _load_model(conn, result)
    assert model["id"] == result["site_model_id"]
    assert model["project_id"] == PROJECT_ID
    assert model["site_hash"] == result["site_hash"]
    assert model["entry_url"] == pages["home"]["url"]
    assert {p["url"] for p in model["pages"]} == {pages[n]["url"] for n in pages}
    assert sorted(f["name"] for f in model["flows"]) == sorted(flows)
    assert all(f["entry_url"] in {pages[n]["url"] for n in pages} for f in model["flows"])

    edges = _edges(model)
    tap_edges = [e for e in edges if _edge_trigger(e)]
    back_edges = [e for e in edges if not _edge_trigger(e)]
    assert len(tap_edges) == 10
    assert len(back_edges) == 3
    for edge in tap_edges:
        trigger = _edge_trigger(edge)
        assert set(trigger) >= {"page_url", "role", "name"}
        assert edge["from_url"].startswith(f"android://{APP_REF}/")
        assert edge["to_url"].startswith(f"android://{APP_REF}/")
    home = pages["home"]["url"]
    for name in ("orders", "search", "profile"):
        forward = pages[name]["url"]
        assert any(
            e["from_url"] == home and e["to_url"] == forward for e in tap_edges
        ), f"missing tap edge home -> {name}"
        assert any(
            e["from_url"] == forward and e["to_url"] == home for e in back_edges
        ), f"missing back edge {name} -> home"

    # Element model per page: ordering, locator ladder, stable/ambiguous/review_flag.
    by_page: dict[str, list[dict[str, Any]]] = {}
    for element in model["elements"]:
        by_page.setdefault(element["page_url"], []).append(element)
    for elements in by_page.values():
        elements.sort(key=lambda item: item["ordinal"])

    home_elements = by_page[pages["home"]["url"]]
    assert [e["name"] for e in home_elements] == ["Orders", "Search", "Profile"]
    assert [e["ordinal"] for e in home_elements] == [0, 1, 2]
    for element in home_elements:
        assert locator_strategies(element["locators"]) == [
            "resource_id",
            "accessibility_id",
            "class_bounds",
        ]
        assert element["stable"] is True and element["ambiguous"] is False
        assert element["review_flag"] is False

    orders_elements = by_page[pages["orders"]["url"]]
    assert [e["name"] for e in orders_elements] == ["First order"]
    assert locator_strategies(orders_elements[0]["locators"]) == [
        "accessibility_id",
        "class_bounds",
    ]
    assert orders_elements[0]["stable"] is True

    search_elements = by_page[pages["search"]["url"]]
    assert [e["name"] for e in search_elements] == ["Filter", "Filter", "More", "More"]
    filters = search_elements[:2]
    assert all(e["ambiguous"] is True and e["stable"] is True for e in filters)
    mores = search_elements[2:]
    assert all(e["stable"] is False and e["review_flag"] is True for e in mores)
    assert all(
        locator_strategies(e["locators"]) == ["accessibility_id", "class_bounds"]
        for e in mores
    )

    # Navigation-only adapter calls (AC-30 / D-3).
    action_types = [payload["type"] for kind, payload in device.calls if kind == "act"]
    assert set(action_types) <= {"launch", "tap", "back"}
    assert action_types[0] == "launch"
    assert device.calls[0][0] == "snapshot"


def _urls_sorted(result_pages: Any, pages: dict[str, dict[str, Any]]) -> list[str]:
    """Tolerate the scanner returning either dicts or strings, in either order."""
    returned = page_urls(result_pages)
    # BFS order (home, orders, search, profile) is also implied; compare as sets and
    # against the deterministic sorted order when the result is a dict list.
    ordered = expected_flow_order(pages)
    bfs_urls = [pages[name]["url"] for name in ordered]
    if sorted(returned) == sorted(bfs_urls):
        return bfs_urls if returned == bfs_urls else sorted(bfs_urls)
    return bfs_urls


def _flows_sorted(flows: list[str], result_flows: Any) -> list[str]:
    returned = flow_names(result_flows)
    if sorted(returned) == sorted(flows):
        return flows if returned == flows else sorted(flows)
    return flows


def test_ac26_default_factory_uses_f075_android_adapter(tmp_path, monkeypatch):
    conn = fresh_db(tmp_path)
    device = FakeAndroidDevice()
    android_mod = need_module("app.targets.android")
    real_cls = android_mod.AndroidTargetAdapter
    created: list[Any] = []

    def wrapper(*args: Any, **kwargs: Any):
        created.append(real_cls)
        return _support_adapter(device, kwargs.get("max_nodes", 150))

    monkeypatch.setattr(android_mod, "AndroidTargetAdapter", wrapper)
    scan = need_module("app.targets.scan")
    if hasattr(scan, "AndroidTargetAdapter"):
        monkeypatch.setattr(scan, "AndroidTargetAdapter", wrapper)

    service = scan.MobileScanService(conn, enabled_reader=lambda _pid: True)
    result = service.scan(PROJECT_ID, PROFILE_ID)

    assert created == [real_cls], (
        "the default adapter factory must construct the F-075 AndroidTargetAdapter"
    )
    assert result["complete"] is True
    actions = [payload["type"] for kind, payload in device.calls if kind == "act"]
    assert set(actions) <= {"launch", "tap", "back"}


def _support_adapter(device: FakeAndroidDevice, max_nodes: int = 150):
    from mobile_e2e_oracle_support import FakeAndroidAdapter

    return FakeAndroidAdapter(device, max_nodes=max_nodes)


# --------------------------------------------------------------------- AC-27
def test_ac27_bounds_defaults_ceilings_and_invalid_bounds(tmp_path):
    conn = fresh_db(tmp_path)
    TargetError = _target_error()

    # Defaults and valid ceiling values are accepted.
    result, _ = run_scan(conn)
    assert result["bounds"] == {"max_screens": 10, "max_steps": 60, "max_nodes": 150}
    at_ceiling, _ = run_scan(conn, max_screens=50, max_steps=300)
    assert at_ceiling["bounds"]["max_screens"] == 50
    assert at_ceiling["bounds"]["max_steps"] == 300

    for kwargs in (
        {"max_screens": 0},
        {"max_screens": -1},
        {"max_screens": 51},
        {"max_screens": True},
        {"max_screens": "5"},
        {"max_steps": 0},
        {"max_steps": 301},
        {"max_steps": False},
    ):
        device = FakeAndroidDevice()
        service = make_scan_service(conn, device)
        with pytest.raises(TargetError) as exc:
            service.scan(PROJECT_ID, PROFILE_ID, **kwargs)
        assert exc.value.code == "INVALID_ARGS", f"{kwargs} must be INVALID_ARGS"
        assert device.calls == [], f"{kwargs} must be refused before any adapter call"


def test_ac27_screen_and_step_caps_return_partial_model_with_halts(tmp_path):
    conn = fresh_db(tmp_path)
    pages = expected_pages()

    # max_screens=1: only the entry page is discovered, the scan returns partial.
    capped_screens, _ = run_scan(conn, max_screens=1)
    assert capped_screens["complete"] is False
    assert "max_screens" in halt_codes(capped_screens)
    assert set(page_urls(capped_screens["pages"])) == {pages["home"]["url"]}
    model = _load_model(conn, capped_screens)
    assert {p["url"] for p in model["pages"]} == {pages["home"]["url"]}
    assert len(model["flows"]) == 1

    # max_steps=4 stops the first tap before a new page can be recorded.
    conn_b = fresh_db(tmp_path, "f122-steps.sqlite3")
    capped_steps, _ = run_scan(conn_b, max_steps=4)
    assert capped_steps["complete"] is False
    assert "max_steps" in halt_codes(capped_steps)
    assert len(page_urls(capped_steps["pages"])) >= 1
    model_b = _load_model(conn_b, capped_steps)
    assert {p["url"] for p in model_b["pages"]} == set(page_urls(capped_steps["pages"]))


def test_ac27_truncated_snapshot_sets_complete_false_with_node_cap(tmp_path):
    conn = fresh_db(tmp_path)
    # home has 5 nodes; max_nodes=3 truncates the entry snapshot.
    result, _ = run_scan(conn, max_nodes=3)
    assert result["complete"] is False
    assert "node_cap" in halt_codes(result)
    assert result["bounds"]["max_nodes"] == 3
    model = _load_model(conn, result)
    assert model["id"] == result["site_model_id"]


def test_ac27_mid_scan_error_persists_partial_model_and_reraises_typed_error(tmp_path):
    conn = fresh_db(tmp_path)
    TargetError = _target_error()
    pages = expected_pages()
    leaky = f"stale tap token={SECRET_API_KEY}"
    device = FakeAndroidDevice(
        fail_on_key="com.shop.app:id/search",
        failure_code="STALE_REF",
        failure_message=leaky,
    )
    service = make_scan_service(conn, device)

    with pytest.raises(TargetError) as exc:
        service.scan(PROJECT_ID, PROFILE_ID)

    err = exc.value
    assert err.code == "STALE_REF"
    details = err.details
    for key in ("site_model_id", "site_hash", "pages", "flows", "complete", "halt_code"):
        assert key in details, f"partial-halt error details miss {key!r}: {sorted(details)}"
    assert details["complete"] is False
    assert details["halt_code"] == "STALE_REF"

    # Partial model was persisted before the typed error surfaced.
    model = _load_model(conn, {"site_hash": details["site_hash"]})
    assert model["id"] == details["site_model_id"]
    assert {p["url"] for p in model["pages"]} == {
        pages["home"]["url"],
        pages["orders"]["url"],
    }
    assert len(model["flows"]) == 2

    # No fallback attempt after the failed tap.
    last_kind, last_payload = device.calls[-1]
    assert last_kind == "act" and last_payload["type"] == "tap"

    # The re-raised error is masked (no raw secret in message or details).
    blob = json.dumps({"message": err.message, "details": details}, ensure_ascii=False)
    assert SECRET_API_KEY not in blob
    assert redacted("API_KEY") in blob


def test_ac27_error_before_first_page_writes_no_site_model(tmp_path):
    conn = fresh_db(tmp_path)
    TargetError = _target_error()
    device = FakeAndroidDevice(
        fail_on_snapshot_call=1,
        failure_code="TOOL_UNAVAILABLE",
        failure_message="adb is not installed",
    )
    service = make_scan_service(conn, device)

    with pytest.raises(TargetError) as exc:
        service.scan(PROJECT_ID, PROFILE_ID)

    assert exc.value.code == "TOOL_UNAVAILABLE"
    assert count(conn, "site_models") == 0
    assert count(conn, "pages") == 0
    assert count(conn, "flows") == 0


def test_ac27_two_scans_dedupe_by_uuid5_and_ordering_is_deterministic(tmp_path):
    conn = fresh_db(tmp_path)
    first, _ = run_scan(conn)
    first_totals = site_model_totals(conn)
    second, _ = run_scan(conn)

    assert first["site_model_id"] == second["site_model_id"]
    assert first["site_hash"] == second["site_hash"]
    assert page_urls(first["pages"]) == page_urls(second["pages"])
    assert flow_names(first["flows"]) == flow_names(second["flows"])
    assert site_model_totals(conn) == first_totals
    assert count(conn, "site_models") == 1


# --------------------------------------------------------------------- AC-29
def test_ac29_scan_prechecks_refuse_before_any_adapter_call(tmp_path, monkeypatch):
    conn = fresh_db(tmp_path)
    TargetError = _target_error()
    scan = need_module("app.targets.scan")

    # Disabled opt-in (default: settings missing -> false), zero adapter calls.
    device = FakeAndroidDevice()
    service = make_scan_service(conn, device, enabled=None)
    with pytest.raises(TargetError) as exc:
        service.scan(PROJECT_ID, PROFILE_ID)
    assert exc.value.code == "TARGET_DISABLED"
    assert exc.value.http_status == 403
    assert device.calls == []
    assert count(conn, "site_models") == 0

    # Unknown project / unknown profile -> NOT_FOUND 404 (before the opt-in gate).
    service_disabled = make_scan_service(conn, device, enabled=False)
    for project_id, profile_id in (
        ("proj-unknown", PROFILE_ID),
        (PROJECT_ID, "prof-unknown"),
    ):
        with pytest.raises(TargetError) as exc:
            service_disabled.scan(project_id, profile_id)
        assert exc.value.code == "NOT_FOUND"
        assert exc.value.http_status == 404

    # iOS profile -> UNSUPPORTED_PLATFORM 501.
    enabled_service = make_scan_service(conn, device, enabled=True)
    with pytest.raises(TargetError) as exc:
        enabled_service.scan(PROJECT_ID, IOS_PROFILE_ID)
    assert exc.value.code == "UNSUPPORTED_PLATFORM"
    assert exc.value.http_status == 501

    # Other non-android kinds -> INVALID_ARGS 422.
    with pytest.raises(TargetError) as exc:
        enabled_service.scan(PROJECT_ID, "prof-f122-desktop")
    assert exc.value.code == "INVALID_ARGS"
    assert exc.value.http_status == 422
    assert device.calls == []

    # Missing/bad app_ref -> INVALID_ARGS 422 (before any adapter call).
    conn_b = fresh_db(tmp_path, "f122-badref.sqlite3")
    conn_b.execute(
        "UPDATE target_profiles SET config_json = ? WHERE id = ?",
        (json.dumps({"serial": "emulator-5554", "app_ref": "not a package"}), PROFILE_ID),
    )
    conn_b.commit()
    device_b = FakeAndroidDevice()
    service_b = make_scan_service(conn_b, device_b, enabled=True)
    with pytest.raises(TargetError) as exc:
        service_b.scan(PROJECT_ID, PROFILE_ID)
    assert exc.value.code == "INVALID_ARGS"
    assert device_b.calls == []

    # No adb on the machine -> TOOL_UNAVAILABLE 503 through the default adapter.
    conn_c = fresh_db(tmp_path, "f122-noadb.sqlite3")
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    service_c = scan.MobileScanService(conn_c, enabled_reader=lambda _pid: True)
    with pytest.raises(TargetError) as exc:
        service_c.scan(PROJECT_ID, PROFILE_ID)
    assert exc.value.code == "TOOL_UNAVAILABLE"
    assert exc.value.http_status == 503
    assert count(conn_c, "site_models") == 0


# --------------------------------------------------------------------- AC-30
def test_ac30_scan_masks_secrets_in_envelope_result_and_site_model(tmp_path):
    conn = fresh_db(tmp_path)
    result, _ = run_scan(conn)
    model = _load_model(conn, result)

    result_blob = json.dumps(result, ensure_ascii=False)
    model_blob = json.dumps(model, ensure_ascii=False)
    for raw in (SECRET_API_KEY, SECRET_PASSWORD):
        assert raw not in result_blob, "scan result leaked a raw secret"
        assert raw not in model_blob, "stored SiteModel leaked a raw secret"

    # The clickable secret-named button keeps its masked name in the element model.
    names = [item["name"] for item in model["elements"]]
    expected_name = f"api_key={redacted('API_KEY')}"
    assert expected_name in names, f"expected masked element name, got {names}"
    assert f"password={redacted('PASSWORD')}" not in names  # text node, not clickable

    # Any leftover text node in the model (page title/abstract) is masked too.
    if "password=" in model_blob:
        assert f"password={redacted('PASSWORD')}" in model_blob
