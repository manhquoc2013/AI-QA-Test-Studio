"""Stream a skill package into a staging tree — never trust the archive (M-019 D-1).

One entry counter and one byte counter, both enforced *as bytes are written*, so
a zip whose ``ZipInfo.file_size`` under-states its payload cannot buy a bigger
cap: the check is on what landed on disk, not on what the archive declared.
Every entry name is normalised and refused before its bytes are read, and a
symlink (dir entry or zip external-attr) is refused — a package is data, never a
pointer out of the tree.

The staging directory is the caller's: this module writes only inside it and
raises :class:`PackageRefused` for every closed reason in
``REFUSAL_REASONS`` (F-067 ``RefusalReason``).
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

from app.extensions.loader import _is_link as _stat_is_link
from app.extensions.loader import _lstat
from app.extensions.manifest import ManifestInvalid, parse_manifest

#: Closed refusal set (F-067). ``already_installed``/``rolled_back``/
#: ``builtin_read_only`` live in :mod:`app.skills.install` — they are outcomes of
#: the transaction, not of staging.
REFUSAL_REASONS = (
    "path_escape",
    "symlink_escape",
    "size_exceeded",
    "manifest_missing",
    "schema_invalid",
    "checksum_mismatch",
    "duplicate_conflict",
    "io_error",
)

MANIFEST_NAME = "SKILL.json"
#: Metadata this layer writes into its own target; never part of a package body.
IGNORED_NAMES = frozenset({".install.json"})
#: Free space kept aside beyond the declared payload (D-1 free-space floor).
FREE_SPACE_RESERVE = 1 << 20
_DRIVE = re.compile(r"^[A-Za-z]:")


class PackageRefused(Exception):
    """A closed reason plus the entry that caused it; nothing was committed."""

    def __init__(self, reason_code: str, detail: str = "", offending_entry: Optional[str] = None):
        super().__init__(f"{reason_code}: {detail}" if detail else reason_code)
        self.reason_code = reason_code
        self.detail = detail
        self.offending_entry = offending_entry


@dataclass(frozen=True)
class StagedPackage:
    """What one successful stage proved about the bytes now in ``path``."""

    skill_id: str
    version: str
    sha256: str
    size_bytes: int
    entry_count: int
    path: Path
    manifest: Any


def package_digest(entries: Iterable[tuple[str, bytes]]) -> str:
    """Canonical digest of a package body: sorted ``rel\\0`` + file digest."""
    digest = hashlib.sha256()
    for rel_path, body in sorted(entries):
        digest.update(rel_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(body).hexdigest().encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def digest_tree(root: Path) -> str:
    """Digest of an unpacked package, ignoring this layer's own metadata."""
    entries: list[tuple[str, bytes]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in IGNORED_NAMES:
            continue
        entries.append((path.relative_to(root).as_posix(), path.read_bytes()))
    return package_digest(entries)


def safe_rel_path(name: str) -> str:
    """Normalise one archive entry name, or raise ``path_escape``."""
    original = name
    rel = name.replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    if not rel or rel.endswith("/"):
        raise PackageRefused("path_escape", "entry has no file name", original)
    if rel.startswith("/") or _DRIVE.match(rel) or os.path.isabs(rel):
        raise PackageRefused("path_escape", f"absolute entry {rel!r}", original)
    parts = rel.split("/")
    if any(part in ("", "..") for part in parts):
        raise PackageRefused("path_escape", f"entry {rel!r} leaves the package root", original)
    return "/".join(parts)


def _free_space_floor(staging: Path, declared_bytes: int) -> None:
    try:
        free = shutil.disk_usage(staging).free
    except OSError as exc:  # pragma: no cover - platform without disk_usage
        raise PackageRefused("io_error", f"free space unknown: {exc}") from None
    if free < declared_bytes + FREE_SPACE_RESERVE:
        raise PackageRefused(
            "io_error",
            f"only {free} bytes free; the package declares {declared_bytes}",
        )


class _Writer:
    """Writes one entry at a time, counting the bytes that actually landed."""

    def __init__(self, staging: Path, max_bytes: int, max_entries: int) -> None:
        self.staging = staging
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self.size_bytes = 0
        self.entry_count = 0
        #: Case-folded relative paths already staged as files (M-25).
        self._files: set[str] = set()
        #: Case-folded relative paths already staged as directories (M-25).
        self._dirs: set[str] = set()

    def add(self, rel_path: str, body: bytes, offending: str) -> None:
        if self.entry_count + 1 > self.max_entries:
            raise PackageRefused(
                "size_exceeded",
                f"more than {self.max_entries} entries (cap is inclusive)",
                offending,
            )
        if self.size_bytes + len(body) > self.max_bytes:
            raise PackageRefused(
                "size_exceeded",
                f"more than {self.max_bytes} uncompressed bytes (cap is inclusive)",
                offending,
            )
        # M-25: two archive entries that land on one staging path (same name,
        # or names differing only in case on a case-insensitive filesystem)
        # would overwrite each other while the digest hashed both; refuse the
        # duplicate. A file/directory collision ("a" vs "a/b") is refused for
        # the same reason before the filesystem can raise a bare OSError.
        parts = [part for part in rel_path.replace("\\", "/").split("/") if part not in ("", ".")]
        key = os.path.normcase("/".join(parts))
        if not key or key in self._files or key in self._dirs:
            raise PackageRefused(
                "duplicate_conflict", f"duplicate entry {rel_path!r}", offending
            )
        for depth in range(1, len(parts)):
            if os.path.normcase("/".join(parts[:depth])) in self._files:
                raise PackageRefused(
                    "duplicate_conflict",
                    f"entry {rel_path!r} collides with a file entry",
                    offending,
                )
        target = self.staging / rel_path
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
        except OSError as exc:
            raise PackageRefused(
                "io_error", f"entry could not be staged: {exc}", offending
            ) from None
        self._files.add(key)
        for depth in range(1, len(parts)):
            self._dirs.add(os.path.normcase("/".join(parts[:depth])))
        self.entry_count += 1
        self.size_bytes += len(body)

    def read_budget(self) -> int:
        """How many bytes one more read may return: the cap, plus one to trip it."""
        return max(self.max_bytes - self.size_bytes + 1, 1)


def _same_or_under(path: Path, floor: Path) -> bool:
    candidate = os.path.normcase(os.path.abspath(str(path)))
    base = os.path.normcase(os.path.abspath(str(floor)))
    return candidate == base or candidate.startswith(base + os.sep)


def _is_linked(path: Path) -> bool:
    """True when ``path`` itself is a link — symlink or win32 junction (N-3).

    ``Path.is_symlink()`` is false for a junction, which is the realistic escape on
    this platform, so the reparse-aware test is the one every stage path uses.
    """
    info = _lstat(path)
    return info is not None and _stat_is_link(info)


def refuse_linked_components(path: os.PathLike[str] | str, floor: os.PathLike[str] | str) -> None:
    """Refuse when any component below ``floor`` is a link (SEC-2).

    ``Path.is_symlink()`` misses a Windows junction, which is the realistic
    escape on this platform; :func:`app.extensions.loader._is_link` reads the
    reparse attribute and is the F-049 test every write path shares. The floor
    itself is trusted (it is a registered project root or the service's own
    extensions root), so its own link-ness is not re-judged.
    """
    current = Path(path)
    if not _same_or_under(current, Path(floor)):
        floor = Path(current.anchor or os.sep)
    floor_key = os.path.normcase(os.path.abspath(str(floor)))
    while True:
        if os.path.normcase(os.path.abspath(str(current))) == floor_key:
            return
        info = _lstat(current)
        if info is not None and _stat_is_link(info):
            raise PackageRefused(
                "symlink_escape",
                f"{current} is a link on the write path",
                str(current),
            )
        if current.parent == current:
            return
        current = current.parent


def _stage_dir(source: Path, staging: Path, writer: _Writer) -> None:
    for directory, dirnames, filenames in os.walk(source, followlinks=False):
        for name in list(dirnames):
            candidate = Path(directory) / name
            # N-3: ``os.walk(followlinks=False)`` still descends a junction, so the
            # refusal has to be the reparse-aware test, not ``is_symlink``.
            if _is_linked(candidate):
                raise PackageRefused(
                    "symlink_escape",
                    "package directory contains a symlinked directory",
                    candidate.relative_to(source).as_posix(),
                )
        for name in sorted(filenames):
            candidate = Path(directory) / name
            if name in IGNORED_NAMES:
                continue
            if _is_linked(candidate):
                raise PackageRefused(
                    "symlink_escape",
                    "package directory contains a symlink",
                    candidate.relative_to(source).as_posix(),
                )
            rel = safe_rel_path(candidate.relative_to(source).as_posix())
            try:
                # SEC-1: never read an entry whole before the cap is checked —
                # read at most one byte past what the cap still allows.
                with candidate.open("rb") as handle:
                    body = handle.read(writer.read_budget())
            except OSError as exc:
                raise PackageRefused("io_error", f"unreadable entry: {exc}", rel) from None
            writer.add(rel, body, rel)


def _stage_zip(source: Path, staging: Path, writer: _Writer) -> None:
    try:
        archive = zipfile.ZipFile(source)
    except (OSError, zipfile.BadZipFile) as exc:
        raise PackageRefused("io_error", f"not a readable zip: {exc}") from None
    with archive:
        infos = archive.infolist()
        # D-1: the free-space floor runs before the first byte. The declared
        # total is an estimate only — the caps below never read it.
        _free_space_floor(staging, sum(info.file_size for info in infos if not info.is_dir()))
        for info in infos:
            if info.is_dir():
                continue
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise PackageRefused(
                    "symlink_escape", "zip entry is a symbolic link", info.filename
                )
            rel = safe_rel_path(info.filename)
            if rel.rsplit("/", 1)[-1] in IGNORED_NAMES:
                continue
            try:
                with archive.open(info) as handle:
                    body = handle.read(writer.max_bytes - writer.size_bytes + 1)
            except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
                raise PackageRefused("io_error", f"unreadable zip entry: {exc}", info.filename) from None
            writer.add(rel, body, info.filename)


def stage_package(
    source: os.PathLike[str] | str,
    staging: os.PathLike[str] | str,
    *,
    max_bytes: int,
    max_entries: int,
    expected_sha256: Optional[str] = None,
) -> StagedPackage:
    """Unpack ``source`` into the empty ``staging`` dir, or refuse with a reason.

    Raises :class:`PackageRefused`; the caller removes the staging tree.
    """
    source_path = Path(source)
    staging_path = Path(staging)
    if not source_path.exists():
        raise PackageRefused("io_error", f"source {source_path} does not exist")
    if _is_linked(source_path):
        # N-3: a junction is not ``is_symlink()`` on win32, and reading a package
        # through one would ingest a tree that lives outside the named source.
        raise PackageRefused(
            "symlink_escape", "package source is a symlink or junction", str(source_path)
        )
    # M-25: every filesystem failure while staging is a closed ``io_error``
    # refusal, never a bare OSError — the caller's cleanup and audit handler
    # keys on PackageRefused.
    try:
        staging_path.mkdir(parents=True, exist_ok=True)
        writer = _Writer(staging_path, max_bytes, max_entries)
        if source_path.is_dir():
            _stage_dir(source_path, staging_path, writer)
        elif source_path.is_file():
            _stage_zip(source_path, staging_path, writer)
        else:  # pragma: no cover - neither file nor dir
            raise PackageRefused("io_error", f"source {source_path} is not a file or directory")

        manifest_path = staging_path / MANIFEST_NAME
        if not manifest_path.is_file():
            raise PackageRefused("manifest_missing", f"package has no {MANIFEST_NAME}")
        raw = manifest_path.read_bytes()
        try:
            manifest = parse_manifest(raw, suffix=".json")
        except ManifestInvalid as error:
            raise PackageRefused("schema_invalid", error.detail, MANIFEST_NAME) from None
        if getattr(manifest, "kind", "") != "skill":
            raise PackageRefused("schema_invalid", "manifest kind must be skill", MANIFEST_NAME)

        # M-25: the digest is measured from the staged tree itself, so it can
        # never drift from what the loader later digests on installed copies.
        sha256 = digest_tree(staging_path)
        if expected_sha256 is not None and expected_sha256 != sha256:
            raise PackageRefused(
                "checksum_mismatch",
                f"expected {expected_sha256}, staged {sha256}",
                MANIFEST_NAME,
            )
        # Re-verify what is on disk: a cap check that trusts the writer's own running
        # total would believe a lying archive. This is the independent measurement.
        measured_bytes = 0
        measured_entries = 0
        for path in sorted(staging_path.rglob("*")):
            if not path.is_file() or path.name in IGNORED_NAMES:
                continue
            measured_entries += 1
            measured_bytes += path.stat().st_size
        if measured_entries > max_entries or measured_bytes > max_bytes:
            raise PackageRefused(
                "size_exceeded",
                f"staged {measured_bytes} bytes / {measured_entries} entries exceeds the cap",
            )
    except OSError as exc:
        raise PackageRefused("io_error", f"staging failed: {exc}") from None
    return StagedPackage(
        skill_id=str(manifest.id),
        version=str(getattr(manifest, "version", "")),
        sha256=sha256,
        size_bytes=writer.size_bytes,
        entry_count=writer.entry_count,
        path=staging_path,
        manifest=manifest,
    )


def scratch_dir(parent: os.PathLike[str] | str, prefix: str = ".staging-") -> Path:
    """A private staging directory beside its target (same filesystem, D-1)."""
    return Path(tempfile.mkdtemp(prefix=prefix, dir=str(parent)))
