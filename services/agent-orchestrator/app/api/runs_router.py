"""Workbench data routes (M-020/F-070, F-071): projects, cases, runs, evidence.

Five routes over the store the workbench reads, mounted once in
``app.api.server`` behind ``_require_settings_token`` (TM-1), so an anonymous
call is a 401 before any statement runs. Every refusal speaks the
``settings_router`` vocabulary: an ``HTTPException`` whose ``detail`` is a dict
carrying ``code`` (plus ``field``/``expected``, or the id that was not found).

Reads use the caller's connection and are never queued; the one write
(``POST /projects``) goes through ``Repository.create_project`` — the
single-writer queue (§13), the same seam ``GET /projects`` already reads.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["workbench"])

#: One evidence listing is bounded: a wedged runner can leave a directory no
#: screen can show, and the read happens on the request thread.
MAX_EVIDENCE_ENTRIES = 1000

#: Same kind names the evidence bundle uses (``V2_KINDS``) plus the two formats
#: a run directory also carries — the manifest and the a11y/report snapshots.
_KIND_BY_SUFFIX: dict[str, str] = {
    ".png": "screenshot",
    ".jpg": "screenshot",
    ".jpeg": "screenshot",
    ".webp": "screenshot",
    ".gif": "screenshot",
    ".webm": "video",
    ".mp4": "video",
    ".zip": "trace",
    ".log": "log",
    ".txt": "log",
    ".html": "report",
    ".json": "json",
}


async def create_project(request: Request) -> JSONResponse:
    """``POST /projects`` — trim the name, insert, answer 201 with ``{id, name}``.

    The body is the F-071 create dialog: a required ``name`` and three optional
    targets. The response is the *same* item shape ``GET /projects`` returns, so
    the switcher appends it without a second read.
    """
    body = await _body(request)
    name = body.get("name")
    if not isinstance(name, str) or not name.strip():
        raise _invalid("name", "non-empty string")
    optional: dict[str, Any] = {}
    for field in ("target_url", "target_framework", "workspace_path"):
        value = body.get(field)
        if value is not None and not isinstance(value, str):
            raise _invalid(field, "string or null")
        optional[field] = value.strip() if isinstance(value, str) else value
    try:
        created = request.app.state.repository.create_project(
            name=name.strip(), **optional
        )
    except ValueError as exc:  # repository refuses what the edge already checked
        raise _invalid("name", "non-empty string") from exc
    return JSONResponse(
        status_code=201,
        content={"id": created["project_id"], "name": created["name"]},
    )


def list_project_test_cases(project_id: str, request: Request) -> dict[str, Any]:
    """``GET /projects/{id}/test-cases`` — flat cases of one project.

    Rows keep the repository's case vocabulary (``_CASE_KEYS``); ``payload_json``
    stays the stored text so the reader, not this route, decodes a payload.
    """
    repository = request.app.state.repository
    _require_project(repository, project_id)
    return {"items": repository.list_project_test_cases(project_id)}


def list_project_runs(project_id: str, request: Request) -> dict[str, Any]:
    """``GET /projects/{id}/runs`` — the campaign-aware runs of one project."""
    repository = request.app.state.repository
    _require_project(repository, project_id)
    return {"items": repository.list_project_case_runs(project_id)}


def get_run(run_id: str, request: Request) -> dict[str, Any]:
    """``GET /runs/{id}`` — one execution run, 404 when the id is unknown."""
    run = request.app.state.repository.get_execution_run(run_id)
    if not run:
        raise _not_found(run_id=run_id)
    return run


def list_run_evidence(run_id: str, request: Request) -> dict[str, Any]:
    """``GET /runs/{id}/evidence`` — the files under the run's ``evidence_dir``.

    Read-only directory listing: nothing is opened for writing, a symlink whose
    resolved target leaves the run directory is skipped rather than followed,
    and a run with no directory yet answers an empty list (a run that has not
    written evidence is not an error).
    """
    run = request.app.state.repository.get_execution_run(run_id)
    if not run:
        raise _not_found(run_id=run_id)
    return {"items": _evidence_entries(run.get("evidence_dir"))}


def _require_project(repository: Any, project_id: str) -> None:
    """A list under an unknown project is a 404, not an empty list."""
    if not repository.get_project(project_id):
        raise _not_found(project_id=project_id)


def _evidence_entries(evidence_dir: Any) -> list[dict[str, Any]]:
    """Files under ``evidence_dir``, bounded and confined to that directory.

    A hand-rolled walk, not ``os.walk(followlinks=False)``: on Windows a
    directory *junction* (and a mount point) is a reparse point the OS reports
    as a plain directory, so ``os.walk`` would descend through it and list what
    lies outside the run. Every entry is resolved first and a target that does
    not stay under the run directory is skipped; ``seen`` keeps a link that
    points back inside from being walked twice.
    """
    if not isinstance(evidence_dir, str) or not evidence_dir.strip():
        return []
    try:
        root = Path(evidence_dir).resolve()
    except OSError:  # pragma: no cover - a path the OS refuses to resolve
        return []
    if not root.is_dir():
        return []
    entries: list[dict[str, Any]] = []
    pending = [root]
    seen = {str(root)}
    while pending:
        directory = pending.pop()
        try:
            scanned = sorted(os.scandir(directory), key=lambda entry: entry.name)
        except OSError:  # a directory that vanished or is unreadable
            continue
        for entry in scanned:
            try:
                target = Path(entry.path).resolve()
            except OSError:  # pragma: no cover - broken link or refused path
                continue
            if not _inside(target, root):
                continue
            if target.is_dir():
                key = str(target)
                if key not in seen:
                    seen.add(key)
                    pending.append(target)
                continue
            try:
                stat = target.stat()
            except OSError:  # vanished between listing and stat
                continue
            entries.append(
                {
                    "name": entry.name,
                    "kind": _KIND_BY_SUFFIX.get(Path(entry.name).suffix.lower(), "file"),
                    "path": Path(entry.path).relative_to(root).as_posix(),
                    "size_bytes": stat.st_size,
                    "created_at": _iso(stat.st_mtime),
                }
            )
            if len(entries) >= MAX_EVIDENCE_ENTRIES:
                return entries
    entries.sort(key=lambda entry: entry["path"])
    return entries


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _invalid(field: str, expected: str) -> HTTPException:
    return HTTPException(
        status_code=422, detail={"code": "invalid_type", "field": field, "expected": expected}
    )


def _not_found(**detail: Any) -> HTTPException:
    return HTTPException(status_code=404, detail={"code": "not_found", **detail})


async def _body(request: Request) -> dict[str, Any]:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_body", "field": "body", "expected": "json object"},
        ) from None
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_body", "field": "body", "expected": "json object"},
        )
    return payload


router.add_api_route("/projects", create_project, methods=["POST"], status_code=201)
router.add_api_route(
    "/projects/{project_id}/test-cases", list_project_test_cases, methods=["GET"]
)
router.add_api_route("/projects/{project_id}/runs", list_project_runs, methods=["GET"])
router.add_api_route("/runs/{run_id}", get_run, methods=["GET"])
router.add_api_route("/runs/{run_id}/evidence", list_run_evidence, methods=["GET"])
