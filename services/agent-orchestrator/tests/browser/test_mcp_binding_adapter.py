"""F-030 Playwright MCP adapter -- slice tests (WO-explorer-adapter).

Drives the real stdio stub (``stub_playwright_mcp.py``) through the adapter's
``runner`` seam: the five port capabilities, the deadline (3 attempts), one
respawn on a dead child, the scheme guard, and the provider error mapping.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.browser.mcp_binding import (  # noqa: E402
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT_MS,
    McpCallTimeout,
    McpProviderClient,
    McpUnavailable,
    PlaywrightMcpAdapter,
    PlaywrightMcpBinding,
)
from app.browser.playwright_binding import McpRunnerClient, McpToolError  # noqa: E402

from stub_playwright_mcp import StdioStubRunner  # noqa: E402

STUB = StdioStubRunner()


def _binding(**kwargs):
    return PlaywrightMcpBinding(runner=StdioStubRunner(), **kwargs)


class RecordingRunner:
    def __init__(self) -> None:
        self.calls = 0
        self.restarts = 0

    def call(self, tool, arguments):
        self.calls += 1
        raise AssertionError(f"{tool} must not reach the provider")

    def restart(self) -> None:
        self.restarts += 1


def test_f030_ac1_five_capabilities_have_the_port_shapes_through_stdio():
    binding = _binding()

    nav = binding.navigate("http://example.test/login")
    assert nav["ok"] is True and nav["status_code"] == 200
    assert nav["url"] == "http://example.test/login"
    assert nav["title"] == "Stub page"
    assert nav["payload"]["status"] == 200
    assert nav["attempts"] == 1

    snapshot = binding.snapshot("http://example.test/login")
    assert set(snapshot) == {"nodes", "truncated"}
    assert snapshot["truncated"] is False
    assert {tuple(sorted(node)) for node in snapshot["nodes"]} == {
        ("depth", "name", "ref", "role", "value")
    }
    roles = {node["role"] for node in snapshot["nodes"]}
    assert "textbox" in roles and "Iframe" not in roles

    with_iframes = binding.snapshot("http://example.test/login", include_iframes=True)
    assert "Iframe" in {node["role"] for node in with_iframes["nodes"]}

    assert binding.click("[e2]")["ok"] is True
    assert binding.type("[e1]", "alice", submit=True)["ok"] is True

    network = binding.network()
    assert {"ok", "payload", "attempts"} <= set(network)
    entries = network["payload"]
    assert [entry["resource_type"] for entry in entries] == ["xhr", "stylesheet"]
    assert {tuple(sorted(entry)) for entry in entries} == {
        ("method", "resource_type", "started_at", "status", "url")
    }

    links = binding.links()
    assert links == [{"ref": "[e1]", "name": "Next", "href": "http://example.test/next"}]

    attrs = binding.form_attributes(["[e1]"])
    assert attrs["[e1]"]["maxlength"] == 32
    assert attrs["[e1]"]["required"] is True
    binding.close()


def test_f030_ac2_non_http_schemes_are_refused_before_any_spawn():
    assert PlaywrightMcpAdapter is PlaywrightMcpBinding
    runner = RecordingRunner()
    binding = PlaywrightMcpBinding(runner=runner)
    for url in ("file:///C:/secret.txt", "data:text/html,<h1>x</h1>", "javascript:alert(1)"):
        with pytest.raises(ValueError):
            binding.navigate(url)
    assert runner.calls == 0
    assert runner.restarts == 0


def test_f030_ac3_a_hung_tool_times_out_after_three_attempts():
    runner = StdioStubRunner(env={"STUB_MODE": "hang"})
    binding = PlaywrightMcpBinding(runner=runner, timeout_ms=50)
    started = time.monotonic()
    with pytest.raises(McpCallTimeout) as info:
        binding.navigate("http://example.test/slow")
    elapsed = time.monotonic() - started
    assert info.value.attempts == 3
    # AC-3 pins three *attempts* (proved above), not three delivered calls: the
    # stub takes its lock before counting a call and the hung worker holds that
    # lock for 30 s, so a retry can be aborted before it records one (observed:
    # calls == 2). A timeout also aborts the stuck provider, so each later
    # attempt legitimately spawns a fresh one (observed: spawns == 3).
    assert runner.calls <= 3
    assert elapsed < 5.0, elapsed
    runner.close()


def test_f030_ac3_default_deadline_is_5s_over_three_attempts():
    # The done-when pins "McpCallTimeout(attempts=3) at 5000 ms"; the 5 s
    # boundary is proved above with a short timeout so the suite stays fast.
    assert DEFAULT_TIMEOUT_MS == 5000
    assert DEFAULT_MAX_RETRIES == 2
    assert PlaywrightMcpBinding(runner=RecordingRunner())._timeout_ms == 5000  # noqa: SLF001


def test_f030_ac4_a_dead_child_is_respawned_once_and_the_call_succeeds(tmp_path):
    runner = StdioStubRunner(env={"STUB_DIE_ONCE": str(tmp_path / "died.marker")})
    binding = PlaywrightMcpBinding(runner=runner, timeout_ms=2000)
    result = binding.navigate("http://example.test/after-respawn")
    assert result["ok"] is True
    assert runner.restarts == 1
    assert runner.spawns == 2
    runner.close()


def test_f030_ac5_a_child_that_stays_dead_raises_unavailable_after_one_respawn():
    runner = StdioStubRunner(env={"STUB_MODE": "die"})
    binding = PlaywrightMcpBinding(runner=runner, timeout_ms=2000)
    with pytest.raises(McpUnavailable):
        binding.navigate("http://example.test/dead")
    assert runner.restarts == 1
    runner.close()


def test_f030_unparseable_provider_text_is_a_loud_tool_error():
    class TextRunner:
        def call(self, tool, arguments):
            return "not-json: <html>"

    with pytest.raises(McpToolError):
        PlaywrightMcpBinding(runner=TextRunner()).navigate("http://example.test/x")


def test_f030_provider_client_overrides_initialize_and_iserror(monkeypatch):
    client = McpProviderClient("unused-binary")
    captured = {}

    def fake_request(self, method, params):
        captured["method"] = method
        captured["params"] = params
        return {"result": {"protocolVersion": "2024-11-05"}}

    monkeypatch.setattr(McpRunnerClient, "_request", fake_request)
    client._request("initialize", {})  # noqa: SLF001 - the override under test
    assert captured["method"] == "initialize"
    assert captured["params"]["protocolVersion"]
    assert captured["params"]["clientInfo"]["name"]

    monkeypatch.setattr(
        McpRunnerClient,
        "_request",
        lambda self, method, params: {
            "result": {"isError": True, "content": [{"type": "text", "text": "boom"}]}
        },
    )
    with pytest.raises(McpToolError) as error:
        client.call("browser_navigate", {"url": "http://example.test"})
    assert "boom" in str(error.value)

    monkeypatch.setattr(
        McpRunnerClient,
        "_request",
        lambda self, method, params: {
            "result": {"content": [{"type": "text", "text": json.dumps({"status": 200})}]}
        },
    )
    assert client.call("browser_navigate", {"url": "http://example.test"}) == {"status": 200}
