"""Gap tests (full-system-review-20261217): McpLifecycle restart and status edges.

Uses a stub ``McpRunnerClient`` (no subprocess) to check: missing-binary handling,
ready/stop transitions, starting twice does not orphan the first child, and a
failed spawn status never echoes a secret from the exception text.
"""
from __future__ import annotations

from pathlib import Path

from app.mcp import lifecycle


class _FakeClient:
    instances: list["_FakeClient"] = []
    fail_message: str | None = None
    close_raises: bool = False

    def __init__(self, binary: str, workspace_root=None, evidence_root=None) -> None:
        self.binary = binary
        self.workspace_root = workspace_root
        self.evidence_root = evidence_root
        self.spawned = 0
        self.closed = 0
        type(self).instances.append(self)

    def _ensure_process(self) -> None:
        self.spawned += 1
        if type(self).fail_message:
            raise RuntimeError(type(self).fail_message)

    def _request(self, method: str, params: dict) -> dict:
        assert method == "tools/list"
        return {"result": {"tools": [{"name": "run"}, {"name": "lint"}]}}

    def close(self) -> None:
        self.closed += 1
        if type(self).close_raises:
            raise RuntimeError("close failed")


def _binary(tmp_path: Path, name: str = "runner.bin") -> Path:
    path = tmp_path / name
    path.write_bytes(b"stub")
    return path


def _reset() -> None:
    _FakeClient.instances = []
    _FakeClient.fail_message = None
    _FakeClient.close_raises = False


def test_missing_binary_is_not_configured_and_stop_is_a_no_op(tmp_path, monkeypatch):
    _reset()
    monkeypatch.setattr(lifecycle, "McpRunnerClient", _FakeClient)
    missing = tmp_path / "absent.bin"
    lc = lifecycle.McpLifecycle({lifecycle.RUNNER_ENV: str(missing)})
    status = lc.start()
    assert status["runner"] == lifecycle.NOT_CONFIGURED
    assert _FakeClient.instances == []
    lc.stop()
    assert lc.status()["runner"] == lifecycle.NOT_CONFIGURED


def test_start_marks_ready_and_stop_closes_and_resets(tmp_path, monkeypatch):
    _reset()
    monkeypatch.setattr(lifecycle, "McpRunnerClient", _FakeClient)
    lc = lifecycle.McpLifecycle({lifecycle.RUNNER_ENV: str(_binary(tmp_path))})
    status = lc.start()
    assert status["runner"] == lifecycle.READY
    assert lc.detail()["runner"] == {"status": lifecycle.READY, "tools": 2}
    assert len(_FakeClient.instances) == 1
    lc.stop()
    assert _FakeClient.instances[0].closed == 1
    assert lc.status()["runner"] == lifecycle.NOT_CONFIGURED
    lc.stop()  # second stop must not close anything twice
    assert _FakeClient.instances[0].closed == 1


def test_start_twice_closes_the_previous_client(tmp_path, monkeypatch):
    _reset()
    monkeypatch.setattr(lifecycle, "McpRunnerClient", _FakeClient)
    lc = lifecycle.McpLifecycle({lifecycle.RUNNER_ENV: str(_binary(tmp_path))})
    try:
        assert lc.start()["runner"] == lifecycle.READY
        assert lc.start()["runner"] == lifecycle.READY
        assert len(_FakeClient.instances) == 2
        first_client = _FakeClient.instances[0]
        assert first_client.closed >= 1, "starting twice leaked the first spawned MCP child"
    finally:
        lc.stop()
    assert _FakeClient.instances[-1].closed >= 1


def test_failed_spawn_status_does_not_echo_a_secret_from_the_exception(tmp_path, monkeypatch):
    _reset()
    token = "tok-" + "gapLifecycleSecret0123456789"
    _FakeClient.fail_message = "spawn failed: Authorization: Bearer " + token
    monkeypatch.setattr(lifecycle, "McpRunnerClient", _FakeClient)
    lc = lifecycle.McpLifecycle({lifecycle.RUNNER_ENV: str(_binary(tmp_path))})
    status = lc.start()
    assert status["runner"] != lifecycle.READY
    assert token not in status["runner"]
    assert "gapLifecycleSecret" not in status["runner"]
    assert _FakeClient.instances[0].closed == 1
