"""QA acceptance seam for M-002: re-exports Repository.

Canonical implementation lives in app.repository.repository (brief contract);
the QA oracle pins `app.repository.repo` — seam mismatch reported in
dev/05-dev-w1-core-storage.md.
"""
from app.repository.repository import Repository, SaveSummary  # noqa: F401

__all__ = ["Repository", "SaveSummary"]
