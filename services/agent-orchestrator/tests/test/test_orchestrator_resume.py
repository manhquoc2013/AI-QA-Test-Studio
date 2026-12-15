"""F-028 oracle — orchestrator DAG with checkpoint/resume (module M-008).

A 4-step plan crashes inside step 3 (index 2). The run must leave the durable
truth in ``task_steps`` (DONE/DONE/FAILED/PENDING), ``resume`` must continue at
the first non-DONE step without re-running the finished ones, and no step may
ever get a second row. ``cancel`` must mark every open step CANCELLED and
publish ``session.error``.

The recording bus validates every published name against the F-026 contract
without needing a socket, so the orchestrator is exercised off-loop.
"""
from __future__ import annotations

import pytest

from app.agents.orchestrator import CANCELLED, DONE, FAILED, DagStep, Orchestrator
from app.api.events import WS_EVENT_NAMES
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


class RecordingBus:
    """EventBus stand-in: records (name, payload) and enforces the name contract."""

    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    def publish(self, name: str, payload=None) -> int:
        assert name in WS_EVENT_NAMES, f"orchestrator emitted an unknown event {name!r}"
        self.events.append((name, dict(payload or {})))
        return 1

    def names(self) -> list[str]:
        return [name for name, _ in self.events]


@pytest.fixture
def env(tmp_path):
    conn = open_connection(tmp_path / "orchestrator.db")
    initialize_schema(conn)
    migrate(conn)
    repository = Repository(conn)
    project = repository.create_project(name="Dự án orchestrator")
    bus = RecordingBus()
    try:
        yield repository, project, bus
    finally:
        repository.close()
        conn.close()


def _plan(calls: list[int], crash_at: int | None = None, once: dict | None = None):
    """Four steps appending their index; ``crash_at`` raises on its first attempt."""

    def make(index: int):
        def action(key: str) -> dict:
            calls.append(index)
            if index == crash_at and once is not None and once["armed"]:
                once["armed"] = False
                raise RuntimeError("simulated crash")
            return {"step": index, "key": key}

        return action

    return [DagStep(name=f"step-{i}", action=make(i)) for i in range(4)]


def test_resume_skips_done_steps_and_completes_the_rest(env):
    repository, project, bus = env
    calls: list[int] = []
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    plan = _plan(calls, crash_at=2, once={"armed": True})

    first = orchestrator.run("R-RESUME", plan, project_id=project["project_id"])
    assert first.status == FAILED
    assert first.failed_step == 2
    # AC-1 reads the durable row, not only the returned report: RunReport is
    # built at orchestrator.py:192 independently of the update_execution_run
    # write at :182, so asserting the stored status is what proves the AC.
    stored = repository.get_execution_run("R-RESUME")
    assert stored["status"] == FAILED, "the crashed run is FAILED in execution_runs"
    assert calls == [0, 1, 2], "the crash stops the plan at step 3"
    states = [row["state"] for row in repository.get_task_steps("R-RESUME")]
    assert states == [DONE, DONE, FAILED, "PENDING"]

    resumed = orchestrator.resume("R-RESUME")
    assert resumed.status == DONE
    assert repository.get_execution_run("R-RESUME")["status"] == DONE, (
        "the completed run is DONE in execution_runs, not only in the report"
    )
    assert calls == [0, 1, 2, 2, 3], "steps 1-2 are never re-run; 3 is retried"
    assert resumed.skipped == (0, 1)
    assert resumed.executed == (2, 3)

    rows = repository.get_task_steps("R-RESUME")
    assert [row["state"] for row in rows] == [DONE, DONE, DONE, DONE]
    assert [row["step_index"] for row in rows] == [0, 1, 2, 3]
    assert [row["attempt"] for row in rows] == [1, 1, 2, 1]

    duplicates = repository._conn.execute(
        "SELECT run_id, step_index, COUNT(*) FROM task_steps"
        " GROUP BY run_id, step_index HAVING COUNT(*) > 1"
    ).fetchall()
    assert duplicates == [], "one row per (run_id, step_index) — no duplicate step records"


def test_step_keys_are_run_scoped_and_reused_after_resume(env):
    repository, project, bus = env
    keys: list[str] = []

    def make(index: int):
        def action(key: str) -> dict:
            keys.append(key)
            if index == 1 and keys.count(key) == 1:
                raise RuntimeError("simulated crash")
            return {"step": index}

        return action

    plan = [DagStep(name=f"step-{i}", action=make(i)) for i in range(3)]
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    orchestrator.run("R-KEYS", plan, project_id=project["project_id"])
    orchestrator.resume("R-KEYS")
    assert keys == ["R-KEYS:00", "R-KEYS:01", "R-KEYS:01", "R-KEYS:02"]


def test_events_are_published_on_every_state_change(env):
    repository, project, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    report = orchestrator.run(
        "R-EVENTS", _plan([], crash_at=None), project_id=project["project_id"]
    )
    assert report.status == DONE
    names = bus.names()
    assert names[0] == "session.started"
    assert names.count("agent.status") == 4
    assert names.count("test.progress") == 4
    assert names[-1] == "session.completed"
    assert bus.events[-1][1]["run_id"] == "R-EVENTS"


def test_cancel_marks_remaining_steps_and_publishes_session_error(env):
    repository, project, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    plan = _plan([], crash_at=1, once={"armed": True})
    failed = orchestrator.run("R-CANCEL", plan, project_id=project["project_id"])
    assert failed.status == FAILED

    report = orchestrator.cancel("R-CANCEL")
    assert report.status == CANCELLED
    states = [row["state"] for row in repository.get_task_steps("R-CANCEL")]
    assert states == [DONE, FAILED, CANCELLED, CANCELLED]
    name, payload = bus.events[-1]
    assert name == "session.error"
    assert payload["reason"] == "cancelled"
    assert repository.get_execution_run("R-CANCEL")["status"] == CANCELLED

    # A cancelled run never revives through resume().
    calls: list[int] = []
    revived = orchestrator.resume("R-CANCEL", _plan(calls, crash_at=None))
    assert revived.status == CANCELLED
    assert calls == []


def test_resume_without_a_known_plan_is_a_lookup_error(env):
    repository, _, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    with pytest.raises(KeyError):
        orchestrator.resume("R-UNKNOWN")


def test_run_without_project_id_refuses_a_new_run(env):
    repository, _, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    with pytest.raises(ValueError):
        orchestrator.run("R-NOPROJ", _plan([], crash_at=None))


def test_cancel_during_a_running_step_keeps_cancelled_and_emits_no_completed(env):
    repository, project, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    calls: list[str] = []

    def first(key: str) -> dict:
        calls.append(key)
        orchestrator.cancel("R-RACE")
        return {"step": 0}

    plan = [
        DagStep(name="step-0", action=first),
        DagStep(name="step-1", action=lambda key: calls.append(key)),
    ]
    report = orchestrator.run("R-RACE", plan, project_id=project["project_id"])

    assert report.status == CANCELLED
    assert calls == ["R-RACE:00"], "the cancelled step must not be overwritten or followed"
    assert repository.get_execution_run("R-RACE")["status"] == CANCELLED
    states = [row["state"] for row in repository.get_task_steps("R-RACE")]
    assert states == [CANCELLED, CANCELLED]
    assert "session.completed" not in bus.names()


def test_a_cancelled_step_stops_the_pass_without_completing_the_run(env):
    repository, project, bus = env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    failed = orchestrator.run(
        "R-STEPCANCEL", _plan([], crash_at=1, once={"armed": True}),
        project_id=project["project_id"],
    )
    assert failed.status == FAILED
    repository.cancel_open_task_steps("R-STEPCANCEL")
    calls: list[int] = []

    report = orchestrator.resume("R-STEPCANCEL", _plan(calls, crash_at=None))

    assert report.status == CANCELLED
    assert calls == [1], "the failed step resumes, then the CANCELLED step stops the pass"
    assert repository.get_execution_run("R-STEPCANCEL")["status"] != DONE
    assert "session.completed" not in bus.names()
