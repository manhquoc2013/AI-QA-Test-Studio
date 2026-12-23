"""Role/tier model router (M-034 / F-112).

``decide_route`` is the pure decision: canonical role -> effective tier -> the
``models.routing_bindings[<tier>]`` entry when one is present and usable, else the
role's ``models.bindings[role]`` entry, else no binding (a deterministic role).
It performs no I/O and never mutates its inputs.

``route_role`` is the per-call reader over the settings store: it reads the
tier map, the role map and the provider list on every call, so a settings write
takes effect on the next dispatch (no restart) and a disabled provider is
refused with ``tier_binding_unusable`` instead of silently downgraded.

``validate_tier_binding_map`` refuses an unusable tier map at the write edge —
the same vocabulary as ``models.bindings`` (F-059) with ``"1".."4"`` keys.
The legacy ``app.models.tier_router`` (F-120) seam is superseded by this module;
``LLMFactory._route`` points here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from app.agents import catalog
from app.models.bindings import validate_binding
from app.models.providers import refuse
from app.settings.registry import SettingKey, UnknownSettingKey

TIER_KEY = "models.routing_bindings"
TIERS: tuple[str, ...] = ("1", "2", "3", "4")

#: M-034 / OD-1: the one tier -> binding map key (object, default ``{}``).
ROUTER_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=TIER_KEY,
        type="object",
        default={},
        description=(
            "Tier (1..4) -> binding map used by the role/tier router (F-112); "
            "empty keeps the F-059 role-binding path."
        ),
    ),
)


class RoutingUnavailable(Exception):
    """A route that cannot be taken: unknown role or unusable tier binding."""

    def __init__(
        self,
        code: str,
        *,
        role: Any = None,
        tier: int | None = None,
        provider_id: str | None = None,
        message: str = "",
    ) -> None:
        self.code = code
        self.role = role
        self.tier = tier
        self.provider_id = provider_id
        detail = message or f"no route for role {role!r} (tier {tier!r}): {code}"
        super().__init__(detail)


@dataclass(frozen=True)
class RoutingDecision:
    """One role's route: canonical role, effective tier, source and binding."""

    role: str
    tier: int
    tier_label: str
    source: str
    binding: dict[str, Any] | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "tier": self.tier,
            "tier_label": self.tier_label,
            "source": self.source,
            "binding": _copy_binding(self.binding),
        }


def _copy_binding(binding: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if binding is None:
        return None
    fallback = binding.get("fallback")
    return {
        "provider_id": binding.get("provider_id"),
        "model": binding.get("model"),
        "max_tokens": binding.get("max_tokens"),
        "fallback": (
            {
                "provider_id": fallback.get("provider_id"),
                "model": fallback.get("model"),
            }
            if isinstance(fallback, Mapping)
            else None
        ),
    }


def _providers_by_id(providers: Any) -> dict[str, Mapping[str, Any]]:
    by_id: dict[str, Mapping[str, Any]] = {}
    if isinstance(providers, Mapping):
        for key, item in providers.items():
            if isinstance(item, Mapping):
                pid = item.get("id", key)
                if isinstance(pid, str):
                    by_id[pid] = item
        return by_id
    if isinstance(providers, (list, tuple)):
        for item in providers:
            if isinstance(item, Mapping) and isinstance(item.get("id"), str):
                by_id[item["id"]] = item
    return by_id


def _entry_usable(raw: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> bool:
    """Exists, ``enabled=true`` and a non-empty model; declared fallback likewise."""
    provider_id = raw.get("provider_id")
    model = raw.get("model")
    if not isinstance(provider_id, str) or not provider_id:
        return False
    if not isinstance(model, str) or not model.strip():
        return False
    provider = by_id.get(provider_id)
    if provider is None or provider.get("enabled") is not True:
        return False
    fallback = raw.get("fallback")
    if fallback is None:
        return True
    if not isinstance(fallback, Mapping):
        return False
    fb_provider_id = fallback.get("provider_id")
    fb_model = fallback.get("model")
    if not isinstance(fb_provider_id, str) or not fb_provider_id:
        return False
    if not isinstance(fb_model, str) or not fb_model.strip():
        return False
    fb_provider = by_id.get(fb_provider_id)
    return fb_provider is not None and fb_provider.get("enabled") is True


def decide_route(
    role: Any,
    *,
    signals: Any = None,
    level: str | None = None,
    pinned_tier: Any = None,
    tier_map: Mapping[str, Any] | None = None,
    role_bindings: Mapping[str, Any] | None = None,
    providers: Any = None,
) -> RoutingDecision:
    """Pure route decision for ``role`` (no I/O, deterministic, never mutates)."""
    canonical = catalog.normalize_role(role)
    if canonical is None:
        raise RoutingUnavailable("unknown_role", role=role)
    item = catalog.entry(canonical)
    tier = catalog.effective_tier(
        canonical, signals=signals, level=level, pinned_tier=pinned_tier
    )
    assert tier is not None  # canonical role is always known
    tier_label = str(tier)
    if not item.uses_llm:
        return RoutingDecision(
            role=canonical, tier=tier, tier_label=tier_label, source="none", binding=None
        )

    raw_entry = tier_map.get(tier_label) if isinstance(tier_map, Mapping) else None
    if raw_entry is not None:
        if not isinstance(raw_entry, Mapping):
            raise RoutingUnavailable(
                "tier_binding_unusable",
                role=canonical,
                tier=tier,
                message=f"tier {tier_label} binding is not an object",
            )
        if providers is not None:
            if not _entry_usable(raw_entry, _providers_by_id(providers)):
                raise RoutingUnavailable(
                    "tier_binding_unusable",
                    role=canonical,
                    tier=tier,
                    provider_id=(
                        raw_entry.get("provider_id")
                        if isinstance(raw_entry.get("provider_id"), str)
                        else None
                    ),
                )
        binding = _copy_binding(raw_entry)
        return RoutingDecision(
            role=canonical,
            tier=tier,
            tier_label=tier_label,
            source="tier_map",
            binding=binding,
        )

    raw_role = role_bindings.get(canonical) if isinstance(role_bindings, Mapping) else None
    binding = _copy_binding(raw_role) if isinstance(raw_role, Mapping) else None
    return RoutingDecision(
        role=canonical,
        tier=tier,
        tier_label=tier_label,
        source="role_binding",
        binding=binding,
    )


def read_tier_map(settings: Any, *, scope: str = "global", scope_id: str = "") -> dict[str, Any]:
    """The stored ``models.routing_bindings`` map at the scope; unknown key -> ``{}``."""
    if settings is None:
        return {}
    try:
        rv = settings.resolve(key=TIER_KEY, scope=scope, scope_id=scope_id)
    except UnknownSettingKey:
        return {}
    value = getattr(rv, "value", None)
    return dict(value) if isinstance(value, Mapping) else {}


def route_role(
    settings: Any,
    role: Any,
    *,
    scope: str = "global",
    scope_id: str = "",
    signals: Any = None,
    level: str | None = None,
    pinned_tier: Any = None,
) -> RoutingDecision:
    """Per-call route over live settings (tier map, role map, providers)."""
    from app.models.bindings import read_bindings, read_providers

    if settings is None:
        return decide_route(role, signals=signals, level=level, pinned_tier=pinned_tier)
    tier_map = read_tier_map(settings, scope=scope, scope_id=scope_id)
    try:
        role_bindings, _ = read_bindings(settings, scope=scope, scope_id=scope_id)
    except UnknownSettingKey:
        role_bindings = {}
    try:
        providers, _ = read_providers(settings, scope=scope, scope_id=scope_id)
    except UnknownSettingKey:
        providers = []
    return decide_route(
        role,
        signals=signals,
        level=level,
        pinned_tier=pinned_tier,
        tier_map=tier_map,
        role_bindings=role_bindings,
        providers=providers,
    )


def validate_tier_binding_map(value: Any, providers: Any) -> dict[str, Any]:
    """Validate a whole tier map at the write edge; returns normalised entries.

    Raises :class:`SettingValueError` (via :func:`app.models.providers.refuse`)
    for a non-object, an unknown tier key, a literal credential or any entry the
    F-059 binding validation refuses (unknown/disabled provider, bad model,
    max_tokens out of range, self-fallback, unknown field).
    """
    if not isinstance(value, dict):
        raise refuse(
            "invalid_type",
            "routing_bindings must be an object of tier -> binding",
            field="routing_bindings",
            expected="object",
        )
    if isinstance(providers, Mapping):
        items = [item for item in providers.values() if isinstance(item, dict)]
    elif isinstance(providers, (list, tuple)):
        items = [item for item in providers if isinstance(item, dict)]
    else:
        items = []
    by_id: dict[str, dict] = {
        item["id"]: item for item in items if isinstance(item.get("id"), str)
    }
    validated: dict[str, Any] = {}
    for tier, raw in value.items():
        if not isinstance(tier, str) or tier not in TIERS:
            raise refuse(
                "invalid_type",
                f"routing_bindings.{tier}: tier must be one of {list(TIERS)}",
                field=f"routing_bindings.{tier}",
                expected='"1".."4"',
            )
        entry = validate_binding(raw, f"routing_bindings.{tier}", by_id)
        validated[tier] = entry.as_dict()
    return validated


__all__ = [
    "ROUTER_SETTING_KEYS",
    "RoutingDecision",
    "RoutingUnavailable",
    "TIERS",
    "TIER_KEY",
    "decide_route",
    "read_tier_map",
    "route_role",
    "validate_tier_binding_map",
]
