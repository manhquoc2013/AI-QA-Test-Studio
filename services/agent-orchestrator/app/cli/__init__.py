"""Headless CI entrypoint (M-026 / F-089): ``qa-studio campaign run``.

The console script registered in ``pyproject.toml`` (``qa-studio = "app.cli:main"``)
and ``python -m app.cli`` both reach :func:`app.cli.campaign_run.main`.
"""
from __future__ import annotations

from app.cli.campaign_run import main

__all__ = ["main"]
