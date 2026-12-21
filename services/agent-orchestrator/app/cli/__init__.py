"""Headless CI entrypoint (M-026 / F-089, M-030 / F-099): ``qa-studio`` verbs.

The console script registered in ``pyproject.toml`` (``qa-studio = "app.cli:main"``)
and ``python -m app.cli`` reach :func:`main`. ``campaign ...`` routes to
:func:`app.cli.campaign_run.main`; ``eval ...`` routes to
:func:`app.cli.eval_run.main`.
"""
from __future__ import annotations

import sys
from typing import Sequence

from app.cli.campaign_run import main as _campaign_main
from app.cli.eval_run import main as _eval_main
from app.cli.maintenance_run import main as _maintenance_main


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "eval":
        return _eval_main(args[1:])
    if args and args[0] == "maintenance":
        return _maintenance_main(args[1:])
    return _campaign_main(args)


__all__ = ["main"]
