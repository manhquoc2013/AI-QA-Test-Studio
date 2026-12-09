"""Rule gate package (C6): the engine plus the pattern policy it compiles with.

Consumers import ``RuleEngine``/``Finding``/``RuleBlocked`` from here, or from
``app.extensions.rule_engine`` (the flat name the acceptance oracles use).
"""
from __future__ import annotations

from .engine import BLOCK, MAX_FINDINGS, WARN, Finding, RuleBlocked, RuleEngine
from .pattern import MAX_FILE_BYTES, MAX_LINE_CHARS, UnsafePattern, compile_pattern

__all__ = [
    "BLOCK",
    "Finding",
    "MAX_FILE_BYTES",
    "MAX_FINDINGS",
    "MAX_LINE_CHARS",
    "RuleBlocked",
    "RuleEngine",
    "UnsafePattern",
    "WARN",
    "compile_pattern",
]
