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
* ``preview_upgrade(source, *, scope, root, project_root=None, pins=None,
  limits=None, audit=None)``
  returning ``UpgradeDiff`` — skill_id, from_version, to_version,
  files[{rel_path, change, sha_before, sha_after}],
  manifest_changes[{field, before, after}]
* ``apply_upgrade(diff, *, scope, root, project_root=None, pins=None,
  audit=None, limits=None)`` — a pinned ``skill_id`` refuses with reason
  ``pinned`` after staging and before the digest/token check and the swap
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
import os
import subprocess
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


def _workspace_key(project: Any) -> str:
    """The ``scope_id`` the settings store files a workspace layer under."""
    from app.settings.resolve import normalize_workspace_id

    return normalize_workspace_id(project)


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

    @property
    def deny(self) -> list[dict[str, Any]]:
        return [row for row in self.rows if row.get("decision") == "deny"]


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

    # The same chain over the router: preview while free -> pin -> both verbs
    # refuse `pinned` with the tree untouched -> unpin -> preview and apply pass.
    from fastapi.testclient import TestClient

    (tmp_path / "http").mkdir()
    conn, app, http_project = _http_app(tmp_path / "http", "pin-upgrade.db")
    try:
        base = {"scope": "project", "project_root": str(http_project)}
        candidate = _write_package(
            tmp_path / "v14", version="1.4.0", files={"a.md": "14"}
        )
        with TestClient(app) as client:
            installed = client.post(
                "/skills/install",
                json={"source": str(pinned_pkg), **base},
                headers=_headers(),
            )
            assert installed.status_code == 200, installed.text
            preview = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(candidate), **base},
                headers=_headers(),
            )
            assert preview.status_code == 200, preview.text
            token = preview.json()
            pinned_now = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.2.0", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert pinned_now.status_code == 200, pinned_now.text
            digest_before = _report_of(_load(app.state.extensions_root, http_project)).digest
            tree_before = _tree_text(http_project)

            refused_preview = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(candidate), **base},
                headers=_headers(),
            )
            assert refused_preview.status_code == 422, (
                f"AC-9: a pinned preview is a 422, got {refused_preview.status_code} "
                f"{refused_preview.text}"
            )
            assert refused_preview.json().get("code") == "pinned"

            refused_apply = client.post(
                "/skills/SK-9/upgrade/apply",
                json={
                    "source": str(candidate),
                    "apply_token": token["apply_token"],
                    "source_sha256": token["source_sha256"],
                    "from_version": token["from_version"],
                    "to_version": token["to_version"],
                    **base,
                },
                headers=_headers(),
            )
            assert refused_apply.status_code == 422, (
                f"AC-9: apply of a previewed diff while pinned is a 422, got "
                f"{refused_apply.status_code} {refused_apply.text}"
            )
            assert refused_apply.json().get("code") == "pinned"
            assert _report_of(_load(app.state.extensions_root, http_project)).digest == (
                digest_before
            ), "AC-9: a refused apply leaves the installed digest unchanged"
            assert _tree_text(http_project) == tree_before, "AC-9: no copy and no staging changed"

            released = client.delete(
                "/skills/SK-9/pin",
                params={"scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert released.status_code == 200, released.text
            after_unpin = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(candidate), **base},
                headers=_headers(),
            )
            assert after_unpin.status_code == 200, after_unpin.text
            applied = client.post(
                "/skills/SK-9/upgrade/apply",
                json={
                    "source": str(candidate),
                    "apply_token": after_unpin.json()["apply_token"],
                    "source_sha256": after_unpin.json()["source_sha256"],
                    "from_version": after_unpin.json()["from_version"],
                    "to_version": after_unpin.json()["to_version"],
                    **base,
                },
                headers=_headers(),
            )
            assert applied.status_code == 200, applied.text
            listed = client.get(
                "/skills", params={"project_root": str(http_project)}, headers=_headers()
            ).json()
            assert listed["skills"][0]["version"] == "1.4.0", (
                "AC-9: after unpin the upgrade applies"
            )
    finally:
        conn.close()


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


# -- SEC-2 / SEC-3: the write boundary (D-9) and the apply token (D-9) -------


def _make_dir_link(link: Path, target: Path) -> str:
    """Create a directory link and say which kind: ``symlink`` or ``junction``.

    Windows without SeCreateSymbolicLinkPrivilege cannot make a symlink, but an
    unprivileged user can still make a junction (``mklink /J``) — which is the
    realistic escape on this platform, so the oracle accepts either and records
    which one it used in the failure message.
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
    assert created.returncode == 0, (
        f"oracle cannot build either link kind for {link}: {created.stdout}{created.stderr}"
    )
    return "junction"


def _outcome_reason(outcome: Any) -> tuple[Any, str]:
    result, error = outcome
    assert error is not None, (
        "SEC-2/SEC-3: the write must be refused, but it returned "
        f"{result!r}"
    )
    return result, _reason(error)


def test_ac6_unregistered_project_root_is_refused(tmp_path: Path) -> None:
    """AC-6 / SEC-2 — a project_root the database does not own is a 403, not a write.

    Design D-9 (line 17): the root is resolved from ``projects.workspace_path``
    and an unregistered root answers 403; nothing outside a registered tree may
    be created, replaced or deleted. Threat model SEC-2 / MF-2 is the same
    control.
    """
    from fastapi.testclient import TestClient

    from app.api.server import create_app
    from app.settings.registry import SKILL_SETTING_KEYS
    from app.storage.db import open_connection

    root = tmp_path / "extensions"
    registered = tmp_path / "registered"
    registered.mkdir()
    foreign = tmp_path / "not-registered"
    package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="2.0.0")

    conn = open_connection(tmp_path / "skills-root.db")
    app = create_app(connection=conn, token="s3cret", settings_keys=SKILL_SETTING_KEYS)
    app.state.extensions_root = root
    try:
        app.state.repository.create_project(
            name="Registered", project_id="P-1", workspace_path=str(registered)
        )
        with TestClient(app) as client:
            headers = {"Authorization": "Bearer s3cret"}
            refused = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(foreign)},
                headers=headers,
            )
            assert refused.status_code == 403, (
                "AC-6 SEC-2: an unregistered project_root is a 403, got "
                f"{refused.status_code} {refused.text}"
            )
            assert refused.json().get("code") == "project_root_unregistered"
            assert not foreign.exists(), (
                "AC-6 SEC-2: a refused root must not even be created"
            )

            allowed = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(registered)},
                headers=headers,
            )
            assert allowed.status_code == 200, (
                f"AC-6 SEC-2: the registered root installs, got {allowed.status_code} {allowed.text}"
            )
            assert (
                registered / ".qa" / "extensions" / "project" / "skills" / "SK-9" / "SKILL.json"
            ).is_file(), "AC-6 SEC-2: the refused root is the only difference between the two calls"
    finally:
        conn.close()


def test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused(tmp_path: Path) -> None:
    """AC-7 / SEC-3 — the preview token is bound to the digest it was previewed on.

    Design D-9 (line 17) and the threat model's SEC-3 fix: a source whose digest
    changes after the preview is refused when apply re-reads it, and the token
    two previews of different content hand out cannot be the same. Nothing is
    written and the installed copy keeps its bytes.
    """
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    v1 = _write_package(tmp_path / "v1", skill_id="SK-9", version="1.0.0")
    _install_through_seam(root, project, v1)
    digest_before = _report_of(_load(root, project)).digest
    tree_before = _tree_text(project)

    manage = _manage()
    candidate = _write_package(
        tmp_path / "v2", skill_id="SK-9", version="2.0.0", files={"assets/notes.md": "v2 notes"}
    )
    diff = _call(
        manage.preview_upgrade, candidate, scope="project", root=root, project_root=project
    )
    token = _attr(diff, "apply_token")
    assert token, "AC-7 SEC-3: a preview must hand out an apply token"
    assert _attr(diff, "source_sha256"), "AC-7 SEC-3: the token is bound to a digest"

    # The reviewer looks at v2; the file is then swapped before anyone applies.
    _write_package(
        candidate, skill_id="SK-9", version="2.0.0", files={"assets/notes.md": "swapped after review"}
    )
    swapped = _call(
        manage.preview_upgrade, candidate, scope="project", root=root, project_root=project
    )
    assert _attr(swapped, "apply_token") != token, (
        "AC-7 SEC-3: two different digests must not preview to the same token"
    )

    audit = _Audit()
    _, reason = _outcome_reason(
        _outcome(
            manage.apply_upgrade,
            diff,
            scope="project",
            root=root,
            project_root=project,
            audit=audit,
        )
    )
    assert reason == "duplicate_conflict", (
        "AC-7 SEC-3: applying a preview whose source changed is a "
        f"duplicate_conflict, got {reason!r}"
    )
    assert _report_of(_load(root, project)).digest == digest_before, (
        "AC-7 SEC-3: the swapped package must not reach the installed tree"
    )
    assert _tree_text(project) == tree_before, "AC-7 SEC-3: no file and no staging dir changed"
    assert len(audit.rows) == 1 and _as_dict(audit.rows[0]).get("decision") == "deny", (
        "AC-7 SEC-3: exactly one deny audit row"
    )

    # Control: the same flow without a swap applies, so the refusal above is
    # about the changed digest and not a broken happy path.
    honest = _write_package(
        tmp_path / "v3", skill_id="SK-9", version="2.0.0", files={"assets/notes.md": "v2 notes"}
    )
    honest_diff = _call(
        manage.preview_upgrade, honest, scope="project", root=root, project_root=project
    )
    result, error = _outcome(
        manage.apply_upgrade,
        honest_diff,
        scope="project",
        root=root,
        project_root=project,
        audit=_Audit(),
    )
    assert error is None, f"AC-7 SEC-3: an unchanged source applies, got {error!r}"
    assert _attr(_row_by_id(manage.list_skills(root, project_root=project), "SK-9"), "version") == (
        "2.0.0"
    )


def test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside(
    tmp_path: Path,
) -> None:
    """AC-10 / SEC-2 — every link component of the target path is refused.

    Design D-9 (line 17) lstat-refuses *every* component of the target path
    before a create, replace or delete, and the threat model's SEC-2 row says so
    explicitly — "a junction at ``.qa``/``extensions``/``project``/``skills``, not
    only ``skills``". The package here lives outside the project tree and is
    reached only through the link; uninstall must refuse and leave it intact.
    """
    manage = _manage()
    root = tmp_path / "extensions"
    results: list[str] = []
    problems: list[str] = []
    for index, (linked_part, tail) in enumerate(
        (
            (".qa", Path("extensions/project/skills")),
            (".qa/extensions", Path("project/skills")),
            (".qa/extensions/project", Path("skills")),
            (".qa/extensions/project/skills", Path()),
        )
    ):
        project = tmp_path / f"project-{index}"
        outside = tmp_path / f"outside-{index}"
        victim = outside / tail / "SK-9"
        _write_package(victim, skill_id="SK-9")
        outside_before = _tree_text(outside)
        kind = _make_dir_link(project / linked_part, outside)
        reason = ""

        try:
            _, reason = _outcome_reason(
                _outcome(
                    manage.uninstall_skill,
                    "SK-9",
                    scope="project",
                    root=root,
                    project_root=project,
                    audit=_Audit(),
                )
            )
            refusal = f"refused {reason}"
        except AssertionError as exc:  # the write went through
            refusal = f"NOT REFUSED ({exc})"
        survived = victim.is_dir() and _tree_text(outside) == outside_before
        results.append(
            f"{linked_part} as {kind}: {refusal}; outside intact={survived}"
        )
        if not refusal.startswith("refused"):
            problems.append(f"{linked_part!r} ({kind}) did not refuse: {refusal}")
        elif reason not in ("symlink_escape", "path_escape"):
            problems.append(
                f"{linked_part!r} ({kind}) refused with {reason!r}, not an F-049 escape code"
            )
        if not survived:
            problems.append(
                f"{linked_part!r} ({kind}) deleted or rewrote a file outside the project tree"
            )
    assert not problems, (
        "AC-10 SEC-2: every link component must refuse before a delete — "
        + "; ".join(problems)
        + " | all: "
        + " | ".join(results)
    )


def test_ac10_install_create_refuses_linked_component_and_writes_nothing_outside(
    tmp_path: Path,
) -> None:
    """AC-10 / SEC-2 — the create path refuses the same linked components."""
    install = _module("app.skills.install")
    root = tmp_path / "extensions"
    problems: list[str] = []
    for index, linked_part in enumerate((".qa", ".qa/extensions/project/skills")):
        project = tmp_path / f"create-project-{index}"
        outside = tmp_path / f"create-outside-{index}"
        outside.mkdir(parents=True)
        kind = _make_dir_link(project / linked_part, outside)
        package = _write_package(tmp_path / f"create-pkg-{index}", skill_id="SK-9")
        report, error = _outcome(
            _call,
            install.install_package,
            package,
            scope="project",
            root=root,
            project_root=project,
        )
        status = None if error is not None else str(_attr(report, "status"))
        reason = _reason(error) if error is not None else str(_attr(report, "reason_code"))
        if status != "refused":
            problems.append(f"{linked_part!r} ({kind}) did not refuse: status={status!r} {reason!r}")
        elif reason not in ("symlink_escape", "path_escape"):
            problems.append(f"{linked_part!r} ({kind}) refused with {reason!r}")
        if (outside / "extensions" / "project" / "skills" / "SK-9").exists():
            problems.append(f"{linked_part!r} ({kind}) wrote a package outside the tree")
    assert not problems, "AC-10 SEC-2 create path: " + "; ".join(problems)


# -- D-7 router contract (wave-2 HTTP half) ---------------------------------


def _http_app(tmp_path: Path, name: str = "skills-routes.db") -> tuple[Any, Any, Path]:
    from fastapi.testclient import TestClient  # noqa: F401  (import check lives here)

    from app.api.server import create_app
    from app.settings.registry import SKILL_SETTING_KEYS
    from app.storage.db import open_connection

    project = tmp_path / "registered"
    project.mkdir()
    conn = open_connection(tmp_path / name)
    app = create_app(connection=conn, token="s3cret", settings_keys=SKILL_SETTING_KEYS)
    app.state.extensions_root = tmp_path / "extensions"
    app.state.repository.create_project(
        name="Registered", project_id="P-1", workspace_path=str(project)
    )
    return conn, app, project


def _headers() -> dict[str, str]:
    return {"Authorization": "Bearer s3cret"}


def test_ac7_apply_over_http_needs_digest_and_matching_token(tmp_path: Path) -> None:
    """AC-7 / SEC-3 — the route refuses a diff without the previewed digest."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "apply-gate.db")
    try:
        v1 = _write_package(tmp_path / "v1", skill_id="SK-9", version="1.0.0")
        v2 = _write_package(
            tmp_path / "v2", skill_id="SK-9", version="2.0.0", files={"assets/notes.md": "v2"}
        )
        base = {"scope": "project", "project_root": str(project)}
        with TestClient(app) as client:
            assert client.post(
                "/skills/install", json={"source": str(v1), **base}, headers=_headers()
            ).status_code == 200
            diff = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(v2), **base},
                headers=_headers(),
            ).json()
            token = diff["apply_token"]
            body = {
                "source": str(v2),
                "apply_token": token,
                "from_version": diff["from_version"],
                "to_version": diff["to_version"],
                **base,
            }
            missing = client.post(
                "/skills/SK-9/upgrade/apply", json=body, headers=_headers()
            )
            assert missing.status_code == 422, (
                f"AC-7 SEC-3: a diff without source_sha256 is refused, got {missing.status_code}"
            )
            assert missing.json().get("code") == "duplicate_conflict"
            wrong = client.post(
                "/skills/SK-9/upgrade/apply",
                json={**body, "source_sha256": "0" * 64},
                headers=_headers(),
            )
            assert wrong.status_code == 422 and wrong.json().get("code") == "duplicate_conflict"
            applied = client.post(
                "/skills/SK-9/upgrade/apply",
                json={**body, "source_sha256": diff["source_sha256"]},
                headers=_headers(),
            )
            assert applied.status_code == 200, applied.text
            version = client.get("/skills", params={"project_root": str(project)}, headers=_headers()).json()
            assert version["skills"][0]["version"] == "2.0.0"
    finally:
        conn.close()


def test_ac6_router_refuses_traversal_and_ignores_a_body_root(tmp_path: Path) -> None:
    """AC-6 / F-1 — a traversal skill_id is refused; ``root`` never comes from the body."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "router-guard.db")
    extensions = app.state.extensions_root
    try:
        canary = extensions / "workspace" / "skills" / "keep"
        canary.mkdir(parents=True)
        (canary / "SKILL.json").write_text("{}", encoding="utf-8")
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        outside_root = tmp_path / "outside-root"
        with TestClient(app) as client:
            for evil in ("%2E%2E", "..%5C..%5Cwindows", "%2E%2E%2F%2E%2E"):
                refused = client.delete(
                    f"/skills/{evil}", params={"scope": "workspace"}, headers=_headers()
                )
                assert refused.status_code in (404, 422), (
                    f"AC-6 F-1: skill_id {evil!r} must be refused, got {refused.status_code}"
                )
                if refused.status_code == 422:
                    assert refused.json().get("code") in ("path_escape", "symlink_escape")
            assert canary.is_dir(), "AC-6 F-1: a traversal must delete nothing"
            served = client.post(
                "/skills/install",
                json={
                    "source": str(package),
                    "scope": "project",
                    "project_root": str(project),
                    "root": str(outside_root),
                },
                headers=_headers(),
            )
            assert served.status_code == 200, served.text
            assert not outside_root.exists(), "AC-6 D-7: the body's root is ignored"
            assert (extensions / "project" / "skills" / "SK-9").is_dir()
    finally:
        conn.close()


def test_ac17_selection_route_reads_the_trail_and_each_mutation_audits(
    tmp_path: Path,
) -> None:
    """AC-17 / D-7 — selection reads the process trail; each write appends one row."""
    from fastapi.testclient import TestClient

    from app.skills.selection import PROCESS_TRAIL, SelectionTrace

    conn, app, project = _http_app(tmp_path, "trail-audit.db")
    try:
        sink = _Audit()
        assert getattr(app.state, "skill_trail", None) is PROCESS_TRAIL
        # A TestClient app with an injected connection never boots the extension
        # loader, so the production `app.state.extensions` object is absent here;
        # install the same sink object the boot would install.
        app.state.extensions = SimpleNamespace(audit=sink)
        PROCESS_TRAIL.append(SelectionTrace(step_key="step-probe", run_id="R-1"))
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        with TestClient(app) as client:
            trail = client.get("/skills/selection", headers=_headers())
            assert trail.status_code == 200
            assert any(step.get("step_key") == "step-probe" for step in trail.json()["steps"]), (
                "AC-17: GET /skills/selection must read the process-wide trail"
            )
            client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert len(sink.rows) == 1, f"D-7: install appends one audit row, got {len(sink.rows)}"
            copies = [
                path
                for path in (
                    app.state.extensions_root / "project" / "skills" / "SK-9",
                    project / ".qa" / "extensions" / "project" / "skills" / "SK-9",
                )
                if path.is_dir()
            ]
            assert copies, "D-7: the install landed in at least one declared project dir"
            client.delete(
                "/skills/SK-9",
                params={"scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            uninstall_rows = [
                row for row in sink.rows if _as_dict(row).get("event") == "uninstall"
            ]
            assert len(uninstall_rows) == 1, (
                "D-7: one uninstall operation is exactly one audit row, with detail.removed_paths "
                f"listing every removed dir; got {len(uninstall_rows)} rows for {len(copies)} copies"
            )
    finally:
        conn.close()


def test_ac6_skills_routes_mount_behind_the_token_and_refuse_bad_scopes(
    tmp_path: Path,
) -> None:
    """AC-6 / D-7 — the eight operations are mounted, 401 anonymously, 403 on scope.

    WO-M019-04's done-when: the eight ``/skills`` routes mount behind the token
    dependency, an unregistered ``project_root`` answers 403 and a
    ``builtin``/unknown scope answers 403. This is the router half of AC-6; the
    read-model half is the AC-6 case above.
    """
    from fastapi.testclient import TestClient

    from app.api.server import create_app
    from app.settings.registry import SKILL_SETTING_KEYS
    from app.storage.db import open_connection

    routes = (
        ("GET", "/skills"),
        ("POST", "/skills/install"),
        ("POST", "/skills/SK-9/upgrade/preview"),
        ("POST", "/skills/SK-9/upgrade/apply"),
        ("DELETE", "/skills/SK-9"),
        ("PUT", "/skills/SK-9/pin"),
        ("DELETE", "/skills/SK-9/pin"),
        ("GET", "/skills/selection"),
    )
    conn = open_connection(tmp_path / "routes.db")
    app = create_app(connection=conn, token="s3cret", settings_keys=SKILL_SETTING_KEYS)
    app.state.extensions_root = tmp_path / "extensions"
    try:
        # "Mounted" is measured at the seam a client sees: an anonymous request
        # reaches the route table (not 404) and the gate answers 401 first.

        with TestClient(app) as client:
            for method, path in routes:
                anonymous = client.request(method, path, json={})
                assert anonymous.status_code != 404, f"D-7: {method} {path} is not mounted"
                assert anonymous.status_code == 401, (
                    f"D-7: {method} {path} must refuse an anonymous caller, "
                    f"got {anonymous.status_code}"
                )

            headers = {"Authorization": "Bearer s3cret"}
            for scope in ("builtin", "global"):
                refused = client.post(
                    "/skills/install",
                    json={"source": str(tmp_path), "scope": scope},
                    headers=headers,
                )
                assert refused.status_code == 403, (
                    f"D-7: scope {scope!r} must be a 403, got {refused.status_code} {refused.text}"
                )
                assert refused.json().get("code") == "builtin_read_only"
            unknown = client.get(
                "/skills", params={"project_root": str(tmp_path / "nowhere")}, headers=headers
            )
            assert unknown.status_code == 403
            assert unknown.json().get("code") == "project_root_unregistered"
    finally:
        conn.close()


# -- wave-3: the seven review majors, verified independently ─────────────────


def test_ac9_pin_scope_uses_a_registered_project_id(tmp_path: Path) -> None:
    """N-2 — a pin's scope_id is a project id the database owns, never a raw path."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "pin-scope.db")
    try:
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        with TestClient(app) as client:
            client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            unknown = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project", "project_id": "P-ghost"},
                headers=_headers(),
            )
            assert unknown.status_code == 403, (
                f"N-2: an unregistered project id is a 403, got {unknown.status_code}"
            )
            assert unknown.json().get("code") == "project_root_unregistered"
            pinned = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert pinned.status_code == 200, pinned.text
            stored = app.state.settings.resolve(
                key="skills.pins", scope="project", scope_id="P-1"
            ).value
            assert dict(stored or {}).get("SK-9") == "1.0.0", (
                "N-2: the pin is stored at the registered project id"
            )
            other = tmp_path / "other-project"
            other.mkdir()
            app.state.repository.create_project(
                name="Other", project_id="P-2", workspace_path=str(other)
            )
            mine = client.get(
                "/skills",
                params={"project_root": str(project), "project_id": "P-1"},
                headers=_headers(),
            ).json()
            theirs = client.get(
                "/skills",
                params={"project_root": str(project), "project_id": "P-2"},
                headers=_headers(),
            ).json()
            assert mine["skills"][0]["pinned"] is True, "AC-9: P-1 sees its own pin"
            assert theirs["skills"][0]["pinned"] is False, (
                "PIN_SCOPE_ALWAYS_GLOBAL: a project pin must be invisible from another project"
            )
            unpinned = client.delete(
                "/skills/SK-9/pin",
                params={"scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert unpinned.status_code == 200
            after = app.state.settings.resolve(
                key="skills.pins", scope="project", scope_id="P-1"
            ).value
            assert "SK-9" not in dict(after or {})
    finally:
        conn.close()


def test_ac9_pin_selected_copy_is_effective_and_not_rejected(tmp_path: Path) -> None:
    """Major 3 — the pinned-version copy is the effective row, never a rejected one."""
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    older = _write_package(tmp_path / "older", skill_id="SK-9", version="1.0.0")
    newer = _write_package(tmp_path / "newer", skill_id="SK-9", version="2.0.0")
    _install_level(root, "project", older, "SK-9")
    _install_level(root, "workspace", newer, "SK-9")

    result = _call(_manage().list_skills, root, project_root=project, pins={"SK-9": "2.0.0"})

    row = _row_by_id(result, "SK-9")
    assert str(_attr(row, "version")) == "2.0.0", (
        "AC-9: the pinned version is the effective copy, not the higher level"
    )
    assert _attr(row, "pinned") is True
    effective = str(_attr(row, "source_path"))
    rejected_paths = {str(_attr(item, "path")) for item in _rejected(result)}
    assert effective not in rejected_paths, (
        "Major 3: the copy the pin selected must not also be emitted as rejected"
    )


def test_ac17_selection_trail_is_bounded_and_per_app(tmp_path: Path) -> None:
    """Major 2 — the trail keeps the newest 500 rows and never bleeds between apps."""
    from app.skills.selection import PROCESS_TRAIL, SelectionTrace, SelectionTrail

    assert PROCESS_TRAIL.max_entries == 500, (
        f"design:24 fixes the bound at 500, got {PROCESS_TRAIL.max_entries}"
    )
    bounded = SelectionTrail(max_entries=3)
    for index in range(5):
        bounded.append(SelectionTrace(step_key=f"s{index}"))
    assert [trace.step_key for trace in bounded.traces] == ["s2", "s3", "s4"], (
        "Major 2: the store keeps the newest rows and drops the oldest"
    )
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    conn_a, app_a, _ = _http_app(tmp_path / "a", "a.db")
    conn_b, app_b, _ = _http_app(tmp_path / "b", "b.db")
    try:
        PROCESS_TRAIL.append(SelectionTrace(step_key="only-b"))
        assert [t.step_key for t in PROCESS_TRAIL.for_app(app_b)] == ["only-b"]
        assert list(PROCESS_TRAIL.for_app(app_a)) == [], (
            "Major 2: app A must not see the rows app B wrote"
        )
    finally:
        conn_a.close()
        conn_b.close()


def test_ac5_staging_and_old_trees_are_swept_when_a_commit_fails(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Major 4 — an induced commit failure leaves no `.staging-*`/`.old-*` behind."""
    install = _module("app.skills.install")
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    tree_before = _tree_text(project)
    fresh = _write_package(tmp_path / "v2", skill_id="SK-10", version="2.0.0")
    real = install.shutil.copytree
    calls = {"count": 0}

    def flaky(source: Any, target: Any, *args: Any, **kwargs: Any) -> Any:
        calls["count"] += 1
        if calls["count"] == 2:
            raise OSError("induced commit failure")
        return real(source, target, *args, **kwargs)

    monkeypatch.setattr(install.shutil, "copytree", flaky)
    report = _install_through_seam(root, project, fresh)

    assert calls["count"] >= 2, "the oracle must fail the commit after the first target"
    assert str(_attr(report, "status")) != "installed", (
        "Major 4: a failed commit is not reported as installed"
    )
    assert _tree_text(project) == tree_before, "Major 4: the rolled-back install leaves no copy"
    leftovers = [
        path.name
        for base in (root, project)
        for pattern in (".staging-*", ".old-*")
        for path in base.rglob(pattern)
    ]
    assert leftovers == [], f"Major 4: staging/old trees must be swept, found {leftovers}"


def test_ac10_install_through_the_router_refuses_a_linked_component(tmp_path: Path) -> None:
    """SEC-2 — the install route itself refuses a junction at `.qa` (not only `_commit`)."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "router-link.db")
    try:
        outside = tmp_path / "outside"
        (outside / "extensions" / "project" / "skills").mkdir(parents=True)
        kind = _make_dir_link(project / ".qa", outside)
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        with TestClient(app) as client:
            refused = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert refused.status_code == 422, (
                f"SEC-2: a linked .qa must refuse the install ({kind}), got "
                f"{refused.status_code} body={refused.text}"
            )
            assert refused.json().get("code") == "symlink_escape"
            assert not (outside / "extensions" / "project" / "skills" / "SK-9").exists(), (
                "SEC-2: nothing may be written outside the project tree"
            )
    finally:
        conn.close()


# -- grade 5: the four behaviours the c66b7307b candidate changed --------------


def test_ac17_two_apps_keep_separate_selection_trails(tmp_path: Path, monkeypatch: Any) -> None:
    """D-6 — the trail a runtime writes is its own app's, through create_app → LLMFactory.

    ``create_app`` opens an app's store and hands it to ``LLMFactory``
    (``selection_trail``/``selection_app``); a runtime the factory builds must land
    its row in *that* app's store, so two apps never read each other's steps.
    """
    from fastapi.testclient import TestClient

    from app.agents.runtime import AgentRuntime
    from app.skills.selection import RunContext

    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    conn_a, app_a, project_a = _http_app(tmp_path / "a", "a.db")
    conn_b, app_b, project_b = _http_app(tmp_path / "b", "b.db")
    try:
        def runtime_of(app: Any) -> Any:
            factory = app.state.llm_factory
            factory.resolve_binding = lambda role: SimpleNamespace(fallback=None, max_tokens=None)
            factory._client = lambda binding, role: object()
            return factory.runtime_for("architect")

        runtime_a = runtime_of(app_a)
        runtime_b = runtime_of(app_b)
        assert isinstance(runtime_a, AgentRuntime) and isinstance(runtime_b, AgentRuntime)
        runtime_a._select_skills("step-a", ("SK-9",), RunContext(), {}, "sys", "user", None)
        runtime_b._select_skills("step-b", ("SK-9",), RunContext(), {}, "sys", "user", None)

        keys_a = [trace.step_key for trace in app_a.state.skill_trail.for_app(app_a)]
        keys_b = [trace.step_key for trace in app_b.state.skill_trail.for_app(app_b)]
        assert keys_a == ["step-a"], f"D-6: app A's trail holds only its step, got {keys_a}"
        assert keys_b == ["step-b"], f"D-6: app B's trail holds only its step, got {keys_b}"
        with TestClient(app_a) as client:
            rows = client.get("/skills/selection", headers=_headers()).json()["steps"]
            assert [row["step_key"] for row in rows] == ["step-a"]
        with TestClient(app_b) as client:
            rows = client.get("/skills/selection", headers=_headers()).json()["steps"]
            assert [row["step_key"] for row in rows] == ["step-b"]
    finally:
        conn_a.close()
        conn_b.close()


def test_ac10_a_rolled_back_install_is_not_a_200(tmp_path: Path, monkeypatch: Any) -> None:
    """D-1/D-6 — a rolled-back transaction is an error status, never a success body."""
    from fastapi.testclient import TestClient

    install = _module("app.skills.install")
    conn, app, project = _http_app(tmp_path, "rollback-http.db")
    try:
        package = _write_package(tmp_path / "pkg", skill_id="SK-11", version="1.0.0")
        # Fail the *swap*, not the copy: the old tree has already been renamed, so
        # the transaction must roll the first target back (status `rolled_back`).
        real = install.os.replace
        calls = {"count": 0}

        def flaky(source: Any, target: Any) -> Any:
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("induced swap failure")
            return real(source, target)

        monkeypatch.setattr(install.os, "replace", flaky)
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
        assert calls["count"] >= 2, "the oracle must fail the commit after the first target"
        assert response.status_code != 200, (
            "D-6: a rolled-back install must never read as success, got 200 "
            f"body={response.text}"
        )
        assert response.status_code == 422 and response.json().get("code") == "io_error", (
            "D-6: an induced swap failure is the closed refusal io_error, got "
            f"{response.status_code} {response.text}"
        )
        for target in (
            app.state.extensions_root / "project" / "skills" / "SK-11",
            project / ".qa" / "extensions" / "project" / "skills" / "SK-11",
        ):
            assert not target.exists(), f"D-6: rollback leaves no copy at {target}"

        # The route's own contract for the `rolled_back` status: a report that is
        # neither installed/ready/already_installed and carries no refusal code
        # must surface as a 5xx, not a success body.
        from app.api import skills_router as router_module

        def rolled_back(*args: Any, **kwargs: Any) -> Any:
            return install.InstallReport(
                status="rolled_back", skill_id="SK-11", detail="rollback incomplete"
            )

        monkeypatch.setattr(router_module, "install_package", rolled_back)
        with TestClient(app, raise_server_exceptions=False) as client:
            mapped = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
        assert mapped.status_code >= 500, (
            "D-6: a `rolled_back` report is a 5xx, got "
            f"{mapped.status_code} {mapped.text}"
        )
        assert "rollback incomplete" in mapped.text, (
            "D-6: the 5xx names the failed transaction, got " + mapped.text
        )
    finally:
        conn.close()


def test_ac9_project_pin_without_a_project_is_refused(tmp_path: Path) -> None:
    """D-4/N-2 — a project pin that names no project is refused, never widened to global."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "pin-noproject.db")
    try:
        with TestClient(app) as client:
            refused = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project"},
                headers=_headers(),
            )
            assert refused.status_code == 403, (
                f"D-4: a project pin with no project is a 403, got {refused.status_code}"
            )
            assert refused.json().get("code") == "project_root_unregistered"
            try:
                global_pins = app.state.settings.resolve(
                    key="skills.pins", scope="global", scope_id=""
                ).value
            except Exception:  # no global row means nothing was written
                global_pins = {}
            assert "SK-9" not in dict(global_pins or {}), (
                "D-4: the refused write must not widen into a global pin"
            )
    finally:
        conn.close()


def test_ac9_pin_store_fault_surfaces_instead_of_no_pins(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """D-4 — a storage fault is loud; an empty pin map must only mean "nothing pinned"."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "pin-fault.db")
    try:
        real_resolve = app.state.settings.resolve

        def angry_resolve(*args: Any, **kwargs: Any) -> Any:
            if kwargs.get("key") == "skills.pins":
                raise RuntimeError("pin store unavailable")
            return real_resolve(*args, **kwargs)

        monkeypatch.setattr(app.state.settings, "resolve", angry_resolve)
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get(
                "/skills",
                params={"project_root": str(project), "project_id": "P-1"},
                headers=_headers(),
            )
        assert response.status_code != 200, (
            "D-4: a pin-store fault must not read as 'nothing pinned', got 200 "
            f"body={response.text}"
        )
        assert response.status_code >= 500
    finally:
        conn.close()


# -- grade 8: the two ACs the shipped suite under-proves ----------------------


def test_ac10_uninstall_writes_exactly_one_audit_row(tmp_path: Path) -> None:
    """AC-10 — one uninstall operation is one audit row, however many dirs it removes.

    A project-scope install writes both declared project dirs (F-049 declares
    ``<root>/project/skills`` and ``<project>/.qa/extensions/project/skills``), so
    an uninstall removes two directories. AC-10 freezes *one* audit row for the
    operation — this oracle counts rows, not directories.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "one-audit-row.db")
    try:
        sink = _Audit()
        app.state.extensions = SimpleNamespace(audit=sink)
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        with TestClient(app) as client:
            installed = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert installed.status_code == 200, installed.text
            sink.rows.clear()
            removed = client.delete(
                "/skills/SK-9",
                params={"scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert removed.status_code == 200, removed.text
        uninstall_rows = [row for row in sink.rows if _as_dict(row).get("event") == "uninstall"]
        assert len(uninstall_rows) == 1, (
            "AC-10: one uninstall is exactly one audit row, got "
            f"{len(uninstall_rows)}: {[ _as_dict(row) for row in uninstall_rows ]}"
        )
    finally:
        conn.close()


def test_ac9_workspace_pin_governs_the_inventory(tmp_path: Path) -> None:
    """AC-9 — a pin stored at the project's workspace layer governs the inventory.

    Preview/apply already merge global + workspace + project pins
    (``_governing_pins``); the inventory must read the same governing set, or a
    workspace pin is invisible to the list and the panel shows an unpinned skill.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "ws-pin.db")
    try:
        # `_http_app` registers P-1 with `project` as its workspace path, which is
        # the scope_id the router uses for the workspace pin layer.
        workspace_scope = str(project)
        older = _write_package(tmp_path / "old", skill_id="SK-9", version="1.0.0")
        newer = _write_package(tmp_path / "new", skill_id="SK-9", version="2.0.0")
        _install_level(app.state.extensions_root, "project", older, "SK-9")
        _install_level(app.state.extensions_root, "workspace", newer, "SK-9")
        _call(
            _manage().pin_skill,
            "SK-9",
            "2.0.0",
            settings=app.state.settings,
            scope="workspace",
            scope_id=workspace_scope,
        )
        with TestClient(app) as client:
            body = client.get(
                "/skills",
                params={"project_root": str(project), "project_id": "P-1"},
                headers=_headers(),
            ).json()
        row = body["skills"][0]
        assert row["version"] == "2.0.0", (
            "AC-9: the workspace pin must select the 2.0.0 copy, got "
            f"{row['version']!r} (pinned={row['pinned']!r})"
        )
        assert row["pinned"] is True
    finally:
        conn.close()


def test_ac9_global_pin_governs_the_inventory(tmp_path: Path) -> None:
    """AC-9 — a global-layer pin must govern the inventory like it governs preview/apply.

    ``_governing_pins`` merges global + workspace + project for the write verbs; if
    the list reads one layer only, a global pin is invisible and the panel shows
    the project copy as unpinned.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "global-pin.db")
    try:
        older = _write_package(tmp_path / "old", skill_id="SK-9", version="1.0.0")
        newer = _write_package(tmp_path / "new", skill_id="SK-9", version="2.0.0")
        _install_level(app.state.extensions_root, "project", older, "SK-9")
        _install_level(app.state.extensions_root, "workspace", newer, "SK-9")
        _call(
            _manage().pin_skill,
            "SK-9",
            "2.0.0",
            settings=app.state.settings,
            scope="global",
            scope_id="",
        )
        with TestClient(app) as client:
            body = client.get(
                "/skills",
                params={"project_root": str(project), "project_id": "P-1"},
                headers=_headers(),
            ).json()
        assert "skills" in body, f"AC-9: the list answered {body!r}"
        row = body["skills"][0]
        assert row["version"] == "2.0.0", (
            "AC-9: the global pin must select the 2.0.0 copy, got "
            f"{row['version']!r} (pinned={row['pinned']!r})"
        )
        assert row["pinned"] is True
    finally:
        conn.close()


def test_ac9_pin_governs_the_load_path_and_the_step_prompt(tmp_path: Path) -> None:
    """AC-9 (load clause) — a step loads the pinned copy, not the tree winner.

    D-4 applies the pin to the *resolved load*, not to the inventory display. The
    workspace copy is 1.2.0 and the project copy 1.3.0 (so the project copy wins
    the tree): pinning 1.2.0 must report the displaced project copy ``pinned``
    and put the 1.2.0 body in the prompt the model actually receives.
    """
    from pydantic import BaseModel

    from app.agents.runtime import AgentRuntime
    from app.extensions import hooks
    from app.llm.adapter import ScriptedLLM
    from app.skills.selection import RunContext

    class _Out(BaseModel):
        ok: bool

    loader = _module("app.extensions.loader")
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    older = _write_package(
        tmp_path / "ws",
        skill_id="SK-9",
        version="1.2.0",
        prompt="BODY-1-2 the pinned workspace copy",
    )
    newer = _write_package(
        tmp_path / "pr",
        skill_id="SK-9",
        version="1.3.0",
        prompt="BODY-1-3 the project winner",
    )
    _install_level(root, "workspace", older, "SK-9")
    _install_level(root, "project", newer, "SK-9")

    # The unpinned tree resolves to the project copy — without this the pin proves nothing.
    winner = [item for item in _loaded(_load(root, project)) if item.id == "SK-9"]
    assert [str(getattr(item.manifest, "version", "")) for item in winner] == ["1.3.0"], (
        "AC-9: the unpinned tree must load the project 1.3.0 copy"
    )

    pinned_view = _call(
        loader.load_extensions, root, project_root=project, pins={"SK-9": "1.2.0"}
    )
    pinned_loaded = [item for item in _loaded(pinned_view) if item.id == "SK-9"]
    assert [getattr(item, "level", "") for item in pinned_loaded] == ["workspace"], (
        "AC-9: the pin must load the 1.2.0 workspace copy, got "
        f"{[(item.level, getattr(item.manifest, 'version', '')) for item in pinned_loaded]}"
    )
    assert str(getattr(pinned_loaded[0].manifest, "version", "")) == "1.2.0"
    displaced = [
        item
        for item in _report_of(pinned_view).rejected
        if item.plugin_id == "SK-9" and item.reason_code == "pinned"
    ]
    assert any(item.level == "project" for item in displaced), (
        "AC-9: the project copy the pin displaced must be reported pinned, got "
        f"{[(item.plugin_id, item.level, item.reason_code) for item in _report_of(pinned_view).rejected]}"
    )

    # The step prompt: publish the unpinned load, then let the runtime apply the pin.
    try:
        hooks.activate(_load(root, project))

        control_llm = ScriptedLLM(['{"ok": true}'])
        AgentRuntime(control_llm, token_budget=10_000).run_step(
            "plan.step",
            system="sys",
            user="user",
            schema=_Out,
            skills=("SK-9",),
            context=RunContext(),
        )
        control_system = "\n".join(str(call.get("system", "")) for call in control_llm.calls)
        assert "BODY-1-3" in control_system, (
            "AC-9 control: an unpinned step must carry the project winner, got "
            f"{control_system!r}"
        )

        pinned_llm = ScriptedLLM(['{"ok": true}'])
        AgentRuntime(pinned_llm, token_budget=10_000).run_step(
            "plan.step",
            system="sys",
            user="user",
            schema=_Out,
            skills=("SK-9",),
            context=RunContext(),
            skill_pins={"SK-9": "1.2.0"},
        )
        pinned_system = "\n".join(str(call.get("system", "")) for call in pinned_llm.calls)
        assert "BODY-1-2" in pinned_system, (
            f"AC-9: the pinned step must carry the 1.2.0 body, got {pinned_system!r}"
        )
        assert "BODY-1-3" not in pinned_system, (
            "AC-9: the pinned step must not carry the displaced project body"
        )
    finally:
        hooks.deactivate()


# -- N-1: the import verifies the digest the user consented to ---------------


def test_ac1_import_refuses_a_source_swapped_after_consent(tmp_path: Path) -> None:
    """AC-1 / N-1 — the install is bound to the digest the consent block showed.

    N-1: the panel used to POST ``source`` alone, and the loader reads a missing
    ``expected_sha256`` as "nothing to verify" — so a package edited between
    review and import installed anyway. The HTTP install carries the reviewed
    digest, so a source swapped after consent is ``checksum_mismatch`` and no
    tree is written.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "import-digest.db")
    sink = _Audit()
    app.state.extensions = SimpleNamespace(audit=sink)
    package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
    try:
        with TestClient(app) as client:
            consented = client.post(
                "/skills/install",
                json={
                    "source": str(package),
                    "scope": "project",
                    "project_root": str(project),
                    "dry_run": True,
                },
                headers=_headers(),
            )
            assert consented.status_code == 200, consented.text
            digest = consented.json().get("sha256")
            assert digest, (
                "AC-1 N-1: the consent body must publish the reviewed digest, got "
                f"{consented.json()!r}"
            )
            sink.rows.clear()

            # Same path, different bytes: the reviewed digest no longer matches.
            (package / "assets" / "notes.md").write_text(
                "swapped after consent", encoding="utf-8"
            )
            refused = client.post(
                "/skills/install",
                json={
                    "source": str(package),
                    "scope": "project",
                    "project_root": str(project),
                    "expected_sha256": digest,
                },
                headers=_headers(),
            )
            assert refused.status_code == 422, (
                f"N-1: a swapped source must be refused, got {refused.status_code} {refused.text}"
            )
            assert refused.json().get("code") == "checksum_mismatch", (
                f"N-1: expected checksum_mismatch, got {refused.text}"
            )
            assert refused.json().get("offending_entry"), (
                "N-1: the refusal names the entry whose digest was verified"
            )

        installed = [str(path) for path in (tmp_path / "extensions").rglob("SK-9")]
        assert installed == [], f"N-1: a refused import must install nothing, got {installed}"
        assert not list(project.rglob("SKILL.json")), (
            "N-1: a refused import must leave the registered project tree untouched"
        )
        assert len(sink.deny) == 1, (
            f"N-1: one refused import is one deny row, got "
            f"{[_as_dict(row) for row in sink.rows]}"
        )
        row = _as_dict(sink.deny[0])
        assert (row.get("detail") or {}).get("reason_code") == "checksum_mismatch", row
    finally:
        conn.close()


# -- N-2: a route-level refusal writes exactly one deny row ------------------


def test_ac17_router_refusal_writes_one_deny_row(tmp_path: Path) -> None:
    """AC-17 / N-2 — a refusal the *route* decides writes exactly one deny row.

    N-2: ``_skill_id``/``_scope``/``_project_root`` raised the same
    ``PackageRefused`` the use cases raise, so a route-level refusal could be
    counted twice or not at all. It now goes through ``_RouterRefused`` and leaves
    one ``router_refusal`` row on the writes' sink; a successful request leaves none.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "refusals.db")
    sink = _Audit()
    app.state.extensions = SimpleNamespace(audit=sink)
    try:
        with TestClient(app) as client:
            sink.rows.clear()
            foreign = client.get(
                "/skills",
                params={"project_root": str(tmp_path / "not-registered")},
                headers=_headers(),
            )
            assert foreign.status_code == 403, foreign.text
            assert foreign.json().get("code") == "project_root_unregistered", foreign.text
            assert len(sink.rows) == 1, (
                "N-2: one refused request must leave exactly one row, got "
                f"{[_as_dict(row) for row in sink.rows]}"
            )
            row = _as_dict(sink.rows[0])
            detail = row.get("detail") or {}
            assert row.get("event") == "deny", row
            assert row.get("decision") == "deny", row
            assert detail.get("reason_code") == "project_root_unregistered", row
            assert detail.get("operation") == "router_refusal", row

            ok = client.get(
                "/skills", params={"project_root": str(project)}, headers=_headers()
            )
            assert ok.status_code == 200, ok.text
            assert len(sink.rows) == 1, (
                "N-2: a successful request writes no refusal row, got "
                f"{[_as_dict(entry) for entry in sink.rows]}"
            )
    finally:
        conn.close()


# -- N-6: a workspace write with no project_root obeys the session workspace's pins


def test_ac9_workspace_pin_governs_a_workspace_apply_without_project_root(
    tmp_path: Path,
) -> None:
    """AC-9 / N-6 — a workspace-scoped apply that names no project is pinned.

    N-6: with no ``project_root`` the gate resolved ``global`` only, so a pin
    stored at the workspace layer vanished on a workspace write. The layer is now
    the session's workspace (``active_scope_ids``) — the same identity a step's
    load resolves — so the pin refuses the apply before any swap.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "workspace-pin.db")
    root = app.state.extensions_root
    installed = _write_package(tmp_path / "installed", skill_id="SK-9", version="1.0.0")
    _install_level(root, "workspace", installed, "SK-9")
    _install_level(root, "project", installed, "SK-9")
    upgrade = _write_package(tmp_path / "v2", skill_id="SK-9", version="1.1.0")
    # Store the pin at the project's workspace layer — the scope_id the router
    # resolves for a request that names only ``scope: workspace``.
    _call(
        _manage().pin_skill,
        "SK-9",
        "1.0.0",
        settings=app.state.settings,
        scope="workspace",
        scope_id=str(project),
    )
    try:
        with TestClient(app) as client:
            # The body names only the workspace scope: no project_root to resolve
            # from, so the session workspace (project P-1's path) must supply it.
            refused = client.post(
                "/skills/SK-9/upgrade/apply",
                json={"source": str(upgrade), "scope": "workspace"},
                headers=_headers(),
            )
            assert refused.status_code == 422, (
                f"N-6: the workspace pin must refuse, got {refused.status_code} {refused.text}"
            )
            assert refused.json().get("code") == "pinned", (
                f"N-6: expected pinned, got {refused.text}"
            )

            # Control: same request at the pinned version, so the pin does not fire
            # and the route reaches the digest gate instead — the 422 above is the
            # pin, not an unrelated early refusal.
            control = client.post(
                "/skills/SK-9/upgrade/apply",
                json={"source": str(installed), "scope": "workspace"},
                headers=_headers(),
            )
            assert control.status_code == 422, control.text
            assert control.json().get("code") != "pinned", (
                f"N-6 control: the pin must not fire at its own version, got {control.json()!r}"
            )

        workspace_copy = root / "workspace" / "skills" / "SK-9" / "SKILL.json"
        version = json.loads(workspace_copy.read_text(encoding="utf-8")).get("version")
        assert version == "1.0.0", f"N-6: a refused apply leaves the copy at 1.0.0, got {version!r}"
    finally:
        conn.close()


# -- R-A: one merged pin map for the load path and the upgrade gate ----------


def test_ac9_two_layer_pin_the_load_and_the_gate_see_one_merged_map(
    tmp_path: Path,
) -> None:
    """AC-9 / R-A — the step's load and the upgrade gate share one merged pin map.

    R-A: ``AgentRuntime.governing_pins`` returned a single layer whole while the
    router merged three, so a workspace pin disappeared at load as soon as a
    project pin existed. Pin SK-10 at the workspace layer and SK-9 at the project
    layer: the runtime's map must carry both and equal the router's, the load must
    obey the workspace pin, and the gate must refuse the same upgrade.
    """
    from app.agents.runtime import AgentRuntime
    from app.api import skills_router
    from app.llm.adapter import ScriptedLLM

    conn, app, project = _http_app(tmp_path, "two-layer-pin.db")
    root = app.state.extensions_root
    workspace_copy = _write_package(
        tmp_path / "ws", skill_id="SK-10", version="1.0.0", prompt="BODY-WS"
    )
    project_copy = _write_package(
        tmp_path / "pr", skill_id="SK-10", version="2.0.0", prompt="BODY-PR"
    )
    _install_level(root, "workspace", workspace_copy, "SK-10")
    _install_level(root, "project", project_copy, "SK-10")
    _install_level(
        root, "project", _write_package(tmp_path / "sk9", skill_id="SK-9", version="2.0.0"), "SK-9"
    )
    upgrade = _write_package(tmp_path / "new", skill_id="SK-10", version="3.0.0")
    try:
        # One pin per layer: the workspace holds SK-10, the project holds SK-9.
        _call(
            _manage().pin_skill,
            "SK-10",
            "1.0.0",
            settings=app.state.settings,
            scope="workspace",
            scope_id=str(project),
        )
        # The second pin is a real ``pin_skill`` at the narrower layer, written
        # against the project layer's own revision: the project row does not exist
        # yet, so that revision is 0 even though ``resolve`` answers with the
        # workspace row's value and revision.
        _call(
            _manage().pin_skill,
            "SK-9",
            "2.0.0",
            settings=app.state.settings,
            scope="project",
            scope_id="P-1",
        )
        # Each layer holds only its own entry: the narrower write starts from the
        # layer's own map, never from the wider one it resolved through.
        workspace_layer = app.state.settings.resolve(
            key="skills.pins", scope="workspace", scope_id=_workspace_key(project)
        )
        project_layer = app.state.settings.resolve(
            key="skills.pins", scope="project", scope_id="P-1"
        )
        assert getattr(workspace_layer, "value", None) == {"SK-10": "1.0.0"}, (
            f"R-A: the workspace layer must hold only its own pin, got {workspace_layer!r}"
        )
        assert getattr(project_layer, "value", None) == {"SK-9": "2.0.0"}, (
            f"R-A: the project layer must hold only its own pin, got {project_layer!r}"
        )

        settings = app.state.settings
        expected = {"SK-9": "2.0.0", "SK-10": "1.0.0"}
        runtime_map = AgentRuntime(
            ScriptedLLM(["{}"]),
            settings=settings,
            project_id="P-1",
            workspace_id=str(project),
        ).governing_pins()
        assert runtime_map == expected, (
            f"R-A: the load path must carry both layers, got {runtime_map!r}"
        )

        request_stub = SimpleNamespace(app=SimpleNamespace(state=app.state))
        gate_map = skills_router._governing_pins(
            settings,
            request_stub,  # type: ignore[arg-type] - only ``app.state`` is read
            {"scope": "project", "project_root": str(project)},
        )
        assert gate_map == runtime_map, (
            "R-A: the upgrade gate and the load must read one map, got "
            f"gate={gate_map!r} load={runtime_map!r}"
        )

        # The load consumer: the workspace pin selects the 1.0.0 copy even though
        # the project 2.0.0 copy wins the unpinned tree.
        loader = _module("app.extensions.loader")
        loaded = [
            item
            for item in _loaded(
                _call(loader.load_extensions, root, project_root=project, pins=runtime_map)
            )
            if item.id == "SK-10"
        ]
        assert [
            (getattr(item, "level", ""), str(getattr(item.manifest, "version", "")))
            for item in loaded
        ] == [("workspace", "1.0.0")], (
            f"R-A: the merged map must load the pinned workspace copy, got {loaded!r}"
        )

        # The gate consumer: the same map must refuse the upgrade it pins.
        result, error = _outcome(
            _manage().preview_upgrade,
            upgrade,
            scope="workspace",
            root=root,
            project_root=project,
            pins=gate_map,
        )
        assert error is not None, f"R-A: the gate must refuse the pinned upgrade, got {result!r}"
        assert _reason(error) == "pinned", f"R-A: expected pinned, got {_reason(error)!r}"
    finally:
        conn.close()


# -- R-B: tokens_charged counts the augmented prompt ------------------------


def test_ac17_selection_charges_the_prompt_it_actually_sends(tmp_path: Path) -> None:
    """AC-17 / R-B — ``tokens_charged`` is the cost of the augmented prompt.

    R-B: the gate decided on the bare system text while the attempt sent
    system+skill body, so a skill's own ``token_budget`` never saw its own prompt.
    The trace must equal the cost of what the model received, and a body that
    pushes the attempt over the skill budget must be refused ``budget_exceeded``.
    """
    from pydantic import BaseModel

    from app.agents.runtime import AgentRuntime
    from app.extensions import hooks
    from app.llm.adapter import ScriptedLLM
    from app.skills.selection import RunContext

    class _Out(BaseModel):
        ok: bool

    loader = _module("app.extensions.loader")
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    body = "BODY-RB " + "x" * 400
    _install_level(
        root,
        "project",
        _write_package(
            tmp_path / "pkg", skill_id="SK-7", version="1.0.0", prompt=body, token_budget=10_000
        ),
        "SK-7",
    )
    _install_level(
        root,
        "project",
        _write_package(
            tmp_path / "tight",
            skill_id="SK-8",
            version="1.0.0",
            prompt="T" * 600,
            token_budget=50,
        ),
        "SK-8",
    )
    try:
        hooks.activate(loader.load_extensions(root, project_root=project))

        sent_llm = ScriptedLLM(['{"ok": true}'])
        runtime = AgentRuntime(sent_llm, token_budget=10_000)
        runtime.run_step(
            "plan.step",
            system="sys",
            user="user",
            schema=_Out,
            skills=("SK-7",),
            context=RunContext(),
        )
        trace = runtime.selection_traces[-1]
        call = sent_llm.calls[0]
        sent_system = str(call.get("system", ""))
        assert body in sent_system, (
            "R-B control: the selected skill body must reach the model, got "
            f"{sent_system!r}"
        )
        assert trace.tokens_charged == runtime.attempt_charge(
            sent_system, str(call.get("user", "")), call.get("max_tokens")
        ), (
            "R-B: tokens_charged must be the cost of the text actually sent, got "
            f"{trace.tokens_charged} for {sent_system!r}"
        )
        assert trace.tokens_charged > runtime.attempt_charge("sys", "user"), (
            "R-B: the augmented prompt must cost more than the bare system text"
        )

        tight_llm = ScriptedLLM(['{"ok": true}'])
        tight = AgentRuntime(tight_llm, token_budget=10_000)
        tight.run_step(
            "plan.step",
            system="sys",
            user="user",
            schema=_Out,
            skills=("SK-8",),
            context=RunContext(),
        )
        tight_trace = tight.selection_traces[-1]
        assert tight_trace.selected == (), (
            "R-B: a body over the skill budget must not be admitted, got "
            f"{tight_trace.selected!r}"
        )
        assert [item.reason_code for item in tight_trace.rejected] == ["budget_exceeded"], (
            "R-B: the refusal reason must be budget_exceeded, got "
            f"{[item.reason_code for item in tight_trace.rejected]}"
        )
        assert tight_trace.tokens_charged == 0, (
            f"R-B: nothing selected charges nothing, got {tight_trace.tokens_charged}"
        )
    finally:
        hooks.deactivate()


# -- R-E: a removal that fails mid-way still leaves one audit row -----------


def test_ac10_partial_removal_failure_writes_one_audit_row(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """AC-10 / R-E — a half-finished removal is audited once and typed ``io_error``.

    R-E: ``shutil.rmtree`` can raise after the first tree is already gone, leaving
    a partially removed install with no row. The failure must write exactly one
    deny row (``io_error`` + the paths that really went) and must not report the
    tree it could not remove.
    """
    import shutil

    manage = _manage()
    root = tmp_path / "extensions"
    project = tmp_path / "project"
    package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
    installed = _install_through_seam(root, project, package)
    assert _report_of(installed).status == "installed", (
        f"R-E: the setup install must land, got {_report_of(installed)!r}"
    )

    audit = _Audit()
    attempted: list[Path] = []
    real_rmtree = shutil.rmtree

    def flaky_rmtree(target: Any, *args: Any, **kwargs: Any) -> Any:
        attempted.append(Path(target))
        if len(attempted) == 1:
            return real_rmtree(target, *args, **kwargs)
        raise OSError("simulated mid-removal failure")

    monkeypatch.setattr(shutil, "rmtree", flaky_rmtree)

    result, error = _outcome(
        manage.uninstall_skill,
        "SK-9",
        scope="project",
        root=root,
        project_root=project,
        audit=audit,
    )
    assert error is not None, f"R-E: a failed removal must raise, got {result!r}"
    assert _reason(error) == "io_error", f"R-E: expected io_error, got {_reason(error)!r}"
    assert len(attempted) == 2, (
        f"R-E: every declared tree is attempted, got {len(attempted)}: {attempted}"
    )
    assert len(audit.deny) == 1, (
        f"R-E: exactly one deny row, got {[_as_dict(row) for row in audit.rows]}"
    )
    row = _as_dict(audit.deny[0])
    detail = row.get("detail") or {}
    assert detail.get("reason_code") == "io_error", row
    assert detail.get("removed_paths") == [str(attempted[0])], (
        "R-E: the row names what was removed, not the tree that survived, got "
        f"{detail.get('removed_paths')!r}"
    )
    assert detail.get("failed_path") == str(attempted[1]), (
        "R-E: the row must name the tree whose removal raised, got "
        f"{detail.get('failed_path')!r} for {attempted[1]!s}"
    )
    assert detail.get("partial") is True, (
        "R-E: the failed tree may be gone only in part, so the row must say "
        f"partial: true, got {detail.get('partial')!r}"
    )
    assert not attempted[0].exists(), "R-E: the first tree really was removed"
    assert attempted[1].exists(), (
        "R-E: the tree whose removal failed is still there, so no report may claim it"
    )


# -- wave-4: M-019 debt closure — pin layer revisions, S-2..S-4, audit sink --


def test_ac9_two_pin_layers_each_hold_their_own_entry_then_unpin_both(
    tmp_path: Path,
) -> None:
    """AC-9 — a workspace pin, then a project pin, both written through the router.

    The narrower write goes against its own layer's revision, so the project layer
    ends up holding only the entry it was given — never the wider map — and each
    unpin succeeds against the layer it was written to.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "pin-layers.db")
    root = app.state.extensions_root
    try:
        _install_level(
            root,
            "workspace",
            _write_package(tmp_path / "ws10", skill_id="SK-10", version="1.0.0"),
            "SK-10",
        )
        _install_level(
            root,
            "project",
            _write_package(tmp_path / "pr10", skill_id="SK-10", version="2.0.0"),
            "SK-10",
        )
        _install_level(
            root,
            "workspace",
            _write_package(tmp_path / "ws9", skill_id="SK-9", version="1.0.0"),
            "SK-9",
        )
        _install_level(
            root,
            "project",
            _write_package(tmp_path / "pr9", skill_id="SK-9", version="2.0.0"),
            "SK-9",
        )
        with TestClient(app) as client:
            wider = client.put(
                "/skills/SK-10/pin",
                json={"version": "1.0.0", "scope": "workspace", "project_id": "P-1"},
                headers=_headers(),
            )
            assert wider.status_code == 200, wider.text

            narrower = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert narrower.status_code == 200, (
                "AC-9: a project pin after a workspace pin must write against the "
                f"project layer's own revision, got {narrower.status_code} {narrower.text}"
            )

            workspace_layer = app.state.settings.resolve(
                key="skills.pins", scope="workspace", scope_id=_workspace_key(project)
            )
            project_layer = app.state.settings.resolve(
                key="skills.pins", scope="project", scope_id="P-1"
            )
            assert getattr(workspace_layer, "value", None) == {"SK-10": "1.0.0"}, (
                f"AC-9: the workspace layer holds only its own pin, got {workspace_layer!r}"
            )
            assert getattr(project_layer, "value", None) == {"SK-9": "1.0.0"}, (
                "AC-9: the narrower layer holds only its own entry — never the wider "
                f"map — got {project_layer!r}"
            )

            listed = client.get(
                "/skills", params={"project_root": str(project)}, headers=_headers()
            )
            assert listed.status_code == 200, listed.text
            rows = {row.get("skill_id"): row for row in listed.json().get("skills", [])}
            for skill_id in ("SK-10", "SK-9"):
                row = rows.get(skill_id) or {}
                assert row.get("pinned") is True, (
                    f"AC-9: both layers must be readable, {skill_id} reads pinned, got {row!r}"
                )
                assert str(row.get("version")) == "1.0.0", (
                    f"AC-9: {skill_id} must load the 1.0.0 copy its pin selected, got {row!r}"
                )

            released_wide = client.delete(
                "/skills/SK-10/pin",
                params={"scope": "workspace", "project_id": "P-1"},
                headers=_headers(),
            )
            assert released_wide.status_code == 200, (
                f"AC-9: the workspace-layer unpin must succeed, got {released_wide.text}"
            )
            released_narrow = client.delete(
                "/skills/SK-9/pin",
                params={"scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert released_narrow.status_code == 200, (
                f"AC-9: the project-layer unpin must succeed, got {released_narrow.text}"
            )

            assert getattr(
                app.state.settings.resolve(
                    key="skills.pins", scope="workspace", scope_id=_workspace_key(project)
                ),
                "value",
                None,
            ) in (None, {}), "AC-9: the workspace pin is gone after its unpin"
            assert getattr(
                app.state.settings.resolve(
                    key="skills.pins", scope="project", scope_id="P-1"
                ),
                "value",
                None,
            ) in (None, {}), "AC-9: the project pin is gone after its unpin"
    finally:
        conn.close()


def test_ac9_project_pin_governs_preview_and_apply_without_a_project_root(
    tmp_path: Path,
) -> None:
    """AC-9 / S-2 — ``scope: project`` and no ``project_root`` is the session project.

    A project-layer pin must refuse the upgrade gate on that request shape too: the
    map is the one the session's project governs (project + its workspace), not the
    global map a root-less lookup would degrade to.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "s2-gate.db")
    root = app.state.extensions_root
    try:
        v1 = _write_package(tmp_path / "v1", skill_id="SK-9", version="1.0.0")
        v2 = _write_package(
            tmp_path / "v2", skill_id="SK-9", version="2.0.0", files={"assets/notes.md": "v2"}
        )
        _install_level(root, "project", v1, "SK-9")
        with TestClient(app) as client:
            pinned = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert pinned.status_code == 200, pinned.text

            previewed = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(v2), "scope": "project"},
                headers=_headers(),
            )
            assert previewed.status_code == 422, (
                "S-2: a project pin must refuse the preview on a request that names no "
                f"project_root, got {previewed.status_code} {previewed.text}"
            )
            assert previewed.json().get("code") == "pinned", previewed.text

            applied = client.post(
                "/skills/SK-9/upgrade/apply",
                json={"source": str(v2), "scope": "project"},
                headers=_headers(),
            )
            assert applied.status_code == 422, (
                "S-2: a project pin must refuse the apply on a request that names no "
                f"project_root, got {applied.status_code} {applied.text}"
            )
            assert applied.json().get("code") == "pinned", applied.text

            manifest = (root / "project" / "skills" / "SK-9" / "SKILL.json").read_text(
                encoding="utf-8"
            )
            assert "1.0.0" in manifest, "S-2: a refused apply moves no copy"

            released = client.delete(
                "/skills/SK-9/pin",
                params={"scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert released.status_code == 200, released.text
            control = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(v2), "scope": "project"},
                headers=_headers(),
            )
            assert control.status_code == 200, (
                "S-2 control: with the pin gone the same root-less request previews, so "
                f"the 422 above is the pin; got {control.status_code} {control.text}"
            )
    finally:
        conn.close()


def test_ac9_empty_pin_version_is_one_typed_refusal_and_one_deny_row(
    tmp_path: Path,
) -> None:
    """AC-9 / S-3 — the refused pin is still one deny row on the trail (CWE-778)."""
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "s3-version.db")
    sink = _Audit()
    app.state.extensions = SimpleNamespace(audit=sink)
    try:
        with TestClient(app) as client:
            refused = client.put(
                "/skills/SK-9/pin",
                json={"version": "", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert refused.status_code == 422, refused.text
            assert refused.json().get("code") == "invalid_version", refused.text

        deny = [_as_dict(row) for row in sink.deny]
        assert len(deny) == 1, (
            f"S-3: an empty version is exactly one deny row, got {len(deny)}: {deny!r}"
        )
        detail = deny[0].get("detail") or {}
        assert detail.get("reason_code") == "invalid_version", deny[0]
        assert detail.get("operation") == "router_refusal", deny[0]
        stored = app.state.settings.resolve(
            key="skills.pins", scope="project", scope_id="P-1"
        )
        assert getattr(stored, "value", None) in (None, {}), (
            f"S-3: a refused pin must store no pin, got {stored!r}"
        )
    finally:
        conn.close()


def test_ac9_workspace_pin_is_pinned_in_the_inventory_the_gate_refuses(
    tmp_path: Path,
) -> None:
    """AC-9 / S-4 — the workspace inventory reads the layer its own gate refuses on.

    After a workspace-layer pin, ``GET /skills`` scoped to the workspace must report
    ``pinned: true`` for exactly the row a workspace-scope upgrade is refused
    ``pinned`` — the inventory may not answer from a layer the gate never reads, and
    so cannot advertise ``pinned: false`` for a copy the next apply refuses.
    """
    from fastapi.testclient import TestClient

    conn, app, project = _http_app(tmp_path, "s4-inventory.db")
    root = app.state.extensions_root
    try:
        _install_level(
            root,
            "workspace",
            _write_package(tmp_path / "ws9", skill_id="SK-9", version="1.0.0"),
            "SK-9",
        )
        _install_level(
            root,
            "project",
            _write_package(
                tmp_path / "pr9", skill_id="SK-9", version="2.0.0", files={"assets/n.md": "pr"}
            ),
            "SK-9",
        )
        upgrade = _write_package(tmp_path / "v3", skill_id="SK-9", version="3.0.0")
        with TestClient(app) as client:
            pinned = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "workspace", "project_id": "P-1"},
                headers=_headers(),
            )
            assert pinned.status_code == 200, pinned.text

            listed = client.get("/skills", params={"scope": "workspace"}, headers=_headers())
            assert listed.status_code == 200, listed.text
            rows = {row.get("skill_id"): row for row in listed.json().get("skills", [])}
            row = rows.get("SK-9") or {}
            assert row.get("pinned") is True, (
                "S-4: the inventory must read the workspace pin the workspace gate "
                f"refuses on, got {row!r}"
            )
            assert str(row.get("effective_level")) == "workspace", row

            refused = client.post(
                "/skills/SK-9/upgrade/preview",
                json={"source": str(upgrade), "scope": "workspace"},
                headers=_headers(),
            )
            assert refused.status_code == 422, (
                f"S-4: the same request must be refused pinned, got {refused.status_code} "
                f"{refused.text}"
            )
            assert refused.json().get("code") == "pinned", refused.text

            released = client.delete(
                "/skills/SK-9/pin",
                params={"scope": "workspace", "project_id": "P-1"},
                headers=_headers(),
            )
            assert released.status_code == 200, released.text
            control = client.get("/skills", params={"scope": "workspace"}, headers=_headers())
            control_row = {
                item.get("skill_id"): item for item in control.json().get("skills", [])
            }.get("SK-9") or {}
            assert control_row.get("pinned") is False, (
                f"S-4 control: with the pin gone the row reads unpinned, got {control_row!r}"
            )
    finally:
        conn.close()


def test_ac17_a_failing_audit_sink_never_breaks_a_decided_refusal_but_fails_a_write_closed(
    tmp_path: Path,
) -> None:
    """AC-17 — auditing a deny is best-effort; the trail is part of a write.

    A request the router already refused keeps its typed 4xx when the audit store
    raises (the row is not what refuses it), while a write still fails closed: its
    own ``audit_row`` raises and the caller never reads a success.
    """
    from fastapi.testclient import TestClient

    class _RaisingAudit:
        def append(self, *args: Any, **kwargs: Any) -> None:
            raise RuntimeError("audit store is down")

        def append_once(self, *args: Any, **kwargs: Any) -> bool:
            raise RuntimeError("audit store is down")

    conn, app, project = _http_app(tmp_path, "audit-sink.db")
    root = app.state.extensions_root
    app.state.extensions = SimpleNamespace(audit=_RaisingAudit())
    try:
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        other = _write_package(tmp_path / "pkg8", skill_id="SK-8", version="1.0.0")
        with TestClient(app, raise_server_exceptions=False) as client:
            served = client.get(
                "/skills", params={"project_root": str(tmp_path / "nowhere")}, headers=_headers()
            )
            assert served.status_code == 403, (
                "audit: a decided refusal must survive a failing sink, got "
                f"{served.status_code} {served.text}"
            )
            assert served.json().get("code") == "project_root_unregistered", served.text

            empty = client.put(
                "/skills/SK-9/pin",
                json={"version": "", "scope": "project", "project_id": "P-1"},
                headers=_headers(),
            )
            assert empty.status_code == 422, (
                "audit: the invalid_version 422 must survive a failing sink, got "
                f"{empty.status_code} {empty.text}"
            )
            assert empty.json().get("code") == "invalid_version", empty.text

            mismatched = client.post(
                "/skills/install",
                json={
                    "source": str(package),
                    "scope": "project",
                    "project_root": str(project),
                    "expected_sha256": "0" * 64,
                },
                headers=_headers(),
            )
            assert mismatched.status_code >= 500, (
                "audit: a refused install must let the failing audit_row raise (fail "
                f"closed), got {mismatched.status_code} {mismatched.text}"
            )
            assert not (root / "project" / "skills" / "SK-9").exists(), (
                "audit: the refused install leaves no copy behind"
            )

            written = client.post(
                "/skills/install",
                json={
                    "source": str(other),
                    "scope": "project",
                    "project_root": str(project),
                },
                headers=_headers(),
            )
            assert written.status_code >= 500, (
                "audit: a write request must never report success while its audit row "
                f"cannot be written, got {written.status_code} {written.text}"
            )
    finally:
        conn.close()


# -- R-D: the six-value writer, not a permissive fake sink -------------------


def test_ac17_a_skills_verb_writes_through_the_real_plugin_audit_writer(
    tmp_path: Path,
) -> None:
    """R-D — the cadence oracle counted rows against a permissive fake sink.

    ``plugin_audit.event`` admits exactly six values, so a `/skills` write cannot
    carry its own operation name there; the shipped writer lands the row as
    ``loaded`` with the operation in ``decision``. This oracle drives the real
    ``PluginAuditWriter`` over a migrated database, which the fake sink never did.
    """
    from fastapi.testclient import TestClient

    from app.extensions.audit import PluginAuditWriter
    from app.repository.repository import Repository

    conn, app, project = _http_app(tmp_path, "real-writer.db")
    try:
        app.state.extensions = SimpleNamespace(
            audit=PluginAuditWriter(Repository(conn).write_tx)
        )
        package = _write_package(tmp_path / "pkg", skill_id="SK-9", version="1.0.0")
        with TestClient(app) as client:
            installed = client.post(
                "/skills/install",
                json={"source": str(package), "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert installed.status_code == 200, installed.text
            pinned = client.put(
                "/skills/SK-9/pin",
                json={"version": "1.0.0", "scope": "project", "project_root": str(project)},
                headers=_headers(),
            )
            assert pinned.status_code == 200, pinned.text
        rows = conn.execute(
            "select event, decision, kind, plugin_id from plugin_audit order by seq"
        ).fetchall()
        assert len(rows) == 2, (
            f"R-D: install and pin are two audited writes, got {len(rows)} rows"
        )
        assert {row[0] for row in rows} == {"loaded"}, (
            "R-D: a /skills write must land as a CHECK-legal 'loaded' event, got "
            f"{[row[0] for row in rows]}"
        )
        assert {row[1] for row in rows} == {"allow"} and all(
            row[2] == "skill" and row[3] == "SK-9" for row in rows
        ), (
            "R-D: the real writer keeps kind/id and the allow decision, got "
            f"{[tuple(row) for row in rows]}"
        )
    finally:
        conn.close()
