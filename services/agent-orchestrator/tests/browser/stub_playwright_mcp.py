"""Stdio stub for the Playwright MCP provider + a JSON-RPC runner (F-030).

Run as a script it is a line-delimited JSON-RPC 2.0 server that answers
``initialize`` and ``tools/call`` the way ``@playwright/mcp`` does. Imported it
provides :class:`StdioStubRunner`, the ``runner`` the adapter's deadline/respawn
logic is proved against.

Modes (environment):

* ``STUB_MODE=hang``  -- a tool call sleeps far past any deadline (AC-3)
* ``STUB_MODE=die``   -- the process exits on the first tool call (AC-5)
* ``STUB_DIE_ONCE``   -- marker path: exit on the first tool call, survive after
                         the marker exists (AC-4: respawn once)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve()

SNAPSHOT_TEXT = """- RootWebArea "Stub"
  - textbox "Tên đăng nhập": ""
  - button "Đăng nhập"
"""


# -- server ----------------------------------------------------------------


def _reply(message_id, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": message_id, "result": result}) + "\n")
    sys.stdout.flush()


def _content(payload):
    return {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}


def _handle(tool, arguments):
    mode = os.environ.get("STUB_MODE", "normal")
    marker = os.environ.get("STUB_DIE_ONCE")
    if mode == "die":
        os._exit(3)
    if marker and not Path(marker).exists():
        Path(marker).write_text("died", encoding="utf-8")
        os._exit(3)
    if mode == "hang":
        time.sleep(30.0)
        return {"ok": True}
    if tool == "browser_navigate":
        return {
            "status": 200,
            "url": arguments.get("url", ""),
            "title": "Stub page",
            "links": ["http://example.test/next"],
        }
    if tool == "browser_snapshot":
        if os.environ.get("STUB_SNAPSHOT") == "text":
            return {"text": SNAPSHOT_TEXT}
        return {
            "role": "RootWebArea",
            "name": "Stub",
            "children": [
                {"role": "textbox", "name": "Tên đăng nhập", "value": "", "outerHTML": "<input>"},
                {"role": "button", "name": "Đăng nhập", "outerHTML": "<button>"},
                {"role": "Iframe", "name": "ads", "children": [{"role": "button", "name": "Ad"}]},
            ],
        }
    if tool == "browser_network_requests":
        return {
            "entries": [
                {"method": "GET", "url": "http://example.test/api/users/1", "status": 200,
                 "resourceType": "xhr", "startedDateTime": "2026-01-01T00:00:00Z"},
                {"method": "GET", "url": "http://example.test/app.css", "status": 200,
                 "resourceType": "stylesheet", "startedDateTime": "2026-01-01T00:00:01Z"},
            ]
        }
    if tool == "browser_evaluate":
        if "refs" in (arguments.get("arguments") or {}):
            return {"values": {
                "[e1]": {"type": "text", "required": True, "pattern": None, "maxlength": 32,
                         "options": None, "hidden": False},
            }}
        return {"links": [{"ref": "[e1]", "name": "Next", "href": "http://example.test/next"}]}
    if tool in ("browser_click", "browser_type"):
        return {"ok": True}
    return {"ok": False, "error": f"unknown tool {tool}"}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        message_id = message.get("id")
        method = message.get("method")
        if method == "initialize":
            _reply(message_id, {"protocolVersion": "2024-11-05", "capabilities": {},
                                "serverInfo": {"name": "stub-playwright", "version": "0"}})
        elif method == "tools/call":
            params = message.get("params") or {}
            _reply(message_id, _content(_handle(params.get("name", ""), params.get("arguments") or {})))
        elif message_id is not None:
            _reply(message_id, {})
    return 0


# -- client ----------------------------------------------------------------


class StdioStubRunner:
    """The ``runner`` seam: JSON-RPC over a real child process, restart counted."""

    def __init__(self, script: str | Path | None = None, env: dict[str, str] | None = None) -> None:
        self._script = str(script or SCRIPT)
        self._env = dict(env or {})
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._id = 0
        self.restarts = 0
        self.spawns = 0
        self.calls = 0

    def _ensure(self) -> subprocess.Popen:
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        env = dict(os.environ)
        env.update(self._env)
        self._proc = subprocess.Popen(
            [sys.executable, self._script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        self.spawns += 1
        return self._proc

    def call(self, tool: str, arguments: dict) -> object:
        with self._lock:
            proc = self._ensure()
            self._id += 1
            self.calls += 1
            request = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": self._id,
                    "method": "tools/call",
                    "params": {"name": tool, "arguments": dict(arguments)},
                },
                ensure_ascii=False,
            )
            try:
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write((request + "\n").encode("utf-8"))
                proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                raise ConnectionResetError(f"stub died before write: {exc}") from exc
            line = proc.stdout.readline()
        if not line:
            raise ConnectionResetError("stub process exited")
        message = json.loads(line.decode("utf-8"))
        result = message.get("result") or {}
        content = result.get("content")
        text = content[0].get("text") if isinstance(content, list) and content else None
        if isinstance(text, str):
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return text
        return result

    def restart(self) -> None:
        self.restarts += 1
        self.kill()

    def kill(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001 - best effort reap
            pass

    def close(self) -> None:
        self.kill()


if __name__ == "__main__":
    raise SystemExit(main())
