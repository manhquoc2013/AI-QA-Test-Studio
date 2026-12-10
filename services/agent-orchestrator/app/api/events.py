"""Event bus behind the HTTP/WS bridge (F-026, module M-009).

The event names are a frozen contract: they mirror ``WS_EVENT_NAMES`` in
``apps/desktop-ui/src/types/sop.ts`` (7 names, same spelling). ``publish``
refuses any other name, so a typo can never reach the UI as a dead event.

``publish`` is synchronous and thread-safe: the orchestrator runs on the
single-writer thread, the sockets live on uvicorn's loop, and a subscriber's
queue is fed through ``call_soon_threadsafe`` (never ``await`` from a plain
step). Zero subscribers is a no-op, not an error.

Fan-out is bounded (DR-3, TM-3): every subscription owns a
``asyncio.Queue(maxsize=MAX_QUEUE_SIZE)``. A subscriber that cannot keep up is
a laggard — it is unsubscribed and its ``on_overflow`` hook (the socket owner)
is asked to close with 1013, so one stalled UI window can never grow the
process without bound or stall the publisher.
"""
from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional

#: Frames one subscriber may lag behind before it is considered stalled (DR-3).
MAX_QUEUE_SIZE = 256
#: RFC 6455 "Try Again Later" — the code a dropped laggard is closed with.
OVERFLOW_CLOSE_CODE = 1013

#: The 8 names of ``WS_EVENT_NAMES`` (sop.ts:156-162 + M-015) — the only legal events.
WS_EVENT_NAMES: tuple[str, ...] = (
    "session.started",
    "agent.status",
    "sop.updated",
    "test.progress",
    "healing.diff_ready",
    "session.completed",
    "session.error",
    "settings.changed",
)


class UnknownEventError(ValueError):
    """publish() got a name outside :data:`WS_EVENT_NAMES`."""


@dataclass
class Subscription:
    """One connected client: its loop plus the bounded queue the pump drains."""

    loop: asyncio.AbstractEventLoop
    queue: "asyncio.Queue[dict[str, Any]]" = field(
        default_factory=lambda: asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
    )
    closed: bool = False
    overflowed: bool = False
    #: Frames published but not yet handed to the socket (queued + in flight).
    pending: int = 0
    #: Set by the socket owner: close the client (1013) when the queue overflows.
    on_overflow: Optional[Callable[[], None]] = None
    _pending_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def reserve(self) -> bool:
        """Claim one delivery slot; False when the client is already a laggard."""
        with self._pending_lock:
            if self.pending >= MAX_QUEUE_SIZE:
                return False
            self.pending += 1
            return True

    def release(self) -> None:
        """One frame reached the socket — free its slot."""
        with self._pending_lock:
            if self.pending > 0:
                self.pending -= 1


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
        """Broadcast one event to every connected client; returns the count queued.

        A closed loop (client gone, server shutting down) drops its
        subscription instead of raising into the publisher. A subscriber whose
        bounded queue is already full is a laggard: it is unsubscribed and its
        ``on_overflow`` hook (the socket owner) is asked to close with 1013,
        rather than growing memory (TM-3, NFR-6).
        """
        envelope = self.envelope(name, payload)
        with self._lock:
            targets = list(self._subscribers)
        delivered = 0
        for subscription in targets:
            if subscription.closed or subscription.loop.is_closed():
                self.unsubscribe(subscription)
                continue
            if not subscription.reserve():
                # MAX_QUEUE_SIZE frames are already undelivered: the burst is
                # the stalling signal, so the frame that would make it 257
                # drops the subscriber instead of growing memory (TM-3).
                self._schedule_drop(subscription)
                continue
            try:
                subscription.loop.call_soon_threadsafe(
                    self._offer, subscription, envelope
                )
            except RuntimeError:  # loop closed between the check and the call
                subscription.release()
                self.unsubscribe(subscription)
                continue
            delivered += 1
        return delivered

    def _schedule_drop(self, subscription: Subscription) -> None:
        """Announce a drop on the subscriber's own loop, or drop inline if it is gone."""
        try:
            subscription.loop.call_soon_threadsafe(self._drop_laggard, subscription)
        except RuntimeError:  # loop closed between the check and the call
            self.unsubscribe(subscription)

    def _offer(self, subscription: Subscription, envelope: dict[str, Any]) -> None:
        """Runs on the subscriber's loop: enqueue, or drop a full-queue laggard."""
        if subscription.closed:
            return
        try:
            subscription.queue.put_nowait(envelope)
        except asyncio.QueueFull:
            self._drop_laggard(subscription)

    def _drop_laggard(self, subscription: Subscription) -> None:
        """Unsubscribe a stalled client and let its owner close the socket (1013)."""
        subscription.overflowed = True
        self.unsubscribe(subscription)
        callback = subscription.on_overflow
        if callback is None:
            return
        try:
            callback()
        except RuntimeError:  # loop shutting down while the drop is announced
            return
