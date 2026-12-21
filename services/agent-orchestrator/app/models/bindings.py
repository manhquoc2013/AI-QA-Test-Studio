"""Role -> model bindings inside ``models.bindings`` (M-016 / F-059).

One whole map, never per-role routes: a ``PUT`` replaces the map, a ``null``
entry is the unbind path, and a role the write omits is reported by
``missing_roles``. The role vocabulary is the spec's five agent roles; it is
pinned here so the wire and the runtime cannot drift.

Validation runs before the compare-and-set, like F-057: a refused map leaves the
stored value, its revision and the audit trail untouched.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.agents.catalog import ROLES
from app.models.model_keys import BINDINGS_KEY, PROVIDERS_KEY
from app.models.providers import refuse, refuse_if_literal

#: F-059: exactly the five agent roles, re-exported from the single catalog
#: (M-028 / F-094: :mod:`app.agents.catalog` owns the vocabulary and its one
#: alias ``browser_coder`` -> ``optimizer``; the map keeps the 5 canonical keys).
MAX_TOKENS_RANGE: tuple[int, int] = (1, 32768)
BINDING_FIELDS: frozenset[str] = frozenset({"provider_id", "model", "max_tokens", "fallback"})
FALLBACK_FIELDS: frozenset[str] = frozenset({"provider_id", "model"})


@dataclass(frozen=True)
class Binding:
    """One role's primary model plus an optional single fallback."""

    provider_id: str
    model: str
    max_tokens: int | None = None
    fallback: dict[str, str] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "model": self.model,
            "max_tokens": self.max_tokens,
            "fallback": dict(self.fallback) if self.fallback is not None else None,
        }


def read_providers(settings: Any, *, scope: str, scope_id: str) -> tuple[list[dict], int]:
    """The provider list at ``(scope, scope_id)`` and the layer's revision."""
    rv = settings.resolve(key=PROVIDERS_KEY, scope=scope, scope_id=scope_id)
    value = rv.value if isinstance(rv.value, list) else []
    return [item for item in value if isinstance(item, dict)], int(rv.revision or 0)


def read_bindings(settings: Any, *, scope: str, scope_id: str) -> tuple[dict[str, Any], int]:
    """The whole binding map at ``(scope, scope_id)`` and its revision."""
    rv = settings.resolve(key=BINDINGS_KEY, scope=scope, scope_id=scope_id)
    value = rv.value if isinstance(rv.value, dict) else {}
    return dict(value), int(rv.revision or 0)


def missing_roles(bindings: dict[str, Any]) -> list[str]:
    return [role for role in ROLES if bindings.get(role) is None]


def _provider(providers: dict[str, dict], provider_id: Any, *, label: str) -> dict:
    if not isinstance(provider_id, str) or not provider_id.strip():
        raise refuse(
            "invalid_type",
            f"{label}.provider_id must name a configured provider",
            field=f"{label}.provider_id",
            expected="provider id",
        )
    provider = providers.get(provider_id)
    if provider is None:
        raise refuse(
            "provider_unknown",
            f"{label} names a provider that is not configured",
            field=f"{label}.provider_id",
            expected="existing provider id",
        )
    if provider.get("enabled") is not True:
        raise refuse(
            "provider_disabled",
            f"{label} names a provider that is disabled",
            field=f"{label}.provider_id",
            expected="enabled provider",
        )
    return provider


def _max_tokens(raw: Any) -> int | None:
    if raw is None:
        return None
    low, high = MAX_TOKENS_RANGE
    if isinstance(raw, bool) or not isinstance(raw, int) or not low <= raw <= high:
        raise refuse(
            "invalid_type",
            f"max_tokens must be an integer in {low}..{high}",
            field="max_tokens",
            expected=f"int {low}..{high} or null",
        )
    return raw


def validate_binding(raw: Any, role: str, providers: dict[str, dict]) -> Binding:
    """One role's entry: known+enabled provider, model, bounded max_tokens, fallback."""
    label = f"bindings.{role}"
    if not isinstance(raw, dict):
        raise refuse(
            "invalid_type", f"{label} must be an object", field=label, expected="object"
        )
    for name, value in raw.items():
        if name in BINDING_FIELDS:
            continue
        refuse_if_literal(value, field=label)
        raise refuse(
            "unknown_field",
            f"{label} has no such field",
            field=label,
            expected="provider_id, model, max_tokens, fallback",
        )
    primary = _provider(providers, raw.get("provider_id"), label=label)
    model = raw.get("model")
    if not isinstance(model, str) or not model.strip():
        raise refuse(
            "invalid_type", f"{label}.model must be a model name", field=f"{label}.model",
            expected="string",
        )
    max_tokens = _max_tokens(raw.get("max_tokens"))
    fallback = raw.get("fallback")
    if fallback is not None:
        if not isinstance(fallback, dict):
            raise refuse(
                "invalid_fallback",
                f"{label}.fallback must be an object or null",
                field=f"{label}.fallback",
                expected="object or null",
            )
        unknown = set(fallback) - FALLBACK_FIELDS
        if unknown:
            refuse_if_literal(fallback, field=f"{label}.fallback")
            raise refuse(
                "invalid_fallback",
                f"{label}.fallback carries a field that is not provider_id/model",
                field=f"{label}.fallback",
                expected="provider_id, model",
            )
        fallback_provider = _provider(
            providers, fallback.get("provider_id"), label=f"{label}.fallback"
        )
        fallback_model = fallback.get("model")
        if not isinstance(fallback_model, str) or not fallback_model.strip():
            raise refuse(
                "invalid_fallback",
                f"{label}.fallback needs a model name",
                field=f"{label}.fallback.model",
                expected="string",
            )
        if fallback_provider.get("id") == primary.get("id"):
            raise refuse(
                "invalid_fallback",
                f"{label}.fallback must not repeat the primary provider",
                field=f"{label}.fallback.provider_id",
                expected="a different provider",
            )
        fallback = {
            "provider_id": fallback_provider["id"],
            "model": fallback_model.strip(),
        }
    return Binding(
        provider_id=primary["id"],
        model=model.strip(),
        max_tokens=max_tokens,
        fallback=fallback,
    )


def validate_binding_map(raw: Any, providers: list[dict]) -> dict[str, Binding | None]:
    """The whole map: roles only, ``null`` unbinds, omitted roles are unbound."""
    if not isinstance(raw, dict):
        raise refuse(
            "invalid_type", "bindings must be an object of role -> binding", field="bindings",
            expected="object",
        )
    by_id: dict[str, dict] = {
        item["id"]: item for item in providers if isinstance(item.get("id"), str)
    }
    validated: dict[str, Binding | None] = {}
    for role, value in raw.items():
        if role not in ROLES:
            raise refuse(
                "unknown_role",
                "role is not one of the five model roles",
                field="bindings",
                expected=", ".join(ROLES),
            )
        if value is None:
            validated[role] = None
            continue
        validated[role] = validate_binding(value, role, by_id)
    return validated


def plain_map(validated: dict[str, Binding | None]) -> dict[str, Any]:
    """The stored shape: every written role, ``null`` kept as the unbind value."""
    return {
        role: (binding.as_dict() if binding is not None else None)
        for role, binding in validated.items()
    }
