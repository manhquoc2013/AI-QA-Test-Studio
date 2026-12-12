"""Retry of a failed provisioning run (F-048).

A download that dies half-way must not leave the install stuck: the job reports
which step failed, and asking again retries it while the steps already on disk
are skipped instead of fetched twice.
"""
from __future__ import annotations

from pathlib import Path

from app.mcp import provision


class _Flaky(provision.Provisioner):
    """A step that fails the first time and succeeds the second."""

    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def _uv(self, root: Path, step: dict) -> None:  # type: ignore[override]
        self.calls += 1
        if self.calls == 1:
            raise provision.ProvisionError("kết nối bị ngắt")
        step["detail"] = "đã có sẵn"

    def _python_tools(self, root: Path, step: dict) -> None:  # type: ignore[override]
        step["detail"] = "bỏ qua"

    def _node(self, root: Path, step: dict) -> None:  # type: ignore[override]
        step["detail"] = "bỏ qua"

    def _chromium(self, root: Path, step: dict) -> None:  # type: ignore[override]
        step["detail"] = "bỏ qua"


def _settle(job: dict, tries: int = 200) -> dict:
    import time

    for _ in range(tries):
        if job["state"] != "running":
            return job
        time.sleep(0.02)
    return job


def test_a_failed_step_names_itself_and_leaves_the_rest_pending(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "runtime_root", lambda: tmp_path)
    runner = _Flaky()
    job = _settle(runner.start())

    assert job["state"] == "failed"
    assert job["steps"][0]["state"] == "failed"
    assert "kết nối bị ngắt" in (job["steps"][0]["detail"] or "")
    assert [step["state"] for step in job["steps"][1:]] == ["pending"] * 3


def test_retry_runs_again_and_finishes(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "runtime_root", lambda: tmp_path)
    runner = _Flaky()
    first = _settle(runner.start())
    assert first["state"] == "failed"

    second = _settle(runner.retry(first["id"]) or first)
    assert second["state"] == "done", second
    assert [step["state"] for step in second["steps"]] == ["done"] * 4
    assert second["id"] != first["id"], "a retry is a new job, not a rewritten one"


def test_retry_of_an_unknown_job_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "runtime_root", lambda: tmp_path)
    assert provision.Provisioner().retry("prov-missing") is None


def test_summary_never_leaks_a_local_path(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "runtime_root", lambda: tmp_path)
    runner = _Flaky()
    body = provision.Provisioner.summary(_settle(runner.start()))
    assert set(body) == {"job", "state", "steps"}
    assert str(tmp_path) not in str(body)
    assert {"id", "label", "state", "detail", "done", "total"} == set(body["steps"][0])
