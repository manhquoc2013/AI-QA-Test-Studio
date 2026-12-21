"""Metadata-only skill catalog route (M-027 / F-091 AC-1, AC-5).

``GET /skills/catalog`` is tier 1 of progressive disclosure: it lists the
builtin skill pack plus any ``mappings/*.json`` metadata pack (OD-2) as
metadata only — id, name, description, version, token_budget, when, requires.
No ``prompt``/``instructions`` body ever leaves this route, and an executable
field in a mapping entry is refused with the typed ``ManifestInvalid``
(``schema_invalid``) instead of being loaded (D-05, AC-3).

The route is mounted in ``app.api.server`` behind the same bearer-token
dependency as every other router, so an unauthenticated caller never reaches
the loader.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.extensions.loader import MAX_MANIFEST_BYTES, _read_manifest_bytes
from app.extensions.manifest import (
    ManifestInvalid,
    SkillManifest,
    parse_manifest,
    parse_skill_metadata,
)
from app.skills.selection import CatalogEntry, catalog_metadata

router = APIRouter(tags=["skills"])

#: The skill pack this build ships (F-049), read-only at request time.
BUILTIN_SKILLS_DIR = (
    Path(__file__).resolve().parents[1] / "extensions" / "builtin" / "skills"
)
#: Optional override for the metadata mapping pack (OD-2).
MAPPINGS_ENV = "QA_SKILL_MAPPINGS_DIR"


def _default_mappings_dir(request: Request) -> Path:
    configured = os.environ.get(MAPPINGS_ENV)
    if configured:
        return Path(configured).expanduser()
    explicit = getattr(request.app.state, "skill_mappings_dir", None)
    if explicit is not None:
        return Path(explicit)
    root = getattr(request.app.state, "extensions_root", None)
    if root is not None:
        return Path(root) / "mappings"
    from app.extensions.hooks import extensions_root

    return Path(extensions_root()) / "mappings"


def _builtin_entries(directory: Path) -> list[CatalogEntry]:
    if not directory.is_dir():
        return []
    entries: list[CatalogEntry] = []
    for path in sorted(directory.glob("*.json")):
        try:
            manifest = parse_manifest(_read_manifest_bytes(path), suffix=path.suffix)
        except (OSError, ManifestInvalid):
            continue
        if isinstance(manifest, SkillManifest):
            entries.append(CatalogEntry.from_manifest(manifest))
    return entries


def _mapping_entries(directory: Path) -> list[CatalogEntry]:
    """Read a metadata mapping pack; a refusal propagates as ``ManifestInvalid``."""
    if not directory.is_dir():
        return []
    entries: list[CatalogEntry] = []
    for path in sorted(directory.glob("*.json")):
        try:
            raw = _read_manifest_bytes(path)
        except ManifestInvalid:
            raise
        except OSError:
            raise ManifestInvalid(
                "malformed_json", f"mapping {path.name} is not valid JSON"
            ) from None
        if len(raw) > MAX_MANIFEST_BYTES:
            raise ManifestInvalid(
                "file_too_large",
                f"mapping {path.name} exceeds the {MAX_MANIFEST_BYTES}-byte ceiling",
            )
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ManifestInvalid(
                "malformed_json", f"mapping {path.name} is not valid JSON"
            ) from None
        if isinstance(payload, dict) and "skills" in payload:
            items = payload.get("skills")
        elif isinstance(payload, list):
            items = payload
        else:
            items = [payload]
        if not isinstance(items, list):
            raise ManifestInvalid("schema_invalid", "mapping skills must be a list")
        for item in items:
            entries.append(CatalogEntry.from_manifest(parse_skill_metadata(item)))
    return entries


def load_catalog_entries(
    *,
    builtin_dir: Path | None = None,
    mappings_dir: Path | None = None,
) -> tuple[CatalogEntry, ...]:
    """Merge the builtin skill pack with the mappings pack, sorted by id."""
    merged: dict[str, CatalogEntry] = {}
    for entry in _builtin_entries(builtin_dir or BUILTIN_SKILLS_DIR):
        merged.setdefault(entry.id, entry)
    builtin_ids = set(merged)
    if mappings_dir is not None:
        for entry in _mapping_entries(mappings_dir):
            if entry.id in builtin_ids:
                raise ManifestInvalid(
                    "schema_invalid",
                    f"mapping skill id {entry.id!r} collides with a builtin skill",
                )
            merged[entry.id] = entry
    return tuple(sorted(merged.values(), key=lambda entry: entry.id))


async def skills_catalog(request: Request) -> dict[str, Any]:
    """``GET /skills/catalog`` — metadata rows only, never a skill body."""
    configured = getattr(request.app.state, "skills_builtin_dir", None)
    builtin_dir = Path(configured) if configured is not None else BUILTIN_SKILLS_DIR
    try:
        entries = load_catalog_entries(
            builtin_dir=builtin_dir,
            mappings_dir=_default_mappings_dir(request),
        )
    except ManifestInvalid as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "manifest_invalid",
                "reason_code": exc.reason_code,
                "detail": exc.detail,
            },
        ) from None
    return {"skills": catalog_metadata(entries)}


router.add_api_route("/skills/catalog", skills_catalog, methods=["GET"])
