"""The ``/models`` subtree (M-016): providers, the connection probe, bindings.

One parent router so ``app.api.server`` attaches the token gate once
(``include_router(..., dependencies=[...])``) and every child path — present and
future — is refused with 401 before a statement runs (TM-1, BR-F056-7).

M-034 / F-113: ``/models/recommendations`` lives in ``recommendations_router``
and is mounted by ``app.api.server`` only when the ``models.recommend.*`` keys
are in the settings catalog (a catalog without them keeps the route absent).
"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.model_bindings_router import router as bindings_router
from app.api.model_providers_router import router as providers_router
from app.api.model_test_router import router as test_router
from app.api.recommendations_router import router as recommendations_router

router = APIRouter(prefix="/models", tags=["models"])
router.include_router(providers_router)
router.include_router(test_router)
router.include_router(bindings_router)

__all__ = ["recommendations_router", "router"]
