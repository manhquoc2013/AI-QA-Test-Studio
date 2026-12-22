"""F-117 oracle — dynamic agent planning on the Orchestrator (M-004, AC-25..AC-31).

Exercises the public contract fixed by design/00-design-plan.md D-1..D-3:
``Orchestrator.run_dynamic`` (plan -> validate -> seed ``task_steps`` -> execute),
the M-023 plan memory row (best-effort, opt-in, masked, project-scoped),
``resume(run_id)`` rebuilding the plan from memory across processes, the
untouched F-028 explicit-plan path, and the ``runtime_planner`` replay seam.
No network, no new dependency; real SQLite schema v9 through ``Repository``.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from app.agents.orchestrator import (
    CANCELLED,
    DONE,
    FAILED,
    PENDING,
    DagStep,
    Orchestrator,
    PlanRequest,
    Planner,
    RunReport,
    StepAction,
    runtime_planner,
)
from app.agents.runtime import StepFailed
from app.api.events import WS_EVENT_NAMES
from app.memory.recall import recall
from app.memory.settings import ENABLED_KEY
from app.memory.store import KINDS, MAX_CONTENT_CHARS, MemoryStore
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate

_MASKED_KEY = "[REDACTED_" + "API_KEY]"


class RecordingBus:
    """EventBus stand-in that records payloads and enforces the F-026 name contract."""

    def __init__(
        self, on_publish: Callable[[str, dict[str, Any]], None] | None = None
    ) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []
        self._on_publish = on_publish

    def publish(self, name: str, payload: dict[str, Any] | None = None) -> int:
        assert name in WS_EVENT_NAMES, f"orchestrator emitted an unknown event {name!r}"
        body = dict(payload or {})
        self.events.append((name, body))
        if self._on_publish is not None:
            self._on_publish(name, body)
        return 1

    def names(self) -> list[str]:
        return [name for name, _ in self.events]


class _ResolvedSetting:
    def __init__(
        self, *, is_set: bool, value: Any = None, scope: str | None = None
    ) -> None:
        self.is_set = is_set
        self.value = value
        self.source = {"scope": scope} if scope is not None else {}


class MemorySettings:
    """Minimal SettingsStore stand-in for the M-023 ``memory.enabled`` reader."""

    def __init__(self, *, enabled: bool = False) -> None:
        self.enabled = enabled

    def resolve(self, *, key: str, scope: str, scope_id: str = "") -> _ResolvedSetting:
        if key == ENABLED_KEY and self.enabled:
            return _ResolvedSetting(is_set=True, value=True, scope=scope)
        return _ResolvedSetting(is_set=False)


@pytest.fixture
def env(tmp_path):
    conn = open_connection(tmp_path / "planning.db")
    initialize_schema(conn)
    migrate(conn)
    repository = Repository(conn)
    project = repository.create_project(name="Dự án planning")
    other = repository.create_project(name="Dự án khác")
    try:
        yield repository, project, other
    finally:
        repository.close()
        conn.close()


_MEMORY_COLUMNS = (
    "id",
    "project_id",
    "kind",
    "content",
    "fingerprint",
    "source_kind",
    "source_id",
    "status",
)


def _memory_rows(repository: Repository, project_id: str) -> list[dict[str, Any]]:
    rows = repository.connection.execute(
        "SELECT id, project_id, kind, content, fingerprint, source_kind, source_id, status"
        " FROM project_memories WHERE project_id = ? ORDER BY created_at, id",
        (project_id,),
    ).fetchall()
    return [{key: row[key] for key in _MEMORY_COLUMNS} for row in rows]


def _plan_memory_rows(
    repository: Repository, project_id: str, run_id: str | None = None
) -> list[dict[str, Any]]:
    rows = [
        row
        for row in _memory_rows(repository, project_id)
        if row["source_kind"] == "orchestrator_plan"
    ]
    if run_id is not None:
        rows = [row for row in rows if row["source_id"] == run_id]
    return rows


def _recording_step_action(calls: list[tuple[str, int, str]]) -> StepAction:
    def factory(name: str, index: int) -> Callable[[str], dict[str, Any]]:
        def action(step_key: str) -> dict[str, Any]:
            calls.append((name, index, step_key))
            return {"step": name, "index": index, "key": step_key}

        return action

    return factory


def _static_planner(names: list[str]) -> Planner:
    def planner(request: PlanRequest) -> list[str]:
        return list(names)

    return planner


def test_ac25_dynamic_plan_seeds_trimmed_steps_in_order_then_executes(env):
    repository, project, _ = env
    project_id = project["project_id"]
    run_id = "R-AC25"
    intent = "plan the checkout regression"
    requests: list[PlanRequest] = []
    rows_at_planner: list[int] = []
    rows_at_started: dict[str, list[dict[str, Any]]] = {}

    def planner(request: PlanRequest) -> list[str]:
        requests.append(request)
        rows_at_planner.append(len(repository.get_task_steps(run_id)))
        return ["  inspect login  ", "drive checkout", "  verify order  "]

    def on_publish(name: str, _payload: dict[str, Any]) -> None:
        if name == "session.started":
            rows_at_started["rows"] = repository.get_task_steps(run_id)

    bus = RecordingBus(on_publish=on_publish)
    calls: list[tuple[str, int, str]] = []
    orchestrator = Orchestrator(
        repository, runtime=None, events=bus, step_action=_recording_step_action(calls)
    )

    report = orchestrator.run_dynamic(
        run_id, project_id=project_id, intent=intent, planner=planner
    )

    assert len(requests) == 1
    assert requests[0] == PlanRequest(
        run_id=run_id,
        project_id=project_id,
        intent=intent,
        step_key=Orchestrator.plan_step_key(run_id),
    )
    assert requests[0].step_key == f"{run_id}:plan"
    assert rows_at_planner == [0], "planner runs before any task_steps row exists"

    started = [payload for name, payload in bus.events if name == "session.started"]
    assert len(started) == 1
    assert started[0]["run_id"] == run_id
    assert started[0]["project_id"] == project_id
    assert started[0]["steps"] == 3

    snapshot = rows_at_started["rows"]
    assert [row["step_index"] for row in snapshot] == [0, 1, 2]
    assert [row["step_name"] for row in snapshot] == [
        "inspect login",
        "drive checkout",
        "verify order",
    ]
    assert [row["state"] for row in snapshot] == [PENDING, PENDING, PENDING]

    assert isinstance(report, RunReport)
    assert report.run_id == run_id
    assert report.status == DONE
    assert report.executed == (0, 1, 2)
    assert report.skipped == ()
    assert calls == [
        ("inspect login", 0, f"{run_id}:00"),
        ("drive checkout", 1, f"{run_id}:01"),
        ("verify order", 2, f"{run_id}:02"),
    ]
    rows = repository.get_task_steps(run_id)
    assert [row["step_name"] for row in rows] == [
        "inspect login",
        "drive checkout",
        "verify order",
    ]
    assert [row["state"] for row in rows] == [DONE, DONE, DONE]
    assert repository.get_execution_run(run_id)["status"] == DONE
    assert bus.names().count("test.progress") == 3
    assert bus.names()[-1] == "session.completed"
    assert bus.events[-1][1]["steps"] == 3


def test_ac26_invalid_plan_and_planner_crash_write_nothing(env):
    repository, project, _ = env
    project_id = project["project_id"]
    run_id = "R-AC26"
    factory_calls: list[tuple[str, int]] = []
    action_calls: list[tuple[str, str]] = []

    def step_action(name: str, index: int):
        factory_calls.append((name, index))

        def action(step_key: str) -> dict[str, Any]:
            action_calls.append((name, step_key))
            return {"ok": True}

        return action

    def assert_nothing_written(bus: RecordingBus, label: str) -> None:
        assert bus.events == [], f"{label}: no event may be emitted"
        assert repository.get_task_steps(run_id) == [], f"{label}: no task_steps row"
        assert repository.get_execution_run(run_id) == {}, f"{label}: no execution_runs row"
        memory_count = repository.connection.execute(
            "SELECT COUNT(*) FROM project_memories WHERE project_id = ?", (project_id,)
        ).fetchone()[0]
        assert memory_count == 0, f"{label}: no memory row"
        assert factory_calls == [], f"{label}: step_action must not be built"
        assert action_calls == [], f"{label}: no action may run"

    bad_plans = [
        ("empty list", lambda request: []),
        ("blank name", lambda request: ["build", "   "]),
        ("str container", lambda request: "build tests"),
        ("bytes container", lambda request: b"build tests"),
        ("non-string item", lambda request: ["build", 42]),
    ]
    for label, planner in bad_plans:
        bus = RecordingBus()
        orchestrator = Orchestrator(repository, events=bus, step_action=step_action)
        with pytest.raises(ValueError):
            orchestrator.run_dynamic(
                run_id, project_id=project_id, intent="intent", planner=planner
            )
        assert_nothing_written(bus, label)

    crash = RuntimeError("planner exploded")

    def crashing_planner(request):
        raise crash

    bus = RecordingBus()
    orchestrator = Orchestrator(repository, events=bus, step_action=step_action)
    with pytest.raises(RuntimeError) as excinfo:
        orchestrator.run_dynamic(
            run_id, project_id=project_id, intent="intent", planner=crashing_planner
        )
    assert excinfo.value is crash, "planner crash propagates unchanged"
    assert_nothing_written(bus, "planner crash")

    step_failed = StepFailed(
        Orchestrator.plan_step_key(run_id), "budget_exceeded", 1, ("pre-call budget",)
    )

    def failing_planner(request):
        raise step_failed

    bus = RecordingBus()
    orchestrator = Orchestrator(repository, events=bus, step_action=step_action)
    with pytest.raises(StepFailed) as excinfo:
        orchestrator.run_dynamic(
            run_id, project_id=project_id, intent="intent", planner=failing_planner
        )
    assert excinfo.value is step_failed, "StepFailed propagates unchanged"
    assert_nothing_written(bus, "StepFailed")

    bus = RecordingBus()
    orchestrator = Orchestrator(repository, events=bus, step_action=step_action)
    with pytest.raises(ValueError):
        orchestrator.run_dynamic(run_id, project_id=project_id, intent="intent")
    assert_nothing_written(bus, "missing planner")

    seen: list[PlanRequest] = []

    def spy_planner(request: PlanRequest) -> list[str]:
        seen.append(request)
        return ["valid"]

    bus = RecordingBus()
    orchestrator = Orchestrator(repository, events=bus, step_action=step_action)
    with pytest.raises(ValueError):
        orchestrator.run_dynamic(
            run_id, project_id="", intent="intent", planner=spy_planner
        )
    assert seen == [], "empty project_id is refused before the planner runs"
    assert_nothing_written(bus, "empty project_id")


def test_ac27_memory_row_scope_mask_dedupe_and_disabled(env):
    repository, project, other = env
    project_id = project["project_id"]
    other_pid = other["project_id"]
    settings = MemorySettings(enabled=True)
    run_id = "R-AC27"
    secret = "sk-abc1234567890"
    padded_names = [
        f"  rotate key {secret}  ",
        f"  ignore project {other_pid}  ",
        "  verify order  ",
    ]
    calls: list[tuple[str, int, str]] = []
    orchestrator = Orchestrator(
        repository,
        events=RecordingBus(),
        settings=settings,
        step_action=_recording_step_action(calls),
    )

    report = orchestrator.run_dynamic(
        run_id,
        project_id=project_id,
        intent="rotate the integration key",
        planner=_static_planner(padded_names),
    )

    assert report.status == DONE and report.executed == (0, 1, 2)
    plan_rows = _plan_memory_rows(repository, project_id, run_id)
    assert len(plan_rows) == 1
    row = plan_rows[0]
    assert row["project_id"] == project_id
    assert row["kind"] == "decision" and row["kind"] in KINDS
    assert row["source_kind"] == "orchestrator_plan"
    assert row["source_id"] == run_id
    assert row["status"] == "active"
    assert secret not in row["content"], "stored plan content is masked before persistence"
    assert _MASKED_KEY in row["content"]
    expected_content = json.dumps(
        {
            "run_id": run_id,
            "sub_goals": [
                {"index": 0, "name": f"rotate key {_MASKED_KEY}"},
                {"index": 1, "name": f"ignore project {other_pid}"},
                {"index": 2, "name": "verify order"},
            ],
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    assert row["content"] == expected_content
    assert _memory_rows(repository, other_pid) == [], "planner output never picks project_id"
    assert _plan_memory_rows(repository, project_id) == [row]

    row_id = row["id"]
    second = Orchestrator(
        repository,
        events=RecordingBus(),
        settings=settings,
        step_action=_recording_step_action([]),
    )
    again = second.run_dynamic(
        run_id,
        project_id=project_id,
        intent="rotate the integration key",
        planner=_static_planner(padded_names),
    )
    assert again.status == DONE and again.skipped == (0, 1, 2)
    deduped = _plan_memory_rows(repository, project_id, run_id)
    assert len(deduped) == 1, "re-writing the same plan dedupes to one active row"
    assert deduped[0]["id"] == row_id
    assert _memory_rows(repository, project_id) == deduped

    for disabled_run, disabled_settings in (
        ("R-AC27-OFF-DEFAULT", None),
        ("R-AC27-OFF-FALSE", MemorySettings(enabled=False)),
    ):
        calls_off: list[tuple[str, int, str]] = []
        off = Orchestrator(
            repository,
            events=RecordingBus(),
            settings=disabled_settings,
            step_action=_recording_step_action(calls_off),
        )
        off_report = off.run_dynamic(
            disabled_run,
            project_id=other_pid,
            intent="run without memory",
            planner=_static_planner(["first goal", "second goal"]),
        )
        assert off_report.status == DONE
        assert off_report.executed == (0, 1)
        assert [r["step_name"] for r in repository.get_task_steps(disabled_run)] == [
            "first goal",
            "second goal",
        ]
    assert _memory_rows(repository, other_pid) == []


def test_ac28_resume_without_plan_rebuilds_from_memory(env):
    repository, project, _ = env
    project_id = project["project_id"]
    settings = MemorySettings(enabled=True)
    run_id = "R-AC28"
    names = ["inspect login flow", "run smoke suite", "publish report"]

    def crashing_step_action(name: str, index: int):
        def action(step_key: str) -> dict[str, Any]:
            if index == 1:
                raise RuntimeError("step 1 crashed")
            return {"step": name, "key": step_key}

        return action

    first = Orchestrator(repository, events=RecordingBus(), settings=settings)
    report = first.run_dynamic(
        run_id,
        project_id=project_id,
        intent="verify the checkout flow",
        planner=_static_planner(names),
        step_action=crashing_step_action,
    )
    assert report.status == FAILED and report.failed_step == 1
    assert [row["state"] for row in repository.get_task_steps(run_id)] == [
        DONE,
        FAILED,
        PENDING,
    ]

    hits = recall(repository.connection, project_id, "inspect login", settings=settings)
    stored_rows = _plan_memory_rows(repository, project_id, run_id)
    assert len(stored_rows) == 1
    assert any(
        hit["id"] == stored_rows[0]["id"]
        and hit["source_kind"] == "orchestrator_plan"
        and hit["source_id"] == run_id
        for hit in hits
    ), "a later batch recalling by sub-goal text receives the stored plan row"

    resumed_calls: list[tuple[str, int, str]] = []
    fresh = Orchestrator(repository, events=RecordingBus(), settings=settings)
    resumed = fresh.resume(run_id, step_action=_recording_step_action(resumed_calls))

    assert resumed.status == DONE
    assert resumed.skipped == (0,)
    assert resumed.executed == (1, 2)
    assert resumed_calls == [
        ("run smoke suite", 1, f"{run_id}:01"),
        ("publish report", 2, f"{run_id}:02"),
    ], "DONE step 0 is never re-run after the memory rebuild"
    rows = repository.get_task_steps(run_id)
    assert [row["state"] for row in rows] == [DONE, DONE, DONE]
    assert [row["step_index"] for row in rows] == [0, 1, 2]
    assert [row["step_name"] for row in rows] == names
    duplicates = repository.connection.execute(
        "SELECT run_id, step_index, COUNT(*) FROM task_steps"
        " GROUP BY run_id, step_index HAVING COUNT(*) > 1"
    ).fetchall()
    assert duplicates == [], "resume creates no second row per (run_id, step_index)"
    assert len(_plan_memory_rows(repository, project_id, run_id)) == 1

    disabled_fresh = Orchestrator(
        repository, events=RecordingBus(), settings=MemorySettings(enabled=False)
    )
    with pytest.raises(KeyError):
        disabled_fresh.resume(run_id)
    enabled_fresh = Orchestrator(repository, events=RecordingBus(), settings=settings)
    with pytest.raises(KeyError):
        enabled_fresh.resume("R-AC28-UNKNOWN")
    repository.record_execution_run(
        run_id="R-AC28-NOPLAN",
        project_id=project_id,
        runner_type="orchestrator",
        status="RUNNING",
    )
    with pytest.raises(KeyError):
        enabled_fresh.resume("R-AC28-NOPLAN")

    off_run = "R-AC28-OFF"
    off = Orchestrator(repository, events=RecordingBus(), settings=MemorySettings(enabled=False))
    off_report = off.run_dynamic(
        off_run,
        project_id=project_id,
        intent="run without memory",
        planner=_static_planner(["alpha step", "beta step"]),
        step_action=crashing_step_action,
    )
    assert off_report.status == FAILED
    assert _plan_memory_rows(repository, project_id, off_run) == []
    with pytest.raises(KeyError):
        Orchestrator(
            repository, events=RecordingBus(), settings=MemorySettings(enabled=False)
        ).resume(off_run)

    noact_run = "R-AC28-NOACT"
    starter = Orchestrator(repository, events=RecordingBus(), settings=settings)
    started = starter.run_dynamic(
        noact_run,
        project_id=project_id,
        intent="fail midway",
        planner=_static_planner(["first task", "second task"]),
        step_action=crashing_step_action,
    )
    assert started.status == FAILED
    no_action = Orchestrator(repository, events=RecordingBus(), settings=settings)
    with pytest.raises(ValueError):
        no_action.resume(noact_run)
    assert [row["state"] for row in repository.get_task_steps(noact_run)] == [
        DONE,
        FAILED,
        PENDING,
    ]


def test_ac29_explicit_plan_path_unchanged(env):
    repository, project, _ = env
    project_id = project["project_id"]
    planner_calls: list[PlanRequest] = []

    def forbidden_planner(request: PlanRequest) -> list[str]:
        planner_calls.append(request)
        raise AssertionError("planner must not be called on the explicit F-028 path")

    bus = RecordingBus()
    orchestrator = Orchestrator(
        repository,
        events=bus,
        settings=MemorySettings(enabled=True),
        planner=forbidden_planner,
    )
    calls: list[int] = []
    armed = {"armed": True}

    def make(index: int):
        def action(step_key: str) -> dict[str, Any]:
            calls.append(index)
            if index == 1 and armed["armed"]:
                armed["armed"] = False
                raise RuntimeError("simulated crash")
            return {"step": index, "key": step_key}

        return action

    def plan():
        return [DagStep(name=f"step-{index}", action=make(index)) for index in range(3)]

    first = orchestrator.run("R-AC29", plan(), project_id=project_id)
    assert first.status == FAILED and first.failed_step == 1
    assert repository.get_execution_run("R-AC29")["status"] == FAILED
    assert [row["state"] for row in repository.get_task_steps("R-AC29")] == [
        DONE,
        FAILED,
        PENDING,
    ]
    assert calls == [0, 1]
    assert bus.names()[0] == "session.started"
    assert bus.events[0][1]["steps"] == 3
    assert bus.names().count("test.progress") == 1
    assert bus.names()[-1] == "session.error"
    assert planner_calls == []

    resumed = orchestrator.resume("R-AC29", plan())
    assert resumed.status == DONE
    assert resumed.skipped == (0,)
    assert resumed.executed == (1, 2)
    assert calls == [0, 1, 1, 2]
    assert [row["state"] for row in repository.get_task_steps("R-AC29")] == [
        DONE,
        DONE,
        DONE,
    ]
    assert repository.get_execution_run("R-AC29")["status"] == DONE
    duplicates = repository.connection.execute(
        "SELECT run_id, step_index, COUNT(*) FROM task_steps"
        " GROUP BY run_id, step_index HAVING COUNT(*) > 1"
    ).fetchall()
    assert duplicates == []

    cancel_bus = RecordingBus()
    cancel_orch = Orchestrator(
        repository,
        events=cancel_bus,
        settings=MemorySettings(enabled=True),
        planner=forbidden_planner,
    )
    cancel_calls: list[int] = []
    cancel_armed = {"armed": True}

    def make_cancel(index: int):
        def action(step_key: str) -> dict[str, Any]:
            cancel_calls.append(index)
            if index == 1 and cancel_armed["armed"]:
                cancel_armed["armed"] = False
                raise RuntimeError("crash before cancel")
            return {"step": index}

        return action

    cancel_plan = [
        DagStep(name=f"c-{index}", action=make_cancel(index)) for index in range(3)
    ]
    failed = cancel_orch.run("R-AC29-CANCEL", cancel_plan, project_id=project_id)
    assert failed.status == FAILED
    cancelled = cancel_orch.cancel("R-AC29-CANCEL")
    assert cancelled.status == CANCELLED
    assert [row["state"] for row in repository.get_task_steps("R-AC29-CANCEL")] == [
        DONE,
        FAILED,
        CANCELLED,
    ]
    assert repository.get_execution_run("R-AC29-CANCEL")["status"] == CANCELLED
    assert cancel_bus.names()[-1] == "session.error"
    assert cancel_bus.events[-1][1]["reason"] == "cancelled"
    assert planner_calls == []
    assert _memory_rows(repository, project_id) == [], (
        "explicit path never writes a plan memory row"
    )


def test_ac30_runtime_planner_stable_key_and_replay(env):
    repository, project, _ = env
    project_id = project["project_id"]

    assert Orchestrator.plan_step_key("R-AC30-A") == "R-AC30-A:plan"
    assert Orchestrator.plan_step_key("R-AC30-A") != Orchestrator.step_key("R-AC30-A", 0)

    class PlanSchema:
        pass

    responses: dict[str, Any] = {
        "R-AC30-A": {"steps": [{"name": "  build fixtures  "}, "run smoke suite"]},
        "R-AC30-B": SimpleNamespace(
            sub_goals=[SimpleNamespace(name="check report"), "archive"]
        ),
    }

    class FakeRuntime:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []
            self.model_calls = 0
            self._replay: dict[str, Any] = {}

        def run_step(
            self,
            step_key: str,
            *,
            system: str,
            user: str,
            schema: Any,
            max_tokens: int | None = None,
        ) -> Any:
            self.calls.append(
                {
                    "step_key": step_key,
                    "system": system,
                    "user": user,
                    "schema": schema,
                    "max_tokens": max_tokens,
                }
            )
            if step_key in self._replay:
                return self._replay[step_key]
            self.model_calls += 1
            run_id = step_key.rsplit(":plan", 1)[0]
            result = responses[run_id]
            self._replay[step_key] = result
            return result

    runtime = FakeRuntime()
    planner = runtime_planner(
        runtime, system="you plan test steps", schema=PlanSchema, max_tokens=512
    )

    calls_a: list[tuple[str, int, str]] = []
    orchestrator = Orchestrator(
        repository,
        events=RecordingBus(),
        planner=planner,
        step_action=_recording_step_action(calls_a),
    )
    report_a = orchestrator.run_dynamic("R-AC30-A", project_id=project_id, intent="intent A")
    assert report_a.status == DONE and report_a.executed == (0, 1)
    assert [row["step_name"] for row in repository.get_task_steps("R-AC30-A")] == [
        "build fixtures",
        "run smoke suite",
    ]
    assert len(runtime.calls) == 1
    first_call = runtime.calls[0]
    assert first_call["step_key"] == "R-AC30-A:plan"
    assert first_call["system"] == "you plan test steps"
    assert first_call["user"] == "intent A"
    assert first_call["schema"] is PlanSchema
    assert first_call["max_tokens"] == 512
    assert runtime.model_calls == 1

    calls_replay: list[tuple[str, int, str]] = []
    second = Orchestrator(
        repository,
        events=RecordingBus(),
        planner=planner,
        step_action=_recording_step_action(calls_replay),
    )
    replayed = second.run_dynamic("R-AC30-A", project_id=project_id, intent="intent A")
    assert runtime.model_calls == 1, "redelivered plan replays without a second model call"
    assert [call["step_key"] for call in runtime.calls] == [
        "R-AC30-A:plan",
        "R-AC30-A:plan",
    ]
    assert replayed.status == DONE
    assert replayed.executed == () and replayed.skipped == (0, 1)

    calls_b: list[tuple[str, int, str]] = []
    third = Orchestrator(
        repository,
        events=RecordingBus(),
        planner=planner,
        step_action=_recording_step_action(calls_b),
    )
    report_b = third.run_dynamic("R-AC30-B", project_id=project_id, intent="intent B")
    assert report_b.status == DONE and report_b.executed == (0, 1)
    assert [row["step_name"] for row in repository.get_task_steps("R-AC30-B")] == [
        "check report",
        "archive",
    ]
    assert runtime.model_calls == 2

    service_root = Path(__file__).resolve().parents[2]
    agents_dir = service_root / "app" / "agents"
    forbidden = ("langgraph", "metagpt", "autogen")
    violations: list[str] = []
    for path in sorted(agents_dir.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for name in forbidden:
            if re.search(rf"^\s*(?:from|import)\s+{name}\b", text, re.MULTILINE):
                violations.append(f"{path.name}: imports {name}")
    for manifest_name in ("pyproject.toml", "requirements.txt"):
        manifest = service_root / manifest_name
        if not manifest.exists():
            continue
        for line in manifest.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for name in forbidden:
                if name in stripped.lower():
                    violations.append(f"{manifest_name}: declares {name}")
    assert violations == [], f"planning frameworks are reference-only: {violations}"


def test_ac31_memory_write_failure_is_best_effort(env, monkeypatch):
    repository, project, _ = env
    project_id = project["project_id"]
    settings = MemorySettings(enabled=True)

    run_long = "R-AC31-TOO-LONG"
    long_names = ["a" * (MAX_CONTENT_CHARS // 2), "b" * (MAX_CONTENT_CHARS // 2)]
    calls_long: list[tuple[str, int, str]] = []
    orchestrator_long = Orchestrator(
        repository,
        events=RecordingBus(),
        settings=settings,
        step_action=_recording_step_action(calls_long),
    )
    report_long = orchestrator_long.run_dynamic(
        run_long,
        project_id=project_id,
        intent="plan larger than the memory cap",
        planner=_static_planner(long_names),
    )
    assert report_long.status == DONE and report_long.executed == (0, 1)
    assert [row["state"] for row in repository.get_task_steps(run_long)] == [DONE, DONE]
    assert [row["step_name"] for row in repository.get_task_steps(run_long)] == long_names
    assert [call[1] for call in calls_long] == [0, 1]
    assert repository.get_execution_run(run_long)["status"] == DONE
    assert _memory_rows(repository, project_id) == [], "no plan row over MAX_CONTENT_CHARS"

    run_raise = "R-AC31-STORE-FAIL"

    def boom(self: Any, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("memory store unavailable")

    monkeypatch.setattr(MemoryStore, "create", boom)
    calls_raise: list[tuple[str, int, str]] = []
    orchestrator_raise = Orchestrator(
        repository,
        events=RecordingBus(),
        settings=settings,
        step_action=_recording_step_action(calls_raise),
    )
    report_raise = orchestrator_raise.run_dynamic(
        run_raise,
        project_id=project_id,
        intent="memory write blows up",
        planner=_static_planner(["persist plan", "execute plan"]),
    )
    assert report_raise.status == DONE and report_raise.executed == (0, 1)
    assert [row["step_name"] for row in repository.get_task_steps(run_raise)] == [
        "persist plan",
        "execute plan",
    ]
    assert [row["state"] for row in repository.get_task_steps(run_raise)] == [DONE, DONE]
    assert [call[1] for call in calls_raise] == [0, 1]
    assert repository.get_execution_run(run_raise)["status"] == DONE
    assert _memory_rows(repository, project_id) == [], (
        "failed write leaves no active memory row"
    )
