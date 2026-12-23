"""Shared fixtures for the M-021 / F-122 acceptance oracles (AC-26..AC-32).

Not a test module (its name does not start with ``test_``). Production imports
happen inside helpers so an unfinished module fails the calling test
(expected-red at wave 1) instead of breaking collection of the whole file.

Pinned to ``design/00-design-plan.md`` (D-1..D-3) and ``ba/00-lean-spec.md``:
- ``app.targets.scan.MobileScanService`` and
  ``app.targets.mobile_suite.generate_mobile_suite``;
- the injected ``adapter_factory`` is the offline graph seam and uses only
  ``snapshot(profile, enabled=True)`` and ``act(snapshot_id, ref, action)``;
- screen keys follow the design formula
  ``sha256(canonical_json([[role, name, resource_id, class_name, clickable] ...]))[:16]``.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

PROJECT_ID = "proj-f122"
OTHER_PROJECT_ID = "proj-f122-other"
PROFILE_ID = "prof-f122-android"
IOS_PROFILE_ID = "prof-f122-ios"
DESKTOP_PROFILE_ID = "prof-f122-desktop"
APP_REF = "com.shop.app"
OTHER_APP_REF = "com.other.app"
NOW = "2026-12-23T00:00:00Z"
SECRET_API_KEY = "sk-test-9f8e7d6c5b4a"
SECRET_PASSWORD = "hunter2-secret"


def need_module(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        pytest.fail(f"module {name!r} is not importable yet: {exc}")


def need_attr(obj: Any, *names: str) -> Any:
    for name in names:
        value = getattr(obj, name, None)
        if value is not None:
            return value
    pytest.fail(f"{obj!r} misses every candidate attribute {names!r}")


def redacted(kind: str) -> str:
    """The mask placeholder built in pieces (docs must not carry the literal)."""
    return "[" + "REDACTED_" + kind + "]"


# --------------------------------------------------------------------- graph
def _node(
    class_name: str,
    *,
    text: str = "",
    desc: str = "",
    res: str = "",
    clickable: bool = False,
    enabled: bool = True,
    bounds: str = "[0,0][0,0]",
) -> str:
    return (
        f'<node text="{text}" content-desc="{desc}" class="{class_name}"'
        f' resource-id="{res}" clickable="{str(clickable).lower()}"'
        f' enabled="{str(enabled).lower()}" bounds="{bounds}" />'
    )


def _xml(*nodes: str) -> str:
    return '<hierarchy rotation="0">' + "".join(nodes) + "</hierarchy>"


SCREENS: dict[str, str] = {
    "home": _xml(
        _node("android.widget.TextView", text="Shop Home", bounds="[0,0][720,80]"),
        _node(
            "android.widget.Button",
            text="Orders",
            res="com.shop.app:id/orders",
            clickable=True,
            bounds="[40,200][240,280]",
        ),
        _node(
            "android.widget.Button",
            text="Search",
            res="com.shop.app:id/search",
            clickable=True,
            bounds="[40,320][240,400]",
        ),
        _node(
            "android.widget.Button",
            text="Profile",
            res="com.shop.app:id/profile",
            clickable=True,
            bounds="[40,440][240,520]",
        ),
        _node(
            "android.widget.Button",
            text="Disabled",
            res="com.shop.app:id/disabled",
            clickable=True,
            enabled=False,
            bounds="[40,560][240,640]",
        ),
    ),
    "orders": _xml(
        _node("android.widget.TextView", text="Orders", bounds="[0,0][720,80]"),
        _node(
            "android.widget.Button",
            text="First order",
            clickable=True,
            bounds="[40,200][400,280]",
        ),
    ),
    "search": _xml(
        _node("android.widget.TextView", text="Search", bounds="[0,0][720,80]"),
        _node(
            "android.widget.Button",
            text="Filter",
            res="com.shop.app:id/filter_a",
            clickable=True,
            bounds="[40,200][200,280]",
        ),
        _node(
            "android.widget.Button",
            text="Filter",
            res="com.shop.app:id/filter_b",
            clickable=True,
            bounds="[240,200][400,280]",
        ),
        _node(
            "android.widget.Button",
            text="More",
            clickable=True,
            bounds="[40,320][240,400]",
        ),
        _node(
            "android.widget.Button",
            text="More",
            clickable=True,
            bounds="[240,320][400,400]",
        ),
    ),
    "profile": _xml(
        _node("android.widget.TextView", text="Account", bounds="[0,0][720,80]"),
        _node(
            "android.widget.TextView",
            text=f"password={SECRET_PASSWORD}",
            bounds="[0,100][720,160]",
        ),
        _node(
            "android.widget.Button",
            text="Save",
            res="com.shop.app:id/save",
            clickable=True,
            bounds="[40,320][240,400]",
        ),
        _node(
            "android.widget.Button",
            text=f"api_key={SECRET_API_KEY}",
            res="com.shop.app:id/rotate",
            clickable=True,
            bounds="[40,440][240,520]",
        ),
    ),
}

#: (current screen, resource_id-or-name) -> target screen; unmapped taps stay put.
TRANSITIONS: dict[tuple[str, str], str] = {
    ("home", "com.shop.app:id/orders"): "orders",
    ("home", "com.shop.app:id/search"): "search",
    ("home", "com.shop.app:id/profile"): "profile",
    ("orders", "First order"): "orders",
    ("search", "com.shop.app:id/filter_a"): "search",
    ("search", "com.shop.app:id/filter_b"): "search",
    ("search", "More"): "search",
    ("profile", "com.shop.app:id/save"): "profile",
    ("profile", "com.shop.app:id/rotate"): "profile",
}


def screen_key(envelope: dict[str, Any]) -> str:
    """The design formula for a screen identity (refs and snapshot ids ignored)."""
    pairs = [
        [
            node.get("role"),
            node.get("name"),
            node.get("resource_id"),
            node.get("class_name"),
            bool(node.get("clickable")),
        ]
        for node in envelope.get("nodes", [])
    ]
    canonical = json.dumps(pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def expected_pages() -> dict[str, dict[str, Any]]:
    """Envelopes + expected page urls for every fixture screen (masked)."""
    android = need_module("app.targets.android")
    out: dict[str, dict[str, Any]] = {}
    for name, xml in SCREENS.items():
        envelope = android.parse_uiautomator_xml(xml, f"sid-{name}")
        key = screen_key(envelope)
        out[name] = {
            "key": key,
            "url": f"android://{APP_REF}/{key}",
            "envelope": envelope,
        }
    return out


def expected_flow_order(pages: dict[str, dict[str, Any]]) -> list[str]:
    """BFS order: entry home first, then depth-1 pages sorted by url."""
    return ["home"] + sorted(
        ["orders", "search", "profile"], key=lambda name: pages[name]["url"]
    )


def expected_flow_names(pages: dict[str, dict[str, Any]]) -> list[str]:
    return [
        f"{APP_REF}:{pages[name]['key']}" for name in expected_flow_order(pages)
    ]


# ------------------------------------------------------------------ fake device
class FakeAndroidDevice:
    """A tiny graph-replay Android device behind the ``AndroidTargetAdapter`` seam."""

    def __init__(
        self,
        *,
        fail_on_key: str | None = None,
        failure_code: str = "STALE_REF",
        failure_message: str = "tap target is stale",
        fail_on_snapshot_call: int | None = None,
        start: str = "home",
    ) -> None:
        self.current = start
        self.history: list[str] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.fail_on_key = fail_on_key
        self.fail_on_snapshot_call = fail_on_snapshot_call
        self.failure_code = failure_code
        self.failure_message = failure_message
        self._failed = False
        self.snapshot_count = 0
        self.tap_count = 0

    # -- device state ------------------------------------------------------
    def current_xml(self) -> str:
        return SCREENS[self.current]

    def launch(self, app_ref: str) -> None:
        if not isinstance(app_ref, str) or not app_ref:
            raise_failure("INVALID_ARGS", "app_ref is required for launch")
        self.history = []
        self.current = "home"

    def back(self) -> None:
        self.current = self.history.pop() if self.history else self.current

    def tap(self, key: str) -> None:
        self.tap_count += 1
        if not self._failed and key == self.fail_on_key:
            self._failed = True
            raise_failure(self.failure_code, self.failure_message)
        target = TRANSITIONS.get((self.current, key))
        if target is None or target == self.current:
            return
        self.history.append(self.current)
        self.current = target

    def snapshot_gate(self) -> None:
        self.snapshot_count += 1
        if (
            not self._failed
            and self.fail_on_snapshot_call is not None
            and self.snapshot_count == self.fail_on_snapshot_call
        ):
            self._failed = True
            raise_failure(self.failure_code, self.failure_message)

    def node_key(self, envelope: Any, ref: Any) -> str | None:
        if not isinstance(envelope, dict) or not isinstance(ref, str):
            return None
        for node in envelope.get("nodes", []):
            if node.get("ref") == ref:
                return str(node.get("resource_id") or node.get("name") or "")
        return None


def raise_failure(code: str, message: str, details: dict[str, Any] | None = None) -> None:
    from app.targets.errors import TargetError

    raise TargetError(code, message, details)


class FakeAndroidAdapter:
    """Envelope-level adapter double implementing the exact F-075 seam."""

    def __init__(self, device: FakeAndroidDevice, max_nodes: int = 150, *_a: Any, **_k: Any) -> None:
        self.device = device
        self._max_nodes = max_nodes
        self._snapshots: dict[str, dict[str, Any]] = {}

    def snapshot(self, profile: Any, *, enabled: Any = None, **_kwargs: Any) -> dict[str, Any]:
        from app.targets.android import parse_uiautomator_xml
        from app.targets.envelope import clean_scalar, new_snapshot_id

        self.device.calls.append(("snapshot", {"screen": self.device.current}))
        if enabled is not True:
            raise_failure("TARGET_DISABLED", "android target requires explicit opt-in")
        self.device.snapshot_gate()
        snapshot_id = new_snapshot_id()
        envelope = parse_uiautomator_xml(
            self.device.current_xml(), snapshot_id, max_nodes=self._max_nodes
        )
        config = profile.get("config") if isinstance(profile, dict) else {}
        if not isinstance(config, dict):
            config = {}
        app_ref = config.get("app_ref")
        envelope["app_ref"] = clean_scalar(app_ref) if app_ref else None
        envelope["device_ref"] = clean_scalar(config.get("serial"))
        self._snapshots[snapshot_id] = envelope
        return envelope

    def act(self, snapshot_id: Any, ref: Any, action: Any) -> dict[str, Any]:
        action_type = action.get("type") if isinstance(action, dict) else None
        key = self.device.node_key(self._snapshots.get(snapshot_id), ref)
        self.device.calls.append(
            ("act", {"type": action_type, "screen": self.device.current, "key": key})
        )
        if action_type not in ("launch", "tap", "back"):
            raise_failure("INVALID_ARGS", f"action {action_type!r} is not navigation")
        if action_type == "launch":
            self.device.launch(action.get("app_ref"))
        elif action_type == "back":
            self.device.back()
        else:
            if key is None:
                raise_failure("STALE_REF", "ref is not part of the remembered snapshot")
            self.device.tap(key)
        return {"ok": True, "action": action_type, "snapshot_id": snapshot_id, "ref": ref}


# ----------------------------------------------------------------------- db
def fresh_db(tmp_path: Path, name: str = "f122.sqlite3") -> sqlite3.Connection:
    storage = need_module("app.storage")
    migrations = need_module("app.storage.migrations")
    conn = storage.open_connection(tmp_path / name)
    storage.initialize_schema(conn)
    migrations.migrate(conn)
    assert migrations.current_version(conn) == 10
    assert migrations.SCHEMA_VERSION == 10, "F-122 keeps schema v10 (AC-32)"
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    add_profile(conn, PROJECT_ID, PROFILE_ID, "android", {"serial": "emulator-5554", "app_ref": APP_REF})
    add_profile(conn, PROJECT_ID, IOS_PROFILE_ID, "ios", {"udid": "00008030-0011223344556677"})
    add_profile(conn, PROJECT_ID, DESKTOP_PROFILE_ID, "desktop", {})
    add_profile(conn, OTHER_PROJECT_ID, "prof-other-android", "android", {"serial": "emulator-5556", "app_ref": APP_REF})
    return conn


def seed_project(conn: sqlite3.Connection, project_id: str) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, project_id, NOW, NOW),
    )
    conn.commit()


def add_profile(
    conn: sqlite3.Connection,
    project_id: str,
    profile_id: str,
    kind: str,
    config: dict[str, Any],
) -> None:
    from app.security.secret_masker import mask_value

    masked = mask_value(config)
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (
            profile_id,
            project_id,
            kind,
            profile_id,
            json.dumps(masked, ensure_ascii=False, sort_keys=True),
            NOW,
        ),
    )
    conn.commit()


def count(conn: sqlite3.Connection, table: str, where: str = "", params: tuple = ()) -> int:
    sql = f"SELECT COUNT(*) FROM {table}"
    if where:
        sql += f" WHERE {where}"
    row = conn.execute(sql, params).fetchone()
    return int(row[0])


def site_model_totals(conn: sqlite3.Connection, project_id: str = PROJECT_ID) -> dict[str, int]:
    model_ids = [
        str(row[0])
        for row in conn.execute(
            "SELECT id FROM site_models WHERE project_id = ?", (project_id,)
        ).fetchall()
    ]
    totals = {"site_models": len(model_ids)}
    for table in ("pages", "elements", "flows", "flow_edges", "api_ops"):
        totals[table] = count(conn, table)
    return totals


# -------------------------------------------------------------------- services
def make_scan_service(
    conn: sqlite3.Connection,
    device: FakeAndroidDevice,
    *,
    enabled: bool | None = True,
    max_nodes: int = 150,
):
    scan = need_module("app.targets.scan")
    kwargs: dict[str, Any] = {
        "adapter_factory": lambda profile: FakeAndroidAdapter(device, max_nodes=max_nodes),
    }
    if enabled is not None:
        kwargs["enabled_reader"] = lambda _pid: enabled
    return scan.MobileScanService(conn, **kwargs)


def run_scan(
    conn: sqlite3.Connection,
    device: FakeAndroidDevice | None = None,
    *,
    enabled: bool | None = True,
    max_nodes: int = 150,
    **kwargs: Any,
):
    device = device or FakeAndroidDevice()
    service = make_scan_service(conn, device, enabled=enabled, max_nodes=max_nodes)
    result = service.scan(PROJECT_ID, PROFILE_ID, **kwargs)
    return result, device


def generate_suite(repository: Any, conn: sqlite3.Connection, **kwargs: Any):
    suite_mod = need_module("app.targets.mobile_suite")
    params: dict[str, Any] = {
        "project_id": PROJECT_ID,
        "profile_id": PROFILE_ID,
    }
    params.update(kwargs)
    return suite_mod.generate_mobile_suite(repository, conn, **params)


def patch_android_adapter(
    monkeypatch: Any,
    device: FakeAndroidDevice,
    *,
    max_nodes: int = 150,
):
    """Replace the F-075 adapter class so route tests stay offline."""
    android_mod = need_module("app.targets.android")
    created: list[Any] = []

    def factory(*_args: Any, **kwargs: Any) -> FakeAndroidAdapter:
        created.append(kwargs)
        return FakeAndroidAdapter(device, max_nodes=kwargs.get("max_nodes", max_nodes))

    monkeypatch.setattr(android_mod, "AndroidTargetAdapter", factory)
    scan_mod = need_module("app.targets.scan")
    if hasattr(scan_mod, "AndroidTargetAdapter"):
        monkeypatch.setattr(scan_mod, "AndroidTargetAdapter", factory)
    return created


# ------------------------------------------------------------------ projections
def halt_codes(result: dict[str, Any]) -> list[str]:
    codes: list[str] = []
    for item in result.get("halts") or []:
        if isinstance(item, str):
            codes.append(item)
        elif isinstance(item, dict):
            codes.append(
                str(item.get("code") or item.get("halt_code") or item.get("reason") or "")
            )
    return codes


def page_urls(value: Any) -> list[str]:
    out: list[str] = []
    for item in value or []:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            out.append(str(item.get("url") or item.get("page_url") or ""))
    return out


def flow_names(value: Any) -> list[str]:
    out: list[str] = []
    for item in value or []:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            out.append(str(item.get("name") or item.get("flow_name") or ""))
    return out


def locator_strategies(locators: Any) -> list[str]:
    out: list[str] = []
    for item in locators or []:
        if isinstance(item, dict):
            out.append(
                str(
                    item.get("strategy")
                    or item.get("kind")
                    or item.get("type")
                    or item.get("by")
                    or ""
                )
            )
    return out


def step_action(step: Any) -> str:
    if not isinstance(step, dict):
        return ""
    return str(step.get("action") or step.get("type") or "")
