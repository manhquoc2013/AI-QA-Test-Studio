"""Event bus behind the HTTP/WS bridge (F-026, module M-008).

The event names are a frozen contract: they mirror ``WS_EVENT_NAMES`` in
``apps/desktop-ui/src/types/sop.ts`` (7 names, same spelling). ``publish``
refuses any other name, so a typo can never reach the UI as a dead event.

``publish`` is synchronous and thread-safe: the orchestrator runs on the
single-writer thread, the sockets live on uvicorn's loop, and a subscriber's
queue is fed through ``call_soon_threadsafe`` (never ``await`` from a plain
step). Zero subscribers is a no-op, not an error.
"""
from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from typing import Any, Mapping

#: The 7 names of ``WS_EVENT_NAMES`` (sop.ts:156-162) — the only legal events.
WS_EVENT_NAMES: tuple[str, ...] = (
    "session.started",
    "agent.status",
    "sop.updated",
    "test.progress",
    "healing.diff_ready",
    "session.completed",
    "session.error",
)


class UnknownEventError(ValueError):
    """publish() got a name outside :data:`WS_EVENT_NAMES`."""


@dataclass
class Subscription:
    """One connected client: its loop plus the queue the pump drains."""

    loop: asyncio.AbstractEventLoop
    queue: "asyncio.Queue[dict[str, Any]]" = field(default_factory=asyncio.Queue)
    closed: bool = False


class EventBus:
    """Fan-out of ``{"event": name, "payload": {...}}`` envelopes to subscribers."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[Subscription] = []

    # -- subscription ------------------------------------------------------
    def subscribe(self, loop: asyncio.AbstractEventLoop | None = None) -> Subscription:
        """Register a client; ``loop`` defaults to the caller's running loop."""
        target = loop if loop is not None else asyncio.get_running_loop()
        subscription = Subscription(loop=target)
        with self._lock:
            self._subscribers.append(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        with self._lock:
            if subscription in self._subscribers:
                self._subscribers.remove(subscription)
        subscription.closed = True

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)

    # -- publish -----------------------------------------------------------
    @staticmethod
    def envelope(name: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Validate ``name`` and build the wire envelope (raises UnknownEventError)."""
        if name not in WS_EVENT_NAMES:
            raise UnknownEventError(
                f"unknown WS event {name!r}; allowed: {list(WS_EVENT_NAMES)}"
            )
        if payload is None:
            body: dict[str, Any] = {}
        elif isinstance(payload, Mapping):
            body = dict(payload)
        else:
            raise TypeError(f"payload must be a mapping or None, got {type(payload)!r}")
        return {"event": name, "payload": body}

    def publish(self, name: str, payload: Mapping[str, Any] | None = None) -> int:
        """Broadcast one event to every connected client; returns the count sent.

        A closed loop (client gone, server shutting down) drops its
        subscription instead of raising into the publisher.
        """
        envelope = self.envelope(name, payload)
        with self._lock:
            targets = list(self._subscribers)
        delivered = 0
        for subscription in targets:
            if subscription.closed or subscription.loop.is_closed():
                self.unsubscribe(subscription)
                continue
            try:
                subscription.loop.call_soon_threadsafe(
                    subscription.queue.put_nowait, envelope
                )
            except RuntimeError:  # loop closed between the check and the call
                self.unsubscribe(subscription)
                continue
            delivered += 1
        return delivered
