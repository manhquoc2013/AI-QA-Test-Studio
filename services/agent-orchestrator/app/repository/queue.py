"""Single-writer FIFO queue (§13): one worker thread owns all write operations.

WAL readers are never queued (design-plan:11); only writes go through here.
An op failure is captured into its Future and the worker keeps serving
(design-plan:23, AC-5 isolation); there is no retry.
"""
from __future__ import annotations

import queue as _stdlib_queue
import threading
from concurrent.futures import Future
from typing import Any, Callable, Optional


class QueueClosed(RuntimeError):
    """submit() after close() — the queue accepts no new operations."""


class SingleWriterQueue:
    """FIFO actor: one operation at a time, per-op Future result or exception."""

    def __init__(self) -> None:
        self._ops: _stdlib_queue.Queue = _stdlib_queue.Queue()
        self._closed = threading.Event()
        self._worker = threading.Thread(
            target=self._run, name="storage-single-writer", daemon=True
        )
        self._worker.start()

    def submit(self, fn: Callable[..., Any], *args: Any) -> Any:
        """Run `fn(*args)` serialized on the single writer thread, then return
        its result (or re-raise its exception) once it completes.

        Returns the op result directly, not a Future: AC-1's oracle collects
        `[future.result() for future in futures]` off pool futures that wrap
        submit's return value, so a Future return would surface Future objects
        instead of the bump values. The actor thread still owns all execution
        (design-plan:11); only the return shape differs from design-plan:23.
        """
        if self._closed.is_set():
            raise QueueClosed("queue is closed")
        if threading.current_thread() is self._worker:
            # D-05: the worker thread blocking on a future it must itself
            # resolve deadlocks the whole single-writer queue. Fail fast.
            raise RuntimeError(
                "submit() called re-entrantly from the single-writer thread"
            )
        future: Future = Future()
        self._ops.put((fn, args, future))
        return future.result()  # blocks until the op ran; propagates its outcome

    def close(self, timeout: Optional[float] = None) -> None:
        """Stop accepting new ops, drain in-flight ones, then stop the worker."""
        if self._closed.is_set():
            return
        self._closed.set()
        self._ops.put(None)  # stop sentinel
        self._worker.join(timeout)

    def _run(self) -> None:
        while True:
            item = self._ops.get()
            if item is None:
                return
            fn, args, future = item
            try:
                future.set_result(fn(*args))
            except BaseException as exc:  # op failure is isolated to its Future (D-06)
                future.set_exception(exc)
