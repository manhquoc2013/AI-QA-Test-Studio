"""LLMFactory (M-016 / F-060): the one place a role becomes a runtime client.

``client_for(role)`` reads the binding and the provider record on every call, so
a settings write changes the next client without a restart (F-060-AC-4), and it
opens the secret only here — never in :meth:`status` (TM-4: an anonymous
``/healthz`` must not reach the keyring).

Fallback policy is exactly one step, on a 5xx, a timeout, or a quota/rate-limit
refusal (HTTP 429, and 402 "payment required / out of credits") — the statuses a
second provider or a free router can satisfy (F-059-AC-4, extended for quota
exhaustion). An auth failure (401/403) or any other 4xx still propagates, because
a second provider will not fix it.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, cast

from app.agents.catalog import LLM_ROLES, normalize_role
from app.agents.complexity import _DECLARED_ATTRIBUTES, declared_efforts
from app.agents.runtime import AgentRuntime
from app.data.secrets import default_store
from app.llm.adapter import (
    LLMClient,
    LLMError,
    LLMHTTPError,
    LLMReply,
    LLMTimeoutError,
    OpenAICompatibleClient,
    ProviderUnavailable,
)
from app.llm.binding_resolver import (
    ModelNotConfigured,
    ResolvedBinding,
    resolve_binding,
    resolve_binding_entry,
    routed_binding,
)
from app.llm.circuit_breaker import (
    DEFAULT_COOLDOWN_SECONDS,
    ProviderBreaker,
    clamp_cooldown,
    qualifying,
)
from app.llm.router import (
    RoutingDecision,
    RoutingUnavailable,
    read_tier_map,
    route_role,
)
from app.llm.usage import CallContext, LedgeredClient, UsageLedger, connection_for
from app.models.bindings import read_bindings, read_providers
from app.security.secrets import UnresolvableSecretRefError, parse_secret_ref, resolve_secret


#: HTTP statuses that mean "this provider is out of room right now, try the
#: other one": 429 Too Many Requests (rate limit / daily or monthly quota) and
#: 402 Payment Required (credits exhausted, e.g. OpenRouter / DeepSeek).
QUOTA_STATUS_CODES: frozenset[int] = frozenset({402, 429})


def _fallback_eligible(status_code: int) -> bool:
    """Whether an HTTP refusal should move the call to the fallback provider."""
    return status_code >= 500 or status_code in QUOTA_STATUS_CODES


def _secret_ref_structurally_ok(provider: Mapping[str, Any]) -> bool:
    # Structural check only: /healthz must not open a secret (TM-4), but a
    # malformed ref makes runtime_for raise ModelNotConfigured.
    try:
        parse_secret_ref(provider.get("secret_ref"))
    except Exception:  # noqa: BLE001 - any invalid shape is unusable
        return False
    return True


def _provider_usable(provider: Any, model: Any) -> bool:
    if not isinstance(provider, Mapping) or provider.get("enabled") is not True:
        return False
    if not isinstance(model, str) or not model.strip():
        return False
    return _secret_ref_structurally_ok(provider)


def binding_usable(entry: Any, providers_by_id: Mapping[Any, Any]) -> bool:
    """A binding (and its fallback, when present) resolves to an enabled provider."""
    if not isinstance(entry, Mapping):
        return False
    if not _provider_usable(providers_by_id.get(entry.get("provider_id")), entry.get("model")):
        return False
    fallback = entry.get("fallback")
    if isinstance(fallback, Mapping):
        if not _provider_usable(
            providers_by_id.get(fallback.get("provider_id")), fallback.get("model")
        ):
            return False
    return True


class FallbackClient:
    """Primary client, with one fallback on 5xx/timeout/quota exhaustion.

    M-029 / F-098: when a breaker is present, an open primary makes **zero**
    primary requests — the call goes to the fallback when it is bound and allowed
    (``fallback_used=1``), otherwise :class:`ProviderUnavailable` is raised with no
    request and no ledger row. ``breaker=None`` keeps the F-060 path unchanged.
    """

    def __init__(
        self,
        primary: LLMClient,
        fallback: LLMClient | None = None,
        *,
        breaker: ProviderBreaker | None = None,
        primary_provider_id: str = "",
        fallback_provider_id: str = "",
        cooldown_provider: Any = None,
        tier: str | None = None,
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._breaker = breaker
        self._primary_provider_id = primary_provider_id
        self._fallback_provider_id = fallback_provider_id
        self._cooldown_provider = cooldown_provider
        # M-016 / F-120: the tier label a routed client stamps on the call context.
        self._tier = tier

    # -- M-029 / F-098 ------------------------------------------------------

    @property
    def inner(self) -> LLMClient:
        """The client a caller would have driven before the breaker existed."""
        return getattr(self._primary, "inner", self._primary)

    @property
    def tier(self) -> str | None:
        """M-016 / F-120: the routed tier label this client stamps, or ``None``."""
        return self._tier

    def bind_context(self, context: CallContext) -> None:
        """Hand the call context to whichever ledgered client will serve it.

        M-016 / F-120: a tier-routed client stamps its tier once here, only when
        the caller supplied none; an explicit caller tier always wins. Routing
        off leaves the context object untouched (F-060 identical).
        """
        if self._tier is not None and context.tier is None:
            context = replace(context, tier=self._tier)
        for client in (self._primary, self._fallback):
            binder = getattr(client, "bind_context", None)
            if callable(binder):
                binder(context)

    def _cooldown(self) -> int:
        if self._cooldown_provider is None:
            return DEFAULT_COOLDOWN_SECONDS
        try:
            return clamp_cooldown(self._cooldown_provider())
        except Exception:  # noqa: BLE001 - a settings fault never blocks a call
            return DEFAULT_COOLDOWN_SECONDS

    def _allowed(self, provider_id: str, cooldown: int) -> bool:
        if self._breaker is None:
            return True
        return self._breaker.allow(provider_id, cooldown)

    def _note(self, provider_id: str, exc: BaseException | None, cooldown: int) -> None:
        if self._breaker is None:
            return
        if exc is None:
            self._breaker.record_success(provider_id)
        elif qualifying(exc):
            self._breaker.record_failure(provider_id, cooldown)

    def _fallback_call(self, kind: str, attempt: dict[str, Any], cooldown: int) -> Any:
        if self._fallback is None:
            raise ProviderUnavailable(
                "no fallback provider is bound for this role"
            )
        if not self._allowed(self._fallback_provider_id, cooldown):
            raise ProviderUnavailable(
                f"the fallback provider {self._fallback_provider_id or 'unknown'} is cooling down"
            )
        call = _complete if kind == "complete" else _chat
        try:
            result = call(self._fallback, **attempt)
        except BaseException as exc:  # noqa: BLE001 - a failing fallback also counts
            self._note(self._fallback_provider_id, exc, cooldown)
            raise
        self._note(self._fallback_provider_id, None, cooldown)
        return result

    @property
    def supports_reasoning_effort(self) -> bool:
        """Only as capable as the client that will actually receive the call."""
        return getattr(self._primary, "supports_reasoning_effort", False) is True

    @property
    def supported_efforts(self) -> frozenset[str]:
        """The declared sets both clients accept — never a value one would drop (D5).

        An absent declaration on the fallback constrains nothing and the primary's
        set stands; a present-but-empty declaration accepts none, so the pair
        accepts none (the same split ``declared_efforts`` applies, D4).
        """
        primary = declared_efforts(self._primary)
        if not any(hasattr(self._fallback, name) for name in _DECLARED_ATTRIBUTES):
            return primary
        return primary & declared_efforts(self._fallback)

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> str:
        cooldown = self._cooldown()
        attempt: dict[str, Any] = {
            "system": system,
            "user": user,
            "model": model,
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
        }
        if not self._allowed(self._primary_provider_id, cooldown):
            return cast("str", self._fallback_call("complete", attempt, cooldown))
        try:
            result = _complete(self._primary, **attempt)
        except LLMTimeoutError as exc:
            self._note(self._primary_provider_id, exc, cooldown)
            return cast("str", self._fallback_call("complete", attempt, cooldown))
        except LLMHTTPError as exc:
            self._note(self._primary_provider_id, exc, cooldown)
            if _fallback_eligible(exc.status_code):
                return cast("str", self._fallback_call("complete", attempt, cooldown))
            raise
        self._note(self._primary_provider_id, None, cooldown)
        return result

    def chat(
        self,
        *,
        messages: Any,
        tools: Any = None,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> LLMReply:
        """The tool-aware turn, with the same one-step fallback as ``complete``.

        A tool round is retried wholesale on the fallback client: the messages
        already carry the earlier tool results, so the second provider sees the
        same conversation instead of restarting it.
        """
        cooldown = self._cooldown()
        attempt: dict[str, Any] = {
            "messages": messages,
            "tools": tools,
            "model": model,
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
        }
        if not self._allowed(self._primary_provider_id, cooldown):
            return cast("LLMReply", self._fallback_call("chat", attempt, cooldown))
        try:
            reply = _chat(self._primary, **attempt)
        except LLMTimeoutError as exc:
            self._note(self._primary_provider_id, exc, cooldown)
            return cast("LLMReply", self._fallback_call("chat", attempt, cooldown))
        except LLMHTTPError as exc:
            self._note(self._primary_provider_id, exc, cooldown)
            if _fallback_eligible(exc.status_code):
                return cast("LLMReply", self._fallback_call("chat", attempt, cooldown))
            raise
        self._note(self._primary_provider_id, None, cooldown)
        return reply


def _complete(
    client: LLMClient,
    *,
    system: str,
    user: str,
    model: str | None,
    max_tokens: int | None,
    reasoning_effort: str | None,
    temperature: float | None = None,
) -> str:
    kwargs: dict[str, Any] = {
        "system": system,
        "user": user,
        "max_tokens": max_tokens,
    }
    if model is not None:
        kwargs["model"] = model
    if temperature is not None:
        kwargs["temperature"] = temperature
    if reasoning_effort is not None and getattr(client, "supports_reasoning_effort", False):
        kwargs["reasoning_effort"] = reasoning_effort
        return getattr(client, "complete")(**kwargs)
    return client.complete(**kwargs)


def _chat(
    client: LLMClient,
    *,
    messages: Any,
    tools: Any,
    model: str | None,
    max_tokens: int | None,
    reasoning_effort: str | None,
    temperature: float | None = None,
) -> LLMReply:
    """One tool-aware turn; a client without ``chat`` fails loudly, never silently."""
    method = getattr(client, "chat", None)
    if not callable(method):
        raise LLMError("the configured client cannot call tools")
    kwargs: dict[str, Any] = {
        "messages": messages,
        "tools": tools,
        "max_tokens": max_tokens,
    }
    if model is not None:
        kwargs["model"] = model
    if temperature is not None:
        kwargs["temperature"] = temperature
    if reasoning_effort is not None and getattr(client, "supports_reasoning_effort", False):
        kwargs["reasoning_effort"] = reasoning_effort
    return cast("LLMReply", method(**kwargs))


class LLMFactory:
    """Builds the client and the runtime for one agent role."""

    #: F-058: how long one provider probe result stays valid.
    probe_ttl = 60.0

    def __init__(
        self,
        settings: Any,
        *,
        scope: str = "global",
        scope_id: str = "",
        secret_store: Any = None,
        probe_cache: Any = None,
        selection_trail: Any = None,
        selection_app: Any = None,
        clock: Any = None,
        breaker: ProviderBreaker | None = None,
        tier_router: Callable[..., Any] | None = None,
    ) -> None:
        self._settings = settings
        self._scope = scope
        self._scope_id = scope_id
        self._secret_store = secret_store
        self._probe_cache = probe_cache
        # M-016 / F-120: injected (tests) or lazily imported (M-034) tier router.
        self._tier_router = tier_router
        # M-019 / D-6: the trail seam, so a runtime this factory builds writes to the
        # trail of the app that owns it instead of whatever app booted last.
        self._selection_trail = selection_trail
        self._selection_app = selection_app
        # M-029 / F-096+F-098: one clock for latency and breaker deadlines (tests
        # inject a fake), one breaker shared by every client this factory builds.
        self._clock = clock if clock is not None else time.monotonic
        self._breaker = breaker if breaker is not None else ProviderBreaker(clock=self._clock)
        self._ledger = UsageLedger(connection_for(settings), clock=time.time)

    # -- bindings ----------------------------------------------------------

    def resolve_binding(self, role: str) -> ResolvedBinding:
        # M-034 / F-112: route through the tier map when the M-034 router owns the
        # route (no F-120 stub injected); otherwise the unchanged F-059 path.
        canonical = normalize_role(role)
        if canonical is None or self._tier_router is not None:
            return resolve_binding(
                self._settings, role, scope=self._scope, scope_id=self._scope_id
            )
        decision = self._route(canonical)
        if decision.source == "tier_map":
            return resolve_binding_entry(
                self._settings,
                decision.role,
                decision.binding,
                scope=self._scope,
                scope_id=self._scope_id,
            )
        if decision.source == "none" and read_tier_map(
            self._settings, scope=self._scope, scope_id=self._scope_id
        ):
            raise ModelNotConfigured(
                decision.role,
                "role does not call an LLM and a tier map is configured",
                code="role_no_llm",
            )
        return resolve_binding(
            self._settings, decision.role, scope=self._scope, scope_id=self._scope_id
        )

    def _tier_router_callable(self) -> Callable[..., Any] | None:
        """The injected F-120 stub router (tests); M-034 routing is ``_route``."""
        return self._tier_router

    def _route(self, role: str) -> RoutingDecision:
        """M-034 / F-112: one per-call route; unusable tier refuses, never downgrades."""
        try:
            return route_role(
                self._settings, role, scope=self._scope, scope_id=self._scope_id
            )
        except RoutingUnavailable as exc:
            raise ModelNotConfigured(
                exc.role, str(exc), provider_id=exc.provider_id, code=exc.code
            ) from None

    def _router_effective_binding(
        self, role: str
    ) -> tuple[ResolvedBinding, int | None, str | None]:
        canonical = normalize_role(role)
        if canonical is None:
            # D-6 seam: honour an instance-level ``resolve_binding`` override
            # (hosts/tests patch the factory, not the module function) — the
            # un-overridden path is byte-identical to the module call below.
            binding = self.resolve_binding(role)
            return binding, None, None
        decision = self._route(canonical)
        # Ruling (c): the opt-in switch is a non-empty models.routing_bindings map.
        routing_on = bool(read_tier_map(self._settings, scope=self._scope, scope_id=self._scope_id))
        if decision.source == "tier_map":
            binding = resolve_binding_entry(
                self._settings,
                decision.role,
                decision.binding,
                scope=self._scope,
                scope_id=self._scope_id,
            )
            return binding, decision.tier, decision.tier_label
        if decision.source == "none" and routing_on:
            raise ModelNotConfigured(
                decision.role,
                "role does not call an LLM and a tier map is configured",
                code="role_no_llm",
            )
        binding = resolve_binding(
            self._settings, decision.role, scope=self._scope, scope_id=self._scope_id
        )
        if decision.source == "none" or not routing_on:
            # Routing off (key absent/empty) or deterministic baseline: no tier label,
            # so the ledger keeps the F-060 "unassigned" contract.
            return binding, None, None
        # AC-4: with routing on, any uses_llm route carries its tier label ("1".."4").
        return binding, decision.tier, decision.tier_label

    def _route_for(self, role: str) -> tuple[int, str, str] | None:
        """One validated ``(effective_tier, provider_id, model)`` or ``None``.

        F-120 / BR-F120-1: the router owns the tier; the factory passes no
        signals and never recomputes it. Any fault or malformed answer degrades
        to the role binding (AC-7).
        """
        router = self._tier_router_callable()
        if router is None:
            return None
        try:
            answer = router(self._settings, role, scope=self._scope, scope_id=self._scope_id)
        except Exception:  # noqa: BLE001 - a router fault degrades, never crashes
            return None
        tier = getattr(answer, "effective_tier", None)
        provider_id = getattr(answer, "provider_id", None)
        model = getattr(answer, "model", None)
        if isinstance(tier, bool) or not isinstance(tier, int) or not 1 <= tier <= 4:
            return None
        if not isinstance(provider_id, str) or not provider_id.strip():
            return None
        if not isinstance(model, str) or not model.strip():
            return None
        return tier, provider_id, model

    def _effective_binding(
        self, role: str
    ) -> tuple[ResolvedBinding, int | None, str | None]:
        """The binding a role resolves to, plus the M-034 tier label (if any)."""
        if self._tier_router is None:
            return self._router_effective_binding(role)
        binding, effective_tier = self._stub_effective_binding(role)
        tier_label = str(effective_tier) if effective_tier is not None else None
        return binding, effective_tier, tier_label

    def _stub_effective_binding(self, role: str) -> tuple[ResolvedBinding, int | None]:
        """F-120 stub path: injected router overlay, fault degrades to the role binding."""
        canonical = normalize_role(role)
        binding = self.resolve_binding(canonical if canonical is not None else role)
        if canonical is None or canonical not in LLM_ROLES:
            return binding, None
        target = self._route_for(canonical)
        if target is None:
            return binding, None
        effective_tier, provider_id, model = target
        providers, _ = read_providers(self._settings, scope=self._scope, scope_id=self._scope_id)
        provider = next(
            (
                item
                for item in providers
                if isinstance(item, Mapping) and item.get("id") == provider_id
            ),
            None,
        )
        if not isinstance(provider, Mapping) or not _provider_usable(provider, model):
            return binding, None
        routed = routed_binding(
            binding, provider=provider, effective_tier=effective_tier, model=model
        )
        return routed, effective_tier

    def _cooldown_provider(self) -> int:
        """``models.cooldown_seconds`` read per call, so a settings write applies."""
        from app.llm.usage import read_usage_settings

        _, _, cooldown = read_usage_settings(
            self._settings, scope=self._scope, scope_id=self._scope_id
        )
        return cooldown

    def client_for(self, role: str) -> LLMClient:
        binding, effective_tier, _tier_label = self._effective_binding(role)
        primary = self._client(binding, role)
        # The breaker applies to a lone provider too: an open primary with no
        # fallback must answer ProviderUnavailable (AC-14), not hit the provider.
        # M-034: the tier label travels on the runtime CallContext only; a client
        # built directly (roleless runtime) keeps the baseline "unassigned" tier.
        stamp_tier = effective_tier if self._tier_router is not None else None
        return self._pair(primary, binding, binding.fallback, role, effective_tier=stamp_tier)

    def _pair(
        self,
        primary: LLMClient,
        binding: ResolvedBinding,
        fallback: ResolvedBinding | None,
        role: str,
        *,
        effective_tier: int | None = None,
    ) -> FallbackClient:
        fallback_client = (
            self._client(fallback, role, fallback_used=True) if fallback is not None else None
        )
        return FallbackClient(
            primary,
            fallback_client,
            breaker=self._breaker,
            primary_provider_id=binding.provider_id,
            fallback_provider_id=fallback.provider_id if fallback is not None else "",
            cooldown_provider=self._cooldown_provider,
            tier=str(effective_tier) if effective_tier is not None else None,
        )

    def runtime_for(
        self,
        role: str,
        *,
        skill_pins: Any = None,
        project_id: str | None = None,
        workspace_id: str | None = None,
        run_id: str | None = None,
        max_retries: int | None = None,
    ) -> AgentRuntime:
        # M-017: the runtime reads the reasoning override ladder over the same
        # store the client was resolved from (F-062-AC-2), and the M-016 binding's
        # max_tokens is the base the level multiplier scales (F-063-AC-3, OD-4).
        # M-019 D-4: a caller holding the request's layer hands its pin map in;
        # omitted, the runtime resolves ``skills.pins`` at its own scope per step.
        # M-017 scope: without an explicit pair the runtime falls back to the
        # most recently updated project, so a caller that knows its scope passes it.
        binding, effective_tier, tier_label = self._effective_binding(role)
        client = self._client(binding, role)
        stamp_tier = effective_tier if self._tier_router is not None else None
        client = self._pair(
            client, binding, binding.fallback, role, effective_tier=stamp_tier
        )
        kwargs: dict[str, Any] = {
            "settings": self._settings,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "base_max_tokens": binding.max_tokens,
            "selection_trail": self._selection_trail,
            "selection_app": self._selection_app,
            "skill_pins": skill_pins,
            # M-029 / F-096: the run this step belongs to, so every ledger row
            # carries it and the budget guard can sum by run.
            "run_id": run_id,
            # M-034 / F-112: the effective tier label of the route ("1".."4").
            "tier_label": tier_label,
        }
        if max_retries is not None:
            kwargs["max_retries"] = max_retries
        # M-028 / F-094: the runtime learns its canonical catalog role (alias
        # normalised, e.g. ``browser_coder`` -> ``optimizer``); the factory is
        # the one seam that maps it.
        kwargs["role"] = normalize_role(role)
        return AgentRuntime(client, **kwargs)

    # -- probe (design seam: ``model_factory.probe(provider_id)``) ----------

    def probe(self, provider_id: str, *, refresh: bool = False) -> Any:
        """One bounded connection test for a configured provider (F-058).

        Read-only: no row, no audit entry, and nothing leaves this process but
        the single request. The cache is the app's, so a route and an in-process
        caller see the same 60 s window.
        """
        from app.models.provider_probe import ProbeCache, probe_provider, provider_cache_key

        providers, revision = read_providers(
            self._settings, scope=self._scope, scope_id=self._scope_id
        )
        provider = next((item for item in providers if item.get("id") == provider_id), None)
        if provider is None:
            raise KeyError(provider_id)
        if self._probe_cache is None:
            self._probe_cache = ProbeCache(self.probe_ttl)
        key = provider_cache_key(
            scope=self._scope,
            scope_id=self._scope_id,
            provider_id=provider_id,
            revision=revision,
            provider=provider,
        )
        if not refresh:
            cached = self._probe_cache.get(key)
            if cached is not None:
                return cached
        result = probe_provider(provider)
        self._probe_cache.put(key, result)
        return result

    # -- readiness (TM-4: no secret is opened here) -------------------------

    def status(self) -> dict[str, Any]:
        bindings, _ = read_bindings(self._settings, scope=self._scope, scope_id=self._scope_id)
        providers, _ = read_providers(self._settings, scope=self._scope, scope_id=self._scope_id)
        # A role is only usable when its binding (and fallback, when present)
        # names a provider that still exists and is enabled, a non-empty model,
        # and a well-formed secret ref: a binding pointing at a deleted or
        # switched-off provider is as missing as a null one (the resolver and
        # runtime_for raise ModelNotConfigured for it), so readiness must match.
        by_id = {
            item.get("id"): item for item in providers if isinstance(item, dict)
        }
        # M-028 / F-094-AC-9: readiness gates only the catalog roles that call an
        # LLM (uses_llm); deterministic roles keep their map key, never gate.
        missing = [role for role in LLM_ROLES if not binding_usable(bindings.get(role), by_id)]
        if not providers:
            return {
                "status": "unconfigured",
                "missing_roles": missing,
                "providers": 0,
                "message": (
                    "no provider is configured and no role has a binding: add a provider, "
                    "then bind a provider and model to each role in Model Connections"
                ),
            }
        if missing:
            return {
                "status": "degraded",
                "missing_roles": missing,
                "providers": len(providers),
                "message": (
                    f"{len(missing)} of {len(LLM_ROLES)} LLM roles have no usable "
                    "provider and model bound: " + ", ".join(missing)
                ),
            }
        return {
            "status": "ready",
            "missing_roles": [],
            "providers": len(providers),
            "message": "every LLM role resolves to an enabled provider",
        }

    # -- internals ---------------------------------------------------------

    def _client(self, binding: ResolvedBinding, role: str, *, fallback_used: bool = False) -> LLMClient:
        api_key = self._open_secret(binding, role)
        concrete = OpenAICompatibleClient(
            binding.base_url,
            api_key,
            binding.model,
            timeout=binding.timeout,
            provider_id=binding.provider_id,
        )
        # M-029 / F-096: every concrete client is ledgered here, so a row exists
        # for a call that never reaches a runtime (AC-2) and never for one that
        # does not happen.
        return LedgeredClient(
            concrete,
            provider_id=binding.provider_id,
            model=binding.model or "",
            ledger=self._ledger,
            fallback_used=fallback_used,
            clock=self._clock,
        )

    def _open_secret(self, binding: ResolvedBinding, role: str) -> str:
        scheme = binding.secret_ref.split("://", 1)[0] if "://" in binding.secret_ref else "ref"
        try:
            locator = parse_secret_ref(binding.secret_ref)
        except Exception:
            raise ModelNotConfigured(
                role,
                f"the {scheme}:// secret ref is not well formed",
                provider_id=binding.provider_id,
            ) from None
        store = self._secret_store
        if store is None and locator.scheme == "keyring":
            store = default_store()
        try:
            return resolve_secret(locator, store)
        except UnresolvableSecretRefError:
            raise ModelNotConfigured(
                role,
                f"the {scheme}:// secret ref is not resolvable in this process",
                provider_id=binding.provider_id,
            ) from None
        except ImportError:
            # TM-5: the optional keyring backend is missing — a configuration
            # answer, not a 500 from deep inside the adapter.
            raise ModelNotConfigured(
                role,
                f"the {scheme}:// secret store is not importable in this process",
                provider_id=binding.provider_id,
            ) from None
