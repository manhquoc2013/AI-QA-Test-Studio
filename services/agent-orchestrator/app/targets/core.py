"""Target adapter core — profiles, snapshots, refs, act (M-021 / F-074)."""
from __future__ import annotations

import json
import os
import sqlite3
from collections import OrderedDict
from pathlib import Path
from typing import Any

from app.targets import store as target_store
from app.targets.envelope import DEFAULT_MAX_NODES, parse_ref
from app.targets.errors import TargetError
from app.targets.web import WebTargetAdapter

SETTING_KEY = "targets.enabled"
#: TM-8: shared per-app snapshot registry keeps the newest 128 snapshots.
MAX_SNAPSHOT_REGISTRY = 128


def is_targets_enabled(settings: Any, project_id: str) -> bool:
    """Resolve ``targets.enabled`` (project → global); unregistered ⇒ False."""
    if settings is None:
        return False
    catalog = getattr(settings, "_catalog", None)
    if catalog is not None and not catalog.has(SETTING_KEY):
        return False
    try:
        resolved = settings.resolve(key=SETTING_KEY, scope="project", scope_id=project_id)
    except Exception:
        return False
    return getattr(resolved, "value", None) is True


def _default_evidence_root(conn: sqlite3.Connection, project_id: str) -> Path:
    row = conn.execute(
        "SELECT evidence_root_dir FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    raw = row[0] if row is not None else None
    if isinstance(raw, str) and raw.strip():
        return Path(raw).expanduser()
    for env_name in ("AI_QA_EVIDENCE_ROOT", "QA_EVIDENCE_ROOT"):
        value = os.environ.get(env_name)
        if value and value.strip():
            return Path(value).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "evidence"


def _safe_path_segment(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if not value or len(value) > 128 or value in (".", ".."):
        return False
    if any(char in value for char in '/\\:*?"<>|'):
        return False
    return not any(ord(char) < 0x20 for char in value)


class TargetCore:
    """One seam over web/android/ios/desktop adapters, the v7 store and the profile API."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        *,
        settings: Any = None,
        evidence_store: Any = None,
        enabled_reader: Any = None,
        max_nodes: int = DEFAULT_MAX_NODES,
        snapshots: Any = None,
    ) -> None:
        self._conn = connection
        self._settings = settings
        self._evidence_store = evidence_store
        self._snapshots = snapshots if snapshots is not None else OrderedDict()
        self._max_snapshots = MAX_SNAPSHOT_REGISTRY
        if enabled_reader is not None:
            self._enabled_reader = enabled_reader
        elif settings is not None:
            self._enabled_reader = lambda pid: is_targets_enabled(settings, pid)
        else:
            # Fail closed: without a settings store the opt-in is absent.
            self._enabled_reader = lambda _pid: False
        self._max_nodes = max_nodes

    # -- profiles --------------------------------------------------------------
    def list_profiles(self, project_id: str) -> list[dict[str, Any]]:
        if not target_store.project_exists(self._conn, project_id):
            raise TargetError("NOT_FOUND", f"unknown project {project_id!r}")
        return target_store.list_profiles(self._conn, project_id)

    def create_profile(
        self, project_id: Any, kind: Any, name: Any, config: Any = None
    ) -> dict[str, Any]:
        return target_store.create_profile(
            self._conn, project_id=project_id, kind=kind, name=name, config=config
        )

    # -- adapters --------------------------------------------------------------
    def _adapter_for(self, kind: str) -> Any:
        if kind == "web":
            return WebTargetAdapter(max_nodes=self._max_nodes)
        if kind == "android":
            try:
                from app.targets import android as android_mod
            except ImportError:
                raise TargetError("UNSUPPORTED_PLATFORM", "android adapter is not installed") from None
            return android_mod.AndroidTargetAdapter()
        if kind == "ios":
            try:
                from app.targets import ios as ios_mod
            except ImportError:
                raise TargetError("UNSUPPORTED_PLATFORM", "ios adapter is not installed") from None
            return ios_mod.IosTargetAdapter()
        if kind == "desktop":
            try:
                from app.targets import desktop as desktop_mod
            except ImportError:
                raise TargetError(
                    "UNSUPPORTED_PLATFORM", "desktop adapter is not installed"
                ) from None
            return desktop_mod.DesktopTargetAdapter(max_nodes=self._max_nodes)
        raise TargetError("INVALID_ARGS", f"unknown target kind {kind!r}")

    def snapshot(
        self,
        project_id: Any,
        *,
        target_kind: Any = None,
        raw_tree: Any = None,
        root_ref: Any = None,
        profile_id: Any = None,
        run_id: Any = None,
        case_id: Any = None,
    ) -> dict[str, Any]:
        if not isinstance(project_id, str) or not target_store.project_exists(
            self._conn, project_id
        ):
            raise TargetError("NOT_FOUND", f"unknown project {project_id!r}")

        profile: dict[str, Any] | None = None
        if profile_id is not None:
            profile = target_store.get_profile(self._conn, project_id, profile_id)
            if profile is None:
                # TM-5: a profile from another project is indistinguishable from absent.
                raise TargetError("NOT_FOUND", f"unknown profile {profile_id!r}")
            kind = profile["kind"]
        else:
            kind = target_kind if target_kind is not None else "android"
        if kind == "web":
            if raw_tree is None:
                raise TargetError("INVALID_ARGS", "web snapshot requires raw_tree")
            adapter = self._adapter_for("web")
            env = adapter.snapshot(raw_tree)
        elif kind in ("android", "ios", "desktop"):
            if not self._enabled_reader(project_id):
                raise TargetError(
                    "TARGET_DISABLED",
                    "targets.enabled is false for this project (opt-in required)",
                )
            adapter = self._adapter_for(kind)
            if profile is None:
                profile = {
                    "id": None,
                    "project_id": project_id,
                    "kind": kind,
                    "name": "fixture",
                    "config": {},
                }
            if kind == "android":
                env = adapter.snapshot(profile, fixture_xml=raw_tree, enabled=True)
            elif kind == "ios":
                env = adapter.snapshot(
                    profile, fixture_json=raw_tree, enabled=True, platform=None
                )
            else:
                env = adapter.snapshot(profile, fixture_json=raw_tree, enabled=True)
        else:
            self._raise_unsupported(kind)

        if root_ref is not None:
            self._apply_root_selector(env, root_ref)
        if kind != "web" and run_id and case_id:
            self._persist_snapshot(project_id, run_id, case_id, env)
        self._remember(
            env["snapshot_id"],
            {
                "kind": kind,
                "adapter": adapter,
                "profile": profile,
                "project_id": project_id,
            },
        )
        return env

    def _remember(self, snapshot_id: str, entry: dict[str, Any]) -> None:
        """Register/refresh one snapshot, evicting the oldest beyond the cap."""
        if snapshot_id in self._snapshots:
            try:
                self._snapshots.move_to_end(snapshot_id)
            except AttributeError:
                pass
            self._snapshots[snapshot_id] = entry
            return
        while len(self._snapshots) >= self._max_snapshots:
            if hasattr(self._snapshots, "popitem"):
                try:
                    self._snapshots.popitem(last=False)
                except TypeError:
                    self._snapshots.pop(next(iter(self._snapshots)))
            else:
                self._snapshots.pop(next(iter(self._snapshots)))
        self._snapshots[snapshot_id] = entry

    @staticmethod
    def _raise_unsupported(kind: str) -> Any:
        raise TargetError("INVALID_ARGS", f"unknown target kind {kind!r}")

    @staticmethod
    def _apply_root_selector(env: dict[str, Any], root_ref: Any) -> None:
        matches = [
            node
            for node in env.get("nodes", [])
            if node.get("ref") == root_ref or node.get("name") == root_ref
        ]
        if not matches:
            raise TargetError("STALE_REF", f"selector {root_ref!r} matched no node")
        if len(matches) > 1:
            raise TargetError(
                "AMBIGUOUS_TARGET",
                f"selector {root_ref!r} matched {len(matches)} nodes",
            )

    def _persist_snapshot(
        self, project_id: str, run_id: str, case_id: str, env: dict[str, Any]
    ) -> None:
        for label, value in (("run_id", run_id), ("case_id", case_id)):
            if not _safe_path_segment(value):
                raise TargetError("INVALID_ARGS", f"{label} is not a safe path segment")
        store_obj = self._evidence_store
        if store_obj is None:
            from app.evidence.store import EvidenceStore

            store_obj = EvidenceStore(_default_evidence_root(self._conn, project_id))
        text = json.dumps(env, ensure_ascii=False)
        record = store_obj.record_text(
            kind="ui_tree",
            filename="ui_tree.json",
            text=text,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
        )
        evidence_path = str((Path(store_obj.root) / record.relative_path).resolve())
        target_store.insert_snapshot(
            self._conn,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            envelope=env,
            evidence_path=evidence_path,
        )

    # -- act -------------------------------------------------------------------
    def act(
        self,
        snapshot_id: Any,
        ref: Any,
        action: Any,
        *,
        project_id: Any = None,
    ) -> dict[str, Any]:
        ref_snapshot, _index = parse_ref(ref)
        if not isinstance(snapshot_id, str):
            raise TargetError("STALE_REF", "snapshot_id must be a string")
        entry = self._snapshots.get(snapshot_id)
        if entry is None:
            raise TargetError("STALE_REF", "snapshot is unknown or has been replaced")
        owner = entry.get("project_id")
        if owner is not None:
            # TM-5/TM-8 + SEC-R-2: a project-scoped snapshot requires an explicit
            # matching project_id; omitting it never skips the boundary check.
            if project_id is None:
                raise TargetError(
                    "INVALID_ARGS",
                    "project_id is required to act on a project snapshot",
                )
            if owner != project_id:
                raise TargetError("STALE_REF", "snapshot is unknown or has been replaced")
        if ref_snapshot != snapshot_id:
            raise TargetError("STALE_REF", "ref belongs to another snapshot")
        if entry["kind"] == "web":
            raise TargetError("INVALID_ARGS", "web snapshot adapter does not support act")
        if (
            entry["kind"] in ("android", "ios", "desktop")
            and entry.get("project_id") is not None
            and not self._enabled_reader(entry["project_id"])
        ):
            raise TargetError(
                "TARGET_DISABLED",
                "targets.enabled is false for this project (opt-in required)",
            )
        try:
            self._snapshots.move_to_end(snapshot_id)
        except AttributeError:
            pass
        return entry["adapter"].act(snapshot_id, ref, action)
