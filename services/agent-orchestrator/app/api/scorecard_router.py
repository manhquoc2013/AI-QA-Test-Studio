"""Campaign scorecard route (M-030 / F-100): ``GET /campaigns/{id}/scorecard``.

Mounted behind the single loopback token gate in ``app.api.server``
(SEC-M030-01): an anonymous call is a 401 before any statement. The route
recomputes the deterministic scorecard, upserts exactly one row and returns it.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.campaigns.scorecard import CampaignNotFound, compute_scorecard, store_scorecard

router = APIRouter(tags=["scorecards"])


def _connection(request: Request) -> Any:
    state = request.app.state
    connection = getattr(state, "connection", None)
    if connection is None:
        repository = getattr(state, "repository", None)
        connection = getattr(repository, "_conn", None)
    if connection is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no database connection"},
        )
    return connection


@router.get("/campaigns/{campaign_id}/scorecard")
def campaign_scorecard(campaign_id: str, request: Request) -> dict[str, Any]:
    """Recompute, upsert and return the campaign's work-quality scorecard."""
    state = request.app.state
    connection = _connection(request)
    repository = getattr(state, "repository", None)
    try:
        summary = compute_scorecard(connection, campaign_id)
    except CampaignNotFound:
        raise HTTPException(
            status_code=404,
            detail={"code": "campaign_not_found", "campaign_id": campaign_id},
        ) from None
    if repository is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no repository configured"},
        )
    return store_scorecard(repository, campaign_id, summary)
