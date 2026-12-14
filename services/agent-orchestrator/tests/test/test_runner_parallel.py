"""Campaign cases run in parallel, each on its own MCP child (ADR-013).

The runner is measured where the requirement lives: four independent cases must
overlap in time, one failing case must not take its siblings down, and the merged
result must be the same shape a sequential run returned.
"""
from __future__ import annotations

import threading
import time
from typing import Any

from app.agents import runner_healer


class _Repo:
    """Only the campaign surface ``run_campaign`` touches."""

    def get_campaign(self, _scope: Any, campaign_id: str) -> dict[str, Any]:
        return {"campaign_id": campaign_id, "project_id": "PRJ-1"}

    def list_campaign_case_ids(self, _campaign_id: str) -> list[str]:
        return ["TC-1", "TC-2", "TC-3", "TC-4"]

    def update_campaign_status(self, *args: Any, **kwargs: Any) -> None:
        self.updated = (args, kwargs)

    def record_case_result(self, **kwargs: Any) -> dict[str, Any]:
        return {"run_id": kwargs["run_id"]}


class _Evidence:
    root = "."


class _Client:
    """A stand-in child: construction must not spawn anything."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def _healer(monkeypatch: Any) -> runner_healer.RunnerHealer:
    monkeypatch.setattr(runner_healer, "McpRunnerClient", _Client)
    healer = runner_healer.RunnerHealer(
        repo=_Repo(), evidence=_Evidence(), runner_binary="unused", max_parallel=4
    )
    healer._assert_runner_contained = lambda _project_id: None  # type: ignore[method-assign]
    monkeypatch.setattr(healer, "_write_campaign_report", lambda *a, **k: None)
    return healer


def test_cases_overlap_and_a_failure_is_isolated(monkeypatch: Any) -> None:
    healer = _healer(monkeypatch)
    active = {"now": 0, "peak": 0}
    lock = threading.Lock()

    def fake_run_case(_client: Any, _campaign: Any, case_id: str) -> dict[str, Any]:
        with lock:
            active["now"] += 1
            active["peak"] = max(active["peak"], active["now"])
        time.sleep(0.15)
        with lock:
            active["now"] -= 1
        if case_id == "TC-3":
            raise RuntimeError("boom")
        return {"attempts": 1, "status": "PASS", "run_id": f"RUN-{case_id}", "duration_ms": 1}

    monkeypatch.setattr(healer, "_run_case", fake_run_case)
    started = time.monotonic()
    results = healer.run_campaign("CMP-1")
    elapsed = time.monotonic() - started

    assert set(results) == {"TC-1", "TC-2", "TC-3", "TC-4"}, results
    assert active["peak"] > 1, "cases ran one after another"
    assert elapsed < 4 * 0.15, f"serial timing: {elapsed:.2f}s"
    assert results["TC-3"]["status"] == runner_healer.FAIL
    assert "boom" in results["TC-3"]["error"]
    assert [results[key]["status"] for key in ("TC-1", "TC-2", "TC-4")] == ["PASS"] * 3


def test_the_merged_order_is_deterministic(monkeypatch: Any) -> None:
    healer = _healer(monkeypatch)

    def fake_run_case(_client: Any, _campaign: Any, case_id: str) -> dict[str, Any]:
        time.sleep(0.01 * (10 - int(case_id[-1])))
        return {"attempts": 1, "status": "PASS", "run_id": f"RUN-{case_id}", "duration_ms": 1}

    monkeypatch.setattr(healer, "_run_case", fake_run_case)

    assert list(healer.run_campaign("CMP-1")) == ["TC-1", "TC-2", "TC-3", "TC-4"]


def test_parallelism_is_clamped(monkeypatch: Any) -> None:
    healer = _healer(monkeypatch)

    assert healer._parallelism(None, 0) == 1
    assert healer._parallelism(99, 4) == 4
    assert healer._parallelism(0, 4) == 1
