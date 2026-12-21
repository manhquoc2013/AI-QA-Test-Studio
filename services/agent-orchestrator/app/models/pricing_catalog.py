"""Model pricing & capability catalog (M-029 / F-097): code-owned, read-only.

No network, no file and no database: the catalog is a code artifact, so a cost
answer never depends on a remote table and an unknown model is an explicit
``None`` instead of a guessed price. Prices are USD per 1M tokens; the entries
below are the published list prices at catalog time and the product owner
revises them (AC-7 keeps the catalog non-empty and every entry valid).

Cost is exact ``Decimal`` arithmetic (AC-8): no float ever touches a price, so
repeated summation cannot drift.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Any, Mapping

#: One million tokens — the unit every price in this catalog is quoted in.
_PER_MTOK = Decimal(1_000_000)

#: The capability keys :func:`capabilities` answers with (AC-7, closed set).
CAPABILITY_KEYS: tuple[str, ...] = ("tools", "vision", "reasoning", "context_window")


def _usd(value: Any, field: str) -> Decimal:
    """One finite, non-negative USD price; bool/str/NaN/inf are refused."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{field}: expected a numeric USD price, got {type(value).__name__}")
    price = value if isinstance(value, Decimal) else Decimal(str(value))
    if not price.is_finite():
        raise ValueError(f"{field}: price must be finite, got {value!r}")
    if price < Decimal(0):
        raise ValueError(f"{field}: price must be >= 0, got {value!r}")
    return price


def _window(value: Any) -> int:
    """A positive int context window; bool and str are refused."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"context_window: expected an int, got {type(value).__name__}")
    if value <= 0:
        raise ValueError(f"context_window: expected > 0, got {value!r}")
    return value


@dataclass(frozen=True)
class PricingEntry:
    """One model's price and capability facts; immutable after construction."""

    model_id: str
    input_usd_per_mtok: Decimal
    output_usd_per_mtok: Decimal
    tools: bool = False
    vision: bool = False
    reasoning: bool = False
    context_window: int = 128_000

    def __post_init__(self) -> None:
        model_id = str(self.model_id or "").strip()
        if not model_id:
            raise ValueError("model_id: expected a non-empty model id")
        object.__setattr__(self, "model_id", model_id)
        object.__setattr__(
            self, "input_usd_per_mtok", _usd(self.input_usd_per_mtok, "input_usd_per_mtok")
        )
        object.__setattr__(
            self, "output_usd_per_mtok", _usd(self.output_usd_per_mtok, "output_usd_per_mtok")
        )
        for flag in ("tools", "vision", "reasoning"):
            value = getattr(self, flag)
            if not isinstance(value, bool):
                raise ValueError(f"{flag}: expected a bool, got {type(value).__name__}")
        object.__setattr__(self, "context_window", _window(self.context_window))


def _entries() -> dict[str, PricingEntry]:
    """The shipped catalog; validated at import so a bad entry fails at boot."""
    raw: dict[str, dict[str, Any]] = {
        "gpt-4o-mini": {
            "input_usd_per_mtok": Decimal("0.15"),
            "output_usd_per_mtok": Decimal("0.60"),
            "tools": True,
            "vision": True,
            "reasoning": False,
            "context_window": 128_000,
        },
        "gpt-4o": {
            "input_usd_per_mtok": Decimal("2.50"),
            "output_usd_per_mtok": Decimal("10.00"),
            "tools": True,
            "vision": True,
            "reasoning": False,
            "context_window": 128_000,
        },
        "gpt-4.1-mini": {
            "input_usd_per_mtok": Decimal("0.40"),
            "output_usd_per_mtok": Decimal("1.60"),
            "tools": True,
            "vision": False,
            "reasoning": True,
            "context_window": 1_047_576,
        },
    }
    return {model_id: PricingEntry(model_id=model_id, **facts) for model_id, facts in raw.items()}


def validate_catalog(entries: Mapping[str, Any]) -> dict[str, PricingEntry]:
    """Every entry must be a valid :class:`PricingEntry`; the first bad one raises."""
    validated: dict[str, PricingEntry] = {}
    for model_id, entry in entries.items():
        if not isinstance(entry, PricingEntry):
            entry = PricingEntry(model_id=str(model_id), **dict(entry))
        validated[str(model_id)] = entry
    if not validated:
        raise ValueError("pricing catalog must not be empty")
    return validated


#: Read-only: a caller cannot add, drop or rewrite a price at runtime (AC-7).
PRICING_CATALOG: Mapping[str, PricingEntry] = MappingProxyType(_entries())

#: Alias kept for the design-plan wording.
PRICING: Mapping[str, PricingEntry] = PRICING_CATALOG


def lookup(model_id: str) -> PricingEntry | None:
    """The entry for an exact model id; unknown, prefix and case variants are ``None``."""
    if not isinstance(model_id, str):
        return None
    return PRICING_CATALOG.get(model_id)


def capabilities(model_id: str) -> Mapping[str, Any] | None:
    """The four capability facts of an exact model id, or ``None`` when unknown."""
    entry = lookup(model_id)
    if entry is None:
        return None
    return MappingProxyType(
        {
            "tools": entry.tools,
            "vision": entry.vision,
            "reasoning": entry.reasoning,
            "context_window": entry.context_window,
        }
    )


def cost_for(
    tokens_in: int, tokens_out: int, entry: PricingEntry | None
) -> Decimal | None:
    """Exact USD cost of one call; ``None`` when the model is unpriced.

    A zero-token call costs ``Decimal("0")`` even without an entry, so an empty
    ledger sums to zero instead of ``None`` (AC-4).
    """
    try:
        tin = int(tokens_in or 0)
        tout = int(tokens_out or 0)
    except (TypeError, ValueError):
        return None
    if entry is None:
        return Decimal(0) if tin == 0 and tout == 0 else None
    return (Decimal(tin) * entry.input_usd_per_mtok + Decimal(tout) * entry.output_usd_per_mtok) / _PER_MTOK


#: Alias kept for the design-plan wording.
compute_cost = cost_for
capabilities_for = capabilities

__all__ = [
    "CAPABILITY_KEYS",
    "PRICING",
    "PRICING_CATALOG",
    "PricingEntry",
    "capabilities",
    "capabilities_for",
    "compute_cost",
    "cost_for",
    "lookup",
    "validate_catalog",
]