"""M-027 / F-091 security residual regression tests (S-01, S-02).

Closure evidence for the two Low findings in
``docs/modules/M-027-skill-catalog-diagrams/issues/RESIDUAL-p7-debt.md``:

* S-01 — the catalog loader reads builtin and mapping manifests through
  ``app.extensions.loader._read_manifest_bytes`` (64 KiB ceiling, symlink
  refusal): a symlinked mapping is 422 ``manifest_invalid`` / ``symlink_manifest``
  and a mapping over ``MAX_MANIFEST_BYTES`` is 422 ``manifest_invalid`` /
  ``file_too_large``.
* S-02 — a mapping entry whose id equals a builtin skill id is refused 422
  ``manifest_invalid`` / ``schema_invalid`` instead of replacing builtin metadata.
"""
from __future__ import annotations

import json
import os
import stat
import types
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api import skills_catalog_router
from app.api.server import create_app
from app.extensions import loader as extension_loader
from app.extensions.manifest import MAX_MANIFEST_BYTES
from app.storage import open_connection

BUILTIN_SKILL_ID = "S-EVIDENCE-FIRST"


# -- helpers (mirroring tests/test/test_skill_catalog_budget.py) --------------


def _client() -> TestClient:
    return TestClient(create_app(connection=open_connection(":memory:"), token="s3cret"))


def _auth() -> dict[str, str]:
    return {"Authorization": "Bearer s3cret"}


def _mapping_entry(skill_id: str, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": skill_id,
        "name": f"Mapped skill {skill_id}",
        "description": "Mapping pack metadata entry.",
        "version": "1.0.0",
        "token_budget": 100,
    }
    payload.update(overrides)
    return payload


def _write_mapping(directory: Any, name: str, content: Any) -> Any:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(content, encoding="utf-8")
    return path


def _assert_refused(response: Any, reason_code: str) -> None:
    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert detail["code"] == "manifest_invalid", detail
    assert detail["reason_code"] == reason_code, detail


# --------------------------------------------------------------------------- S-01: symlink


def test_f091_s01_symlinked_mapping_is_refused_422_symlink_manifest(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-027 S-01: a symlinked mapping JSON is never read; route refuses symlink_manifest."""
    real_dir = tmp_path / "real-mappings"
    target = _write_mapping(
        real_dir, "linked.json", json.dumps([_mapping_entry("S-LINKED")])
    )
    mappings = tmp_path / "mappings"
    mappings.mkdir()
    link = mappings / "linked.json"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        # win32 without symlink privilege: keep a real file at the mapping path
        # and report it as a link through the loader's lstat seam, like
        # tests/test/test_ext_hardening.py.
        link.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
        real_lstat = extension_loader._lstat
        key = os.path.normcase(os.fspath(link))
        link_info = types.SimpleNamespace(st_mode=stat.S_IFLNK | 0o777, st_size=0)

        def fake_lstat(path: Any) -> Any:
            if os.path.normcase(os.fspath(path)) == key:
                return link_info
            return real_lstat(path)

        monkeypatch.setattr(extension_loader, "_lstat", fake_lstat)

    monkeypatch.setenv(skills_catalog_router.MAPPINGS_ENV, str(mappings))
    response = _client().get("/skills/catalog", headers=_auth())

    _assert_refused(response, "symlink_manifest")


# --------------------------------------------------------------------------- S-01: size


def test_f091_s01_mapping_over_max_manifest_bytes_is_refused_422_file_too_large(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-027 S-01: a mapping over MAX_MANIFEST_BYTES is refused before parse."""
    mappings = tmp_path / "big-mappings"
    oversized = _mapping_entry(
        "S-OVERSIZED", description="x" * (MAX_MANIFEST_BYTES + 64)
    )
    path = _write_mapping(mappings, "oversized.json", json.dumps(oversized))
    assert path.stat().st_size > MAX_MANIFEST_BYTES

    monkeypatch.setenv(skills_catalog_router.MAPPINGS_ENV, str(mappings))
    response = _client().get("/skills/catalog", headers=_auth())

    _assert_refused(response, "file_too_large")


# --------------------------------------------------------------------------- S-02: collision


def test_f091_s02_mapping_id_colliding_with_builtin_is_refused_422_schema_invalid(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-027 S-02: a mapping id that equals a builtin skill id cannot replace it."""
    builtin_ids = {entry.id for entry in skills_catalog_router.load_catalog_entries()}
    assert BUILTIN_SKILL_ID in builtin_ids, "fixture must name a shipped builtin skill id"

    mappings = tmp_path / "colliding-mappings"
    _write_mapping(
        mappings,
        "collide.json",
        json.dumps([_mapping_entry(BUILTIN_SKILL_ID, name="Hijacked builtin skill")]),
    )

    monkeypatch.setenv(skills_catalog_router.MAPPINGS_ENV, str(mappings))
    response = _client().get("/skills/catalog", headers=_auth())

    _assert_refused(response, "schema_invalid")
