"""F-029 AC-6 oracle — ``McpRunnerClient.snapshot`` (module M-009, wave 1).

The Rust side of ``snapshot`` is pinned by
``crates/qa-runner-mcp/tests/tools_list.rs`` (caps, root boundary, typed tool
error) and the wire schema by ``tests/test_ipc_contract.py``. Neither test ever
crosses the Python client the coder calls, so this file pins the seam between
``BrowserCoderAgent`` and ``qa-runner-mcp``:

* a ``tools/call`` frame named ``snapshot`` carries exactly
  ``{"url", "include_iframes"}` and nothing the server does not declare;
* a blank/non-string url is refused before any process is spawned;
* ``is_error`` content and JSON-RPC errors both become ``McpToolError`` carrying
  ``tool="snapshot"`` (and the JSON-RPC code when the server sent one);
* a non-object ``content`` (a raw HTML string) never crosses the seam — ``{}``
  is returned, per ADR-003 ("no raw HTML into the LLM").

``subprocess.Popen`` is replaced by a scripted stand-in process, so the client's
own framing/validation behaviour is observed without a built Rust binary or a
real browser. Process-level behaviour against the real binary stays with the
Rust targets.
"""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from app.browser import playwright_binding
from app.browser.playwright_binding import ERROR_INVALID_PARAMS, McpRunnerClient, McpToolError

#: What a configured fixture backend returns: the reduced a11y tree only.
TREE: dict[str, Any] = {
    "nodes": [{"role": "button", "name": "Chạy kiểm thử", "ref": "e1"}],
    "meta": {"node_count": 1, "total_nodes": 1, "truncated": False, "backend": "fixture"},
}


class _FakeStdin:
    def __init__(self, proc: "ScriptedRunner") -> None:
        self._proc = proc

    def write(self, data: bytes) -> int:
        self._proc.receive(data.decode("utf-8"))
        return len(data)

    def flush(self) -> None:
        pass

    def close(self) -> None:
        self._proc.stdin_closed = True


class _FakeStdout:
    def __init__(self, proc: "ScriptedRunner") -> None:
        self._proc = proc

    def readline(self) -> bytes:
        return self._proc.drain()


class ScriptedRunner:
    """Just enough of ``subprocess.Popen`` for ``McpRunnerClient``.

    ``handler(request)`` returns a response dict (or a list of frames); every
    request the client writes is recorded in ``requests``.
    """

    def __init__(self, handler: Callable[[dict[str, Any]], Any]) -> None:
        self._handler = handler
        self._outbox: list[bytes] = []
        self.requests: list[dict[str, Any]] = []
        self.stdin = _FakeStdin(self)
        self.stdout = _FakeStdout(self)
        self.stdin_closed = False
        self.killed = False

    def receive(self, text: str) -> None:
        request = json.loads(text)
        self.requests.append(request)
        response = self._handler(request)
        frames = response if isinstance(response, list) else [response]
        for frame in frames:
            self._outbox.append((json.dumps(frame) + "\n").encode("utf-8"))

    def drain(self) -> bytes:
        return self._outbox.pop(0) if self._outbox else b""

    # -- Popen surface used by McpRunnerClient ------------------------------
    def poll(self) -> None:
        return None

    def wait(self, timeout: float | None = None) -> int:
        return 0

    def kill(self) -> None:
        self.killed = True


def _ok(request: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request["id"], "result": result}


def _server(*tool_responses: dict[str, Any]) -> Callable[[dict[str, Any]], Any]:
    """Answer ``initialize``; hand out the queued ``tools/call`` responses in order."""
    queue = list(tool_responses)

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if request["method"] == "initialize":
            return _ok(request, {"serverInfo": {"name": "qa-runner-mcp", "version": "0.1.0"}})
        assert request["method"] == "tools/call", request["method"]
        return {"jsonrpc": "2.0", "id": request["id"], **queue.pop(0)}

    return handler


@pytest.fixture
def spawn(monkeypatch):
    """Install a scripted process in place of ``subprocess.Popen``."""
    factory: dict[str, ScriptedRunner] = {}

    def _spawn(handler: Callable[[dict[str, Any]], Any]) -> ScriptedRunner:
        proc = ScriptedRunner(handler)
        factory["proc"] = proc
        shim = SimpleNamespace(
            PIPE=playwright_binding.subprocess.PIPE,
            DEVNULL=playwright_binding.subprocess.DEVNULL,
            TimeoutExpired=playwright_binding.subprocess.TimeoutExpired,
            Popen=lambda *args, **kwargs: proc,
        )
        monkeypatch.setattr(playwright_binding, "subprocess", shim)
        return proc

    return _spawn


def test_snapshot_sends_only_the_declared_arguments_and_returns_the_tree(spawn):
    proc = spawn(_server({"result": {"content": TREE, "is_error": False}}))
    client = McpRunnerClient("qa-runner-mcp")
    try:
        tree = client.snapshot("http://127.0.0.1:3210/login", include_iframes=True)
    finally:
        client.close()

    assert tree == TREE, "the reduced tree is returned as-is"
    assert [r["method"] for r in proc.requests] == ["initialize", "tools/call"]
    for request in proc.requests:
        assert request["jsonrpc"] == "2.0"
        assert isinstance(request["id"], str) and request["id"]
    call = proc.requests[1]
    assert call["params"] == {
        "name": "snapshot",
        "arguments": {"url": "http://127.0.0.1:3210/login", "include_iframes": True},
    }
    assert proc.stdin_closed, "close() closes the child's stdin"


def test_include_iframes_defaults_to_false(spawn):
    proc = spawn(_server({"result": {"content": TREE, "is_error": False}}))
    client = McpRunnerClient("qa-runner-mcp")
    try:
        client.snapshot("http://127.0.0.1:3210/")
    finally:
        client.close()
    arguments = proc.requests[1]["params"]["arguments"]
    assert arguments["include_iframes"] is False


@pytest.mark.parametrize("bad_url", ["", "   ", None, 7])
def test_a_blank_or_non_string_url_is_refused_before_spawning(monkeypatch, bad_url):
    spawned: list[tuple] = []
    shim = SimpleNamespace(
        PIPE=playwright_binding.subprocess.PIPE,
        DEVNULL=playwright_binding.subprocess.DEVNULL,
        TimeoutExpired=playwright_binding.subprocess.TimeoutExpired,
        Popen=lambda *args, **kwargs: spawned.append(args),
    )
    monkeypatch.setattr(playwright_binding, "subprocess", shim)
    client = McpRunnerClient("qa-runner-mcp")
    with pytest.raises(ValueError):
        client.snapshot(bad_url)  # type: ignore[arg-type]
    assert spawned == [], "invalid input must not spawn the runner"


def test_tool_is_error_becomes_an_mcp_error_naming_the_snapshot_tool(spawn):
    message = "snapshot backend not configured: set QA_SNAPSHOT_BACKEND=fixture"
    spawn(_server({"result": {"is_error": True, "content": {"error": message}}}))
    client = McpRunnerClient("qa-runner-mcp")
    try:
        with pytest.raises(McpToolError) as raised:
            client.snapshot("http://127.0.0.1:3210/")
    finally:
        client.close()
    assert raised.value.tool == "snapshot"
    assert raised.value.code is None, "a tool error is not a JSON-RPC error"
    assert message in str(raised.value)


def test_jsonrpc_error_code_survives_the_translation(spawn):
    spawn(
        _server(
            {
                "error": {
                    "code": ERROR_INVALID_PARAMS,
                    "message": "snapshot requires a non-empty string url",
                }
            }
        )
    )
    client = McpRunnerClient("qa-runner-mcp")
    try:
        with pytest.raises(McpToolError) as raised:
            client.snapshot("http://127.0.0.1:3210/")
    finally:
        client.close()
    assert raised.value.code == ERROR_INVALID_PARAMS
    assert raised.value.tool == "snapshot"
    assert "non-empty string url" in str(raised.value)


def test_raw_html_content_never_crosses_the_seam(spawn):
    spawn(
        _server(
            {
                "result": {
                    "content": "<html><body><button>Chạy</button></body></html>",
                    "is_error": False,
                }
            }
        )
    )
    client = McpRunnerClient("qa-runner-mcp")
    try:
        tree = client.snapshot("http://127.0.0.1:3210/")
    finally:
        client.close()
    assert tree == {}, "only a reduced dict may cross the seam (ADR-003)"
    assert isinstance(tree, dict)
