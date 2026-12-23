"""Resolve one role's model binding to its concrete connection (M-016 / F-059).

A binding is a *reference*: ``models.bindings[role]`` names a provider id, a
model and an optional single fallback, and the provider record carries the
endpoint and a secret ref. This module turns that into a
:class:`ResolvedBinding` without opening the secret — :mod:`app.llm.factory`
opens it at client-build time, so ``/healthz`` can report readiness without ever
touching the keyring (TM-4).

Every failure is a :class:`ModelNotConfigured` naming the role, the provider id
and the ref *scheme*; the ref key and the value never appear (F-060-AC-5).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.models.bindings import ROLES, read_bindings, read_providers


class ModelNotConfigured(RuntimeError):
    """The role has no usable model: unbound, unknown provider, or no secret.

    ``code`` is the wire code the resolve projection reports: ``binding_unbound``
    (404), ``provider_unknown`` / ``provider_disabled`` (422), or
    ``model_not_configured`` for a credential that cannot be opened.
    """

    def __init__(
        self,
        role: str,
        reason: str,
        *,
        provider_id: str | None = None,
        code: str = "model_not_configured",
    ) -> None:
        self.role = role
        self.reason = reason
        self.provider_id = provider_id
        self.code = code
        where = f"provider {provider_id}: " if provider_id else ""
        super().__init__(f"role {role} has no usable model: {where}{reason}")


@dataclass(frozen=True)
class ResolvedBinding:
    """What a role actually calls: endpoint, model and the ref it will open."""

    role: str
    provider_id: str
    kind: str
    base_url: str
    model: str
    max_tokens: int | None
    secret_ref: str
    timeout: float
    fallback: "ResolvedBinding | None" = None
    #: F-120: effective routing tier when a tier route supplied this target.
    tier: int | None = None
    #: F-120: ``"tier"`` when a tier route supplied this target, else the role binding.
    source: str = "role_binding"


def routed_binding(
    base: ResolvedBinding,
    *,
    provider: Mapping[str, Any],
    effective_tier: int,
    model: str,
) -> ResolvedBinding:
    """Overlay a tier route target on a role binding (M-016 / F-120).

    The routed provider record drives endpoint, timeout and secret ref and the
    route names the model; ``max_tokens`` and the single ``fallback`` stay the
    role binding's (AC-1, AC-4). Nothing here opens a secret.
    """
    return ResolvedBinding(
        role=base.role,
        provider_id=str(provider.get("id", "")),
        kind=str(provider.get("kind", "")),
        base_url=str(provider.get("base_url", "")),
        model=model,
        max_tokens=base.max_tokens,
        secret_ref=str(provider.get("secret_ref", "")),
        timeout=float(provider.get("timeout") or 60),
        fallback=base.fallback,
        tier=effective_tier,
        source="tier",
    )


def _require_role(role: Any) -> str:
    if role not in ROLES:
        raise ValueError(f"unknown model role {role!r}; expected one of {list(ROLES)}")
    return role


def resolve_binding(
    settings: Any, role: str, *, scope: str = "global", scope_id: str = ""
) -> ResolvedBinding:
    """Read the map and the providers, then return the concrete connection."""
    name = _require_role(role)
    bindings, _ = read_bindings(settings, scope=scope, scope_id=scope_id)
    entry = bindings.get(name)
    return resolve_binding_entry(settings, name, entry, scope=scope, scope_id=scope_id)


def resolve_binding_entry(
    settings: Any, role: str, entry: Any, *, scope: str = "global", scope_id: str = ""
) -> ResolvedBinding:
    """Resolve one binding entry (F-059 body; M-034 tier entries reuse it)."""
    name = _require_role(role)
    if not isinstance(entry, dict):
        raise ModelNotConfigured(
            name,
            "no binding is configured — choose a provider and model for this role",
            code="binding_unbound",
        )
    providers, _ = read_providers(settings, scope=scope, scope_id=scope_id)
    by_id: dict[str, dict] = {
        item["id"]: item for item in providers if isinstance(item.get("id"), str)
    }
    raw_pid = entry.get("provider_id")
    if not isinstance(raw_pid, str) or raw_pid not in by_id:
        raise ModelNotConfigured(
            name,
            "the bound provider is not configured",
            provider_id=raw_pid if isinstance(raw_pid, str) else None,
            code="provider_unknown",
        )
    provider_id = raw_pid
    provider = by_id[provider_id]
    if provider.get("enabled") is not True:
        raise ModelNotConfigured(
            name, "the bound provider is disabled", provider_id=provider_id,
            code="provider_disabled",
        )
    resolved = ResolvedBinding(
        role=name,
        provider_id=provider_id,
        kind=str(provider.get("kind", "")),
        base_url=str(provider.get("base_url", "")),
        model=str(entry.get("model", "")),
        max_tokens=entry.get("max_tokens"),
        secret_ref=str(provider.get("secret_ref", "")),
        timeout=float(provider.get("timeout") or 60),
    )
    fallback = entry.get("fallback")
    if isinstance(fallback, dict):
        fallback_id = fallback.get("provider_id")
        fallback_provider = by_id.get(fallback_id) if isinstance(fallback_id, str) else None
        if fallback_provider is None:
            raise ModelNotConfigured(
                name,
                "the bound fallback provider is not configured",
                provider_id=str(fallback_id) if fallback_id else None,
                code="provider_unknown",
            )
        if fallback_provider.get("enabled") is not True:
            raise ModelNotConfigured(
                name,
                "the bound fallback provider is disabled",
                provider_id=fallback_provider["id"],
                code="provider_disabled",
            )
        return ResolvedBinding(
            role=resolved.role,
            provider_id=resolved.provider_id,
            kind=resolved.kind,
            base_url=resolved.base_url,
            model=resolved.model,
            max_tokens=resolved.max_tokens,
            secret_ref=resolved.secret_ref,
            timeout=resolved.timeout,
            fallback=ResolvedBinding(
                role=name,
                provider_id=fallback_provider["id"],
                kind=str(fallback_provider.get("kind", "")),
                base_url=str(fallback_provider.get("base_url", "")),
                model=str(fallback.get("model", "")),
                max_tokens=None,
                secret_ref=str(fallback_provider.get("secret_ref", "")),
                timeout=float(fallback_provider.get("timeout") or 60),
            ),
        )
    return resolved
