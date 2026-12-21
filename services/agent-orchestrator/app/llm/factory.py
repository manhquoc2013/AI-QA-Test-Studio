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

from collections.abc import Mapping
from functools import lru_cache
from inspect import signature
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
)
from app.llm.binding_resolver import (
    ModelNotConfigured,
    ResolvedBinding,
    resolve_binding,
)
from app.models.bindings import read_bindings, read_providers
from app.security.secrets import UnresolvableSecretRefError, parse_secret_ref, resolve_secret


#: HTTP statuses that mean "this provider is out of room right now, try the
#: other one": 429 Too Many Requests (rate limit / daily or monthly quota) and
#: 402 Payment Required (credits exhausted, e.g. OpenRouter / DeepSeek).
QUOTA_STATUS_CODES: frozenset[int] = frozenset({402, 429})


def _fallback_eligible(status_code: int) -> bool:
    """Whether an HTTP refusal should move the call to the fallback provider."""
    return status_code >= 500 or status_code in QUOTA_STATUS_CODES


@lru_cache(maxsize=1)
def _runtime_accepts_role() -> bool:
    """True once :class:`AgentRuntime` takes ``role`` (M-028 role attribution)."""
    return "role" in signature(AgentRuntime.__init__).parameters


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
    """Primary client, with one fallback on 5xx/timeout/quota exhaustion."""

    def __init__(self, primary: LLMClient, fallback: LLMClient) -> None:
        self._primary = primary
        self._fallback = fallback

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
        try:
            return _complete(
                self._primary,
                system=system,
                user=user,
                model=model,
                max_tokens=max_tokens,
                reasoning_effort=reasoning_effort,
                temperature=temperature,
            )
        except LLMTimeoutError:
            return _complete(
                self._fallback,
                system=system,
                user=user,
                model=model,
                max_tokens=max_tokens,
                reasoning_effort=reasoning_effort,
                temperature=temperature,
            )
        except LLMHTTPError as exc:
            if _fallback_eligible(exc.status_code):
                return _complete(
                    self._fallback,
                    system=system,
                    user=user,
                    model=model,
                    max_tokens=max_tokens,
                    reasoning_effort=reasoning_effort,
                    temperature=temperature,
                )
            raise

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
        attempt = {
            "messages": messages,
            "tools": tools,
            "model": model,
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
        }
        try:
            return _chat(self._primary, **attempt)
        except LLMTimeoutError:
            return _chat(self._fallback, **attempt)
        except LLMHTTPError as exc:
            if _fallback_eligible(exc.status_code):
                return _chat(self._fallback, **attempt)
            raise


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
    ) -> None:
        self._settings = settings
        self._scope = scope
        self._scope_id = scope_id
        self._secret_store = secret_store
        self._probe_cache = probe_cache
        # M-019 / D-6: the trail seam, so a runtime this factory builds writes to the
        # trail of the app that owns it instead of whatever app booted last.
        self._selection_trail = selection_trail
        self._selection_app = selection_app

    # -- bindings ----------------------------------------------------------

    def resolve_binding(self, role: str) -> ResolvedBinding:
        return resolve_binding(self._settings, role, scope=self._scope, scope_id=self._scope_id)

    def client_for(self, role: str) -> LLMClient:
        binding = self.resolve_binding(role)
        primary = self._client(binding, role)
        if binding.fallback is None:
            return primary
        return FallbackClient(primary, self._client(binding.fallback, role))

    def runtime_for(
        self,
        role: str,
        *,
        skill_pins: Any = None,
        project_id: str | None = None,
        workspace_id: str | None = None,
    ) -> AgentRuntime:
        # M-017: the runtime reads the reasoning override ladder over the same
        # store the client was resolved from (F-062-AC-2), and the M-016 binding's
        # max_tokens is the base the level multiplier scales (F-063-AC-3, OD-4).
        # M-019 D-4: a caller holding the request's layer hands its pin map in;
        # omitted, the runtime resolves ``skills.pins`` at its own scope per step.
        # M-017 scope: without an explicit pair the runtime falls back to the
        # most recently updated project, so a caller that knows its scope passes it.
        binding = self.resolve_binding(role)
        client = self._client(binding, role)
        if binding.fallback is not None:
            client = FallbackClient(client, self._client(binding.fallback, role))
        kwargs: dict[str, Any] = {
            "settings": self._settings,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "base_max_tokens": binding.max_tokens,
            "selection_trail": self._selection_trail,
            "selection_app": self._selection_app,
            "skill_pins": skill_pins,
        }
        # M-028 / F-094: the runtime learns its canonical catalog role (alias
        # normalised, e.g. ``browser_coder`` -> ``optimizer``) once its
        # constructor accepts ``role``; the factory is the one seam that maps it.
        if _runtime_accepts_role():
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

    def _client(self, binding: ResolvedBinding, role: str) -> OpenAICompatibleClient:
        api_key = self._open_secret(binding, role)
        return OpenAICompatibleClient(
            binding.base_url, api_key, binding.model, timeout=binding.timeout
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
