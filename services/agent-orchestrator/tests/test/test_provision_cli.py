"""F-048: the installer's provisioning entry (`orchestrator.exe --provision`).

The NSIS hook runs that command once after the files land, shows its lines in
the detail log, and asks before retrying when the exit code is non-zero. These
tests pin the two halves of that contract without downloading anything: the
step lines the hook reads, and the exit code that makes it ask.
"""
from __future__ import annotations

from typing import Any

import orchestrator_entry


def _steps() -> list[dict[str, Any]]:
    return [
        {"id": "uv", "label": "uv", "state": "pending", "detail": None, "done": 0, "total": 0},
        {
            "id": "chromium",
            "label": "Chromium",
            "state": "pending",
            "detail": None,
            "done": 0,
            "total": 0,
        },
    ]


def test_every_step_is_printed_once_and_a_finished_job_exits_zero(
    monkeypatch: Any, capsys: Any
) -> None:
    import app.mcp.provision as provision_module

    steps = _steps()
    job: dict[str, Any] = {"state": "running", "steps": steps}
    ticks: list[int] = []

    class FakeProvisioner:
        def start(self) -> dict[str, Any]:
            return job

    def settle(_seconds: float) -> None:
        ticks.append(1)
        if len(ticks) == 1:
            steps[0]["state"] = "done"
            steps[1].update(state="running", done=3, total=4)
        else:
            steps[1]["state"] = "done"
            job["state"] = "done"

    monkeypatch.setattr(provision_module, "Provisioner", FakeProvisioner)
    monkeypatch.setattr("time.sleep", settle)

    assert orchestrator_entry.provision() == 0
    out = capsys.readouterr().out
    lines = [line for line in out.splitlines() if line]
    # One line per transition, never a repaint loop: the hook's log stays readable.
    assert lines.count("STEP uv=pending") == 1
    assert "STEP uv=done" in lines
    assert "STEP chromium=running 75%" in lines
    assert "STEP chromium=done" in lines
    assert lines[-1] == "DONE all MCP components are ready"


def test_a_failed_step_prints_its_reason_and_exits_non_zero(
    monkeypatch: Any, capsys: Any
) -> None:
    import app.mcp.provision as provision_module

    steps = _steps()
    steps[0].update(state="failed", detail="HTTP 503 từ cdn.playwright.dev")
    job: dict[str, Any] = {"state": "failed", "steps": steps}

    class FakeProvisioner:
        def start(self) -> dict[str, Any]:
            return job

    monkeypatch.setattr(provision_module, "Provisioner", FakeProvisioner)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    assert orchestrator_entry.provision() == 1
    out = capsys.readouterr().out
    assert "STEP uv=failed" in out
    assert "FAILED uv: HTTP 503 từ cdn.playwright.dev" in out
    assert "DONE" not in out
