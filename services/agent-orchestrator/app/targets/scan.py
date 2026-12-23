"""Mobile E2E context scan — Android adapter → SiteModel (M-021 / F-122, D-2, D-4).

Drives only ``snapshot`` / ``act(launch|tap|back)`` on the injected F-075
Android adapter, builds the D-2 SiteModel payload (one flow per screen, tap
edges for screen transitions and self loops, back edges for discovered
screens), and saves it through the frozen ``SiteModelStore`` (6 tables, uuid5
ids, no schema change).
"""
import hashlib
import json
import re
import sqlite3
from typing import Any, Callable

from app.explorer.store import SiteModelStore
from app.security.secret_masker import mask_value
from app.targets import android as android_adapter
from app.targets import store as target_store
from app.targets.core import is_targets_enabled
from app.targets.envelope import DEFAULT_MAX_NODES
from app.targets.errors import TargetError

DEFAULT_MAX_SCREENS = 10
DEFAULT_MAX_STEPS = 60
MAX_SCREENS_CEILING = 50
MAX_STEPS_CEILING = 300

_APP_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def _bounds(node: dict[str, Any]) -> list[int]:
    raw = node.get("bounds_px")
    if isinstance(raw, (list, tuple)) and len(raw) == 4:
        try:
            return [int(value) for value in raw]
        except (TypeError, ValueError):
            pass
    return [0, 0, 0, 0]


def _node_key(node: dict[str, Any]) -> tuple[Any, ...]:
    b = _bounds(node)
    return (
        b[1],
        b[0],
        b[2],
        b[3],
        str(node.get("role") or ""),
        str(node.get("name") or ""),
        str(node.get("resource_id") or ""),
        str(node.get("class_name") or ""),
    )


def _is_interactive(node: dict[str, Any]) -> bool:
    return node.get("clickable") is True and node.get("enabled", True) is not False


def _screen_digest(nodes: list[dict[str, Any]]) -> str:
    """Canonical screen hash: roles/names/resources/classes/clickable only."""
    pairs = [
        [
            node.get("role"),
            node.get("name"),
            node.get("resource_id"),
            node.get("class_name"),
            bool(node.get("clickable")),
        ]
        for node in nodes
    ]
    canonical = json.dumps(pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _screen_key(nodes: list[dict[str, Any]]) -> str:
    return _screen_digest(nodes)[:16]


def _bounds_text(node: dict[str, Any]) -> str:
    b = _bounds(node)
    return f"[{b[0]},{b[1]}][{b[2]},{b[3]}]"


def _locators(node: dict[str, Any]) -> list[dict[str, str]]:
    locators: list[dict[str, str]] = []
    resource_id = str(node.get("resource_id") or "")
    name = str(node.get("name") or "")
    value = str(node.get("value") or "")
    if resource_id:
        locators.append({"strategy": "resource_id", "value": resource_id})
    locators.append({"strategy": "accessibility_id", "value": name})
    if value and value != name:
        locators.append({"strategy": "text", "value": value})
    locators.append(
        {
            "strategy": "class_bounds",
            "value": f"{node.get('class_name') or ''}{_bounds_text(node)}",
        }
    )
    return locators


def _candidate_specs(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Interactive candidates in D-2 order with stable/ambiguous element flags.

    ``SiteModelStore`` resolves a flow-edge trigger by ``(page_url, role, name)``
    and drops role+name keys that collide on one page as ambiguous. To keep every
    tap edge bound to its element, the *stored* role of a later duplicate gets an
    ordinal suffix (``button#2``); the semantic ``ambiguous``/``stable`` flags are
    still computed from the original role+name pair.
    """
    # D-2 order by bounds first; the envelope's bounds_px tie (and XML document
    # order) is the deterministic fallback when bounds are equal/unparsed.
    indexed = [(index, node) for index, node in enumerate(nodes) if _is_interactive(node)]
    indexed.sort(
        key=lambda pair: (
            _bounds(pair[1])[1],
            _bounds(pair[1])[0],
            _bounds(pair[1])[2],
            _bounds(pair[1])[3],
            pair[0],
        )
    )
    interactive = [node for _index, node in indexed]
    counts: dict[tuple[str, str], int] = {}
    for node in interactive:
        key = (str(node.get("role") or ""), str(node.get("name") or ""))
        counts[key] = counts.get(key, 0) + 1
    first_seen: dict[tuple[str, str], int] = {}
    specs: list[dict[str, Any]] = []
    for ordinal, node in enumerate(interactive):
        role = str(node.get("role") or "")
        name = str(node.get("name") or "")
        resource_id = str(node.get("resource_id") or "")
        key = (role, name)
        duplicate = counts[key] > 1
        stored_role = role
        if duplicate:
            if key in first_seen:
                stored_role = f"{role}#{ordinal}"
            else:
                first_seen[key] = ordinal
        stable = bool(resource_id) or not duplicate
        specs.append(
            {
                "node": node,
                "ordinal": ordinal,
                "role": stored_role,
                "name": name,
                "resource_id": resource_id,
                "locators": _locators(node),
                "stable": stable,
                "ambiguous": duplicate,
                "review_flag": not stable,
            }
        )
    return specs


def _title(nodes: list[dict[str, Any]]) -> str:
    for node in nodes:
        if node.get("role") == "text" and node.get("name"):
            return str(node["name"])
    for node in nodes:
        if node.get("name"):
            return str(node["name"])
    return ""


def _int_bound(value: Any, *, name: str, default: int, ceiling: int) -> int:
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise TargetError("INVALID_ARGS", f"{name} must be a positive integer")
    if value <= 0 or value > ceiling:
        raise TargetError(
            "INVALID_ARGS", f"{name} must be between 1 and {ceiling}"
        )
    return value


class _Halts:
    def __init__(self) -> None:
        self.codes: list[str] = []

    def add(self, code: str) -> None:
        if code not in self.codes:
            self.codes.append(code)


class MobileScanService:
    """One deterministic Android scan → one SiteModel version (D-2, D-4)."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        *,
        settings: Any = None,
        enabled_reader: Callable[[str], bool] | None = None,
        adapter_factory: Callable[[dict[str, Any]], Any] | None = None,
    ) -> None:
        self._conn = conn
        self._settings = settings
        self._enabled_reader = enabled_reader
        self._adapter_factory = adapter_factory

    def _enabled(self, project_id: str) -> bool:
        if self._enabled_reader is not None:
            return bool(self._enabled_reader(project_id))
        return is_targets_enabled(self._settings, project_id)

    def _build_adapter(self, profile: dict[str, Any]) -> Any:
        if self._adapter_factory is not None:
            return self._adapter_factory(profile)
        return android_adapter.AndroidTargetAdapter(max_nodes=DEFAULT_MAX_NODES)

    def scan(
        self,
        project_id: Any,
        profile_id: Any,
        *,
        max_screens: Any = None,
        max_steps: Any = None,
    ) -> dict[str, Any]:
        # D-4 pre-checks, in order: existence → opt-in → kind → args → tools.
        if not isinstance(project_id, str) or not target_store.project_exists(
            self._conn, project_id
        ):
            raise TargetError("NOT_FOUND", "unknown project")
        profile = (
            target_store.get_profile(self._conn, project_id, profile_id)
            if isinstance(profile_id, str)
            else None
        )
        if profile is None:
            raise TargetError("NOT_FOUND", "unknown target profile")
        if not self._enabled(project_id):
            raise TargetError("TARGET_DISABLED", "mobile targets require explicit opt-in")
        kind = profile.get("kind")
        if kind == "ios":
            raise TargetError(
                "UNSUPPORTED_PLATFORM", "iOS target scanning is deferred (F-076)"
            )
        if kind != "android":
            raise TargetError("INVALID_ARGS", "mobile scan requires an android profile")
        raw_config = profile.get("config")
        config: dict[str, Any] = raw_config if isinstance(raw_config, dict) else {}
        app_ref = config.get("app_ref")
        if not isinstance(app_ref, str) or not _APP_REF_RE.match(app_ref):
            raise TargetError("INVALID_ARGS", "android profile app_ref is missing or invalid")
        screens_cap = _int_bound(
            max_screens,
            name="max_screens",
            default=DEFAULT_MAX_SCREENS,
            ceiling=MAX_SCREENS_CEILING,
        )
        steps_cap = _int_bound(
            max_steps,
            name="max_steps",
            default=DEFAULT_MAX_STEPS,
            ceiling=MAX_STEPS_CEILING,
        )

        adapter = self._build_adapter(profile)
        max_nodes_value = getattr(adapter, "_max_nodes", None)
        max_nodes = (
            max_nodes_value
            if isinstance(max_nodes_value, int)
            and not isinstance(max_nodes_value, bool)
            and max_nodes_value > 0
            else DEFAULT_MAX_NODES
        )
        bounds = {
            "max_screens": screens_cap,
            "max_steps": steps_cap,
            "max_nodes": max_nodes,
        }

        scan_state: dict[str, Any] = {
            "halts": _Halts(),
            "pages": {},
            "edges": [],
            "edge_keys": set(),
            "steps": 0,
            "stopped": False,
            "snapshot_id": None,
            "current_nodes": [],
            "complete": True,
        }

        def _check_cap() -> bool:
            if scan_state["steps"] >= steps_cap:
                scan_state["halts"].add("max_steps")
                scan_state["complete"] = False
                scan_state["stopped"] = True
                return False
            return True

        def _snapshot() -> dict[str, Any]:
            env = adapter.snapshot(profile, enabled=True)
            scan_state["steps"] += 1
            scan_state["snapshot_id"] = env.get("snapshot_id")
            scan_state["current_nodes"] = list(env.get("nodes") or [])
            if env.get("truncated"):
                scan_state["halts"].add("node_cap")
                scan_state["complete"] = False
            return env

        def _act(action: dict[str, Any], ref: str | None = None) -> None:
            adapter.act(scan_state["snapshot_id"], ref, action)
            scan_state["steps"] += 1

        def _page_url(nodes: list[dict[str, Any]]) -> tuple[str, str]:
            key = _screen_key(nodes)
            return key, f"android://{app_ref}/{key}"

        def _add_edge(
            flow_name: str,
            from_url: str,
            to_url: str,
            trigger: dict[str, Any] | None,
        ) -> None:
            trigger_key = (
                None
                if trigger is None
                else (
                    trigger.get("page_url"),
                    trigger.get("role"),
                    trigger.get("name"),
                )
            )
            key = (flow_name, from_url, to_url, trigger_key)
            if key in scan_state["edge_keys"]:
                return
            scan_state["edge_keys"].add(key)
            scan_state["edges"].append(
                {
                    "flow_name": flow_name,
                    "from_url": from_url,
                    "to_url": to_url,
                    "trigger": trigger,
                }
            )

        def _record_page(
            env: dict[str, Any], key: str, url: str, depth: int, parent_url: str | None
        ) -> None:
            nodes = list(env.get("nodes") or [])
            scan_state["pages"][url] = {
                "key": key,
                "url": url,
                "title": _title(nodes),
                "depth": depth,
                "parent_url": parent_url,
                "nodes": nodes,
                "specs": _candidate_specs(nodes),
                "truncated_reason": "node_cap" if env.get("truncated") else None,
            }

        def _explore(
            env: dict[str, Any], key: str, url: str, depth: int, parent_url: str | None
        ) -> None:
            _record_page(env, key, url, depth, parent_url)
            page = scan_state["pages"][url]
            specs = page["specs"]
            if page["truncated_reason"] == "node_cap" or not specs:
                return
            if len(scan_state["pages"]) >= screens_cap:
                scan_state["halts"].add("max_screens")
                scan_state["complete"] = False
                scan_state["stopped"] = True
                return
            for spec in specs:
                current_specs = _candidate_specs(scan_state["current_nodes"])
                if spec["ordinal"] < len(current_specs):
                    node = current_specs[spec["ordinal"]]["node"]
                else:
                    node = spec["node"]
                if scan_state["stopped"] or not _check_cap():
                    return
                ref = node.get("ref") if isinstance(node, dict) else None
                _act({"type": "tap"}, ref)
                if not _check_cap():
                    return
                env2 = _snapshot()
                nodes2 = list(env2.get("nodes") or [])
                if not nodes2:
                    scan_state["complete"] = False
                    raise TargetError(
                        "TARGET_ERROR", "app left the foreground during scan"
                    )
                key2, url2 = _page_url(nodes2)
                # Every observed tap yields a tap edge (self loops included).
                _add_edge(
                    f"{app_ref}:{key}",
                    url,
                    url2,
                    {
                        "page_url": url,
                        "role": str(spec["role"] or ""),
                        "name": str(spec["name"] or ""),
                    },
                )
                if url2 not in scan_state["pages"]:
                    if len(scan_state["pages"]) >= screens_cap:
                        scan_state["halts"].add("max_screens")
                        scan_state["complete"] = False
                        scan_state["stopped"] = True
                        return
                    _explore(env2, key2, url2, depth + 1, url)
                    if scan_state["stopped"]:
                        return
                    # Back from the newly discovered screen to this one.
                    if not _check_cap():
                        return
                    _act({"type": "back"})
                    if not _check_cap():
                        return
                    env3 = _snapshot()
                    _add_edge(f"{app_ref}:{key2}", url2, url, None)
                    scan_state["snapshot_id"] = env3.get("snapshot_id")
                elif url2 != url:
                    # Visited screen reached by a new transition: restore this one.
                    if not _check_cap():
                        return
                    _act({"type": "back"})
                    if not _check_cap():
                        return
                    env3 = _snapshot()
                    scan_state["snapshot_id"] = env3.get("snapshot_id")
                else:
                    scan_state["snapshot_id"] = env2.get("snapshot_id")

        entry_url = f"android://{app_ref}/"
        try:
            _snapshot()  # creates the snapshot id the launch action needs
            _act({"type": "launch", "app_ref": app_ref})
            entry = _snapshot()
            entry_nodes = list(entry.get("nodes") or [])
            if not entry_nodes:
                scan_state["complete"] = False
                raise TargetError("TARGET_ERROR", "app did not present a first screen")
            entry_key, entry_url = _page_url(entry_nodes)
            _explore(entry, entry_key, entry_url, 0, None)
        except TargetError as exc:
            masked = mask_value(
                {
                    "message": exc.message,
                    "details": dict(exc.details),
                    "code": exc.code,
                }
            )
            if not scan_state["pages"]:
                raise TargetError(
                    str(masked["code"]), str(masked["message"]), masked["details"]
                ) from None
            summary = self._persist(
                project_id, profile_id, app_ref, entry_url, scan_state, bounds
            )
            details = dict(masked["details"])
            details.update(
                {
                    "site_model_id": summary["site_model_id"],
                    "site_hash": summary["site_hash"],
                    "pages": summary["pages"],
                    "flows": summary["flows"],
                    "complete": False,
                    "halt_code": str(masked["code"]),
                }
            )
            raise TargetError(
                str(masked["code"]), str(masked["message"]), details
            ) from None

        if not scan_state["complete"]:
            if not scan_state["halts"].codes:
                scan_state["halts"].add("max_steps")
        return self._persist(
            project_id, profile_id, app_ref, entry_url, scan_state, bounds
        )

    def _persist(
        self,
        project_id: str,
        profile_id: str,
        app_ref: str,
        entry_url: str,
        state: dict[str, Any],
        bounds: dict[str, int],
    ) -> dict[str, Any]:
        pages = list(state["pages"].values())
        ordered_pages = sorted(pages, key=lambda page: (page["depth"], page["url"]))
        flows = [
            {"name": f"{app_ref}:{page['key']}", "entry_url": page["url"]}
            for page in ordered_pages
        ]
        elements: list[dict[str, Any]] = []
        for page in ordered_pages:
            for spec in page["specs"]:
                elements.append(
                    {
                        "page_url": page["url"],
                        "ref": None,
                        "ordinal": spec["ordinal"],
                        "role": spec["role"],
                        "name": spec["name"],
                        "name_source": "resource_id" if spec["resource_id"] else "accessibility",
                        "locators": spec["locators"],
                        "stable": spec["stable"],
                        "ambiguous": spec["ambiguous"],
                        "review_flag": spec["review_flag"],
                        "required": False,
                    }
                )
        elements.sort(key=lambda element: (element["page_url"], element["ordinal"]))
        edges = sorted(
            state["edges"],
            key=lambda edge: (
                str(edge["flow_name"]),
                str(edge["from_url"]),
                str(edge["to_url"]),
                ""
                if edge["trigger"] is None
                else f"{edge['trigger'].get('role')}|{edge['trigger'].get('name')}",
            ),
        )
        payload = mask_value(
            {
                "project_id": project_id,
                "entry_url": entry_url,
                "pages": [
                    {
                        "url": page["url"],
                        "title": page["title"],
                        "depth": page["depth"],
                        "state": "ok",
                        "content_hash": _screen_digest(page["nodes"]),
                        "parent_url": page["parent_url"],
                        "truncated_reason": page["truncated_reason"],
                    }
                    for page in ordered_pages
                ],
                "elements": elements,
                "flows": flows,
                "flow_edges": edges,
                "api_ops": [],
            }
        )
        store = SiteModelStore(self._conn)
        site_hash = store.save(payload)
        model = store.load(site_hash, project_id=project_id)
        site_model_id = str(model["id"]) if model else ""
        return {
            "project_id": project_id,
            "profile_id": profile_id,
            "app_ref": app_ref,
            "site_model_id": site_model_id,
            "site_hash": site_hash,
            "pages": [page["url"] for page in ordered_pages],
            "flows": [flow["name"] for flow in flows],
            "complete": bool(state["complete"]),
            "bounds": dict(bounds),
            "halts": list(state["halts"].codes),
        }
