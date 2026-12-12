"""Line-delimited JSON-RPC client for one stdio MCP child (ADR-012 §Decision).

One request is outstanding per client at a time — the monitor thread does the
probing — so a single lock plus a reader thread is enough; no asyncio, no
selector differences between Windows and POSIX.
"""
from __future__ import annotations

import json
import queue
import subprocess
import threading
from typing import Any


class McpClientError(RuntimeError):
    """Base for the two ways a probe can fail: too slow, or the child is gone."""


class McpTimeout(McpClientError):
    """No reply inside ``health.timeout_ms`` — one miss, never an exception outward."""


class McpClosed(McpClientError):
    """The child exited (or closed stdout) before replying."""


class McpRpcError(McpClientError):
    """The child answered with a JSON-RPC error object."""


_CLOSED = object()


class StdioClient:
    """A thin, reusable JSON-RPC-over-stdio session around a ``Popen``."""

    def __init__(self, proc: subprocess.Popen) -> None:
        self._proc = proc
        self._lock = threading.Lock()
        self._next_id = 0
        self._lines: queue.Queue[Any] = queue.Queue()
        self._reader = threading.Thread(target=self._pump, name="mcp-reader", daemon=True)
        self._reader.start()

    @property
    def pid(self) -> int | None:
        return self._proc.pid

    def _pump(self) -> None:
        stdout = self._proc.stdout
        if stdout is None:
            self._lines.put(_CLOSED)
            return
        try:
            for line in stdout:
                if line and line.strip():
                    self._lines.put(line)
        except (ValueError, OSError):
            pass
        finally:
            self._lines.put(_CLOSED)

    def alive(self) -> bool:
        return self._proc.poll() is None

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        """Send a JSON-RPC notification (no id, no reply) — the MCP handshake needs one."""
        with self._lock:
            stdin = self._proc.stdin
            if stdin is None or not self.alive():
                raise McpClosed("child is gone")
            try:
                stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}}) + "\n")
                stdin.flush()
            except (BrokenPipeError, OSError, ValueError) as exc:
                raise McpClosed(f"cannot write to child: {exc}") from None

    def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float,
    ) -> dict[str, Any]:
        import time

        with self._lock:
            if not self.alive():
                raise McpClosed(f"child pid {self._proc.pid} already exited")
            self._next_id += 1
            ident = self._next_id
            payload = {"jsonrpc": "2.0", "id": ident, "method": method, "params": params or {}}
            stdin = self._proc.stdin
            if stdin is None:
                raise McpClosed("child stdin is not piped")
            try:
                stdin.write(json.dumps(payload) + "\n")
                stdin.flush()
            except (BrokenPipeError, OSError, ValueError) as exc:
                raise McpClosed(f"cannot write to child: {exc}") from None

            deadline = time.monotonic() + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise McpTimeout(f"no reply to {method!r} within {timeout:.2f}s")
                try:
                    raw = self._lines.get(timeout=remaining)
                except queue.Empty:
                    raise McpTimeout(
                        f"no reply to {method!r} within {timeout:.2f}s"
                    ) from None
                if raw is _CLOSED:
                    raise McpClosed(f"child pid {self._proc.pid} closed its stdout")
                try:
                    message = json.loads(raw)
                except json.JSONDecodeError:
                    continue  # a stray non-JSON line is not this request's answer
                if not isinstance(message, dict) or message.get("id") != ident:
                    continue
                if "error" in message:
                    raise McpRpcError(f"{method!r} failed: {message['error']}")
                result = message.get("result")
                return result if isinstance(result, dict) else {}

    def close(self) -> None:
        for stream in (self._proc.stdin, self._proc.stdout):
            try:
                if stream is not None:
                    stream.close()
            except (OSError, ValueError):
                pass
