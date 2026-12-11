"""M-019 / F-068 acceptance oracle — scope, version, pin, uninstall (AC-6..AC-11).

Authored before the implementation exists (wave 1). The read model is checked
against the shipped F-049 loader output it must derive from (``LoadReport.loaded``
and ``LoadReport.overrides``), and every write is checked on disk, so a report
cannot claim an effect the tree does not show.

Seam contract this file binds to (named in the wave-1 report §2):

* ``app.skills.manage.list_skills(root, *, project_root=None, pins=None)``
  returning ``SkillListReadModel`` with ``skills`` (sorted by ``skill_id``),
  ``rejected`` and ``digest``
* ``SkillView`` — skill_id, version, effective_level, source_path, sha256,
  size_bytes, pinned, shadowed_sources[{level, path, sha256, version}]
* ``preview_upgrade(source, *, scope, root, project_root=None, pins=None)``
  returning ``UpgradeDiff`` — skill_id, from_version, to_version,
  files[{rel_path, change, sha_before, sha_after}],
  manifest_changes[{field, before, after}]
* ``apply_upgrade(diff, *, scope, root, project_root=None, audit=None)``
* ``uninstall_skill(skill_id, *, scope, root, project_root=None, audit=None)``
  returning ``UninstallReport`` with ``revealed_level``
* ``pin_skill(skill_id, version, *, settings, scope, scope_id)`` and
  ``unpin_skill(skill_id, *, settings, scope, scope_id)`` writing ``skills.pins``

Expected red today: ``app.skills.manage`` does not exist. A green run after the
dev wave is the pass.
"""
from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

#: The six row facts AC-11 requires on every listed skill.
VIEW_FIELDS = ("skill_id", "version", "effective_level", "source_path", "sha256", "pinned")


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _manage() -> Any:
    return _module("app.skills.manage")


def _call(fn: Any, *args: Any, **kwargs: Any) -> Any:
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


def _attr(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        if name not in item:
            pytest.fail(f"read model item is missing field {name!r}", pytrace=False)
        return item[name]
    if not hasattr(item, name):
        pytest.fail(f"read model item is missing field {name!r}: {item!r}", pytrace=False)
    return getattr(item, name)


def _read_model(result: Any) -> Any:
    """Accept the named ``SkillListReadModel`` shape (a bare row list is adopted)."""
    if hasattr(result, "skills"):
        return result
    if isinstance(result, (list, tuple)):
        return SimpleNamespace(skills=tuple(result), rejected=(), digest=None)
    pytest.fail(
        f"list_skills must return SkillListReadModel{{skills, rejected, digest}}, got {type(result)!r}",
        pytrace=False,
    )


def _rows(result: Any) -> list[Any]:
    return list(_read_model(result).skills)


def _row_by_id(result: Any, skill_id: str) -> Any:
    matches = [row for row in _rows(result) if _attr(row, "skill_id") == skill_id]
    assert len(matches) == 1, f"AC-6: exactly one row per effective skill, got {len(matches)}"
    return matches[0]


def _rejected(result: Any) -> list[Any]:
    return list(getattr(_read_model(result), "rejected", ()) or ())


def _reason(result_or_exc: BaseException) -> str:
    """Read the refusal reason from either an error channel or a report."""
    for name in ("reason_code", "reason"):
        value = getattr(result_or_exc, name, None)
        if isinstance(value, str) and value:
            return value
    return ""


def _outcome(fn: Any, *args: Any, **kwargs: Any) -> tuple[Any, Any]:
    """Return (result, error) for a write whose error channel the design owns."""
    try:
        return _call(fn, *args, **kwargs), None
    except Exception as exc:  # noqa: BLE001 - the oracle classifies the failure below
        if _reason(exc) or getattr(exc, "status", None) == "refused":
            return None, exc
        raise


def _load(root: Path, project_root: Path) -> Any:
    loader = _module("app.extensions.loader")
    return loader.load_extensions(root, project_root=project_root)


def _report_of(outcome: Any) -> Any:
    return getattr(outcome, "report", outcome)


def _loaded(outcome: Any) -> list[Any]:
    return [item for item in _report_of(outcome).loaded if getattr(item, "kind", None) == "skill"]


# -- tree / package builders -------------------------------------------------


def _skill_manifest(
    skill_id: str = "SK-9",
    version: str = "1.0.0",
    *,
    token_budget: int = 1000,
    requires_mcp: tuple[str, ...] = (),
    prompt: str = "attach evidence before claiming a pass",
) -> dict[str, Any]:
    return {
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


def _write_package(base: Path, **manifest_kwargs: Any) -> Path:
    files = manifest_kwargs.pop("files", {"assets/notes.md": "notes"})
    base.mkdir(parents=True, exist_ok=True)
    (base / "SKILL.json").write_text(
        json.dumps(_skill_manifest(**manifest_kwargs), indent=2), encoding="utf-8"
    )
    for rel_path, body in files.items():
        target = base / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    return base


def _install_level(root: Path, level: str, package: Path, skill_id: str) -> Path:
    """Place a package at one level the way the F-049 loader reads it."""
    base = root / level / "skills" / skill_id
    base.mkdir(parents=True, exist_ok=True)
    for entry in package.rglob("*"):
        if entry.is_file():
            target = base / entry.relative_to(package)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(entry.read_bytes())
    return base


def _install_through_seam(root: Path, project_root: Path, package: Path) -> Any:
    install = _module("app.skills.install")
    return _call(
        install.install_package,
        package,
        scope="project",
        root=root,
        project_root=project_root,
    )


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


# -- settings double (M-015 store is not the behaviour under test) -----------


class _Resolved:
    def __init__(self, value: Any, revision: int = 1) -> None:
        self.value = value
        self.revision = revision


class _Settings:
    def __init__(self, values: dict[str, Any] | None = None) -> None:
        self.values = dict(values or {})
        self.writes: list[dict[str, Any]] = []
        self.deletes: list[dict[str, Any]] = []

    def resolve(self, **kwargs: Any) -> _Resolved:
        key = kwargs.get("key")
        return _Resolved(self.values.get(str(key), {}), len(self.writes) + 1)

    def put(self, **kwargs: Any) -> Any:
        key = str(kwargs.get("key"))
        self.values[key] = kwargs.get("value")
        self.writes.append(kwargs)
        return SimpleNamespace(key=key, revision=len(self.writes))

    def delete(self, **kwargs: Any) -> Any:
        key = str(kwargs.get("key"))
        self.values.pop(key, None)
        self.deletes.append(kwargs)
        return SimpleNamespace(key=key, revision=len(self.writes) + len(self.deletes))


# -- audit recorder ----------------------------------------------------------

_AUDIT_POSITIONS = ("event", "level", "kind", "plugin_id", "target", "decision")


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


# -- AC-6: effective source and shadowed sources ----------------------------


def test_ac6_inventory_reports_project_source_and_shadowed_workspace_copy(
    tmp_path: Path,
) -> None:
    """AC-6 — one row for SK-9, effective at project, with the workspace copy shadowed."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    workspace_pkg = _write_package(tmp_path / "ws", version="1.0.0", files={"a.md": "ws"})
    project_pkg = _write_package(tmp_path / "pr", version="2.0.0", files={"a.md": "pr"})
    _install_level(root, "workspace", workspace_pkg, "SK-9")
    _install_level(root, "project", project_pkg, "SK-9")

    result = _call(_manage().list_skills, root, project_root=project)

    row = _row_by_id(result, "SK-9")
    for name in VIEW_FIELDS:
        _attr(row, name)
    assert _attr(row, "effective_level") == "project"
    assert Path(str(_attr(row, "source_path"))).resolve() == (
        root / "project" / "skills" / "SK-9"
    ).resolve()
    row_sha = str(_attr(row, "sha256"))
    assert len(row_sha) == 64 and all(char in "0123456789abcdef" for char in row_sha)
    assert _attr(row, "version") == "2.0.0"

    shadowed = list(_attr(row, "shadowed_sources"))
    assert len(shadowed) == 1, "AC-6: the workspace copy is the one shadowed source"
    entry = shadowed[0]
    assert _attr(entry, "level") == "workspace"
    assert str(root / "workspace" / "skills" / "SK-9") in str(_attr(entry, "path"))
    assert _attr(entry, "sha256")

    # the read model must agree with the shipped loader, not recompute a dialect
    report = _report_of(_load(root, project))
    loaded_ids = {item.id: item for item in _loaded(report)}
    assert loaded_ids["SK-9"].level == "project"
    overrides = [item for item in report.overrides if item.plugin_id == "SK-9"]
    assert len(overrides) == 1, "AC-6: F-049 reports the override the row is derived from"
    assert overrides[0].loser_level == "workspace"
    assert overrides[0].winner_level == "project"


# -- AC-7: preview a diff before writing ------------------------------------


def test_ac7_preview_reports_diff_and_writes_nothing_until_applied(tmp_path: Path) -> None:
    """AC-7 — the diff names added/removed/changed files and manifest fields first."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    old = _write_package(
        tmp_path / "old",
        version="1.0.0",
        files={"assets/keep.md": "same", "assets/old.md": "old"},
        token_budget=1000,
    )
    _install_through_seam(root, project, old)
    tree_before = _tree_text(root)

    new = _write_package(
        tmp_path / "new",
        version="1.1.0",
        files={"assets/keep.md": "changed", "assets/new.md": "new"},
        token_budget=2000,
    )
    diff = _call(
        _manage().preview_upgrade,
        new,
        scope="project",
        root=root,
        project_root=project,
    )

    assert _attr(diff, "skill_id") == "SK-9"
    assert str(_attr(diff, "from_version")) == "1.0.0"
    assert str(_attr(diff, "to_version")) == "1.1.0"
    changes = {str(_attr(item, "rel_path")): str(_attr(item, "change")) for item in _attr(diff, "files")}
    assert changes.get("assets/old.md") == "removed"
    assert changes.get("assets/new.md") == "added"
    assert changes.get("assets/keep.md") == "changed"
    fields = {str(_attr(item, "field")): item for item in _attr(diff, "manifest_changes")}
    assert "token_budget" in fields, "AC-7: a manifest field change must be in the diff"
    assert _tree_text(root) == tree_before, "AC-7: the preview must not write"

    applied = _call(
        _manage().apply_upgrade,
        diff,
        scope="project",
        root=root,
        project_root=project,
    )
    assert applied is not None, "AC-7: apply_upgrade must report the applied upgrade"
    manifest = json.loads((root / "project" / "skills" / "SK-9" / "SKILL.json").read_text("utf-8"))
    assert manifest["version"] == "1.1.0", "AC-7: confirm applies the previewed version"
    row = _row_by_id(_call(_manage().list_skills, root, project_root=project), "SK-9")
    assert _attr(row, "version") == "1.1.0"


# -- AC-8: a failed upgrade rolls back --------------------------------------


def test_ac8_upgrade_failure_rolls_back_and_keeps_digest(tmp_path: Path) -> None:
    """AC-8 — a diff that escapes the target rolls back and changes nothing."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    old = _write_package(tmp_path / "old", version="1.0.0")
    _install_through_seam(root, project, old)
    digest_before = _report_of(_load(root, project)).digest
    tree_before = _tree_text(root)

    new = _write_package(tmp_path / "new", version="1.1.0", files={"assets/new.md": "new"})
    diff = _call(
        _manage().preview_upgrade, new, scope="project", root=root, project_root=project
    )
    files = list(_attr(diff, "files"))
    assert files, "the preview of a changed package must carry file entries"
    # tamper with the preview: a diff is untrusted input when it is applied
    payload = files[0].model_dump() if hasattr(files[0], "model_dump") else dict(vars(files[0]))
    tampered = SimpleNamespace(
        skill_id="SK-9",
        from_version="1.0.0",
        to_version="1.1.0",
        files=[{**payload, "rel_path": "../../escape.md"}],
        manifest_changes=[],
        source=str(new),
    )

    audit = _Audit()
    result, error = _outcome(
        _manage().apply_upgrade,
        tampered,
        scope="project",
        root=root,
        project_root=project,
        audit=audit,
    )

    reason = _reason(error) if error is not None else _reason(result) or str(
        getattr(result, "reason_code", "")
    )
    assert reason == "path_escape", f"AC-8: the escaping diff must be refused, got {reason!r}"
    assert not (tmp_path / "escape.md").exists(), "AC-8: nothing may be written outside"
    assert _tree_text(root) == tree_before, "AC-8: the tree before the upgrade load stays identical"
    assert _report_of(_load(root, project)).digest == digest_before, (
        "AC-8: the LoadReport digest before and after must be equal"
    )
    assert len(audit.rows) == 1 and audit.rows[0].get("decision") == "deny", (
        "AC-8: exactly one deny row for a rolled-back upgrade"
    )


# -- AC-9: pin wins over a newer import -------------------------------------


def test_ac9_pin_blocks_upgrade_and_unpin_restores_latest(tmp_path: Path) -> None:
    """AC-9 — a pinned version stays effective, the newer copy is reported pinned."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    pinned_pkg = _write_package(tmp_path / "v12", version="1.2.0", files={"a.md": "12"})
    newer_pkg = _write_package(tmp_path / "v13", version="1.3.0", files={"a.md": "13"})
    _install_level(root, "workspace", pinned_pkg, "SK-9")
    _install_level(root, "project", newer_pkg, "SK-9")

    settings = _Settings()
    _call(_manage().pin_skill, "SK-9", "1.2.0", settings=settings, scope="project", scope_id="p-1")
    assert settings.writes, "AC-9: pin_skill must write through the settings store"
    written = settings.writes[-1]
    assert str(written.get("key")) == "skills.pins"
    assert "SK-9" in json.dumps(written.get("value"), default=str)
    assert "1.2.0" in json.dumps(written.get("value"), default=str)

    pinned = _call(
        _manage().list_skills,
        root,
        project_root=project,
        pins={"SK-9": "1.2.0"},
    )
    row = _row_by_id(pinned, "SK-9")
    assert _attr(row, "version") == "1.2.0", "AC-9: the pinned version stays effective"
    assert _attr(row, "effective_level") == "workspace"
    pinned_rows = [
        item for item in _rejected(pinned) if "pinned" == str(_attr(item, "reason_code"))
    ]
    assert pinned_rows, "AC-9: the newer copy must be reported with reason_code pinned"

    _call(_manage().unpin_skill, "SK-9", settings=settings, scope="project", scope_id="p-1")
    assert settings.deletes, "AC-9: unpin must delete the pin entry"
    free = _call(_manage().list_skills, root, project_root=project, pins={})
    free_row = _row_by_id(free, "SK-9")
    assert _attr(free_row, "version") == "1.3.0", "AC-9: after unpin the newest copy wins"
    assert _attr(free_row, "effective_level") == "project"
    assert not [item for item in _rejected(free) if str(_attr(item, "reason_code")) == "pinned"]


# -- AC-10: uninstall reveals the shadowed copy; builtin is read-only -------


def test_ac10_uninstall_project_copy_reveals_workspace_version(tmp_path: Path) -> None:
    """AC-10 — removing the project copy reveals the workspace copy, one audit row."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    workspace_pkg = _write_package(tmp_path / "ws", version="1.0.0", files={"a.md": "ws"})
    project_pkg = _write_package(tmp_path / "pr", version="2.0.0", files={"a.md": "pr"})
    _install_level(root, "workspace", workspace_pkg, "SK-9")
    _install_level(root, "project", project_pkg, "SK-9")

    audit = _Audit()
    report = _call(
        _manage().uninstall_skill,
        "SK-9",
        scope="project",
        root=root,
        project_root=project,
        audit=audit,
    )

    assert str(_attr(report, "revealed_level")) == "workspace", (
        "AC-10: uninstalling the project copy reveals the workspace copy"
    )
    assert not (root / "project" / "skills" / "SK-9").exists(), "AC-10: the project dir is gone"
    row = _row_by_id(_call(_manage().list_skills, root, project_root=project), "SK-9")
    assert _attr(row, "effective_level") == "workspace"
    assert _attr(row, "version") == "1.0.0"
    assert len(audit.rows) == 1, f"AC-10: exactly one audit row, got {audit.rows}"
    assert "uninstall" in str(audit.rows[0].get("event")), (
        "AC-10: the row must record an uninstall event"
    )


def test_ac10_uninstall_builtin_refused_without_writing(tmp_path: Path) -> None:
    """AC-10 — a builtin skill cannot be removed: builtin_read_only, nothing written."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    project_pkg = _write_package(tmp_path / "pr", version="2.0.0")
    _install_level(root, "project", project_pkg, "SK-9")
    tree_before = _tree_text(root)

    audit = _Audit()
    result, error = _outcome(
        _manage().uninstall_skill,
        "SK-9",
        scope="builtin",
        root=root,
        project_root=project,
        audit=audit,
    )
    reason = _reason(error) if error is not None else _reason(result)
    assert reason == "builtin_read_only", f"AC-10: expected builtin_read_only, got {reason!r}"
    assert _tree_text(root) == tree_before, "AC-10: a refused uninstall writes nothing"


# -- AC-11: determinism and rejected rows -----------------------------------


def test_ac11_two_builds_of_the_same_tree_are_byte_identical(tmp_path: Path) -> None:
    """AC-11 — two builds of one tree are identical bytes, ordered by skill_id."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    for skill_id, reference in (("SK-2", "beta"), ("SK-1", "alpha"), ("SK-3", "gamma")):
        package = _write_package(tmp_path / skill_id, skill_id=skill_id, files={"a.md": reference})
        _install_level(root, "project", package, skill_id)

    first = _call(_manage().list_skills, root, project_root=project)
    second = _call(_manage().list_skills, root, project_root=project)

    ids = [str(_attr(row, "skill_id")) for row in _rows(first)]
    assert ids == ["SK-1", "SK-2", "SK-3"], "AC-11: rows are ordered by skill_id"
    for name in VIEW_FIELDS:
        for row in _rows(first):
            _attr(row, name)
    assert json.dumps([_as_dict(row) for row in _rows(first)], sort_keys=True) == json.dumps(
        [_as_dict(row) for row in _rows(second)], sort_keys=True
    ), "AC-11: two builds over the same tree must be identical"
    if getattr(first, "digest", None) is not None:
        assert first.digest == second.digest


def test_ac11_unloadable_skill_still_listed_as_rejected_row(tmp_path: Path) -> None:
    """AC-11 — a skill that cannot load keeps its own row with the loader's reason."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    good = _write_package(tmp_path / "good", skill_id="SK-2")
    _install_level(root, "project", good, "SK-2")
    broken = root / "project" / "skills" / "SK-broken.json"
    broken.parent.mkdir(parents=True, exist_ok=True)
    broken.write_text("{ not json", encoding="utf-8")

    result = _call(_manage().list_skills, root, project_root=project)

    rejected = _rejected(result)
    assert rejected, "AC-11: an unloadable skill must appear as a rejected row"
    loader_reason = {
        item.reason_code for item in _report_of(_load(root, project)).rejected
    }
    for item in rejected:
        for name in ("level", "path", "reason_code"):
            _attr(item, name)
        assert str(_attr(item, "reason_code")) in loader_reason, (
            "AC-11: the row reason comes from LoadReport.rejected, not a new dialect"
        )
    assert "SK-2" in [str(_attr(row, "skill_id")) for row in _rows(result)]


def _as_dict(row: Any) -> Any:
    if hasattr(row, "model_dump"):
        return row.model_dump()
    if isinstance(row, dict):
        return row
    try:
        return dict(vars(row))
    except TypeError:
        return repr(row)
