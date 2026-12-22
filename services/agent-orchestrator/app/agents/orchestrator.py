"""Orchestrator DAG with durable checkpoints (F-028, module M-009).

An ordered plan of :class:`DagStep` runs through ``AgentRuntime`` step actions
(late-bound: the action receives the run-scoped step key, so a step that calls
``runtime.run_step(step_key=...)`` reuses the LLM replay cache of F-019/F-020).

Durability lives in ``task_steps`` (migrated v1): the orchestrator writes
PENDING before the plan starts, RUNNING before a step runs, then DONE/FAILED
with the step's checkpoint. ``resume(run_id)`` reloads that table and
``_step_already_done`` makes it continue at the first step that is not DONE —
never re-running a completed step and never inserting a second row for one
(run_id, step_index) pair (the table's primary key backs the upsert).

Events are published through the F-026 bus on every state change:
``session.started``, ``agent.status`` (step RUNNING), ``test.progress`` (step
DONE), ``session.completed`` and ``session.error``.

F-117 (module M-004) adds dynamic planning on top of that loop: an injected
``planner`` produces the ordered sub-goals before any ``task_steps`` row is
written, a valid plan is stored as one project-memory row (M-023, opt-in,
best-effort) and ``resume(run_id)`` without an explicit plan rebuilds the steps
from that row. The F-028 ``run``/``resume(run_id, plan)``/``cancel`` paths are
unchanged.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Optional

from app.memory.settings import read_enabled
from app.memory.store import MemoryStore

_LOGGER = logging.getLogger(__name__)

DONE = "DONE"
FAILED = "FAILED"
CANCELLED = "CANCELLED"
PENDING = "PENDING"
RUNNING = "RUNNING"

PLAN_MEMORY_KIND = "decision"
PLAN_MEMORY_SOURCE_KIND = "orchestrator_plan"


@dataclass(frozen=True)
class DagStep:
    """One node of the plan: a name plus the work to run for it."""

    name: str
    action: Callable[[str], Any] = field(repr=False)


@dataclass(frozen=True)
class RunReport:
    """Outcome of one ``run``/``resume``/``cancel`` pass."""

    run_id: str
    status: str
    executed: tuple[int, ...] = ()
    skipped: tuple[int, ...] = ()
    failed_step: Optional[int] = None
    error: Optional[str] = None


@dataclass(frozen=True)
class PlanRequest:
    """What a planner receives: the run it plans for and its stable step key."""

    run_id: str
    project_id: str
    intent: str
    step_key: str


Planner = Callable[[PlanRequest], Iterable[str]]
StepAction = Callable[[str, int], Callable[[str], Any]]


def _validated_plan_names(raw: Any) -> tuple[str, ...]:
    """Validate planner output before any DB write or event (F-117 D-1)."""
    if raw is None or isinstance(raw, (str, bytes, bytearray)):
        raise ValueError("a plan must be a non-string iterable of sub-goal names")
    try:
        items = list(raw)
    except TypeError:
        raise ValueError("a plan must be an iterable of sub-goal names") from None
    if not items:
        raise ValueError("a plan needs at least one sub-goal")
    names: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("every sub-goal name must be a non-empty string")
        names.append(item.strip())
    return tuple(names)


def plan_memory_content(run_id: str, names: Iterable[str]) -> str:
    """Canonical JSON for the M-023 plan row (``run_id`` keeps runs distinct)."""
    return json.dumps(
        {
            "run_id": run_id,
            "sub_goals": [
                {"index": index, "name": name} for index, name in enumerate(names)
            ],
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _stored_plan_names(content: Any, run_id: str) -> Optional[tuple[str, ...]]:
    """Names from a stored plan row, or ``None`` when it is not this run's plan."""
    try:
        payload = json.loads(content) if isinstance(content, str) else None
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("run_id") != run_id:
        return None
    sub_goals = payload.get("sub_goals")
    if not isinstance(sub_goals, list) or not sub_goals:
        return None
    names: list[str] = []
    for index, entry in enumerate(sub_goals):
        if not isinstance(entry, dict):
            return None
        entry_index = entry.get("index")
        if isinstance(entry_index, bool) or entry_index != index:
            return None
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            return None
        names.append(name.strip())
    return tuple(names)


def _plan_names_from_result(result: Any) -> list[Any]:
    """Extract raw sub-goal entries from a runtime step result."""
    container: Any = None
    if isinstance(result, Mapping):
        for key in ("steps", "sub_goals"):
            if result.get(key) is not None:
                container = result[key]
                break
    else:
        for attr in ("steps", "sub_goals"):
            value = getattr(result, attr, None)
            if value is not None:
                container = value
                break
    if container is None:
        raise ValueError("a planner result needs 'steps' or 'sub_goals'")
    if isinstance(container, (str, bytes, bytearray)):
        raise ValueError("a plan must be an iterable of sub-goal entries")
    names: list[Any] = []
    for item in container:
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, Mapping):
            names.append(item.get("name"))
        else:
            names.append(getattr(item, "name", None))
    return names


def runtime_planner(
    runtime: Any,
    *,
    system: str,
    schema: Any,
    max_tokens: Optional[int] = None,
) -> Planner:
    """An LLM-backed planner that runs as one F-013 runtime step (D-3)."""

    def planner(request: PlanRequest) -> list[Any]:
        result = runtime.run_step(
            request.step_key,
            system=system,
            user=request.intent,
            schema=schema,
            max_tokens=max_tokens,
        )
        return _plan_names_from_result(result)

    return planner


class Orchestrator:
    """Executes a step plan through the repository's single-writer queue."""

    def __init__(
        self,
        repository: Any,
        runtime: Any = None,
        events: Any = None,
        mcp_registry: Any = None,
        settings: Any = None,
        *,
        planner: Optional[Planner] = None,
        step_action: Optional[StepAction] = None,
    ) -> None:
        self._repository = repository
        self._runtime = runtime
        self._events = events
        self._mcp_registry = mcp_registry
        self._settings = settings
        self._planner = planner
        self._step_action = step_action
        self._plans: dict[str, tuple[DagStep, ...]] = {}

    @property
    def mcp_registry(self) -> Any:
        return self._mcp_registry

    @property
    def settings(self) -> Any:
        return self._settings

    def mcp_binding(self) -> dict[str, Any]:
        """The registry/settings pair a composition root splats into its agents.

        One run-scoped binding, so no agent can be built without it by accident;
        ``None``/``None`` is the explicit default-deny pair.
        """
        return {"mcp_registry": self._mcp_registry, "settings": self._settings}

    # -- plan helpers ------------------------------------------------------
    @staticmethod
    def step_key(run_id: str, step_index: int) -> str:
        """Stable per-run key: the same step of two runs never collides."""
        return f"{run_id}:{step_index:02d}"

    @staticmethod
    def plan_step_key(run_id: str) -> str:
        """Stable per-run planning key, disjoint from step keys (AC-30)."""
        return f"{run_id}:plan"

    def _emit(self, name: str, payload: Mapping[str, Any]) -> None:
        if self._events is not None:
            self._events.publish(name, payload)

    def _ensure_run(self, run_id: str, project_id: Optional[str], case_id: Optional[str]) -> None:
        if self._repository.get_execution_run(run_id):
            return
        if project_id is None:
            raise ValueError("a new run needs a project_id")
        self._repository.record_execution_run(
            run_id=run_id,
            project_id=project_id,
            case_id=case_id,
            runner_type="orchestrator",
            status=RUNNING,
        )

    def _seed_steps(self, run_id: str, plan: Iterable[DagStep]) -> None:
        """Write every step as PENDING; the upsert keeps an existing state."""
        for index, step in enumerate(plan):
            self._repository.upsert_task_step(
                run_id=run_id, step_index=index, step_name=step.name, state=PENDING
            )

    def _remember_plan(
        self, run_id: str, project_id: Optional[str], names: tuple[str, ...]
    ) -> None:
        """Store the plan as one M-023 row; best-effort, never fatal (AC-31)."""
        try:
            if not project_id or not read_enabled(self._settings, project_id=project_id):
                return
            connection = getattr(self._repository, "connection", None)
            if connection is None:
                return
            MemoryStore(
                connection, settings=self._settings, repository=self._repository
            ).create(
                project_id,
                PLAN_MEMORY_KIND,
                plan_memory_content(run_id, names),
                source_kind=PLAN_MEMORY_SOURCE_KIND,
                source_id=run_id,
            )
        except Exception as exc:  # memory is context, not the plan itself
            _LOGGER.warning(
                "orchestrator.plan_memory_failed run_id=%s error=%s",
                run_id,
                type(exc).__name__,
            )

    def _rebuild_from_memory(
        self, run_id: str, step_action: Optional[StepAction]
    ) -> tuple[DagStep, ...]:
        """Rebuild a run's steps from its stored M-023 plan row (AC-28)."""
        existing = self._repository.get_execution_run(run_id)
        if not existing:
            raise KeyError(f"unknown run {run_id!r}; use run() to start it")
        project_id = existing.get("project_id")
        if not project_id or not read_enabled(self._settings, project_id=project_id):
            raise KeyError(f"no plan known for run {run_id!r}; pass the plan to resume()")
        connection = getattr(self._repository, "connection", None)
        if connection is None:
            raise KeyError(f"no plan known for run {run_id!r}; pass the plan to resume()")
        rows = MemoryStore(
            connection, settings=self._settings, repository=self._repository
        ).list(project_id, kind=PLAN_MEMORY_KIND)
        names: Optional[tuple[str, ...]] = None
        for row in rows:
            if (
                row.get("source_kind") == PLAN_MEMORY_SOURCE_KIND
                and row.get("source_id") == run_id
                and row.get("status") == "active"
            ):
                names = _stored_plan_names(row.get("content"), run_id)
                if names is not None:
                    break
        if names is None:
            raise KeyError(f"no plan known for run {run_id!r}; pass the plan to resume()")
        factory = step_action if step_action is not None else self._step_action
        if factory is None:
            raise ValueError(
                "resume() rebuilt the plan from memory; pass step_action to run it"
            )
        return tuple(
            DagStep(name, factory(name, index)) for index, name in enumerate(names)
        )

    def _step_already_done(self, run_id: str, step_index: int) -> bool:
        row = self._repository.get_task_step(run_id, step_index)
        return bool(row) and row["state"] == DONE

    def _run_cancelled(self, run_id: str) -> bool:
        row = self._repository.get_execution_run(run_id)
        return isinstance(row, Mapping) and row.get("status") == CANCELLED

    def _step_cancelled(self, run_id: str, step_index: int) -> bool:
        """A concurrent cancel wins: either the run or the step row says so."""
        if self._run_cancelled(run_id):
            return True
        row = self._repository.get_task_step(run_id, step_index)
        return bool(row) and row["state"] == CANCELLED

    # -- public API --------------------------------------------------------
    def run_dynamic(
        self,
        run_id: str,
        *,
        project_id: str,
        intent: str,
        planner: Optional[Planner] = None,
        step_action: Optional[StepAction] = None,
        case_id: Optional[str] = None,
    ) -> RunReport:
        """Plan, validate, store, seed and execute a dynamic run (AC-25..AC-31)."""
        resolved_planner = planner if planner is not None else self._planner
        if resolved_planner is None:
            raise ValueError("run_dynamic needs a planner callable")
        resolved_step_action = step_action if step_action is not None else self._step_action
        if resolved_step_action is None:
            raise ValueError("run_dynamic needs a step_action callable")
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("run_dynamic needs a project_id")
        request = PlanRequest(
            run_id=run_id,
            project_id=project_id,
            intent=intent,
            step_key=self.plan_step_key(run_id),
        )
        names = _validated_plan_names(resolved_planner(request))
        self._ensure_run(run_id, project_id, case_id)
        run_project_id = self._repository.get_execution_run(run_id).get("project_id")
        self._remember_plan(run_id, run_project_id, names)
        steps = tuple(
            DagStep(name, resolved_step_action(name, index))
            for index, name in enumerate(names)
        )
        self._plans[run_id] = steps
        self._seed_steps(run_id, steps)
        self._emit(
            "session.started",
            {"run_id": run_id, "project_id": run_project_id, "steps": len(steps)},
        )
        return self._execute(run_id, steps)

    def run(
        self,
        run_id: str,
        plan: Iterable[DagStep],
        *,
        project_id: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> RunReport:
        steps = tuple(plan)
        self._plans[run_id] = steps
        self._ensure_run(run_id, project_id, case_id)
        self._seed_steps(run_id, steps)
        self._emit(
            "session.started",
            {"run_id": run_id, "project_id": project_id, "steps": len(steps)},
        )
        return self._execute(run_id, steps)

    def resume(
        self,
        run_id: str,
        plan: Optional[Iterable[DagStep]] = None,
        *,
        step_action: Optional[StepAction] = None,
    ) -> RunReport:
        """Continue at the first non-DONE step; DONE steps are skipped, not re-run."""
        slots = tuple(plan) if plan is not None else self._plans.get(run_id)
        if slots is None:
            slots = self._rebuild_from_memory(run_id, step_action)
        steps: tuple[DagStep, ...] = slots
        self._plans[run_id] = steps
        existing = self._repository.get_execution_run(run_id)
        if not existing:
            # An unknown run has no durable row to continue (and no project_id
            # here to create one): a typed lookup error, never a phantom pass.
            raise KeyError(f"unknown run {run_id!r}; use run() to start it")
        if existing.get("status") == CANCELLED:
            # A cancelled run stays cancelled: resume() never revives it.
            return RunReport(run_id=run_id, status=CANCELLED)
        if existing.get("status") != RUNNING:
            # A FAILED (or stalled) run is RUNNING again while resume executes it.
            self._repository.update_execution_run(run_id, status=RUNNING)
        self._emit("agent.status", {"run_id": run_id, "state": RUNNING, "resumed": True})
        return self._execute(run_id, steps)

    def cancel(self, run_id: str) -> RunReport:
        """Cancel every open step of a run and publish ``session.error``."""
        cancelled = self._repository.cancel_open_task_steps(run_id)
        self._repository.update_execution_run(run_id, status=CANCELLED)
        executed = tuple(
            row["step_index"]
            for row in self._repository.get_task_steps(run_id)
            if row["state"] == DONE
        )
        self._emit(
            "session.error",
            {"run_id": run_id, "reason": "cancelled", "cancelled_steps": cancelled},
        )
        return RunReport(run_id=run_id, status=CANCELLED, executed=executed)

    # -- execution ---------------------------------------------------------
    def _prompt_ref(self) -> Optional[dict]:
        """The runtime's ``last_prompt_ref`` as ``{step_key, prompt_id, prompt_version}``."""
        ref = getattr(self._runtime, "last_prompt_ref", None)
        if isinstance(ref, dict) and ref.get("prompt_id"):
            return ref
        if isinstance(ref, (tuple, list)) and len(ref) == 2:
            return {"prompt_id": ref[0], "prompt_version": ref[1]}
        return None

    def _step_prompt_ref(self, before: Optional[dict]) -> Optional[dict]:
        """The ref a just-finished step recorded (``None`` when nothing changed)."""
        after = self._prompt_ref()
        if after is None or after == before:
            return None
        if not after.get("step_key"):
            return None
        return after

    def _execute(self, run_id: str, plan: tuple[DagStep, ...]) -> RunReport:
        executed: list[int] = []
        skipped: list[int] = []
        for index, step in enumerate(plan):
            if self._run_cancelled(run_id):
                return RunReport(
                    run_id=run_id,
                    status=CANCELLED,
                    executed=tuple(executed),
                    skipped=tuple(skipped),
                )
            if self._step_already_done(run_id, index):
                skipped.append(index)
                continue
            current = self._repository.get_task_step(run_id, index)
            if current and current["state"] == CANCELLED:
                # A cancelled step ends the pass as CANCELLED; it is never
                # finalized as DONE and no session.completed is emitted.
                return RunReport(
                    run_id=run_id,
                    status=CANCELLED,
                    executed=tuple(executed),
                    skipped=tuple(skipped),
                )
            attempt = int(current["attempt"] or 0) + 1 if current else 1
            key = self.step_key(run_id, index)
            if current:
                self._repository.set_task_step_state(
                    run_id, index, state=RUNNING, attempt=attempt
                )
            else:
                self._repository.upsert_task_step(
                    run_id=run_id,
                    step_index=index,
                    step_name=step.name,
                    state=RUNNING,
                    attempt=attempt,
                )
            self._emit(
                "agent.status",
                {
                    "run_id": run_id,
                    "step_index": index,
                    "step": step.name,
                    "state": RUNNING,
                    "attempt": attempt,
                },
            )
            prompt_before = self._prompt_ref()
            try:
                result = step.action(key)
            except Exception as exc:  # a crashed step is durable, not fatal to the process
                if self._step_cancelled(run_id, index):
                    return RunReport(
                        run_id=run_id,
                        status=CANCELLED,
                        executed=tuple(executed),
                        skipped=tuple(skipped),
                    )
                message = f"{type(exc).__name__}: {exc}"
                failed_checkpoint = {"error": message}
                # M-028 / F-095-AC-18: a failed LLM step keeps its prompt ref
                # (only when this step's action actually recorded one).
                failed_ref = self._step_prompt_ref(prompt_before)
                if failed_ref is not None:
                    failed_checkpoint["prompt_id"] = failed_ref["prompt_id"]
                    failed_checkpoint["prompt_version"] = failed_ref["prompt_version"]
                self._repository.set_task_step_state(
                    run_id, index, state=FAILED, checkpoint=failed_checkpoint
                )
                self._repository.update_execution_run(run_id, status=FAILED)
                self._emit(
                    "session.error",
                    {
                        "run_id": run_id,
                        "step_index": index,
                        "step": step.name,
                        "reason": message,
                    },
                )
                return RunReport(
                    run_id=run_id,
                    status=FAILED,
                    executed=tuple(executed),
                    skipped=tuple(skipped),
                    failed_step=index,
                    error=message,
                )
            if self._step_cancelled(run_id, index):
                # The step finished after a cancel wrote CANCELLED: leave the
                # durable state CANCELLED and do not emit session.completed.
                return RunReport(
                    run_id=run_id,
                    status=CANCELLED,
                    executed=tuple(executed),
                    skipped=tuple(skipped),
                )
            checkpoint = {"result": result}
            # M-028 / F-095: additive prompt ref keys on the existing checkpoint
            # (no schema change); attached only when this step's action recorded
            # the ref, so a non-LLM step never inherits a sibling's ref.
            step_ref = self._step_prompt_ref(prompt_before)
            if step_ref is not None:
                checkpoint["prompt_id"] = step_ref["prompt_id"]
                checkpoint["prompt_version"] = step_ref["prompt_version"]
            self._repository.set_task_step_state(
                run_id, index, state=DONE, checkpoint=checkpoint
            )
            executed.append(index)
            self._emit(
                "test.progress",
                {
                    "run_id": run_id,
                    "step_index": index,
                    "step": step.name,
                    "state": DONE,
                    "done": len(executed),
                    "total": len(plan),
                },
            )
        if self._run_cancelled(run_id):
            return RunReport(
                run_id=run_id,
                status=CANCELLED,
                executed=tuple(executed),
                skipped=tuple(skipped),
            )
        self._repository.update_execution_run(run_id, status=DONE)
        self._emit(
            "session.completed",
            {
                "run_id": run_id,
                "executed": list(executed),
                "skipped": list(skipped),
                "steps": len(plan),
            },
        )
        return RunReport(
            run_id=run_id,
            status=DONE,
            executed=tuple(executed),
            skipped=tuple(skipped),
        )
