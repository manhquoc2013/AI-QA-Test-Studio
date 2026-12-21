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
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Optional

DONE = "DONE"
FAILED = "FAILED"
CANCELLED = "CANCELLED"
PENDING = "PENDING"
RUNNING = "RUNNING"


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


class Orchestrator:
    """Executes a step plan through the repository's single-writer queue."""

    def __init__(
        self,
        repository: Any,
        runtime: Any = None,
        events: Any = None,
        mcp_registry: Any = None,
        settings: Any = None,
    ) -> None:
        self._repository = repository
        self._runtime = runtime
        self._events = events
        self._mcp_registry = mcp_registry
        self._settings = settings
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

    def resume(self, run_id: str, plan: Optional[Iterable[DagStep]] = None) -> RunReport:
        """Continue at the first non-DONE step; DONE steps are skipped, not re-run."""
        slots = tuple(plan) if plan is not None else self._plans.get(run_id)
        if slots is None:
            raise KeyError(f"no plan known for run {run_id!r}; pass the plan to resume()")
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
