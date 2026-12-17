"""Inventory, versioned upgrade, pin and uninstall over one extensions tree (M-019 D-3/D-4/D-9).

The read model is *derived* from the shipped F-049 loader — it never rescans a
manifest itself — so the inventory, the trace and the runtime all agree on which
copy is effective. Writes go through the same staging discipline as install:
a preview stages in private scratch space and writes nothing, and ``apply``
re-checks the digest the preview was bound to before the first rename.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from app.extensions.loader import load_extensions, pin_map_of
from app.extensions.manifest import _ID_RE
from app.skills.install import (
    InstallLimits,
    _Created,
    _commit,
    audit_row,
    package_targets,
    target_pairs,
)
from app.skills.loader import (
    IGNORED_NAMES,
    PackageRefused,
    refuse_linked_components,
    safe_rel_path,
    scratch_dir,
    stage_package,
)

#: Rejection reasons a pin adds (F-068 §Entities); ``loader.apply_pins`` reports the
#: same two codes, so the inventory and the load a step performs read alike.
MANAGE_REASONS = ("pinned", "pin_unavailable")


@dataclass(frozen=True)
class ShadowedSource:
    level: str
    path: str
    sha256: str
    version: Optional[str] = None


@dataclass(frozen=True)
class SkillView:
    skill_id: str
    version: str
    effective_level: str
    source_path: str
    sha256: str
    size_bytes: int
    pinned: bool = False
    shadowed_sources: tuple[ShadowedSource, ...] = ()


@dataclass(frozen=True)
class RejectedSkill:
    skill_id: Optional[str]
    level: str
    path: str
    reason_code: str
    detail: str = ""


@dataclass(frozen=True)
class SkillListReadModel:
    skills: tuple[SkillView, ...] = ()
    rejected: tuple[RejectedSkill, ...] = ()
    digest: str = ""


@dataclass(frozen=True)
class FileChange:
    rel_path: str
    change: str
    sha_before: Optional[str] = None
    sha_after: Optional[str] = None


@dataclass(frozen=True)
class ManifestChange:
    field: str
    before: Any = None
    after: Any = None


@dataclass(frozen=True)
class UpgradeDiff:
    skill_id: str
    from_version: Optional[str]
    to_version: str
    files: tuple[FileChange, ...] = ()
    manifest_changes: tuple[ManifestChange, ...] = ()
    apply_token: str = ""
    source: str = ""
    source_sha256: str = ""


@dataclass(frozen=True)
class ApplyReport:
    skill_id: str
    status: str = "applied"
    from_version: Optional[str] = None
    to_version: Optional[str] = None
    applied_paths: tuple[str, ...] = ()
    reason_code: Optional[str] = None

    @property
    def reason(self) -> Optional[str]:
        return self.reason_code


@dataclass(frozen=True)
class UninstallReport:
    skill_id: str
    status: str = "uninstalled"
    level: Optional[str] = None
    removed_path: Optional[str] = None
    revealed_level: Optional[str] = None
    reason_code: Optional[str] = None

    @property
    def reason(self) -> Optional[str]:
        return self.reason_code


def _get(item: Any, name: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _pin_map(pins: Any) -> dict[str, str]:
    """``{"SK-9": "1.2.0"}`` or the stored ``{"SK-9": {"version": ...}}``."""
    return pin_map_of(pins)


#: The settings key a pin map lives under (D-4).
PINS_KEY = "skills.pins"


def read_pins(settings: Any, *, scope: str = "global", scope_id: str = "") -> dict[str, Any]:
    """``skills.pins`` at ``scope`` — ``{}`` when the catalog or the layer has none.

    The one tolerant read both the router and a step use, so the inventory and the
    load can never disagree about which layer governs. A layer the catalog does not
    declare reads as none; a storage fault is neither and must fail loud (a silent
    ``{}`` would drop every pin and let a pinned skill upgrade or load unpinned).
    """
    from app.settings.registry import UnknownSettingKey
    from app.settings.resolve import ScopeError

    resolve = getattr(settings, "resolve", None)
    if not callable(resolve):
        return {}
    try:
        resolved = resolve(key=PINS_KEY, scope=scope, scope_id=scope_id)
    except (UnknownSettingKey, ScopeError):
        return {}
    value = getattr(resolved, "value", None)
    return dict(value) if isinstance(value, dict) else {}


def governing_pins(
    settings: Any, *, project_id: Any = None, workspace_id: Any = None
) -> dict[str, Any]:
    """Every pin layer that governs one scope, narrowest read last (D-4 / AC-9 / R-A).

    Global, then the workspace, then the project, keyed by ``skill_id``: the one
    merge the router's inventory and write gate and a step's load all read, so a
    workspace pin stays visible at load while a project pin exists. ``{}`` when
    nothing is pinned; a storage fault still raises (:func:`read_pins`).
    """
    merged = dict(read_pins(settings))
    if workspace_id:
        merged.update(read_pins(settings, scope="workspace", scope_id=str(workspace_id)))
    if project_id:
        merged.update(read_pins(settings, scope="project", scope_id=str(project_id)))
    return merged


def _package_root(path: str) -> Path:
    candidate = Path(path)
    return candidate.parent if candidate.name == "SKILL.json" else candidate


def _body_files(root: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    if root.is_file():
        return {root.name: root}
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name not in IGNORED_NAMES:
            files[path.relative_to(root).as_posix()] = path
    return files


def _size_bytes(root: Path) -> int:
    return sum(path.stat().st_size for path in _body_files(root).values())


def _manifest_dict(root: Path) -> dict[str, Any]:
    manifest = (root / "SKILL.json") if root.is_dir() else root
    try:
        return json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # pragma: no cover - loader already validated it
        return {}


def _existing_packages(
    skill_id: str, scope: str, root: Any, project_root: Any = None
) -> list[Path]:
    _require_skill_id(skill_id)
    found: list[Path] = []
    for directory, floor in target_pairs(scope, root, project_root):
        refuse_linked_components(directory / skill_id, floor)
        candidate = directory / skill_id
        if candidate.is_dir():
            found.append(candidate)
    return found


def _require_skill_id(skill_id: str) -> None:
    """F-1: an id is a manifest id, never a path — ``..`` is traversal, not a name."""
    text = str(skill_id)
    if not _ID_RE.match(text) or ".." in text or "/" in text or "\\" in text:
        raise PackageRefused("path_escape", f"{skill_id!r} is not a skill id", text)


def list_skills(
    root: os.PathLike[str] | str,
    *,
    project_root: Any = None,
    pins: Any = None,
    include_builtin: bool = False,
) -> SkillListReadModel:
    """Every writable skill with its effective level and every shadowed copy.

    ``builtin`` is read-only and ships with the service, so it is not an
    inventory row (and cannot be uninstalled); pass ``include_builtin=True`` for
    a diagnostic view.
    """
    outcome = load_extensions(root, project_root=project_root)
    report = outcome.report
    pin_map = _pin_map(pins)

    shadowed_by_id: dict[str, list[Any]] = {}
    for copy in report.shadowed:
        if copy.kind == "skill" and (include_builtin or copy.level != "builtin"):
            shadowed_by_id.setdefault(copy.plugin_id, []).append(copy)

    skills: list[SkillView] = []
    rejected: list[RejectedSkill] = [
        RejectedSkill(
            skill_id=item.plugin_id, level=item.level, path=item.path,
            reason_code=item.reason_code, detail=item.detail,
        )
        for item in report.rejected
    ]

    for item in report.loaded:
        if item.kind != "skill":
            continue
        if item.level == "builtin" and not include_builtin:
            continue
        package = _package_root(item.path)
        version = str(getattr(item.manifest, "version", ""))
        copies = list(shadowed_by_id.get(item.id, ()))
        pin = pin_map.get(item.id)
        if pin is not None and pin != version:
            # Highest-ranked copy at the pinned version wins (D-4), matching the
            # load a step performs (``loader.apply_pins``): ``copies`` is in scan
            # order, so the last match is the most specific level.
            pinned_copy = next(
                (copy for copy in reversed(copies) if str(copy.version or "") == pin), None
            )
            for copy in copies:
                if copy is pinned_copy:
                    # The copy the pin selected is the effective one: it is not a
                    # rejection, only the copies it displaced are.
                    continue
                rejected.append(
                    RejectedSkill(
                        skill_id=item.id, level=copy.level, path=str(_package_root(copy.path)),
                        reason_code="pinned",
                        detail=f"pin {pin} selects another copy",
                    )
                )
            rejected.append(
                RejectedSkill(
                    skill_id=item.id, level=item.level, path=str(package),
                    reason_code="pinned", detail=f"pin {pin} selects another copy",
                )
            )
            if pinned_copy is None:
                rejected.append(
                    RejectedSkill(
                        skill_id=item.id, level=item.level, path=str(package),
                        reason_code="pin_unavailable",
                        detail=f"no copy is at the pinned version {pin}",
                    )
                )
                continue
            package = _package_root(pinned_copy.path)
            version = str(pinned_copy.version)
            skills.append(
                SkillView(
                    skill_id=item.id,
                    version=version,
                    effective_level=pinned_copy.level,
                    source_path=str(package),
                    sha256=pinned_copy.manifest_sha256,
                    size_bytes=_size_bytes(package),
                    pinned=True,
                    shadowed_sources=tuple(
                        ShadowedSource(
                            level=other.level,
                            path=str(_package_root(other.path)),
                            sha256=other.manifest_sha256,
                            version=str(other.version or ""),
                        )
                        for other in copies
                        if other is not pinned_copy
                    ),
                )
            )
            continue
        skills.append(
            SkillView(
                skill_id=item.id,
                version=version,
                effective_level=item.level,
                source_path=str(package),
                sha256=item.manifest_sha256,
                size_bytes=_size_bytes(package),
                pinned=pin is not None,
                shadowed_sources=tuple(
                    ShadowedSource(
                        level=copy.level,
                        path=str(_package_root(copy.path)),
                        sha256=copy.manifest_sha256,
                        version=str(copy.version or ""),
                    )
                    for copy in copies
                ),
            )
        )

    skills.sort(key=lambda row: row.skill_id)
    rejected.sort(key=lambda row: (str(row.skill_id), row.level, row.path))
    return SkillListReadModel(
        skills=tuple(skills), rejected=tuple(rejected), digest=report.digest
    )


def _diff_files(staged: Path, installed: Path) -> tuple[FileChange, ...]:
    before = {rel: path for rel, path in _body_files(installed).items()}
    after = {rel: path for rel, path in _body_files(staged).items()}
    changes: list[FileChange] = []
    for rel in sorted(set(before) | set(after)):
        old = before.get(rel)
        new = after.get(rel)
        sha_before = hashlib.sha256(old.read_bytes()).hexdigest() if old is not None else None
        sha_after = hashlib.sha256(new.read_bytes()).hexdigest() if new is not None else None
        if old is None:
            change = "added"
        elif new is None:
            change = "removed"
        elif sha_before != sha_after:
            change = "changed"
        else:
            change = "unchanged"
        changes.append(FileChange(rel, change, sha_before, sha_after))
    return tuple(changes)


def _diff_manifest(old: dict[str, Any], new: dict[str, Any]) -> tuple[ManifestChange, ...]:
    changes: list[ManifestChange] = []
    for key in sorted(set(old) | set(new)):
        if old.get(key) != new.get(key):
            changes.append(ManifestChange(key, old.get(key), new.get(key)))
    return tuple(changes)


# SEC-3 / M-25 (review): a preview token is an opaque server-issued nonce, never a
# hash of public diff fields a caller could recompute. The pending preview lives
# only in this process, expires, is bound to the package, target, scope and
# versions it was previewed for, and is burned by the first apply that validates
# against it.
APPLY_TOKEN_TTL_SECONDS = 600.0
MAX_PENDING_PREVIEWS = 256
_PENDING_PREVIEWS: "OrderedDict[str, dict[str, Any]]" = OrderedDict()
_PENDING_LOCK = threading.Lock()


def _target_key(path: Any) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _issue_apply_token(
    *,
    skill_id: str,
    scope: str,
    target_path: Any,
    source_sha256: str,
    from_version: Any,
    to_version: Any,
) -> str:
    token = secrets.token_urlsafe(32)
    now = time.monotonic()
    record = {
        "skill_id": skill_id,
        "scope": str(scope),
        "target_path": _target_key(target_path),
        "source_sha256": source_sha256,
        "from_version": str(from_version),
        "to_version": str(to_version),
        "expires_at": now + float(APPLY_TOKEN_TTL_SECONDS),
    }
    with _PENDING_LOCK:
        for stale in [
            key for key, item in _PENDING_PREVIEWS.items() if item["expires_at"] <= now
        ]:
            _PENDING_PREVIEWS.pop(stale, None)
        while len(_PENDING_PREVIEWS) >= MAX_PENDING_PREVIEWS:
            _PENDING_PREVIEWS.popitem(last=False)
        _PENDING_PREVIEWS[token] = record
    return token


def _consume_apply_token(
    presented: str,
    *,
    skill_id: str,
    scope: str,
    target_path: Any,
    source_sha256: str,
    from_version: Any,
    to_version: Any,
) -> None:
    """Validate and burn a server-issued preview token (single use, bound, expiring)."""
    now = time.monotonic()
    with _PENDING_LOCK:
        record = _PENDING_PREVIEWS.get(presented) if presented else None
        if record is None:
            raise PackageRefused(
                "duplicate_conflict",
                "the apply token is not a pending preview (unknown or already used)",
                skill_id,
            )
        if record["expires_at"] <= now:
            _PENDING_PREVIEWS.pop(presented, None)
            raise PackageRefused(
                "duplicate_conflict",
                "the apply token has expired; preview again",
                skill_id,
            )
        if (
            record["skill_id"] != skill_id
            or record["scope"] != str(scope)
            or record["target_path"] != _target_key(target_path)
            or record["source_sha256"] != source_sha256
            or record["from_version"] != str(from_version)
            or record["to_version"] != str(to_version)
        ):
            raise PackageRefused(
                "duplicate_conflict",
                "the apply token does not match this package and target",
                skill_id,
            )
        _PENDING_PREVIEWS.pop(presented, None)


def preview_upgrade(
    source: os.PathLike[str] | str,
    *,
    scope: str = "project",
    root: os.PathLike[str] | str,
    project_root: Any = None,
    pins: Any = None,
    limits: Optional[InstallLimits] = None,
    audit: Any = None,
) -> UpgradeDiff:
    """Diff a candidate package against the effective copy — and write nothing."""
    caps = limits or InstallLimits()
    scratch_parent = Path(scratch_dir(Path(os.getenv("TEMP") or ".")))
    try:
        staged = stage_package(
            source, scratch_parent / "body", max_bytes=caps.max_bytes,
            max_entries=caps.max_entries,
        )
        try:
            pin = _pin_map(pins).get(staged.skill_id)
            existing = _existing_packages(staged.skill_id, scope, root, project_root)
            if not existing:
                raise PackageRefused(
                    "io_error", f"{staged.skill_id} is not installed at {scope}", staged.skill_id
                )
            installed = existing[0]
            from_version = str(_manifest_dict(installed).get("version", ""))
            if pin is not None and pin != staged.version:
                # D-4 / AC-9: a pin blocks an upgrade until unpinned, at every level
                # — the refusal reason is the closed code ``pinned``, so the panel and
                # the route report one cause rather than a generic conflict.
                raise PackageRefused(
                    "pinned",
                    f"{staged.skill_id} is pinned at {pin}; unpin before upgrading",
                    staged.skill_id,
                )
        except PackageRefused as refused:
            audit_row(
                audit, "deny", scope, staged.skill_id,
                refused.offending_entry or staged.skill_id, "deny",
                reason_code=refused.reason_code, detail=refused.detail,
            )
            raise
        files = _diff_files(staged.path, installed)
        manifest_changes = _diff_manifest(
            _manifest_dict(installed), _manifest_dict(staged.path)
        )
        return UpgradeDiff(
            skill_id=staged.skill_id,
            from_version=from_version,
            to_version=staged.version,
            files=files,
            manifest_changes=manifest_changes,
            apply_token=_issue_apply_token(
                skill_id=staged.skill_id,
                scope=scope,
                target_path=installed,
                source_sha256=staged.sha256,
                from_version=from_version,
                to_version=staged.version,
            ),
            source=str(source),
            source_sha256=staged.sha256,
        )
    finally:
        shutil.rmtree(scratch_parent, ignore_errors=True)


def apply_upgrade(
    diff: Any,
    *,
    scope: str = "project",
    root: os.PathLike[str] | str,
    project_root: Any = None,
    pins: Any = None,
    audit: Any = None,
    limits: Optional[InstallLimits] = None,
) -> ApplyReport:
    """Re-validate the previewed diff and swap every installed copy (D-9).

    ``pins`` is the pin map resolved for the caller's scope; a pinned ``skill_id``
    refuses before any write, so the AC-9 guard is enforced by the contract and not
    only by the preview route (or the panel's disabled button).
    """
    skill_id = str(_get(diff, "skill_id", "") or "")
    scratch_parent: Optional[Path] = None
    try:
        for item in _get(diff, "files", ()) or ():
            safe_rel_path(str(_get(item, "rel_path", "")))
        existing = _existing_packages(skill_id, scope, root, project_root)
        if not existing:
            raise PackageRefused("io_error", f"{skill_id} is not installed at {scope}", skill_id)
        source = str(_get(diff, "source", "") or "")
        if not source or not Path(source).exists():
            raise PackageRefused("io_error", "the previewed source is gone", skill_id)
        caps = limits or InstallLimits()
        scratch_parent = Path(scratch_dir(Path(os.getenv("TEMP") or ".")))
        staged = stage_package(
            source, scratch_parent / "body", max_bytes=caps.max_bytes,
            max_entries=caps.max_entries,
        )
        # D-4 / AC-9: the pin gate is re-checked here, as soon as the target version
        # is known and before any digest/token work or swap — a pinned skill refuses
        # with ``pinned`` even when the caller presents a stale or forged diff, and
        # bypassing the preview route (or the panel's disabled button) cannot move a
        # pinned copy.
        pin = _pin_map(pins).get(skill_id)
        if pin is not None and pin != staged.version:
            raise PackageRefused(
                "pinned",
                f"{skill_id} is pinned at {pin}; unpin before upgrading",
                skill_id,
            )
        expected = _get(diff, "source_sha256", None)
        if expected is not None and str(expected) != staged.sha256:
            raise PackageRefused(
                "duplicate_conflict", "the source changed after the preview", skill_id
            )
        if expected is None:
            raise PackageRefused(
                "duplicate_conflict", "the diff carries no previewed digest", skill_id
            )
        if staged.skill_id != skill_id:
            raise PackageRefused(
                "duplicate_conflict",
                f"the source holds {staged.skill_id}, not {skill_id}",
                skill_id,
            )
        installed_version = str(_manifest_dict(existing[0]).get("version", ""))
        from_version = _get(diff, "from_version", None)
        if from_version is not None and str(from_version) != installed_version:
            raise PackageRefused(
                "duplicate_conflict",
                f"preview was for {from_version}, installed is {installed_version}",
                skill_id,
            )
        # SEC-3 / M-25: the presented nonce must be a pending server-issued preview,
        # unexpired, bound to what is on disk *now* (target, scope, package digest,
        # versions) and is burned here — a forged, replayed, expired or re-aimed
        # token cannot reach a write.
        presented = str(_get(diff, "apply_token", "") or "")
        _consume_apply_token(
            presented,
            skill_id=skill_id,
            scope=scope,
            target_path=existing[0],
            source_sha256=staged.sha256,
            from_version=installed_version,
            to_version=staged.version,
        )
        pairs = [
            (directory, floor)
            for directory, floor in target_pairs(scope, root, project_root)
            if (directory / skill_id).is_dir()
        ]
        applied = _commit(staged, pairs, _Created())
    except PackageRefused as refused:
        audit_row(
            audit, "deny", scope, skill_id, refused.offending_entry or skill_id, "deny",
            reason_code=refused.reason_code, detail=refused.detail,
        )
        raise
    finally:
        if scratch_parent is not None:
            shutil.rmtree(scratch_parent, ignore_errors=True)

    audit_row(
        audit, "upgrade", scope, skill_id, str(applied[-1] if applied else ""), "allow",
        operation="upgrade", from_version=installed_version, to_version=staged.version,
        sha256=staged.sha256,
    )
    return ApplyReport(
        skill_id=skill_id,
        from_version=installed_version,
        to_version=staged.version,
        applied_paths=tuple(str(path) for path in applied),
    )


def uninstall_skill(
    skill_id: str,
    *,
    scope: str = "project",
    root: os.PathLike[str] | str,
    project_root: Any = None,
    audit: Any = None,
) -> UninstallReport:
    """Remove one level's copy; a builtin copy is read-only (D-9)."""
    if scope == "builtin":
        audit_row(
            audit, "uninstall", "builtin", skill_id, str(skill_id), "deny",
            reason_code="builtin_read_only",
        )
        raise PackageRefused("builtin_read_only", "the builtin level is read-only", skill_id)
    try:
        existing = _existing_packages(skill_id, scope, root, project_root)
        if not existing:
            raise PackageRefused("io_error", f"{skill_id} is not installed at {scope}", skill_id)
        directories = package_targets(scope, root, project_root)
        removed: list[Path] = []
        failure: Optional[PackageRefused] = None
        for target in existing:
            # Never delete through a link, and never delete outside the declared
            # level directory: both are checked before the first rmdir (D-9).
            if target.parent not in directories:
                raise PackageRefused(
                    "path_escape", f"{target} is outside the {scope} skills dirs", skill_id
                )
            try:
                shutil.rmtree(target)
            except OSError as exc:
                # R-E: a removal that fails mid-way has already deleted files, so the
                # failed operation must leave a trace and name what went with it;
                # ``removed`` holds only trees whose removal returned, ``failed_path``
                # the tree whose removal raised, and ``partial`` says that tree may be
                # gone only in part (``rmtree`` deletes as it walks) — the one row then
                # tells "nothing removed" from "half of this tree removed".
                failure = PackageRefused(
                    "io_error", f"removal of {target} failed: {exc}", str(target)
                )
                audit_row(
                    audit, "deny", scope, skill_id, str(target), "deny",
                    operation="uninstall",
                    reason_code=failure.reason_code,
                    detail=failure.detail,
                    removed_paths=[str(path) for path in removed],
                    failed_path=str(target),
                    partial=True,
                )
                break
            removed.append(target)
    except PackageRefused as refused:
        audit_row(
            audit, "deny", scope, skill_id, refused.offending_entry or skill_id, "deny",
            reason_code=refused.reason_code, detail=refused.detail,
        )
        raise
    if failure is not None:
        # Raised after the handler above, never inside it: the failed removal already
        # wrote its one row (with ``removed_paths``), and a second row would double it.
        raise failure

    # AC-10: one uninstall operation is exactly one audit row, however many
    # declared level directories the operation removed (a project-scope install
    # writes two, so the row is appended after the loop, not inside it).
    audit_row(
        audit, "uninstall", scope, skill_id, str(removed[-1]), "allow",
        operation="uninstall",
        removed_paths=[str(path) for path in removed],
    )
    remaining = list_skills(root, project_root=project_root)
    revealed = next(
        (row.effective_level for row in remaining.skills if row.skill_id == skill_id), None
    )
    return UninstallReport(
        skill_id=skill_id,
        level=scope,
        removed_path=str(existing[0]),
        revealed_level=revealed,
    )


def _own_pins(
    settings: Any, *, scope: str, scope_id: Any = ""
) -> tuple[dict[str, Any], int, bool]:
    """``skills.pins`` as ``scope`` itself stores it, plus that layer's own revision.

    ``resolve`` walks the ladder, so at a narrower layer with no row of its own it
    answers with a wider layer's value *and* revision; handing that revision to a
    write is what refused the second pin (a project pin after a workspace pin is
    revision 0 at the project layer, never the workspace row's 1 — F-068 AC-9). The
    resolved value counts as the own row only when ``source`` names this layer;
    otherwise the layer is empty: revision 0 and a map that starts from ``{}``,
    never seeded with a wider layer's pins. A double that reports no ``source`` at
    all has no ladder to report and answers for the layer it was asked about.
    """
    current = settings.resolve(key=PINS_KEY, scope=scope, scope_id=scope_id)
    source = getattr(current, "source", None)
    if source is None:
        own = True
        had_row = bool(getattr(current, "value", None))
    else:
        own = (
            isinstance(source, dict)
            and source.get("scope") == scope
            and str(source.get("scope_id") or "") == str(scope_id or "")
        )
        had_row = own
    value = getattr(current, "value", None) if own else None
    revision = int(getattr(current, "revision", 0) or 0) if own else 0
    return (dict(value) if isinstance(value, dict) else {}), revision, had_row


def _installed_skill_versions(
    root: os.PathLike[str] | str, project_root: Any = None
) -> dict[str, set[str]]:
    """Every version of every non-builtin skill copy in the ladder."""
    outcome = load_extensions(root, project_root=project_root)
    report = getattr(outcome, "report", outcome)
    versions: dict[str, set[str]] = {}
    for item in getattr(report, "loaded", ()):
        if getattr(item, "kind", None) != "skill" or item.level == "builtin":
            continue
        version = str(getattr(item.manifest, "version", "") or "")
        if version:
            versions.setdefault(str(item.plugin_id), set()).add(version)
    for copy in getattr(report, "shadowed", ()):
        if getattr(copy, "kind", None) != "skill" or copy.level == "builtin":
            continue
        version = str(getattr(copy, "version", None) or "")
        if version:
            versions.setdefault(str(copy.plugin_id), set()).add(version)
    return versions


def pin_skill(
    skill_id: str,
    version: str,
    *,
    settings: Any,
    scope: str = "project",
    scope_id: Any = "",
    root: os.PathLike[str] | str | None = None,
    project_root: Any = None,
    audit: Any = None,
) -> Any:
    """Pin one skill id to one version in ``skills.pins`` (F-068 AC-9)."""
    try:
        _require_skill_id(skill_id)
        if (
            not isinstance(version, str)
            or not version.strip()
            or len(version) > 64
        ):
            raise PackageRefused(
                "invalid_version",
                "version must be a non-empty string of at most 64 characters",
                str(skill_id),
            )
        if root is not None:
            offered = _installed_skill_versions(root, project_root).get(
                str(skill_id), set()
            )
            if not offered:
                raise PackageRefused(
                    "pin_unavailable",
                    f"no installed skill {skill_id!r} to pin",
                    str(skill_id),
                )
            if version not in offered:
                raise PackageRefused(
                    "pin_unavailable",
                    f"{skill_id} has no copy at version {version}",
                    str(skill_id),
                )
    except PackageRefused as refused:
        audit_row(
            audit, "deny", scope, skill_id, refused.offending_entry or skill_id, "deny",
            reason_code=refused.reason_code, detail=refused.detail, operation="pin",
            version=version if isinstance(version, str) else None,
        )
        raise
    pins, revision, _ = _own_pins(settings, scope=scope, scope_id=scope_id)
    # Flat ``{"<skill_id>": "<version>"}``: the pinned version is the value, so a
    # reader needs no nested key (F-068 AC-9 oracle pins the flat shape).
    pins[str(skill_id)] = str(version)
    result = settings.put(
        key=PINS_KEY,
        value=pins,
        scope=scope,
        scope_id=scope_id,
        if_revision=revision,
    )
    audit_row(audit, "pin", scope, skill_id, f"{skill_id}@{version}", "allow",
              operation="pin", version=version)
    return result


def unpin_skill(
    skill_id: str,
    *,
    settings: Any,
    scope: str = "project",
    scope_id: Any = "",
    audit: Any = None,
) -> Any:
    """Drop one pin; ``skills.pins`` is rewritten without the id (F-068 AC-9)."""
    pins, revision, had_row = _own_pins(settings, scope=scope, scope_id=scope_id)
    if not had_row:
        # No row at this layer: nothing to delete, and DELETE on an absent row
        # would raise MissingRow (500) for an ordinary unpin of an unpinned skill.
        return None
    pins.pop(str(skill_id), None)
    if not pins:
        result = settings.delete(
            key=PINS_KEY, scope=scope, scope_id=scope_id,
            if_revision=revision,
        )
        audit_row(audit, "unpin", scope, skill_id, skill_id, "allow", operation="unpin")
        return result
    result = settings.put(
        key=PINS_KEY,
        value=pins,
        scope=scope,
        scope_id=scope_id,
        if_revision=revision,
    )
    audit_row(audit, "unpin", scope, skill_id, skill_id, "allow", operation="unpin")
    return result


__all__ = [
    "ApplyReport",
    "FileChange",
    "MANAGE_REASONS",
    "ManifestChange",
    "RejectedSkill",
    "ShadowedSource",
    "SkillListReadModel",
    "SkillView",
    "UninstallReport",
    "UpgradeDiff",
    "apply_upgrade",
    "governing_pins",
    "list_skills",
    "pin_skill",
    "preview_upgrade",
    "uninstall_skill",
    "unpin_skill",
]
