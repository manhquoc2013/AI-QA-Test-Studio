"""Role catalog (M-028 / F-094): the one source of agent-role metadata.

Every role-shaped fact lives here once — the five roles (same order as the
``models.bindings`` map), which of them actually call an LLM, each role's tier
(0 = deterministic, 1..4 = model tier, M-028/F-125), its MCP policy role, its
default prompt id/version, and the single declared alias (``browser_coder`` ->
``optimizer``, ADR-017). ``app.models.bindings``, ``app.llm.factory``,
``app.mcp.policy``, ``app.mcp.runtime`` and the ``GET /agents/roles`` route all
read this module, so there is no second role table to drift.

The tier resolver (:func:`adjusted_tier`, :func:`effective_tier`) reuses the
pure M-017 complexity scorer (``app.agents.complexity``, stdlib-only leaf): no
network, no database, no clock, no environment, no I/O — same input, same tier.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.agents import complexity


@dataclass(frozen=True)
class RoleCatalogEntry:
    """One role's static metadata (defaults; a profile may override prompt refs)."""

    role: str
    uses_llm: bool
    mcp_policy_role: str
    prompt_id: str | None = None
    prompt_version: str | None = None
    #: Trailing additive field (F-125): 0 = deterministic, 1..4 = model tier.
    tier: int = 0


#: Fixed order — identical to ``models.bindings`` and the role vocabulary the
#: shipped wire surfaces publish. A deterministic role carries no prompt ref.
CATALOG: tuple[RoleCatalogEntry, ...] = (
    RoleCatalogEntry("test_architect", True, "test_architect", "test_architect", "1", tier=2),
    RoleCatalogEntry("analyzer", False, "analyzer", tier=0),
    RoleCatalogEntry("optimizer", True, "optimizer", "optimizer", "1", tier=3),
    RoleCatalogEntry("runner_healer", False, "runner_healer", tier=4),
    RoleCatalogEntry("orchestrator", False, "orchestrator", tier=1),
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


# -- F-125: role tiers & effective-tier resolver --------------------------------

#: Level -> tier offset (OD-2 default; ``[CẦN BỔ SUNG: official mapping]``).
TIER_OFFSETS: dict[str, int] = {"minimal": -1, "low": 0, "medium": 0, "high": 1}

MIN_LLM_TIER = 1
MAX_TIER = 4


def tier_for_role(role: object) -> int | None:
    """Catalog tier of a role or declared alias; ``None`` for an unknown role."""
    canonical = normalize_role(role)
    if canonical is None:
        return None
    return _BY_ROLE[canonical].tier


def adjusted_tier(base_tier: int, level: str | None) -> int:
    """Clamp ``base_tier`` to 1..4, apply the level offset, clamp again."""
    raw = base_tier if isinstance(base_tier, int) and not isinstance(base_tier, bool) else MIN_LLM_TIER
    base = max(MIN_LLM_TIER, min(MAX_TIER, raw))
    offset = TIER_OFFSETS.get(level, 0) if isinstance(level, str) else 0
    return max(MIN_LLM_TIER, min(MAX_TIER, base + offset))


def effective_tier(
    role: object,
    *,
    signals: complexity.TaskSignals | None = None,
    level: str | None = None,
    pinned_tier: object = None,
) -> int | None:
    """Effective tier of ``role`` for the model router (pure, deterministic).

    Unknown role -> ``None``. A deterministic role (``uses_llm=False``) keeps
    its catalog tier, ignoring signals/level/pin. An LLM role with a valid
    pinned tier (int 1..4, not bool) returns it unchanged; otherwise the catalog
    tier is adjusted by the explicit level, else by the M-017 band of
    ``signals``, else left at the catalog tier.
    """
    canonical = normalize_role(role)
    if canonical is None:
        return None
    item = _BY_ROLE[canonical]
    if not item.uses_llm:
        return item.tier
    if (
        isinstance(pinned_tier, int)
        and not isinstance(pinned_tier, bool)
        and MIN_LLM_TIER <= pinned_tier <= MAX_TIER
    ):
        return pinned_tier
    chosen = level if isinstance(level, str) and level in complexity.LEVELS else None
    if chosen is None and signals is not None:
        chosen = complexity.level_for_score(complexity.score(signals))
    if chosen is None:
        return item.tier
    return adjusted_tier(item.tier, chosen)
