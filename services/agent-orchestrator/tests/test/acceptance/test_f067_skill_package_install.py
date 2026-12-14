"""M-019 / F-067 acceptance oracle — install & validate (AC-1..AC-5).

Authored before the implementation exists (wave 1). Every check drives the
product through its public seam ``app.skills.install`` and then reads the result
back through the shipped F-049 loader (``app.extensions.loader.load_extensions``)
and the F-051 audit writer shape, so a green run means the install transaction
really happened — not that a report object said it did.

Seam contract this file binds to (named in the wave-1 report §2):

* ``app.skills.install.install_package(source, *, scope, root, project_root=None,
  expected_sha256=None, limits=None, audit=None) -> InstallReport``
* ``app.skills.install.InstallLimits(max_bytes=..., max_entries=...)``
* ``InstallReport`` fields — status, reason_code, skill_id, version, sha256,
  size_bytes, entry_count, installed_path, offending_entry
* ``RefusalReason`` closed set — path_escape, symlink_escape, size_exceeded,
  manifest_missing, schema_invalid, checksum_mismatch, duplicate_conflict,
  io_error

Expected red today: the module does not exist, so each case fails on
``missing implementation seam``. A green run after the dev wave is the pass.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import stat
import struct
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import pytest

#: Closed set the refusal report may carry (F-067 `RefusalReason`, feature brief
#: §Entities). A code outside this tuple is a broken oracle, not a pass.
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

#: Fields AC-1 requires on a successful report.
REPORT_FIELDS = (
    "status",
    "reason_code",
    "skill_id",
    "version",
    "sha256",
    "size_bytes",
    "entry_count",
    "installed_path",
    "offending_entry",
)


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _install_module() -> Any:
    return _module("app.skills.install")


def _call(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Call a seam and turn a missing parameter into a readable oracle failure."""
    try:
        return fn(*args, **kwargs)
    except TypeError as exc:
        text = str(exc)
        if "unexpected keyword argument" in text or "missing" in text and "argument" in text:
            pytest.fail(
                f"missing implementation seam {fn.__module__}.{fn.__name__}: {exc}",
                pytrace=False,
            )
        raise


def _field(report: Any, name: str) -> Any:
    """Read one report field, failing the oracle when the field is absent."""
    if isinstance(report, dict):
        if name not in report:
            pytest.fail(f"InstallReport is missing field {name!r}", pytrace=False)
        return report[name]
    if not hasattr(report, name):
        pytest.fail(f"InstallReport is missing field {name!r}", pytrace=False)
    return getattr(report, name)


def _install(source: Path, **kwargs: Any) -> Any:
    module = _install_module()
    return _call(module.install_package, source, **kwargs)


def _limits(**kwargs: Any) -> Any:
    module = _install_module()
    factory = getattr(module, "InstallLimits", None)
    if factory is None:
        pytest.fail("missing implementation seam app.skills.install.InstallLimits", pytrace=False)
    return _call(factory, **kwargs)


def _load(root: Path, project_root: Path) -> Any:
    loader = _module("app.extensions.loader")
    return loader.load_extensions(root, project_root=project_root)


def _report_of(outcome: Any) -> Any:
    return getattr(outcome, "report", outcome)


def _loaded_skills(outcome: Any) -> dict[str, Any]:
    return {
        item.id: item
        for item in _report_of(outcome).loaded
        if getattr(item, "kind", None) == "skill"
    }


# -- audit recorder ----------------------------------------------------------

_AUDIT_POSITIONS = ("event", "level", "kind", "plugin_id", "target", "decision")


class _Audit:
    """Minimal stand-in for the F-051 ``PluginAuditWriter`` shape."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def append(self, *args: Any, **kwargs: Any) -> None:
        row = {name: args[index] for index, name in enumerate(_AUDIT_POSITIONS) if index < len(args)}
        row.update(kwargs)
        self.rows.append(row)

    def append_once(self, *args: Any, **kwargs: Any) -> bool:
        self.append(*args, **kwargs)
        return True

    @property
    def deny(self) -> list[dict[str, Any]]:
        return [row for row in self.rows if row.get("decision") == "deny"]

    @property
    def allow(self) -> list[dict[str, Any]]:
        return [row for row in self.rows if row.get("decision") == "allow"]


def _row_text(row: dict[str, Any]) -> str:
    return json.dumps(row, default=str, ensure_ascii=False)


# -- package builders --------------------------------------------------------


def _skill_manifest(
    skill_id: str = "SK-1",
    version: str = "1.0.0",
    *,
    token_budget: int = 1000,
    requires_mcp: tuple[str, ...] = (),
    when: dict[str, Any] | None = None,
    prompt: str = "attach evidence before claiming a pass",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": 1,
        "id": skill_id,
        "kind": "skill",
        "name": f"skill {skill_id}",
        "version": version,
        "requires": {"mcp": list(requires_mcp)},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "prompt": prompt,
        "token_budget": token_budget,
    }
    if when is not None:
        payload["when"] = when
    return payload


def _write_package(
    base: Path,
    *,
    skill_id: str = "SK-1",
    version: str = "1.0.0",
    files: dict[str, str] | None = None,
    **manifest_kwargs: Any,
) -> Path:
    """A well-formed package directory: SKILL.json plus optional payload files."""
    base.mkdir(parents=True, exist_ok=True)
    (base / "SKILL.json").write_text(
        json.dumps(_skill_manifest(skill_id, version, **manifest_kwargs), indent=2),
        encoding="utf-8",
    )
    for rel_path, body in (files or {"assets/notes.md": "notes"}).items():
        target = base / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    return base


def _zip(
    path: Path,
    entries: dict[str, bytes],
    *,
    mode: int = 0o644,
    link_entries: tuple[str, ...] = (),
) -> Path:
    """Build a zip at ``path``; ``link_entries`` are stored as symlink entries."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in entries.items():
            info = zipfile.ZipInfo(name)
            is_link = name in link_entries
            info.external_attr = (
                (stat.S_IFLNK | 0o777) if is_link else (stat.S_IFREG | mode)
            ) << 16
            info.create_system = 3  # unix: the mode bits above are read as a link
            archive.writestr(info, body)
    return path


def _zip_of_package(path: Path, **manifest_kwargs: Any) -> Path:
    manifest = _skill_manifest(**manifest_kwargs)
    return _zip(
        path,
        {
            "SKILL.json": json.dumps(manifest).encode("utf-8"),
            "assets/notes.md": b"notes",
        },
    )


def _file_bytes(source: Path) -> int:
    """Uncompressed package bytes: the sum of file lengths (AC-3 wording)."""
    if source.is_file():
        with zipfile.ZipFile(source) as archive:
            return sum(info.file_size for info in archive.infolist() if not info.is_dir())
    return sum(entry.stat().st_size for entry in source.rglob("*") if entry.is_file())


def _file_count(source: Path) -> int:
    if source.is_file():
        with zipfile.ZipFile(source) as archive:
            return sum(1 for info in archive.infolist() if not info.is_dir())
    return sum(1 for entry in source.rglob("*") if entry.is_file())


def _tree_text(root: Path) -> str:
    """Everything a rollback must leave untouched, in one comparable string."""
    lines: list[str] = []
    for entry in sorted(root.rglob("*")):
        rel = entry.relative_to(root).as_posix()
        if entry.is_file():
            lines.append(f"f {rel} {hashlib.sha256(entry.read_bytes()).hexdigest()}")
        else:
            lines.append(f"d {rel}")
    return "\n".join(lines)


def _target_skills(project_root: Path) -> Path:
    return project_root / ".qa" / "extensions" / "project" / "skills"


# -- AC-1: a clean dir / zip import lands in the project level ---------------


def test_ac1_dir_import_installs_and_next_load_has_effective_level_project(tmp_path: Path) -> None:
    """AC-1 — dir import writes the package and the next load sees level project."""
    package = _write_package(tmp_path / "pkg", skill_id="SK-1", version="1.0.0")
    root = tmp_path / "extensions"
    project = tmp_path / "project"

    report = _install(package, scope="project", root=root, project_root=project)

    assert _field(report, "status") == "installed"
    assert _field(report, "skill_id") == "SK-1"
    assert _field(report, "version") == "1.0.0"
    installed = Path(str(_field(report, "installed_path")))
    expected = _target_skills(project) / "SK-1"
    assert installed == expected or expected in installed.parents, (
        f"AC-1: package must land under {expected}, report says {installed}"
    )
    assert installed.is_dir(), "AC-1: the installed package directory must exist"
    assert (installed / "SKILL.json").is_file()

    for name in REPORT_FIELDS:
        _field(report, name)

    loaded = _loaded_skills(_load(root, project))
    assert "SK-1" in loaded, "AC-1: the next F-049 load must contain the installed skill"
    assert loaded["SK-1"].level == "project"


def test_ac1_zip_import_installs_and_reports_package_facts(tmp_path: Path) -> None:
    """AC-1 — a zip import reports the same facts as the dir import."""
    archive = _zip_of_package(tmp_path / "pkg.zip", skill_id="SK-2", version="0.9.0")
    root = tmp_path / "extensions"
    project = tmp_path / "project"

    report = _install(archive, scope="project", root=root, project_root=project)

    assert _field(report, "status") == "installed"
    assert _field(report, "skill_id") == "SK-2"
    assert _field(report, "size_bytes") == _file_bytes(archive), (
        "AC-1: size_bytes must be the uncompressed package size"
    )
    assert _field(report, "entry_count") == _file_count(archive), (
        "AC-1: entry_count must count the package files"
    )
    assert len(str(_field(report, "sha256"))) == 64
    loaded = _loaded_skills(_load(root, project))
    assert loaded["SK-2"].level == "project"


# -- AC-2: path traversal, absolute paths and links --------------------------


def _assert_refused(
    report: Any,
    reason_codes: tuple[str, ...],
    *,
    outside: Path,
) -> dict[str, Any]:
    status = _field(report, "status")
    reason = _field(report, "reason_code")
    assert status in ("refused", "rolled_back"), f"AC-2: expected a refusal, got {status!r}"
    assert reason in reason_codes, f"AC-2: expected one of {reason_codes}, got {reason!r}"
    assert reason in REFUSAL_REASONS, f"AC-2: {reason!r} is outside the closed reason set"
    assert not outside.exists(), f"AC-2: {outside} must not be created outside the package root"
    return {"status": status, "reason_code": reason}


def test_ac2_zip_slip_entry_refused_and_no_file_escapes(tmp_path: Path) -> None:
    """AC-2 — a ``../`` entry is refused with path_escape and nothing is written."""
    escaped = tmp_path / "evil"
    archive = _zip(
        tmp_path / "slip.zip",
        {
            "SKILL.json": json.dumps(_skill_manifest("SK-3")).encode("utf-8"),
            "../evil/SKILL.json": b"{}",
        },
    )
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    before = _tree_text(project) if project.exists() else ""

    audit = _Audit()
    report = _install(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    _assert_refused(report, ("path_escape",), outside=escaped)
    assert _field(report, "offending_entry"), "AC-2: the offending entry must be reported"
    assert _tree_text(project) == before, "AC-2: the target tree must not change"
    assert "SK-3" not in _loaded_skills(_load(root, project))
    assert len(audit.deny) == 1, "AC-2: exactly one deny audit row"


def test_ac2_absolute_entry_refused(tmp_path: Path) -> None:
    """AC-2 — a drive-qualified entry is refused instead of written to that drive."""
    archive = _zip(
        tmp_path / "absolute.zip",
        {
            "SKILL.json": json.dumps(_skill_manifest("SK-4")).encode("utf-8"),
            "C:/pwn/SKILL.json": b"{}",
        },
    )
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    polluting = tmp_path / "pwn"
    audit = _Audit()

    report = _install(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    _assert_refused(report, ("path_escape",), outside=polluting)
    assert "C:/pwn/SKILL.json" in str(_field(report, "offending_entry")) or "pwn" in str(
        _field(report, "offending_entry")
    )
    assert len(audit.deny) == 1


def test_ac2_symlink_entry_refused(tmp_path: Path) -> None:
    """AC-2 — a symlink entry pointing out of the package root is refused."""
    archive = _zip(
        tmp_path / "link.zip",
        {
            "SKILL.json": json.dumps(_skill_manifest("SK-5")).encode("utf-8"),
            "link.txt": b"../outside.txt",
        },
        link_entries=("link.txt",),
    )
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    audit = _Audit()

    report = _install(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    _assert_refused(report, ("symlink_escape",), outside=tmp_path / "outside.txt")
    assert "SK-5" not in _loaded_skills(_load(root, project))
    assert len(audit.deny) == 1


def test_ac2_refusal_writes_one_deny_audit_row_and_loads_nothing(tmp_path: Path) -> None:
    """AC-2 — the deny row carries the normalised entry and the closed reason code."""
    archive = _zip(
        tmp_path / "slip2.zip",
        {
            "SKILL.json": json.dumps(_skill_manifest("SK-6")).encode("utf-8"),
            "nested/../../escape.txt": b"x",
        },
    )
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    audit = _Audit()

    report = _install(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    _assert_refused(report, ("path_escape",), outside=tmp_path / "escape.txt")
    assert len(audit.rows) == 1, f"AC-2: one audit row per refusal, got {audit.rows}"
    row = audit.rows[0]
    assert row.get("decision") == "deny"
    assert row.get("kind") == "skill"
    text = _row_text(row)
    assert "path_escape" in text, "AC-2: the deny row must name the reason code"
    assert _field(report, "reason_code") in text


# -- AC-3: size cap, boundary uses > ----------------------------------------


def _probe(tmp_path: Path, package: Path) -> tuple[int, int]:
    """Reported size and entry count from a reference install (second oracle)."""
    report = _install(
        package,
        scope="project",
        root=tmp_path / "probe-extensions",
        project_root=tmp_path / "probe-project",
    )
    assert _field(report, "status") == "installed"
    return int(_field(report, "size_bytes")), int(_field(report, "entry_count"))


def test_ac3_byte_cap_boundary_equal_accepted_over_refused(tmp_path: Path) -> None:
    """AC-3 — at the cap the package installs, one byte over it is refused."""
    package = _write_package(
        tmp_path / "pkg",
        skill_id="SK-7",
        files={"assets/a.md": "a" * 200, "assets/b.md": "b" * 400},
    )
    size_bytes, _ = _probe(tmp_path, package)
    assert size_bytes == _file_bytes(package), (
        "AC-3: the reported size must be the uncompressed package size"
    )
    root = tmp_path / "extensions"
    project = tmp_path / "project"

    at_cap = _install(
        package,
        scope="project",
        root=root,
        project_root=project,
        limits=_limits(max_bytes=size_bytes),
    )
    assert _field(at_cap, "status") == "installed", "AC-3: equal to the cap is allowed"

    other = _write_package(
        tmp_path / "pkg2",
        skill_id="SK-8",
        files={"assets/a.md": "a" * 200, "assets/b.md": "b" * 400},
    )
    over = _install(
        other,
        scope="project",
        root=root,
        project_root=project,
        limits=_limits(max_bytes=size_bytes - 1),
    )
    assert _field(over, "status") == "refused"
    assert _field(over, "reason_code") == "size_exceeded"
    assert not (_target_skills(project) / "SK-8").exists(), "AC-3: nothing is extracted"


def test_ac3_entry_cap_boundary_equal_accepted_over_refused(tmp_path: Path) -> None:
    """AC-3 — at the entry cap the package installs, one entry over it is refused."""
    package = _write_package(
        tmp_path / "pkg",
        skill_id="SK-9",
        files={"assets/a.md": "a", "assets/b.md": "b", "assets/c.md": "c"},
    )
    _, entry_count = _probe(tmp_path, package)
    assert entry_count == _file_count(package)
    root = tmp_path / "extensions"
    project = tmp_path / "project"

    at_cap = _install(
        package,
        scope="project",
        root=root,
        project_root=project,
        limits=_limits(max_entries=entry_count),
    )
    assert _field(at_cap, "status") == "installed"

    other = _write_package(
        tmp_path / "pkg2",
        skill_id="SK-10",
        files={"assets/a.md": "a", "assets/b.md": "b", "assets/c.md": "c"},
    )
    over = _install(
        other,
        scope="project",
        root=root,
        project_root=project,
        limits=_limits(max_entries=entry_count - 1),
    )
    assert _field(over, "status") == "refused"
    assert _field(over, "reason_code") == "size_exceeded"
    assert not (_target_skills(project) / "SK-10").exists()


# -- AC-4: checksum ---------------------------------------------------------


def test_ac4_declared_checksum_matches_installs_or_mismatch_refused(tmp_path: Path) -> None:
    """AC-4 — a matching declared sha256 installs; one byte off is refused."""
    package = _write_package(tmp_path / "pkg", skill_id="SK-11")
    reference = _install(
        package,
        scope="project",
        root=tmp_path / "ref-extensions",
        project_root=tmp_path / "ref-project",
    )
    digest = str(_field(reference, "sha256"))

    root = tmp_path / "extensions"
    project = tmp_path / "project"
    matched = _install(
        package,
        scope="project",
        root=root,
        project_root=project,
        expected_sha256=digest,
    )
    assert _field(matched, "status") == "installed"
    assert _field(matched, "sha256") == digest

    tampered = digest[:-1] + ("0" if digest[-1] != "0" else "1")
    other = _write_package(tmp_path / "pkg2", skill_id="SK-12")
    audit = _Audit()
    refused = _install(
        other,
        scope="project",
        root=root,
        project_root=project,
        expected_sha256=tampered,
        audit=audit,
    )
    assert _field(refused, "status") == "refused"
    assert _field(refused, "reason_code") == "checksum_mismatch"
    assert not (_target_skills(project) / "SK-12").exists(), "AC-4: nothing is written"
    assert len(audit.deny) == 1


def test_ac4_no_declared_checksum_returns_sha256_and_reimport_is_already_installed(
    tmp_path: Path,
) -> None:
    """AC-4 — without a declared checksum the computed sha256 becomes the record."""
    package = _write_package(tmp_path / "pkg", skill_id="SK-13")
    root = tmp_path / "extensions"
    project = tmp_path / "project"

    first = _install(package, scope="project", root=root, project_root=project)
    assert _field(first, "status") == "installed"
    digest = str(_field(first, "sha256"))
    assert len(digest) == 64 and all(char in "0123456789abcdef" for char in digest)

    audit = _Audit()
    second = _install(
        package, scope="project", root=root, project_root=project, audit=audit
    )
    assert _field(second, "status") == "already_installed", (
        "AC-4: identical content in the same scope is idempotent"
    )
    assert _field(second, "sha256") == digest
    assert audit.allow == [], "AC-4: already_installed must not write an extra allow row"


# -- AC-5: rollback ---------------------------------------------------------


def test_ac5_duplicate_conflict_rolls_back_with_equal_digest(tmp_path: Path) -> None:
    """AC-5 — a same-scope id with different content rolls back, digest unchanged."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    first = _write_package(tmp_path / "pkg", skill_id="SK-14", version="1.0.0")
    _install(first, scope="project", root=root, project_root=project)
    digest_before = _report_of(_load(root, project)).digest
    tree_before = _tree_text(project)

    conflicting = _write_package(
        tmp_path / "pkg2", skill_id="SK-14", version="2.0.0", files={"assets/new.md": "new"}
    )
    audit = _Audit()
    report = _install(
        conflicting, scope="project", root=root, project_root=project, audit=audit
    )

    assert _field(report, "status") == "refused", (
        "AC-5: a same-scope conflicting id is a duplicate_conflict refusal"
    )
    assert _field(report, "reason_code") == "duplicate_conflict"
    assert _report_of(_load(root, project)).digest == digest_before, (
        "AC-5: the LoadReport digest before and after must be equal"
    )
    assert _tree_text(project) == tree_before, (
        "AC-5: no partial install and no staging directory may remain"
    )
    leftovers = [entry.name for entry in _target_skills(project).iterdir()]
    assert leftovers == ["SK-14"], f"AC-5: staging must be gone, found {leftovers}"
    assert len(audit.deny) == 1, "AC-5: exactly one deny audit row"


# -- AC-3 / SEC-1: the archive is a liar, the counter is not ------------------


def _patch_uncompressed_size(archive: Path, entry: str, declared: int) -> None:
    """Rewrite one entry's declared uncompressed size in both headers.

    ``zipfile`` writes the truth; a hostile archive states a smaller
    ``file_size`` than it delivers so a reader that trusts the field lets a
    payload past the cap. Both the local header (``PK\\x03\\x04``) and the
    central directory (``PK\\x01\\x02``) are patched, or the archive is refused
    as corrupt before the cap is ever considered.
    """
    raw = bytearray(archive.read_bytes())
    patched = 0
    cursor = 0
    while True:
        index = raw.find(b"PK\x03\x04", cursor)
        if index < 0:
            break
        name_len = struct.unpack_from("<H", raw, index + 26)[0]
        extra_len = struct.unpack_from("<H", raw, index + 28)[0]
        name = bytes(raw[index + 30 : index + 30 + name_len])
        if name == entry.encode("utf-8"):
            struct.pack_into("<I", raw, index + 22, declared)
            patched += 1
        cursor = index + 30 + name_len + extra_len
    cursor = 0
    while True:
        index = raw.find(b"PK\x01\x02", cursor)
        if index < 0:
            break
        name_len = struct.unpack_from("<H", raw, index + 28)[0]
        name = bytes(raw[index + 46 : index + 46 + name_len])
        if name == entry.encode("utf-8"):
            struct.pack_into("<I", raw, index + 24, declared)
            patched += 1
        cursor = index + 46 + name_len
    assert patched == 2, f"AC-3 SEC-1: the oracle patched {patched} headers, expected 2"
    archive.write_bytes(bytes(raw))


def test_ac3_zip_lies_about_file_size_and_is_refused_at_cap(tmp_path: Path) -> None:
    """AC-3 / SEC-1 — a zip that under-states ``file_size`` still hits the cap.

    Design D-1 (line 9) fixes the control: one counter measured *as bytes are
    written*, ``ZipInfo.file_size`` explicitly untrusted; WO-M019-01's done-when
    (design plan line 32) repeats "a zip that under-states `file_size` is
    refused at cap+1". Threat model SEC-1 is the same control. The payload here
    declares 16 bytes and delivers 2 MiB; the cap is 1 MiB, so a reader that
    believes the field installs it and the shipped one refuses ``size_exceeded``.
    """
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    payload = b"A" * (2 * 1024 * 1024)
    lying = tmp_path / "lying.zip"
    with zipfile.ZipFile(lying, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("SKILL.json", json.dumps(_skill_manifest("SK-11")).encode("utf-8"))
        archive.writestr("assets/payload.bin", payload)
    _patch_uncompressed_size(lying, "assets/payload.bin", 16)

    audit = _Audit()
    report = _install(
        lying,
        scope="project",
        root=root,
        project_root=project,
        limits=_limits(max_bytes=1024 * 1024, max_entries=100),
        audit=audit,
    )

    assert _field(report, "status") == "refused", (
        "AC-3 SEC-1: a package whose declared file_size hides 2 MiB must be refused, "
        f"got {_field(report, 'status')!r} / {_field(report, 'reason_code')!r}"
    )
    # The control is an outcome, not one mechanism: the lie must buy nothing.
    # ``size_exceeded`` is the byte counter aborting at cap+1; ``io_error`` is
    # CPython's ``ZipExtFile`` truncating the read at the declared 16 bytes and
    # failing its own CRC check before the counter can reach cap+1. Both mean
    # "refused, nothing written"; anything else (a success, ``already_installed``
    # or ``checksum_mismatch``) would mean the header had been believed.
    # One design sentence (WO-01 "refused at cap+1") names only the first; see
    # qa/07-qa-report-w2.md finding F-W2-01.
    assert _field(report, "reason_code") in ("size_exceeded", "io_error"), (
        "AC-3 SEC-1: a lying header must end in a refusal from the byte counter or "
        f"the archive check, got {_field(report, 'reason_code')!r}"
    )
    assert _field(report, "offending_entry") == "assets/payload.bin"
    assert _field(report, "reason_code") in REFUSAL_REASONS
    assert not (_target_skills(project) / "SK-11").exists(), (
        "AC-3 SEC-1: nothing is extracted when the cap aborts"
    )
    assert _tree_text(project) == "", "AC-3 SEC-1: not one byte lands in the project tree"
    assert len(audit.deny) == 1, "AC-3 SEC-1: exactly one deny audit row"


# -- AC-1 / SEC-4: the consent surface ---------------------------------------


def test_ac1_dry_run_consent_masks_secrets_and_publishes_requirements(tmp_path: Path) -> None:
    """AC-1 / SEC-4 — the consent report names what the package asks for, masked.

    Design D-1's consent step (``dry_run=True``) stages and validates but commits
    nothing; the report carries the prompt excerpt after ``SecretMasker``, the
    ``requires.mcp`` list and the permission map, so a person can refuse the
    package *before* Import. The UI half of AC-1 is asserted in
    ``apps/desktop-ui/tests/skills_settings.test.ts``.
    """
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    package = tmp_path / "consent"
    package.mkdir()
    manifest = _skill_manifest(
        "SK-12",
        prompt=(
            "Call github with key sk-live-ABCDEF0123456789 and "
            "password=hunter2, then attach evidence."
        ),
        requires_mcp=("github", "filesystem"),
    )
    manifest["permissions"] = {"fs_read": ["src/**"], "fs_write": [], "hosts": ["api.github.com"]}
    (package / "SKILL.json").write_text(json.dumps(manifest), encoding="utf-8")
    (package / "assets").mkdir()
    (package / "assets" / "notes.md").write_text("notes", encoding="utf-8")

    report = _install(
        package, scope="project", root=root, project_root=project, dry_run=True
    )

    assert _field(report, "status") == "ready", (
        f"AC-1: a dry run reports consent, got {_field(report, 'status')!r}"
    )
    excerpt = _field(report, "prompt_excerpt")
    assert "sk-live-ABCDEF0123456789" not in excerpt, "AC-1 SEC-4: the API key is masked"
    assert "hunter2" not in excerpt, "AC-1 SEC-4: the password is masked"
    assert "[REDACTED" in excerpt, f"AC-1 SEC-4: the standard placeholder shows, got {excerpt!r}"
    assert "attach evidence" in excerpt, "AC-1: the prompt itself still explains what runs"
    assert tuple(_field(report, "requires_mcp")) == ("github", "filesystem")
    assert _field(report, "permissions").get("hosts") == ["api.github.com"]
    assert not _tree_text(project), "AC-1 SEC-4: consent commits nothing"


def test_ac1_dry_run_reports_already_installed_and_the_frozen_ready_status(
    tmp_path: Path,
) -> None:
    """AC-1 — a duplicate dry run is ``already_installed``; a new one is ``ready``."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    first = _write_package(tmp_path / "pkg", skill_id="SK-13", version="1.0.0")
    _install(first, scope="project", root=root, project_root=project)
    tree_before = _tree_text(project)

    duplicate = _install(first, scope="project", root=root, project_root=project, dry_run=True)
    assert _field(duplicate, "status") == "already_installed", (
        f"AC-1: an identical dry run reports the duplicate, got {_field(duplicate, 'status')!r}"
    )
    # A different id is a *new* package; the same id would be the upgrade path and
    # correctly reports duplicate_conflict instead of ready.
    fresh_pkg = _write_package(tmp_path / "pkg2", skill_id="SK-14", version="2.0.0")
    fresh = _install(fresh_pkg, scope="project", root=root, project_root=project, dry_run=True)
    assert _field(fresh, "status") == "ready", (
        f"AC-1: a new package's consent status is 'ready', got {_field(fresh, 'status')!r}"
    )
    assert _field(fresh, "sha256"), "AC-1: the consent report names the digest it would install"
    assert _tree_text(project) == tree_before, "AC-1: a dry run writes nothing"


def test_ac1_consent_excerpt_samples_head_and_tail(tmp_path: Path) -> None:
    """AC-1 / SEC-4 — a padded prompt cannot hide its tail from the consent excerpt."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    package = tmp_path / "padded"
    package.mkdir()
    prompt = "HEAD-MARKER run the checks" + " filler" * 200 + " TAIL-MARKER delete the database"
    manifest = _skill_manifest("SK-15", prompt=prompt)
    (package / "SKILL.json").write_text(json.dumps(manifest), encoding="utf-8")

    report = _install(package, scope="project", root=root, project_root=project, dry_run=True)

    excerpt = _field(report, "prompt_excerpt")
    assert "HEAD-MARKER" in excerpt, "AC-1: the excerpt keeps the head"
    assert "TAIL-MARKER" in excerpt, "AC-1 SEC-4: the excerpt also samples the tail"
    assert len(excerpt) < len(prompt), "AC-1: the excerpt is a sample, not the whole prompt"


# -- AC-3 / N-3: a reparse point inside the source tree ----------------------


def _try_dir_link(link: Path, target: Path) -> str | None:
    """Make a directory link and name its kind, or ``None`` where the host allows neither.

    Windows without SeCreateSymbolicLinkPrivilege cannot make a symlink, but an
    unprivileged user can still make a junction (``mklink /J``). N-3 is about the
    reparse point itself, so the oracle runs on either kind and skips only where
    the platform can build neither.
    """
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link, target_is_directory=True)
        return "symlink"
    except (OSError, NotImplementedError):
        pass
    created = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    if created.returncode != 0:
        return None
    return "junction"


def test_ac3_dir_source_refuses_a_junction_inside_the_tree(tmp_path: Path) -> None:
    """AC-3 / N-3 — a link *inside* the source tree is refused, never walked.

    N-3: ``os.walk`` descended a Windows junction as if it were a plain
    directory, so a package could smuggle an outside tree into its own install.
    Staging must see the reparse point and refuse with ``symlink_escape`` before
    one byte of the linked tree is copied.
    """
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    outside = tmp_path / "outside"
    (outside / "assets").mkdir(parents=True)
    (outside / "SKILL.json").write_text("{}", encoding="utf-8")
    (outside / "assets" / "secret.md").write_text("outside the package", encoding="utf-8")

    package = _write_package(tmp_path / "pkg", skill_id="SK-1", version="1.0.0")
    kind = _try_dir_link(package / "linked", outside)
    if kind is None:
        pytest.skip("platform can build neither a symlink nor a junction")

    audit = _Audit()
    report = _install(package, scope="project", root=root, project_root=project, audit=audit)

    status = _field(report, "status")
    reason = _field(report, "reason_code")
    assert status in ("refused", "rolled_back"), (
        f"AC-3 N-3 ({kind}): a linked entry must refuse the package, got {status!r}"
    )
    assert reason == "symlink_escape", (
        f"AC-3 N-3 ({kind}): expected symlink_escape, got {reason!r}"
    )
    assert "linked" in str(_field(report, "offending_entry")), (
        f"AC-3 N-3 ({kind}): the refusal names the linked entry, got "
        f"{_field(report, 'offending_entry')!r}"
    )
    assert "SK-1" not in _loaded_skills(_load(root, project)), (
        f"AC-3 N-3 ({kind}): a refused package installs nothing"
    )
    # ``rglob`` follows the junction, so scan only the declared target trees for
    # content that came from outside the package.
    copied = [
        str(path)
        for tree in (root, project)
        for path in tree.rglob("secret.md")
    ]
    assert copied == [], f"AC-3 N-3 ({kind}): the linked tree was copied to {copied}"
    assert len(audit.deny) == 1, (
        f"AC-3 N-3 ({kind}): exactly one deny audit row, got "
        f"{[_row_text(row) for row in audit.rows]}"
    )
