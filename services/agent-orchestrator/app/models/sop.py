"""QA acceptance seam for M-002: re-exports the SOP models.

Canonical implementation lives in app.schemas.sop_models (brief contract); the
QA oracle pins `app.models.sop`, which re-exports the same models
(see dev/05-dev-w1-F-106-suite-storage-v9.md).
"""
from app.schemas.sop_models import (  # noqa: F401
    AutomationRef,
    Scenario,
    SuiteCase,
    SopArtifact,
    Story,
    TestCase,
    TestSuite,
    TestStep,
)

__all__ = [
    "AutomationRef",
    "SopArtifact",
    "Story",
    "Scenario",
    "TestCase",
    "TestStep",
    "TestSuite",
    "SuiteCase",
]
