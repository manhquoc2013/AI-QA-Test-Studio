"""Flat import name for the rule gate (C6).

The gate itself lives in the ``app.extensions.rules`` package (``engine`` +
``pattern``). The acceptance oracles import ``app.extensions.rule_engine``, so
this module is the single alias: one implementation, two import paths, no
second copy of the scanning logic to drift.
"""
from __future__ import annotations

from .rules import (
    BLOCK,
    MAX_FINDINGS,
    WARN,
    Finding,
    RuleBlocked,
    RuleEngine,
    UnsafePattern,
    compile_pattern,
)

__all__ = [
    "BLOCK",
    "Finding",
    "MAX_FINDINGS",
    "RuleBlocked",
    "RuleEngine",
    "UnsafePattern",
    "WARN",
    "compile_pattern",
]
