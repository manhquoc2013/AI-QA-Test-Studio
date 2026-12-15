"""Regression oracle for the skills review findings (TRI-1797320297711-d3e5).

Two findings are pinned here:

* **M-25 — zip staging collisions/errors.** Duplicate archive entry names used to
  overwrite one staging path while the digest hashed both, and a file/directory
  collision escaped as a bare ``OSError`` past cleanup and audit. Both are now
  closed ``PackageRefused`` refusals: nothing installed, no staging left behind,
  exactly one deny audit row, and a digest measured from the staged tree itself.
* **Apply token.** The preview token used to be a deterministic hash of public
  diff fields a caller could recompute, so the preview could be bypassed. It is
  now an opaque server-issued nonce held in pending preview state: expiring,
  bound to the previewed package/target/scope/versions, and single-use.
"""
from __future__ import annotations

import hashlib
import json
import warnings
import zipfile
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from app.skills import manage
from app.skills.install import InstallLimits, install_package
from app.skills.loader import PackageRefused, digest_tree, stage_package

SKILL_ID = "SK-9"
_AUDIT_POSITIONS = ("event", "level", "kind", "plugin_id", "target", "decision")


# -- builders ----------------------------------------------------------------


def _manifest(skill_id: str = SKILL_ID, version: str = "1.0.0") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": skill_id,
        "kind": "skill",
        "name": f"skill {skill_id}",
        "version": version,
        "requires": {"mcp": []},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "prompt": "attach evidence before claiming a pass",
        "token_budget": 1000,
    }


def _write_package(
    base: Path,
    *,
    version: str = "1.0.0",
    files: dict[str, str] | None = None,
    skill_id: str = SKILL_ID,
) -> Path:
    base.mkdir(parents=True, exist_ok=True)
    (base / "SKILL.json").write_text(
        json.dumps(_manifest(skill_id, version), indent=2), encoding="utf-8"
    )
    for rel_path, body in (files or {"assets/notes.md": "notes"}).items():
        target = base / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    return base


def _write_zip(
    path: Path,
    entries: list[tuple[str, bytes]],
    *,
    version: str = "1.0.0",
    skill_id: str = SKILL_ID,
) -> Path:
    """A zip may legally carry duplicate names and file/dir collisions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # zipfile warns on duplicate names
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("SKILL.json", json.dumps(_manifest(skill_id, version)))
            for name, body in entries:
                archive.writestr(name, body)
    return path


def _place_package(target: Path, package: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for entry in package.rglob("*"):
        if entry.is_file():
            dest = target / entry.relative_to(package)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(entry.read_bytes())


def _tree_text(root: Path) -> str:
    if not root.exists():
        return ""
    lines: list[str] = []
    for entry in sorted(root.rglob("*")):
        rel = entry.relative_to(root).as_posix()
        if entry.is_file():
            lines.append(f"f {rel} {hashlib.sha256(entry.read_bytes()).hexdigest()}")
        else:
            lines.append(f"d {rel}")
    return "\n".join(lines)


def _files_under(root: Path) -> list[Path]:
    return [entry for entry in root.rglob("*") if entry.is_file()] if root.exists() else []


def _staging_leftovers(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return [entry for entry in root.rglob(".staging-*") if entry.is_dir()]


class _Audit:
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


def _detail(row: dict[str, Any]) -> dict[str, Any]:
    return row.get("detail") or {}


def _upgradable(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    old = _write_package(tmp_path / "old", version="1.0.0")
    new = _write_package(tmp_path / "new", version="1.1.0", files={"assets/notes.md": "v2"})
    installed = install_package(old, scope="project", root=root, project_root=project)
    assert installed.status == "installed", installed
    return root, project, old, new


# -- M-25: zip staging collisions/errors -------------------------------------


def test_install_refuses_duplicate_zip_entry_with_cleanup_and_audit(
    tmp_path: Path,
) -> None:
    """Two entries naming one staging path are refused, not silently overwritten."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    archive = _write_zip(
        tmp_path / "dup.zip",
        [("assets/notes.md", b"first"), ("assets/notes.md", b"second")],
    )
    audit = _Audit()

    report = install_package(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    assert report.status == "refused", report
    assert report.reason_code == "duplicate_conflict", report
    assert report.offending_entry == "assets/notes.md", report
    assert not (root / "project" / "skills" / SKILL_ID).exists()
    assert _files_under(root) == [], "a refused duplicate must leave no file behind"
    assert _staging_leftovers(root) == [], "the staging tree must be cleaned up"
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows
    assert _detail(audit.rows[0]).get("reason_code") == "duplicate_conflict"
    assert _detail(audit.rows[0]).get("offending_entry") == "assets/notes.md"


@pytest.mark.parametrize(
    ("entries", "offending"),
    [
        ([("assets", b"a file"), ("assets/notes.md", b"a nested file")], "assets/notes.md"),
        ([("assets/notes.md", b"a nested file"), ("assets", b"a file")], "assets"),
    ],
)
def test_install_refuses_file_directory_collision_in_both_orders(
    tmp_path: Path, entries: list[tuple[str, bytes]], offending: str
) -> None:
    """A file entry colliding with a directory prefix is a refusal, not an OSError."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    archive = _write_zip(tmp_path / "collide.zip", entries)
    audit = _Audit()

    report = install_package(
        archive, scope="project", root=root, project_root=project, audit=audit
    )

    assert report.status == "refused", report
    assert report.reason_code == "duplicate_conflict", report
    assert report.offending_entry == offending, report
    assert not (root / "project" / "skills" / SKILL_ID).exists()
    assert _files_under(root) == []
    assert _staging_leftovers(root) == []
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows
    assert _detail(audit.rows[0]).get("reason_code") == "duplicate_conflict"


def test_staging_io_error_is_converted_to_package_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A filesystem error while staging becomes ``io_error`` with cleanup + audit."""
    package = _write_package(tmp_path / "pkg", files={"assets/notes.md": "notes"})
    limits = InstallLimits()
    staging = tmp_path / ".staging-direct"
    staging.mkdir()

    real_write_bytes = Path.write_bytes

    def flaky_write_bytes(self: Path, data: bytes) -> int:
        if ".staging-" in str(self):
            raise OSError("simulated disk full")
        return real_write_bytes(self, data)

    monkeypatch.setattr(Path, "write_bytes", flaky_write_bytes)

    with pytest.raises(PackageRefused) as direct:
        stage_package(
            package, staging, max_bytes=limits.max_bytes, max_entries=limits.max_entries
        )
    assert direct.value.reason_code == "io_error", direct.value
    assert direct.value.offending_entry in {"SKILL.json", "assets/notes.md"}

    root = tmp_path / "extensions"
    project = tmp_path / "project"
    audit = _Audit()
    report = install_package(
        package, scope="project", root=root, project_root=project, audit=audit
    )

    assert report.status == "refused", report
    assert report.reason_code == "io_error", report
    assert report.offending_entry in {"SKILL.json", "assets/notes.md"}
    assert not (root / "project" / "skills" / SKILL_ID).exists()
    assert _files_under(root) == []
    assert _staging_leftovers(root) == [], "the staging tree must be cleaned up on OSError"
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows
    assert _detail(audit.rows[0]).get("reason_code") == "io_error"


def test_installed_digest_matches_staged_tree_and_reinstall_is_already_installed(
    tmp_path: Path,
) -> None:
    """The reported digest is the staged tree's digest, so a re-install sees identity."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    archive = _write_zip(
        tmp_path / "pkg.zip",
        [("assets/notes.md", b"notes"), ("docs/readme.md", b"hi")],
        version="1.2.0",
    )

    first = install_package(archive, scope="project", root=root, project_root=project)
    assert first.status == "installed", first
    installed = root / "project" / "skills" / SKILL_ID
    assert first.sha256 == digest_tree(installed), (
        "the reported sha256 must equal the digest of the installed tree"
    )

    second = install_package(archive, scope="project", root=root, project_root=project)
    assert second.status == "already_installed", second
    assert second.sha256 == first.sha256


# -- apply token: server-issued nonce, no recomputation ----------------------


def test_forged_public_hash_token_cannot_bypass_preview(tmp_path: Path) -> None:
    """The pre-fix token was a deterministic hash of public fields; it must fail now."""
    root, project, _old, new = _upgradable(tmp_path)
    diff = manage.preview_upgrade(new, scope="project", root=root, project_root=project)
    installed = root / "project" / "skills" / SKILL_ID
    tree_before = _tree_text(root)

    payload = {
        "source_sha256": diff.source_sha256,
        "target_path": str(installed),
        "from_version": diff.from_version,
        "to_version": diff.to_version,
    }
    forged = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    assert diff.apply_token != forged, "the token must not be derivable from public diff fields"

    audit = _Audit()
    with pytest.raises(PackageRefused) as caught:
        manage.apply_upgrade(
            replace(diff, apply_token=forged),
            scope="project",
            root=root,
            project_root=project,
            audit=audit,
        )

    assert caught.value.reason_code == "duplicate_conflict", caught.value
    assert _tree_text(root) == tree_before, "a forged token must not write anything"
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows
    assert _detail(audit.rows[0]).get("reason_code") == "duplicate_conflict"

    # The failed forgery did not burn the genuine token.
    applied = manage.apply_upgrade(diff, scope="project", root=root, project_root=project)
    assert applied.to_version == "1.1.0", applied


@pytest.mark.parametrize("bad_token", ["", "not-a-issued-nonce"])
def test_unknown_or_empty_token_is_refused(tmp_path: Path, bad_token: str) -> None:
    root, project, _old, new = _upgradable(tmp_path)
    diff = manage.preview_upgrade(new, scope="project", root=root, project_root=project)
    tree_before = _tree_text(root)
    audit = _Audit()

    with pytest.raises(PackageRefused) as caught:
        manage.apply_upgrade(
            replace(diff, apply_token=bad_token),
            scope="project",
            root=root,
            project_root=project,
            audit=audit,
        )

    assert caught.value.reason_code == "duplicate_conflict", caught.value
    assert _tree_text(root) == tree_before
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows
    applied = manage.apply_upgrade(diff, scope="project", root=root, project_root=project)
    assert applied.to_version == "1.1.0", applied


def test_preview_tokens_are_random_and_single_use(tmp_path: Path) -> None:
    """Each preview issues a fresh random nonce, and an applied nonce cannot be replayed."""
    root, project, old, new = _upgradable(tmp_path)
    first = manage.preview_upgrade(new, scope="project", root=root, project_root=project)
    second = manage.preview_upgrade(new, scope="project", root=root, project_root=project)

    assert first.apply_token and second.apply_token
    assert first.apply_token != second.apply_token, "each preview must issue a fresh nonce"

    applied = manage.apply_upgrade(first, scope="project", root=root, project_root=project)
    assert applied.to_version == "1.1.0", applied

    # Put the old copy back so only the burned nonce blocks the replay.
    installed = root / "project" / "skills" / SKILL_ID
    _place_package(installed, old)
    tree_before = _tree_text(root)
    audit = _Audit()
    with pytest.raises(PackageRefused) as caught:
        manage.apply_upgrade(
            first, scope="project", root=root, project_root=project, audit=audit
        )

    assert caught.value.reason_code == "duplicate_conflict", caught.value
    assert "pending preview" in caught.value.detail, caught.value
    assert _tree_text(root) == tree_before, "a replayed token must not write anything"
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows

    # A second, unused preview token still applies.
    again = manage.apply_upgrade(second, scope="project", root=root, project_root=project)
    assert again.to_version == "1.1.0", again


def test_apply_token_expires(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, project, _old, new = _upgradable(tmp_path)
    monkeypatch.setattr(manage, "APPLY_TOKEN_TTL_SECONDS", -1.0)
    stale = manage.preview_upgrade(new, scope="project", root=root, project_root=project)
    monkeypatch.setattr(manage, "APPLY_TOKEN_TTL_SECONDS", 600.0)
    tree_before = _tree_text(root)
    audit = _Audit()

    with pytest.raises(PackageRefused) as caught:
        manage.apply_upgrade(
            stale, scope="project", root=root, project_root=project, audit=audit
        )

    assert caught.value.reason_code == "duplicate_conflict", caught.value
    assert "expired" in caught.value.detail, caught.value
    assert _tree_text(root) == tree_before
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows

    fresh = manage.preview_upgrade(new, scope="project", root=root, project_root=project)
    applied = manage.apply_upgrade(fresh, scope="project", root=root, project_root=project)
    assert applied.to_version == "1.1.0", applied


def test_apply_token_is_bound_to_the_previewed_target(tmp_path: Path) -> None:
    root_a = tmp_path / "extensions-a"
    project_a = tmp_path / "project-a"
    root_b = tmp_path / "extensions-b"
    project_b = tmp_path / "project-b"
    old = _write_package(tmp_path / "old", version="1.0.0")
    new = _write_package(tmp_path / "new", version="1.1.0", files={"assets/notes.md": "v2"})
    for root, project in ((root_a, project_a), (root_b, project_b)):
        assert install_package(old, scope="project", root=root, project_root=project).status == (
            "installed"
        )

    diff = manage.preview_upgrade(new, scope="project", root=root_a, project_root=project_a)
    tree_b = _tree_text(root_b)
    audit = _Audit()

    with pytest.raises(PackageRefused) as caught:
        manage.apply_upgrade(
            diff, scope="project", root=root_b, project_root=project_b, audit=audit
        )

    assert caught.value.reason_code == "duplicate_conflict", caught.value
    assert _tree_text(root_b) == tree_b, "a re-aimed token must not write to another target"
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", audit.rows

    # Aiming the token at another target did not burn it for the previewed one.
    applied = manage.apply_upgrade(
        diff, scope="project", root=root_a, project_root=project_a
    )
    assert applied.to_version == "1.1.0", applied
