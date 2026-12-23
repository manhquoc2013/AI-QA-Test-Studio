"""Mobile E2E suite generation from a scanned SiteModel (M-021 / F-122, D-3).

Reads one persisted Android SiteModel, names the suite ``android:e2e:<app_ref>``
and writes — inside ONE ``repository.write_tx`` transaction — the story,
scenario, content-addressed case (``mcase-<hash>``), replay ``steps`` with
F-077 ``machine_checks`` and ``target_bindings`` rows for every case.
"""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Callable

from app.explorer.store import SiteModelStore
from app.repository.repository import is_unique_conflict
from app.security.secret_masker import mask_value
from app.targets import APP_REF_RE
from app.targets import store as target_store
from app.targets.core import is_targets_enabled
from app.targets.errors import TargetError


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _digest(parts: Any) -> str:
    canonical = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _model_by_id(conn: sqlite3.Connection, project_id: str, site_model_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT site_hash FROM site_models WHERE id = ? AND project_id = ?",
        (site_model_id, project_id),
    ).fetchone()
    if row is None:
        raise TargetError("NOT_FOUND", "unknown site model")
    try:
        model = SiteModelStore(conn).load(str(row[0]), project_id=project_id)
    except KeyError:
        raise TargetError("NOT_FOUND", "unknown site model") from None
    if model is None:
        raise TargetError("NOT_FOUND", "unknown site model")
    return model


def _load_model(
    conn: sqlite3.Connection,
    project_id: str,
    site_hash: Any,
    site_model_id: Any,
) -> dict[str, Any]:
    store = SiteModelStore(conn)
    if isinstance(site_model_id, str) and site_model_id:
        return _model_by_id(conn, project_id, site_model_id)
    if isinstance(site_hash, str) and site_hash:
        try:
            model = store.load(site_hash, project_id=project_id)
        except KeyError:
            raise TargetError("NOT_FOUND", "unknown site model hash") from None
        if model is None:
            raise TargetError("NOT_FOUND", "unknown site model hash")
        return model
    latest = store.latest(project_id)
    if not latest:
        raise TargetError("NOT_FOUND", "no site model for project")
    return latest


def _transition_path(
    entry_url: str, page_url: str, tap_edges: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """BFS path of tap edges from the entry page to ``page_url``."""
    if page_url == entry_url:
        return []
    adjacency: dict[str, list[dict[str, Any]]] = {}
    for edge in tap_edges:
        adjacency.setdefault(str(edge["from_url"]), []).append(edge)
    seen = {entry_url}
    queue: list[tuple[str, list[dict[str, Any]]]] = [(entry_url, [])]
    while queue:
        current, path = queue.pop(0)
        for edge in adjacency.get(current, []):
            target = str(edge["to_url"])
            if target == current or target in seen:
                continue
            next_path = path + [edge]
            if target == page_url:
                return next_path
            seen.add(target)
            queue.append((target, next_path))
    return []


def _page_elements(model: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    by_page: dict[str, list[dict[str, Any]]] = {}
    for element in model.get("elements") or []:
        by_page.setdefault(str(element.get("page_url") or ""), []).append(element)
    for items in by_page.values():
        items.sort(key=lambda item: int(item.get("ordinal") or 0))
    return by_page


def _locators_for(
    elements: list[dict[str, Any]], role: str, name: str
) -> list[dict[str, Any]]:
    for element in elements:
        if str(element.get("role") or "") == role and str(element.get("name") or "") == name:
            locators = element.get("locators")
            if isinstance(locators, list) and len(locators) >= 2:
                return [dict(item) for item in locators if isinstance(item, dict)]
    return [
        {"strategy": "accessibility_id", "value": name},
        {"strategy": "class_bounds", "value": role},
    ]


def _machine_checks(
    app_ref: str, page: dict[str, Any], elements: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = [{"kind": "app_running", "app_ref": app_ref}]
    seen: set[str] = set()
    title = str(page.get("title") or "")
    if title:
        seen.add(title)
        checks.append({"kind": "ui_contains", "text": title})
    for element in elements:
        name = str(element.get("name") or "")
        if name and name not in seen:
            seen.add(name)
            checks.append({"kind": "ui_contains", "text": name})
    return checks


def _build_case(
    app_ref: str,
    flow: dict[str, Any],
    page: dict[str, Any],
    model: dict[str, Any],
    elements_by_page: dict[str, list[dict[str, Any]]],
    tap_edges: list[dict[str, Any]],
) -> dict[str, Any]:
    flow_name = str(flow["name"])
    page_url = str(flow["entry_url"])
    path = _transition_path(str(model.get("entry_url") or ""), page_url, tap_edges)

    steps: list[dict[str, Any]] = [{"action": "launch", "app_ref": app_ref}]
    bindings: list[dict[str, Any]] = [
        {
            "step_no": 0,
            "role": "app",
            "name": app_ref,
            "locator": {
                "app_ref": app_ref,
                "action": "launch",
                "locators": [{"strategy": "package", "value": app_ref}],
            },
        }
    ]
    step_no = 1
    for edge in path:
        trigger = edge.get("trigger") or {}
        from_url = str(edge["from_url"])
        role = str(trigger.get("role") or "")
        name = str(trigger.get("name") or "")
        locators = _locators_for(elements_by_page.get(from_url, []), role, name)
        steps.append(
            {
                "action": "tap",
                "page_url": from_url,
                "role": role,
                "name": name,
                "locators": locators,
            }
        )
        bindings.append(
            {
                "step_no": step_no,
                "role": role,
                "name": name,
                "locator": {
                    "app_ref": app_ref,
                    "action": "tap",
                    "page_url": from_url,
                    "locators": locators,
                },
            }
        )
        step_no += 1
    for edge in reversed(path):
        child_url = str(edge["to_url"])
        steps.append({"action": "back", "page_url": child_url})
        bindings.append(
            {
                "step_no": step_no,
                "role": "navigation",
                "name": "back",
                "locator": {
                    "app_ref": app_ref,
                    "action": "back",
                    "page_url": child_url,
                    "locators": [],
                },
            }
        )
        step_no += 1

    checks = _machine_checks(app_ref, page, elements_by_page.get(page_url, []))
    payload = mask_value(
        {
            "flow_name": flow_name,
            "page_url": page_url,
            "target_kind": "android",
            "app_ref": app_ref,
            "steps": steps,
            "machine_checks": checks,
            "assertions": checks,
        }
    )
    case_id = "mcase-" + _digest(
        [app_ref, payload["flow_name"], payload["steps"], payload["machine_checks"]]
    )
    scenario_id = "mscn-" + _digest([app_ref, flow_name])
    safe_bindings = [
        {
            "step_no": binding["step_no"],
            "role": binding["role"],
            "name": binding["name"],
            "locator": mask_value(binding["locator"]),
        }
        for binding in bindings
    ]
    return {
        "flow_name": flow_name,
        "page_url": page_url,
        "case_id": case_id,
        "scenario_id": scenario_id,
        "payload": payload,
        "bindings": safe_bindings,
    }


def generate_mobile_suite(
    repository: Any,
    conn: sqlite3.Connection,
    *,
    project_id: Any,
    profile_id: Any,
    site_hash: Any = None,
    site_model_id: Any = None,
    settings: Any = None,
    enabled_reader: Callable[[str], bool] | None = None,
) -> dict[str, Any]:
    if not isinstance(project_id, str) or not target_store.project_exists(conn, project_id):
        raise TargetError("NOT_FOUND", "unknown project")
    profile = (
        target_store.get_profile(conn, project_id, profile_id)
        if isinstance(profile_id, str)
        else None
    )
    if profile is None:
        raise TargetError("NOT_FOUND", "unknown target profile")
    if enabled_reader is not None:
        if not enabled_reader(project_id):
            raise TargetError("TARGET_DISABLED", "mobile targets require explicit opt-in")
    elif settings is not None and not is_targets_enabled(settings, project_id):
        raise TargetError("TARGET_DISABLED", "mobile targets require explicit opt-in")
    kind = profile.get("kind")
    if kind == "ios":
        raise TargetError(
            "UNSUPPORTED_PLATFORM", "iOS target suites are deferred (F-076)"
        )
    if kind != "android":
        raise TargetError("INVALID_ARGS", "mobile suite requires an android profile")
    raw_config = profile.get("config")
    config: dict[str, Any] = raw_config if isinstance(raw_config, dict) else {}
    app_ref = config.get("app_ref")
    if not isinstance(app_ref, str) or not APP_REF_RE.match(app_ref):
        raise TargetError("INVALID_ARGS", "android profile app_ref is missing or invalid")

    model = _load_model(conn, project_id, site_hash, site_model_id)
    entry_url = str(model.get("entry_url") or "")
    if not entry_url.startswith(f"android://{app_ref}/") or model.get("project_id") != project_id:
        raise TargetError(
            "INVALID_ARGS", "profile app_ref does not match the SiteModel package"
        )
    flows = list(model.get("flows") or [])
    if not flows:
        raise TargetError(
            "INVALID_ARGS",
            "site model has no flows to generate a suite from",
            {"reason": "NO_FLOWS"},
        )

    pages_by_url = {str(page.get("url") or ""): page for page in model.get("pages") or []}
    elements_by_page = _page_elements(model)
    tap_edges = [
        edge
        for edge in model.get("flow_edges") or []
        if edge.get("trigger") and edge.get("from_url") != edge.get("to_url")
    ]
    ordered_flows = sorted(
        flows,
        key=lambda flow: (
            len(_transition_path(entry_url, str(flow.get("entry_url") or ""), tap_edges)),
            str(flow.get("entry_url") or ""),
        ),
    )
    cases = [
        _build_case(
            app_ref,
            flow,
            pages_by_url.get(str(flow.get("entry_url") or ""), {}),
            model,
            elements_by_page,
            tap_edges,
        )
        for flow in ordered_flows
    ]
    name = f"android:e2e:{app_ref}"
    suite_seed = "SUITE-" + hashlib.sha256(
        f"android-e2e|{project_id}|{app_ref}".encode("utf-8")
    ).hexdigest()[:16]
    story_id = "mstory-" + _digest([project_id, app_ref])
    now = _utcnow()

    def _find_suite() -> dict[str, Any] | None:
        return next(
            (suite for suite in repository.list_suites(project_id) if suite.get("name") == name),
            None,
        )

    existing_suite = _find_suite()
    if existing_suite is not None:
        suite_id = str(existing_suite["id"])
    else:
        suite_id = suite_seed
        try:
            repository.create_suite(
                project_id=project_id,
                name=name,
                description=f"Mobile E2E flows for {app_ref}",
                criteria_json=mask_value(
                    {
                        "site_model_id": model.get("id"),
                        "site_hash": model.get("site_hash"),
                        "app_ref": app_ref,
                    }
                ),
                suite_id=suite_id,
            )
        except sqlite3.IntegrityError as exc:
            # Reviewer N-1: list_suites + create_suite are two repository ops, so a
            # concurrent POST /targets/suites (or generation) for the same
            # project+app can land in between. The UNIQUE(id) / UNIQUE(project_id,
            # name) conflict means the suite now exists — re-read it by name
            # instead of surfacing an uncaught IntegrityError as HTTP 500.
            if not is_unique_conflict(exc):
                raise
            existing_suite = _find_suite()
            if existing_suite is None:
                raise
            suite_id = str(existing_suite["id"])

    def _write(tx: sqlite3.Connection) -> dict[str, Any]:
        tx.execute(
            "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, description,"
            " source_doc_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                story_id,
                project_id,
                f"MOBILE-E2E-{app_ref}",
                f"Mobile E2E {app_ref}",
                "Generated from Android SiteModel scan (F-122)",
                str(model.get("id") or ""),
                now,
            ),
        )
        created = 0
        case_ids: list[str] = []
        for order_no, case in enumerate(cases):
            case_id = case["case_id"]
            case_ids.append(case_id)
            tx.execute(
                "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title,"
                " description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    case["scenario_id"],
                    story_id,
                    case["flow_name"],
                    case["flow_name"],
                    f"Flow {case['flow_name']}",
                    now,
                ),
            )
            inserted = tx.execute(
                "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, objective,"
                " test_type, priority, binding_status, review_flag, payload_json,"
                " script_path, last_run_status, heal_confidence, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    case_id,
                    case["scenario_id"],
                    case["flow_name"],
                    f"Mobile E2E flow {case['flow_name']}",
                    f"Replay mobile flow {case['flow_name']} with machine checks",
                    "e2e",
                    "High",
                    "BOUND",
                    "VERIFIED",
                    json.dumps(case["payload"], ensure_ascii=False, sort_keys=True),
                    None,
                    "PENDING",
                    None,
                    now,
                ),
            ).rowcount
            if inserted:
                created += 1
            for binding in case["bindings"]:
                tx.execute(
                    "INSERT OR IGNORE INTO target_bindings (case_id, step_no, target_kind,"
                    " role, name, locator_json, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        case_id,
                        binding["step_no"],
                        "android",
                        binding["role"],
                        binding["name"],
                        json.dumps(binding["locator"], ensure_ascii=False, sort_keys=True),
                        now,
                    ),
                )
        return {"created": created, "case_ids": case_ids}

    written = repository.write_tx(_write)
    existing_members = {
        str(member.get("case_id")) for member in repository.list_suite_cases(suite_id)
    }
    for order_no, case in enumerate(cases):
        if case["case_id"] in existing_members:
            continue
        try:
            repository.add_suite_case(suite_id, case["case_id"], order_no=order_no)
        except sqlite3.IntegrityError as exc:
            # Reviewer N-1: same race on membership (PK suite_id, case_id). A
            # concurrent generation may have inserted this row after our read;
            # accept it when the membership is now present, re-raise otherwise.
            if not is_unique_conflict(exc):
                raise
            if case["case_id"] not in {
                str(member.get("case_id"))
                for member in repository.list_suite_cases(suite_id)
            }:
                raise
    return {
        "suite_id": suite_id,
        "name": name,
        "project_id": project_id,
        "site_model_id": str(model.get("id") or ""),
        "site_hash": str(model.get("site_hash") or ""),
        "flows": [case["flow_name"] for case in cases],
        "cases": written["case_ids"],
        "created": written["created"],
    }
