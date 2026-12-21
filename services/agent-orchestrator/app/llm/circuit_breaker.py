"""Provider cooldown & quota circuit breaker (M-029 / F-098): in-memory, stdlib-only.

State lives in this process only — no table, no env var, no file — so a restart
clears it (AC-18) and nothing about a provider's health is persisted. The
breaker decides whether a primary call may leave at all; it never retries and
never changes what a successful call returns.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable

from app.llm.adapter import LLMHTTPError, LLMTimeoutError

#: OD-4: three consecutive qualifying failures open the breaker.
DEFAULT_THRESHOLD = 3

#: SEC-M029-02: a settings value can never ask for an unbounded cooldown, so a
#: huge int cannot overflow the breaker's deadline arithmetic.
MAX_COOLDOWN_SECONDS = 24 * 60 * 60

#: OD-4 fallback when no ``models.cooldown_seconds`` row is set.
DEFAULT_COOLDOWN_SECONDS = 60

CLOSED = "closed"
OPEN = "open"
HALF_OPEN = "half_open"


def qualifying(exc: BaseException) -> bool:
    """A failure that counts against the provider: timeout, 402/429 or 5xx.

    Other 4xx (401/403/404/…) are a configuration or credential problem, not a
    provider health signal, so they never count (AC-14).
    """
    if isinstance(exc, LLMTimeoutError):
        return True
    if isinstance(exc, LLMHTTPError):
        status = int(getattr(exc, "status_code", 0) or 0)
        return status in (402, 429) or status >= 500
    return False


def clamp_cooldown(seconds: Any) -> int:
    """A non-negative int bounded to one day; junk falls back to the default."""
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        try:
            seconds = int(seconds)
        except (TypeError, ValueError):
            return DEFAULT_COOLDOWN_SECONDS
    if seconds < 0:
        return 0
    return min(seconds, MAX_COOLDOWN_SECONDS)


@dataclass
class _ProviderState:
    """One provider's breaker state; ``probing`` guards the half-open attempt."""

    consecutive_failures: int = 0
    state: str = CLOSED
    open_until: float = 0.0
    probing: bool = False


class ProviderBreaker:
    """Per-``provider_id`` closed / open / half-open state over an injected clock."""

    def __init__(
        self,
        clock: Callable[[], float] = time.monotonic,
        threshold: int = DEFAULT_THRESHOLD,
    ) -> None:
        self._clock = clock
        self._threshold = max(1, int(threshold))
        self._states: dict[str, _ProviderState] = {}

    # -- reads --------------------------------------------------------------

    def state(self, provider_id: str) -> str:
        current = self._states.get(provider_id)
        return current.state if current is not None else CLOSED

    def consecutive_failures(self, provider_id: str) -> int:
        current = self._states.get(provider_id)
        return current.consecutive_failures if current is not None else 0

    def reset(self, provider_id: str | None = None) -> None:
        """Forget one provider, or every provider (tests and a settings change)."""
        if provider_id is None:
            self._states.clear()
        else:
            self._states.pop(provider_id, None)

    # -- decisions ----------------------------------------------------------

    def allow(self, provider_id: str, cooldown_seconds: Any = DEFAULT_COOLDOWN_SECONDS) -> bool:
        """May this provider serve a primary call right now?

        ``cooldown_seconds <= 0`` disables the breaker: always allow, and the
        recorded state is reset (AC-15). An open provider is refused until its
        deadline passes, then becomes half-open for exactly one attempt.
        """
        cooldown = clamp_cooldown(cooldown_seconds)
        current = self._states.get(provider_id)
        if current is None:
            return True
        if cooldown <= 0:
            self.reset(provider_id)
            return True
        if current.state == CLOSED:
            return True
        now = self._clock()
        if current.state == OPEN:
            if now < current.open_until:
                return False
            current.state = HALF_OPEN
            current.probing = False
        if current.state == HALF_OPEN:
            if current.probing:
                return False  # one attempt at a time while half-open
            current.probing = True
            return True
        return True

    def record_success(self, provider_id: str) -> None:
        """A served call closes the breaker and clears the failure count."""
        current = self._states.get(provider_id)
        if current is None:
            return
        current.consecutive_failures = 0
        current.state = CLOSED
        current.open_until = 0.0
        current.probing = False

    def record_failure(self, provider_id: str, cooldown_seconds: Any = DEFAULT_COOLDOWN_SECONDS) -> None:
        """One qualifying failure; the third consecutive one opens the breaker."""
        cooldown = clamp_cooldown(cooldown_seconds)
        current = self._states.get(provider_id)
        if current is None:
            current = _ProviderState()
            self._states[provider_id] = current
        if cooldown <= 0:
            self.reset(provider_id)
            return
        current.consecutive_failures += 1
        if current.state == HALF_OPEN:
            # A half-open probe that failed re-opens for a full cooldown (AC-15).
            current.state = OPEN
            current.open_until = self._clock() + cooldown
            current.probing = False
            return
        if current.consecutive_failures >= self._threshold:
            current.state = OPEN
            current.open_until = self._clock() + cooldown
            current.probing = False


__all__ = [
    "CLOSED",
    "DEFAULT_COOLDOWN_SECONDS",
    "DEFAULT_THRESHOLD",
    "HALF_OPEN",
    "MAX_COOLDOWN_SECONDS",
    "OPEN",
    "ProviderBreaker",
    "clamp_cooldown",
    "qualifying",
]