"""QA acceptance seam for M-002: re-exports the SOP models.

Canonical implementation lives in app.schemas.sop_models (brief contract); the
QA oracle pins `app.models.sop` — seam mismatch reported in
dev/05-dev-w1-core-storage.md.
"""
from app.schemas.sop_models import (  # noqa: F401
    AutomationRef,
    Scenario,
    SopArtifact,
    Story,
    TestCase,
    TestStep,
)

__all__ = ["AutomationRef", "SopArtifact", "Story", "Scenario", "TestCase", "TestStep"]
