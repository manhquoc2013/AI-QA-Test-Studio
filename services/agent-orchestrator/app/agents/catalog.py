"""Role catalog (M-028 / F-094): the one source of agent-role metadata.

Every role-shaped fact lives here once — the five roles (same order as the
``models.bindings`` map), which of them actually call an LLM, each role's MCP
policy role, its default prompt id/version, and the single declared alias
(``browser_coder`` -> ``optimizer``, ADR-017). ``app.models.bindings``,
``app.llm.factory``, ``app.mcp.policy``, ``app.mcp.runtime`` and the
``GET /agents/roles`` route all read this module, so there is no second role
table to drift.

Stdlib only: a leaf any layer may import.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RoleCatalogEntry:
    """One role's static metadata (defaults; a profile may override prompt refs)."""

    role: str
    uses_llm: bool
    mcp_policy_role: str
    prompt_id: str | None = None
    prompt_version: str | None = None


#: Fixed order — identical to ``models.bindings`` and the role vocabulary the
#: shipped wire surfaces publish. A deterministic role carries no prompt ref.
CATALOG: tuple[RoleCatalogEntry, ...] = (
    RoleCatalogEntry("test_architect", True, "test_architect", "test_architect", "1"),
    RoleCatalogEntry("analyzer", False, "analyzer"),
    RoleCatalogEntry("optimizer", True, "optimizer", "optimizer", "1"),
    RoleCatalogEntry("runner_healer", False, "runner_healer"),
    RoleCatalogEntry("orchestrator", False, "orchestrator"),
)

ROLES: tuple[str, ...] = tuple(entry.role for entry in CATALOG)
LLM_ROLES: tuple[str, ...] = tuple(entry.role for entry in CATALOG if entry.uses_llm)

#: The only role alias in the product: the legacy ``browser_coder`` spelling
#: resolves to the canonical catalog role ``optimizer``.
ROLE_ALIASES: dict[str, str] = {"browser_coder": "optimizer"}

_BY_ROLE: dict[str, RoleCatalogEntry] = {entry.role: entry for entry in CATALOG}


def normalize_role(role: object) -> str | None:
    """Canonical role name for a catalog role or declared alias, else ``None``."""
    if not isinstance(role, str):
        return None
    if role in _BY_ROLE:
        return role
    alias = ROLE_ALIASES.get(role)
    if alias is not None and alias in _BY_ROLE:
        return alias
    return None


def is_known_role(role: object) -> bool:
    """True for a catalog role or a declared alias; every other name is unknown."""
    return normalize_role(role) is not None


def entry(role: str) -> RoleCatalogEntry:
    """The catalog entry of a canonical role or alias (``KeyError`` otherwise)."""
    canonical = normalize_role(role)
    if canonical is None:
        raise KeyError(role)
    return _BY_ROLE[canonical]


def default_prompt_id(role: str) -> str | None:
    """Default prompt id of a role; ``None`` for a deterministic role."""
    return entry(role).prompt_id


def mcp_policy_role(role: str) -> str | None:
    """Catalog default MCP policy role of a role (``None`` when unknown)."""
    canonical = normalize_role(role)
    if canonical is None:
        return None
    return _BY_ROLE[canonical].mcp_policy_role
