"""Flat import name for the skill gate (C7).

The gate itself lives in the ``app.extensions.skills`` package. The acceptance
oracles import ``app.extensions.skill_registry``, so this module is the single
alias: one implementation, two import paths, no second copy of the budget or
``requires.mcp`` logic to drift.
"""
from __future__ import annotations

from .skills import (
    BUDGET_EXCEEDED,
    HEALTHY,
    MCP_NOT_HEALTHY,
    UNKNOWN_SKILL,
    PreparedSkills,
    SkillRegistry,
    SkillUnavailable,
)

__all__ = [
    "BUDGET_EXCEEDED",
    "HEALTHY",
    "MCP_NOT_HEALTHY",
    "PreparedSkills",
    "SkillRegistry",
    "SkillUnavailable",
    "UNKNOWN_SKILL",
]
