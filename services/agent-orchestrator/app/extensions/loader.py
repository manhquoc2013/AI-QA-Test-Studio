"""Three-level extension loader: builtin < workspace < project (C2 / ADR-009).

The loader is a *reader*: it scans ``<root>/<level>/<group>/*.json``, validates
each file through ``manifest.parse_manifest``, resolves one winner per
``(kind, id)`` and reports what happened. It never spawns a process, never opens
a socket and never writes into the scanned tree (ADR-012 spawn policy), so a
manifest cannot enable itself just by existing.

Determinism is part of the contract: the same tree yields the same ``digest`` and
the same audit rows, because load-time events go through ``append_once`` keyed on
``(event, level, kind, id, version, sha256, project)``. A second load of an
unchanged tree therefore writes zero rows.

Fail-closed: if the audit log cannot be written (or its append-only triggers are
gone), the report comes back ``extensions_disabled_audit_failed`` with no loaded
plugins — an extension that cannot be audited is not enabled.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

from pydantic import BaseModel, ConfigDict, Field

from .manifest import MAX_MANIFEST_BYTES, ManifestInvalid, PluginEnvelope, parse_manifest

#: Rank order: a higher level shadows a lower one (ADR-009).
LEVELS: tuple[str, ...] = ("builtin", "workspace", "project")
RANK = {level: index for index, level in enumerate(LEVELS)}
#: Manifest groups scanned inside every level.
GROUPS: tuple[str, ...] = ("rules", "skills", "mcp")
#: A project may not declare more manifests than this; beyond it, ``over_capacity``.
MAX_MANIFESTS = 200
#: Hard stop on directory entries so a 10k-file tree cannot stall startup.
MAX_SCAN_ENTRIES = 10_000
#: Builtin samples ship inside the package and are always on the search path.
PACKAGE_BUILTIN = Path(__file__).resolve().parent / "builtin"
#: Rejection reasons that mean "this is not a manifest", not "this is a bad one".
NON_MANIFEST_SUFFIXES = frozenset({".yaml", ".yml", ".toml", ".ini", ".txt", ".md"})

READY = "ready"
AUDIT_FAILED = "extensions_disabled_audit_failed"


def _is_link(info: os.stat_result) -> bool:
    """True for a symlink or a win32 reparse point (junction / mount point).

    ``Path.is_dir()`` follows both, so a linked level or group directory used to
    be scanned as if it lived inside the tree (S-1, CWE-59 ingest provenance).
    ``st_file_attributes`` exists only on Windows and carries the reparse bit a
    junction is reported with (``stat.S_ISLNK`` is false for a junction).
    """
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _lstat(path: Path) -> Optional[os.stat_result]:
    """``os.lstat`` that treats "not there / not readable" as "not a directory"."""
    try:
        return os.lstat(path)
    except OSError:  # missing or unreadable: never a directory to descend into
        return None


def _linked_directory(level: str, directory: Path, rel_path: str) -> Optional[RejectedPlugin]:
    """Refuse a level/group directory that is a link instead of scanning through it."""
    info = _lstat(directory)
    if info is None or not _is_link(info):
        return None
    return RejectedPlugin(
        level=level,
        path=str(directory),
        rel_path=rel_path,
        reason_code="symlink_manifest",
        detail=(
            f"linked_directory: {directory.name} is a symlink or reparse point;"
            " its contents are never scanned"
        ),
    )


def _payload_id(raw: Optional[bytes]) -> Optional[str]:
    """The plugin id a rejected file *was* (best effort, never a second parse gate).

    Takes the bytes already read for validation: re-reading the path here would
    load an oversized file a second time.
    """
    import json

    if raw is None:
        return None
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    payload = data.get("payload")
    ident = data.get("id")
    if not isinstance(ident, str) and isinstance(payload, dict):
        ident = payload.get("id")
    return ident if isinstance(ident, str) and ident else None


def _read_manifest_bytes(path: Path) -> bytes:
    """Read one manifest with the size ceiling applied before a full read.

    A file over ``MAX_MANIFEST_BYTES`` is refused from ``lstat`` alone; any other
    file is read at most ``MAX_MANIFEST_BYTES + 1`` bytes so ``parse_manifest``
    sees one byte past the ceiling and never parses a truncated manifest as valid.
    """
    info = _lstat(path)
    if info is not None and _is_link(info):
        raise ManifestInvalid(
            "symlink_manifest", "manifest is a symlink; only regular files load"
        )
    if info is not None and stat.S_ISREG(info.st_mode) and info.st_size > MAX_MANIFEST_BYTES:
        raise ManifestInvalid(
            "file_too_large",
            f"manifest is {info.st_size} bytes; the ceiling is {MAX_MANIFEST_BYTES}",
        )
    with path.open("rb") as handle:
        return handle.read(MAX_MANIFEST_BYTES + 1)


class ExtensionsWarning(UserWarning):
    """A manifest shadowed a builtin id — loaded, but worth a warning."""


class RejectedPlugin(BaseModel):
    model_config = ConfigDict(extra="allow")

    plugin_id: Optional[str] = None
    kind: Optional[str] = None
    level: str
    path: str
    rel_path: str
    reason_code: str
    detail: str = ""
    #: F-064-AC-2: the offending manifest field, when the refusal names one.
    field: Optional[str] = None


class LoadedPlugin(BaseModel):
    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    id: str
    kind: str
    level: str
    path: str
    rel_path: str
    manifest_sha256: str
    manifest: Any = Field(default=None)

    @property
    def plugin_id(self) -> str:
        return self.id


class Override(BaseModel):
    """One ``(kind, id)`` that was declared at more than one level."""

    plugin_id: str
    kind: str
    loser_level: str
    winner_level: str
    loser_path: str
    winner_path: str
    manifest_sha256: str


class ShadowedCopy(BaseModel):
    """One declared copy that lost resolution (M-019 / F-068 inventory input).

    ``overrides`` keeps one row per ``(kind, id)`` for the level that lost; the
    inventory also shows a copy that lost *inside* one level, so every parsed
    candidate that is not the winner is reported here with its own digest.
    """

    plugin_id: str
    kind: str
    level: str
    path: str
    rel_path: str
    version: Optional[str] = None
    manifest_sha256: str


class LoadReport(BaseModel):
    loaded: tuple[LoadedPlugin, ...] = ()
    rejected: tuple[RejectedPlugin, ...] = ()
    overrides: tuple[Override, ...] = ()
    shadowed: tuple[ShadowedCopy, ...] = ()
    digest: str = ""
    status: str = READY

    @property
    def rules(self) -> tuple[Any, ...]:
        """Resolved rule manifests in ``(kind, id)`` order — the C6 engine input."""
        return tuple(item.manifest for item in self.loaded if item.kind == "rule")

    @property
    def resolved(self) -> tuple[Any, ...]:
        """Every resolved manifest, whatever its kind (skills/mcp filter their own)."""
        return tuple(item.manifest for item in self.loaded)


class LoadOutcome:
    """What ``load_extensions`` returns: the report plus the fail-closed status."""

    def __init__(self, report: LoadReport, status: str = READY) -> None:
        self.report = report
        self.status = status
        self.loaded = report.loaded
        self.rejected = report.rejected
        self.overrides = report.overrides
        self.digest = report.digest

    def __iter__(self) -> Iterable[LoadedPlugin]:
        return iter(self.loaded)


@dataclass(frozen=True)
class _Candidate:
    level: str
    group: str
    path: str
    rel_path: str


@dataclass(frozen=True)
class _Parsed:
    candidate: _Candidate
    manifest: PluginEnvelope
    sha256: str


def _level_dirs(
    base: Path, project_root: Optional[Path]
) -> tuple[list[tuple[str, Path]], list[RejectedPlugin]]:
    """Real level directories plus one rejection per linked level directory (S-1)."""
    dirs: list[tuple[str, Path]] = []
    rejected: list[RejectedPlugin] = []
    declared: list[tuple[str, Path]] = [
        ("builtin", PACKAGE_BUILTIN),
        ("builtin", base / "builtin"),
        ("workspace", base / "workspace"),
        ("project", base / "project"),
    ]
    if project_root is not None:
        # A project may keep its own tree outside the shared extensions root.
        declared.append(("project", Path(project_root) / ".qa" / "extensions" / "project"))
    for level, directory in declared:
        linked = _linked_directory(level, directory, directory.name)
        if linked is not None:
            rejected.append(linked)
            continue
        info = _lstat(directory)
        if info is not None and stat.S_ISDIR(info.st_mode):
            dirs.append((level, directory))
    return dirs, rejected


def _scan(
    base: Path, project_root: Optional[Path]
) -> tuple[list[_Candidate], list[RejectedPlugin], bool]:
    candidates: list[_Candidate] = []
    level_dirs, rejected = _level_dirs(base, project_root)
    scanned = 0
    over_capacity = False
    for level, directory in level_dirs:
        for group in GROUPS:
            group_dir = directory / group
            linked = _linked_directory(level, group_dir, group)
            if linked is not None:
                # A linked rules/skills/mcp dir is a directory-shaped pointer out of
                # the tree: report it and never read through it (S-1).
                rejected.append(linked)
                continue
            info = _lstat(group_dir)
            if info is None or not stat.S_ISDIR(info.st_mode):
                continue
            try:
                entries = sorted(os.scandir(group_dir), key=lambda entry: entry.name)
            except OSError as exc:  # unreadable directory: report, do not abort
                rejected.append(
                    RejectedPlugin(
                        level=level,
                        path=str(group_dir),
                        rel_path=f"{group}",
                        reason_code="unsupported_format",
                        detail=f"unreadable directory: {exc.errno}",
                    )
                )
                continue
            for entry in entries:
                scanned += 1
                if scanned > MAX_SCAN_ENTRIES:
                    over_capacity = True
                    break
                name = entry.name
                rel_path = f"{group}/{name}"
                if name.startswith(".") or name.startswith("._"):
                    # AppleDouble / editor sidecars are never manifests.
                    rejected.append(
                        RejectedPlugin(
                            level=level,
                            path=str(entry.path),
                            rel_path=rel_path,
                            reason_code="unsupported_format",
                            detail="hidden or overlay file is not a manifest",
                        )
                    )
                    continue
                try:
                    is_link = entry.is_symlink()
                    is_file = entry.is_file(follow_symlinks=False)
                except OSError:  # pragma: no cover - vanished mid-scan
                    continue
                if is_link:
                    # Refuse before reading: a link is not a manifest in this tree.
                    rejected.append(
                        RejectedPlugin(
                            level=level,
                            path=str(entry.path),
                            rel_path=rel_path,
                            reason_code="symlink_manifest",
                            detail="manifest is a symlink; only regular files load",
                        )
                    )
                    continue
                if not is_file:
                    # M-019 / D-2: a skills *package* is a directory holding
                    # ``SKILL.json``. Only that file is the manifest; a directory
                    # without one is not a candidate (and not a rejection, so the
                    # F-049 scan contract is unchanged for plain directories).
                    if group != "skills":
                        continue
                    # A package directory can itself be a link (on Windows a
                    # junction is not ``entry.is_symlink()``): never descend into it.
                    package_dir_info = _lstat(Path(entry.path))
                    if package_dir_info is not None and _is_link(package_dir_info):
                        rejected.append(
                            RejectedPlugin(
                                level=level,
                                path=str(entry.path),
                                rel_path=rel_path,
                                reason_code="symlink_manifest",
                                detail=(
                                    f"linked_directory: {name} is a symlink or reparse point;"
                                    " its contents are never scanned"
                                ),
                            )
                        )
                        continue
                    package = Path(entry.path) / "SKILL.json"
                    package_info = _lstat(package)
                    if package_info is None:
                        continue
                    if _is_link(package_info):
                        rejected.append(
                            RejectedPlugin(
                                level=level,
                                path=str(package),
                                rel_path=rel_path,
                                reason_code="symlink_manifest",
                                detail="manifest is a symlink; only regular files load",
                            )
                        )
                        continue
                    if not stat.S_ISREG(package_info.st_mode):
                        continue
                    if len(candidates) >= MAX_MANIFESTS:
                        over_capacity = True
                        continue
                    candidates.append(
                        _Candidate(
                            level=level,
                            group=group,
                            path=str(package),
                            rel_path=f"{group}/{name}/SKILL.json",
                        )
                    )
                    continue
                if Path(name).suffix.lower() in NON_MANIFEST_SUFFIXES or not name.lower().endswith(
                    ".json"
                ):
                    rejected.append(
                        RejectedPlugin(
                            level=level,
                            path=str(entry.path),
                            rel_path=rel_path,
                            reason_code="unsupported_format",
                            detail=f"manifest suffix {Path(name).suffix!r} is not supported",
                        )
                    )
                    continue
                if len(candidates) >= MAX_MANIFESTS:
                    over_capacity = True
                    continue
                candidates.append(
                    _Candidate(level=level, group=group, path=str(entry.path), rel_path=rel_path)
                )
            if over_capacity:
                break
        if over_capacity:
            break
    return candidates, rejected, over_capacity


def _digest(
    loaded: Iterable[LoadedPlugin],
    rejected: Iterable[RejectedPlugin],
    overrides: Iterable[Override],
) -> str:
    payload = {
        "loaded": sorted(
            [item.level, item.rel_path, item.kind, item.id, item.manifest_sha256]
            for item in loaded
        ),
        "rejected": sorted([item.level, item.rel_path, item.reason_code] for item in rejected),
        "overrides": sorted(
            [item.kind, item.plugin_id, item.loser_level, item.winner_level]
            for item in overrides
        ),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _audit(writer: Any) -> bool:
    if writer is None:
        return True
    verify = getattr(writer, "verify_triggers", None)
    if callable(verify):
        try:
            if not verify():
                return False
        except Exception:
            return False
    return True


def _record(writer: Any, *args: Any, **kwargs: Any) -> None:
    if writer is None:
        return
    writer.append_once(*args, **kwargs)


def load_extensions(
    root: os.PathLike[str] | str,
    *,
    project_root: Optional[os.PathLike[str] | str] = None,
    project_id: Optional[str] = None,
    audit: Any = None,
    pins: Any = None,
) -> LoadOutcome:
    """Scan, validate, resolve and (optionally) audit one extensions tree.

    ``pins`` (M-019 D-4) returns the pinned *view* of that resolution: the copy at
    the pinned version replaces the tree winner and every displaced copy is
    reported ``pinned``. The view is caller-scoped — it never becomes the
    process-wide :func:`last_load`, which stays the unpinned tree view.
    """
    base = Path(root)
    project_path = Path(project_root) if project_root is not None else None
    candidates, rejected, over_capacity = _scan(base, project_path)
    if over_capacity:
        rejected.append(
            RejectedPlugin(
                level="project",
                path=str(base),
                rel_path="",
                reason_code="over_capacity",
                detail=f"more than {MAX_MANIFESTS} manifests (or {MAX_SCAN_ENTRIES} entries)",
            )
        )

    parsed: list[_Parsed] = []
    for candidate in candidates:
        raw: Optional[bytes] = None
        try:
            raw = _read_manifest_bytes(Path(candidate.path))
            manifest = parse_manifest(raw)
        except OSError as exc:  # pragma: no cover - raced away between scan and read
            rejected.append(
                RejectedPlugin(
                    level=candidate.level,
                    path=candidate.path,
                    rel_path=candidate.rel_path,
                    reason_code="unsupported_format",
                    detail=f"unreadable: {exc.errno}",
                )
            )
            continue
        except ManifestInvalid as error:
            rejected.append(
                RejectedPlugin(
                    level=candidate.level,
                    path=candidate.path,
                    rel_path=candidate.rel_path,
                    reason_code=error.reason_code,
                    detail=error.detail,
                    field=getattr(error, "field", None),
                    plugin_id=_payload_id(raw),
                )
            )
            continue
        parsed.append(
            _Parsed(
                candidate=candidate,
                manifest=manifest,
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )

    # One winner per (kind, id): the highest level wins, and within a level the
    # later file name wins (``parsed`` is already in scan order).
    chains: dict[tuple[str, str], list[_Parsed]] = {}
    for item in parsed:
        chains.setdefault((item.manifest.kind, item.manifest.id), []).append(item)

    loaded: list[LoadedPlugin] = []
    overrides: list[Override] = []
    shadowed: list[ShadowedCopy] = []
    for (kind, plugin_id), chain in sorted(chains.items()):
        winner = chain[-1]
        loaded.append(
            LoadedPlugin(
                id=plugin_id,
                kind=kind,
                level=winner.candidate.level,
                path=winner.candidate.path,
                rel_path=winner.candidate.rel_path,
                manifest_sha256=winner.sha256,
                manifest=winner.manifest,
            )
        )
        for loser in chain[:-1]:
            shadowed.append(
                ShadowedCopy(
                    plugin_id=plugin_id,
                    kind=kind,
                    level=loser.candidate.level,
                    path=loser.candidate.path,
                    rel_path=loser.candidate.rel_path,
                    version=getattr(loser.manifest, "version", None),
                    manifest_sha256=loser.sha256,
                )
            )
        levels_present = {item.candidate.level for item in chain}
        if len(levels_present) > 1:
            loser = min(chain, key=lambda item: RANK[item.candidate.level])
            overrides.append(
                Override(
                    plugin_id=plugin_id,
                    kind=kind,
                    loser_level=loser.candidate.level,
                    winner_level=winner.candidate.level,
                    loser_path=loser.candidate.path,
                    winner_path=winner.candidate.path,
                    manifest_sha256=winner.sha256,
                )
            )
            if loser.candidate.level == "builtin":
                warnings.warn(
                    f"plugin {plugin_id!r} shadows the builtin manifest",
                    ExtensionsWarning,
                    stacklevel=2,
                )

    report = LoadReport(
        loaded=tuple(loaded),
        rejected=tuple(rejected),
        overrides=tuple(overrides),
        shadowed=tuple(shadowed),
        digest=_digest(loaded, rejected, overrides),
        status=READY,
    )

    if not _audit(audit):
        outcome = LoadOutcome(
            report.model_copy(update={"loaded": (), "status": AUDIT_FAILED}), AUDIT_FAILED
        )
        _remember(outcome)
        return outcome

    try:
        for item in loaded:
            _record(
                audit,
                "loaded",
                item.level,
                item.kind,
                item.id,
                f"{item.level}:{item.rel_path}",
                "allow",
                plugin_version=getattr(item.manifest, "version", None),
                project_id=project_id,
                manifest_sha256=item.manifest_sha256,
            )
        for item in rejected:
            _record(
                audit,
                "rejected",
                item.level,
                item.kind,
                item.plugin_id,
                f"{item.level}:{item.rel_path}",
                "reject",
                detail={"reason_code": item.reason_code, "detail": item.detail},
                project_id=project_id,
            )
        for item in overrides:
            _record(
                audit,
                "override",
                item.winner_level,
                item.kind,
                item.plugin_id,
                f"{item.loser_level}:{item.loser_path}->{item.winner_level}",
                f"shadowed_by:{item.winner_level}",
                project_id=project_id,
                manifest_sha256=item.manifest_sha256,
                detail={
                    "loser_level": item.loser_level,
                    "winner_level": item.winner_level,
                    "winner_sha256": item.manifest_sha256,
                },
            )
    except Exception:
        # Fail closed: an extension whose load could not be audited is not enabled.
        return LoadOutcome(
            report.model_copy(update={"loaded": (), "status": AUDIT_FAILED}), AUDIT_FAILED
        )

    outcome = LoadOutcome(report, READY)
    if pins:
        pinned_view = apply_pins(outcome, pins)
        if pinned_view is not None:
            return pinned_view
    _remember(outcome)
    return outcome


#: The most recent scan in this process. A caller that already holds the outcome
#: passes it explicitly; this is the fallback for a step engine that receives only
#: ``skills`` ids (M-019 / F-069 AC-17), never a second source of truth.
_LAST_LOAD: Optional[LoadOutcome] = None


def _remember(outcome: LoadOutcome) -> None:
    global _LAST_LOAD
    _LAST_LOAD = outcome


def last_load() -> Optional[LoadOutcome]:
    """The last :func:`load_extensions` outcome in this process, or ``None``."""
    return _LAST_LOAD


def pin_map_of(pins: Any) -> dict[str, str]:
    """``{"SK-9": "1.2.0"}`` from either the flat or the stored ``{"version"}`` form."""
    if not pins:
        return {}
    result: dict[str, str] = {}
    for skill_id, value in dict(pins).items():
        version = value.get("version") if isinstance(value, dict) else value
        if version is not None and str(version).strip():
            result[str(skill_id)] = str(version).strip()
    return result


def apply_pins(source: Any, pins: Any) -> Optional[LoadOutcome]:
    """The pinned view of one resolved load (M-019 D-4 / AC-9): filter, never mutate.

    A pin names the version a *step* must load. The process-wide cache keeps the
    unpinned tree view, so this returns a new ``LoadOutcome`` over the same report:
    the highest-ranked non-builtin copy at the pinned version replaces the winner
    (the inventory offers no builtin copy to pin), and every copy the pin displaced
    is reported ``pinned`` — the resolved winner included. A pin nothing satisfies
    loads nothing and is reported ``pin_unavailable``, so a step never silently
    falls back to the unpinned winner. ``digest`` and ``overrides`` still describe
    the tree. ``source`` comes back as-is when there is no pin or the load is not
    ready (fail-closed).
    """
    if source is None:
        return None
    pin_map = pin_map_of(pins)
    if isinstance(source, LoadOutcome):
        report, status = source.report, source.status
    else:
        report, status = source, str(getattr(source, "status", READY))
    outcome = LoadOutcome(report, status)
    if not pin_map:
        return source if isinstance(source, LoadOutcome) else outcome
    if status != READY:
        return outcome

    loaded: list[LoadedPlugin] = []
    rejected = list(report.rejected)
    seen_pins: set[str] = set()
    for item in report.loaded:
        pin = pin_map.get(item.id) if item.kind == "skill" else None
        if pin is not None:
            seen_pins.add(item.id)
        version = str(getattr(item.manifest, "version", "") or "")
        if pin is None or pin == version:
            loaded.append(item)
            continue
        copies = [
            copy
            for copy in report.shadowed
            if copy.kind == "skill" and copy.plugin_id == item.id and copy.level != "builtin"
        ]
        # Highest-ranked match wins: ``shadowed`` is in scan order, so reversed().
        chosen = next((copy for copy in reversed(copies) if str(copy.version or "") == pin), None)
        for copy in copies:
            if copy is chosen:
                continue  # the copy the pin selected is effective, not refused
            rejected.append(
                RejectedPlugin(
                    plugin_id=item.id,
                    kind="skill",
                    level=copy.level,
                    path=copy.path,
                    rel_path=copy.rel_path,
                    reason_code="pinned",
                    detail=f"pin {pin} selects another copy",
                )
            )
        rejected.append(
            RejectedPlugin(
                plugin_id=item.id,
                kind="skill",
                level=item.level,
                path=item.path,
                rel_path=item.rel_path,
                reason_code="pinned",
                detail=f"pin {pin} selects another copy",
            )
        )
        selected, why = _pinned_copy(chosen) if chosen is not None else (None, "")
        if selected is not None:
            loaded.append(selected)
            continue
        detail = (
            f"no copy is at the pinned version {pin}"
            if chosen is None
            else f"the copy at {pin} cannot be loaded: {why}"
        )
        rejected.append(
            RejectedPlugin(
                plugin_id=item.id,
                kind="skill",
                level=chosen.level if chosen is not None else item.level,
                path=chosen.path if chosen is not None else item.path,
                rel_path=chosen.rel_path if chosen is not None else item.rel_path,
                reason_code="pin_unavailable",
                detail=detail,
            )
        )
    for skill_id in sorted(pin_map):
        if skill_id in seen_pins:
            continue
        existing = next(
            (
                item
                for item in report.rejected
                if item.kind == "skill" and item.plugin_id == skill_id
            ),
            None,
        )
        rejected.append(
            RejectedPlugin(
                plugin_id=skill_id,
                kind="skill",
                level=existing.level if existing is not None else "project",
                path=existing.path if existing is not None else "",
                rel_path=existing.rel_path if existing is not None else "",
                reason_code="pin_unavailable",
                detail=f"no loaded skill matches pinned id {skill_id}",
            )
        )
    pinned_report = report.model_copy(
        update={"loaded": tuple(loaded), "rejected": tuple(rejected)}
    )
    return LoadOutcome(pinned_report, status)


def _pinned_copy(copy: ShadowedCopy) -> tuple[Optional[LoadedPlugin], str]:
    """Re-read one pinned copy; bytes that no longer match the scan load nothing (TOCTOU)."""
    path = Path(copy.path)
    try:
        raw = _read_manifest_bytes(path)
        manifest = parse_manifest(raw, suffix=path.suffix or ".json")
    except (OSError, ManifestInvalid) as exc:
        return None, f"unreadable or invalid ({exc})"
    if hashlib.sha256(raw).hexdigest() != copy.manifest_sha256:
        return None, "the bytes changed since the scan"
    return (
        LoadedPlugin(
            id=copy.plugin_id,
            kind=copy.kind,
            level=copy.level,
            path=copy.path,
            rel_path=copy.rel_path,
            manifest_sha256=copy.manifest_sha256,
            manifest=manifest,
        ),
        "",
    )


def level_dirs(base: os.PathLike[str] | str, project_root: Any = None) -> dict[str, list[Path]]:
    """Every *declared* directory of each level, whether or not it exists yet.

    ``_level_dirs`` is the scan view (existing directories only); an installer
    needs the declared set to know where a package belongs (M-019 / D-3). A
    project level owns two directories — ``<base>/project`` and
    ``<project_root>/.qa/extensions/project`` — and the loader reads both.
    """
    root = Path(base)
    declared: dict[str, list[Path]] = {
        "builtin": [PACKAGE_BUILTIN, root / "builtin"],
        "workspace": [root / "workspace"],
        "project": [root / "project"],
    }
    if project_root is not None:
        declared["project"].append(Path(project_root) / ".qa" / "extensions" / "project")
    return declared
