"""The install transaction: stage beside the target, verify, swap, roll back (M-019 D-1).

A package is never unpacked over a live skill. ``stage_package`` writes one
private staging tree under the caps, the target is renamed to ``.old-<rand>``,
the staged tree is moved into place and the old copy is deleted **last** — so
every refusal leaves the previous copy and its digest intact and one audit row
behind it.

The project level has two declared directories (``<root>/project`` and
``<project_root>/.qa/extensions/project``); the loader reads both, so a project
install writes both and reports the project tree it wrote as ``installed_path``.
"""
from __future__ import annotations

import json
import os
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from app.extensions.loader import level_dirs
from app.skills.loader import (
    IGNORED_NAMES,
    PackageRefused,
    StagedPackage,
    digest_tree,
    scratch_dir,
    stage_package,
)

#: Outcomes the write verbs may report beyond the staging refusals (F-067/F-068).
OUTCOME_REASONS = ("already_installed", "rolled_back", "builtin_read_only")


@dataclass(frozen=True)
class InstallLimits:
    """Caps on one package; both are inclusive (F-067 AC-3)."""

    max_bytes: int = 8 * 1024 * 1024
    max_entries: int = 2_000


@dataclass
class InstallReport:
    status: str = "installed"
    reason_code: Optional[str] = None
    skill_id: Optional[str] = None
    version: Optional[str] = None
    sha256: str = ""
    size_bytes: int = 0
    entry_count: int = 0
    installed_path: Optional[str] = None
    offending_entry: Optional[str] = None
    detail: str = ""

    @property
    def reason(self) -> Optional[str]:
        return self.reason_code


@dataclass
class _Created:
    """Directories this transaction created, newest last, for rollback pruning."""

    paths: list[Path] = field(default_factory=list)

    def ensure(self, path: Path) -> Path:
        missing: list[Path] = []
        walk = path
        while not walk.exists():
            missing.append(walk)
            if walk.parent == walk:  # pragma: no cover - filesystem root
                break
            walk = walk.parent
        for item in reversed(missing):
            item.mkdir()
            self.paths.append(item)
        return path

    def prune(self) -> None:
        for item in reversed(self.paths):
            try:
                item.rmdir()
            except OSError:
                return


def audit_row(
    audit: Any,
    event: str,
    level: str,
    skill_id: Optional[str],
    target: Optional[str],
    decision: str,
    **detail: Any,
) -> None:
    """Append one row, falling back to the sink's closed event set (D-7 R-1).

    BR-3 names install/upgrade/uninstall/pin, but ``plugin_audit.event`` has a
    CHECK that holds only ``loaded|rejected|override|deny|restart|failed`` and no
    schema migration may widen it. A sink that accepts the operation name records
    it; the shipped writer refuses that value, and the operation then rides
    ``decision`` with the ``loaded`` event — the divergence R-1 reports.
    """
    if audit is None:
        return
    args = (event, level, "skill", skill_id, target, decision)
    try:
        audit.append(*args, detail=detail)
    except ValueError:
        audit.append("loaded", level, "skill", skill_id, target, decision, detail=detail)


def package_targets(
    scope: str, root: os.PathLike[str] | str, project_root: Any = None
) -> list[Path]:
    """Every ``skills`` directory the loader reads for ``scope`` (D-3)."""
    declared = level_dirs(root, project_root)
    if scope not in declared or scope == "builtin":
        raise ValueError(f"scope must be workspace or project, got {scope!r}")
    seen: list[Path] = []
    for directory in declared[scope]:
        candidate = directory / "skills"
        if candidate not in seen:
            seen.append(candidate)
    return seen


def _write_meta(target: Path, staged: StagedPackage) -> None:
    payload = {
        "skill_id": staged.skill_id,
        "version": staged.version,
        "sha256": staged.sha256,
        "size_bytes": staged.size_bytes,
        "entry_count": staged.entry_count,
    }
    (target / ".install.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
    )


def _existing_digest(target: Path) -> Optional[str]:
    try:
        return digest_tree(target)
    except OSError:  # pragma: no cover - raced away
        return None


def install_package(
    source: os.PathLike[str] | str,
    *,
    scope: str = "project",
    root: os.PathLike[str] | str,
    project_root: Any = None,
    expected_sha256: Optional[str] = None,
    limits: Optional[InstallLimits] = None,
    audit: Any = None,
) -> InstallReport:
    """Install one dir or zip at ``scope``; every refusal writes exactly one row."""
    caps = limits or InstallLimits()
    targets = package_targets(scope, root, project_root)
    created = _Created()
    staging_parent = targets[0]
    staging: Optional[Path] = None
    try:
        created.ensure(staging_parent)
        staging = scratch_dir(staging_parent)
    except OSError as exc:
        created.prune()
        report = InstallReport(
            status="refused", reason_code="io_error", detail=f"staging unavailable: {exc}"
        )
        audit_row(audit, "deny", scope, None, str(staging_parent), "deny",
                  reason_code="io_error", detail=report.detail)
        return report

    try:
        staged = stage_package(
            source,
            staging,
            max_bytes=caps.max_bytes,
            max_entries=caps.max_entries,
            expected_sha256=expected_sha256,
        )
    except PackageRefused as refused:
        shutil.rmtree(staging, ignore_errors=True)
        created.prune()
        audit_row(
            audit,
            "deny",
            scope,
            None,
            refused.offending_entry or str(targets[0]),
            "deny",
            reason_code=refused.reason_code,
            detail=refused.detail,
            offending_entry=refused.offending_entry,
        )
        return InstallReport(
            status="refused",
            reason_code=refused.reason_code,
            detail=refused.detail,
            offending_entry=refused.offending_entry,
        )

    try:
        existing = [target / staged.skill_id for target in targets if (target / staged.skill_id).exists()]
        digests = [_existing_digest(path) for path in existing]
        if existing and all(item == staged.sha256 for item in digests):
            shutil.rmtree(staging, ignore_errors=True)
            created.prune()
            return InstallReport(
                status="already_installed",
                skill_id=staged.skill_id,
                version=staged.version,
                sha256=staged.sha256,
                size_bytes=staged.size_bytes,
                entry_count=staged.entry_count,
                installed_path=str(existing[-1]),
            )
        if existing:
            shutil.rmtree(staging, ignore_errors=True)
            created.prune()
            raise PackageRefused(
                "duplicate_conflict",
                f"{staged.skill_id} is already installed at {scope} with different content",
                staged.skill_id,
            )
        installed = _commit(staged, targets, created)
    except PackageRefused as refused:
        shutil.rmtree(staging, ignore_errors=True)
        created.prune()
        audit_row(
            audit, "deny", scope, staged.skill_id, refused.offending_entry or str(targets[0]),
            "deny", reason_code=refused.reason_code, detail=refused.detail,
        )
        return InstallReport(
            status="refused",
            reason_code=refused.reason_code,
            skill_id=staged.skill_id,
            version=staged.version,
            sha256=staged.sha256,
            size_bytes=staged.size_bytes,
            entry_count=staged.entry_count,
            detail=refused.detail,
            offending_entry=refused.offending_entry,
        )

    shutil.rmtree(staging, ignore_errors=True)
    report = InstallReport(
        status="installed",
        skill_id=staged.skill_id,
        version=staged.version,
        sha256=staged.sha256,
        size_bytes=staged.size_bytes,
        entry_count=staged.entry_count,
        installed_path=str(installed[-1]),
    )
    audit_row(
        audit, "loaded", scope, staged.skill_id, str(installed[-1]), "allow",
        operation="install", version=staged.version, sha256=staged.sha256,
    )
    return report


def _commit(staged: StagedPackage, targets: list[Path], created: _Created) -> list[Path]:
    """Place the staged body at every declared target, old copy removed last."""
    installed: list[Path] = []
    olds: list[tuple[Path, Path]] = []
    token = uuid.uuid4().hex[:8]
    try:
        for target_root in targets:
            created.ensure(target_root)
            target = target_root / staged.skill_id
            fresh = target_root / f".staging-{staged.skill_id}-{token}"
            shutil.copytree(staged.path, fresh)
            _write_meta(fresh, staged)
            if target.exists():
                old = target_root / f".old-{staged.skill_id}-{token}"
                os.replace(target, old)
                olds.append((old, target))
            os.replace(fresh, target)
            installed.append(target)
    except OSError as exc:
        for target in installed:
            shutil.rmtree(target, ignore_errors=True)
        for old, target in olds:
            if not target.exists() and old.exists():
                try:
                    os.replace(old, target)
                except OSError:  # pragma: no cover - best effort
                    pass
        raise PackageRefused("io_error", f"commit failed: {exc}", staged.skill_id) from None
    for old, _target in olds:
        shutil.rmtree(old, ignore_errors=True)
    return installed


__all__ = [
    "IGNORED_NAMES",
    "InstallLimits",
    "InstallReport",
    "OUTCOME_REASONS",
    "audit_row",
    "install_package",
    "package_targets",
]
