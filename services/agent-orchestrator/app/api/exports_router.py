"""Test-document export route (M-033 / F-110, OD-3).

``GET /projects/{project_id}/exports/{format}`` returns the ISO 29119 test
document in ``md|docx|pdf|xlsx``. Mounted behind ``_require_settings_token``
in ``app.api.server``; the handler itself is read-only (no DB write, no file
written). Guard order: token (at mount) -> project 404 ``not_found`` ->
format 422 ``invalid_format``.
"""
from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from app.api.runs_router import _not_found
from app.export import CONTENT_TYPES, EXTENSIONS, FORMATS, render_document
from app.export.document import build_document

router = APIRouter(tags=["export"])

_MEDIA_TYPES: dict[str, str] = {
    **CONTENT_TYPES,
    "md": "text/markdown; charset=utf-8",
}


def _project_slug(project_id: str) -> str:
    """ASCII filename slug; Starlette header values must be latin-1 encodable."""
    cleaned = "".join(
        ch if (ch.isascii() and (ch.isalnum() or ch in "-_")) else "-"
        for ch in str(project_id)
    )
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    cleaned = cleaned.strip("-_")
    return cleaned or "project"


def _invalid_format() -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={
            "code": "invalid_format",
            "field": "format",
            "allowed": list(FORMATS),
        },
    )


@router.get("/projects/{project_id}/exports/{format}")
def export_project(project_id: str, format: str, request: Request) -> Response:
    """Render one format from one shared document; read-only, typed errors."""
    state = request.app.state
    if not state.repository.get_project(project_id):
        raise _not_found(project_id=project_id)
    fmt = format
    if fmt not in FORMATS:
        raise _invalid_format()
    document = build_document(state.repository, project_id)
    if document is None:
        raise _not_found(project_id=project_id)
    payload = render_document(document, fmt)
    filename = f"{_project_slug(project_id)}-test-document{EXTENSIONS[fmt]}"
    disposition = (
        f'attachment; filename="{filename}"; '
        f"filename*=UTF-8''{quote(filename, safe='')}"
    )
    return Response(
        content=payload,
        media_type=_MEDIA_TYPES[fmt],
        headers={"Content-Disposition": disposition},
    )
