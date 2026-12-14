"""M-019 / F-069 acceptance oracle — execution conditions (AC-12..AC-17).

Authored before the implementation exists (wave 1). The selection run is a pure
call on ``SkillRegistry`` fed by the shipped F-049 loader output; the runtime
case drives ``AgentRuntime`` with the existing ``ScriptedLLM`` so "no model call"
is an observed fact and never a real provider request.

Seam contract this file binds to (named in the wave-1 report §2):

* ``app.extensions.skills.registry.RunContext(intent='', step='', tags=())``
* ``SkillRegistry.select(skill_ids, *, context=None, mcp_states=None, charge=0,
  remaining_budget=...) -> SelectionOutcome``
  - ``outcome.selected`` — entries with ``skill_id`` and ``charge``
  - ``outcome.rejected`` — entries with ``skill_id``, ``reason_code``, ``detail``
  - ``outcome.charge``, ``outcome.remaining_budget``, ``outcome.budget``
* closed reason set — ``when_not_matched``, ``mcp_not_healthy``,
  ``budget_exceeded``, ``unknown_skill``
* ``AgentRuntime.run_step`` accepts ``skills=`` and ``context=`` and appends one
  ``StepSelectionTrace`` per step to ``runtime.selection_traces``

Expected red today: ``select`` / ``RunContext`` / ``StepSelectionTrace`` do not
exist. The shipped ``prepare`` cases stay green before and after the wave: they
pin F-049 behaviour that F-069 must not change.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.llm.adapter import ScriptedLLM

#: Closed set AC-15 requires for every rejected skill.
SELECTION_REASONS = (
    "when_not_matched",
    "mcp_not_healthy",
    "budget_exceeded",
    "unknown_skill",
)


@pytest.fixture(autouse=True)
def _no_leftover_active_extensions() -> Any:
    """Keep the process-wide active extension set from leaking between files.

    ``AgentRuntime`` reads ``app.extensions.hooks.active()`` before the last load,
    so a pytest run that executed an app-booting file first (f067/f068) would hand
    these cases another root's skills and turn a real ``when_not_matched`` into
    ``unknown_skill``. Each case here loads its own root, so start from nothing.
    """
    from app.extensions import hooks

    hooks.deactivate()
    yield
    hooks.deactivate()


class _Out(BaseModel):
    ok: bool


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _registry_module() -> Any:
    return _module("app.extensions.skills.registry")


def _healthy() -> str:
    return getattr(_registry_module(), "HEALTHY", "healthy")


def _call(fn: Any, *args: Any, **kwargs: Any) -> Any:
    try:
        return fn(*args, **kwargs)
    except TypeError as exc:
        text = str(exc)
        if "unexpected keyword argument" in text or "missing" in text and "argument" in text:
            pytest.fail(
                f"missing implementation seam {fn.__module__}.{fn.__name__}: {exc}",
                pytrace=False,
            )
        raise


def _attr(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        if name not in item:
            pytest.fail(f"selection entry is missing field {name!r}: {item!r}", pytrace=False)
        return item[name]
    if not hasattr(item, name):
        pytest.fail(f"selection entry is missing field {name!r}: {item!r}", pytrace=False)
    return getattr(item, name)


def _context(intent: str = "", step: str = "") -> Any:
    factory = getattr(_registry_module(), "RunContext", None)
    if factory is None:
        pytest.fail(
            "missing implementation seam app.extensions.skills.registry.RunContext",
            pytrace=False,
        )
    return _call(factory, intent=intent, step=step)


def _select(
    registry: Any,
    skill_ids: Any,
    *,
    intent: str = "",
    step: str = "",
    mcp_states: dict[str, str] | None = None,
    charge: int = 0,
    remaining_budget: int = 10_000,
) -> Any:
    select = getattr(registry, "select", None)
    if select is None:
        pytest.fail(
            "missing implementation seam SkillRegistry.select(...)", pytrace=False
        )
    return _call(
        select,
        list(skill_ids),
        context=_context(intent, step),
        mcp_states=dict(mcp_states or {}),
        charge=charge,
        remaining_budget=remaining_budget,
    )


def _selected_ids(outcome: Any) -> list[str]:
    return [str(_attr(item, "skill_id")) for item in _attr(outcome, "selected")]


def _rejection(outcome: Any, skill_id: str) -> Any:
    matches = [
        item for item in _attr(outcome, "rejected") if str(_attr(item, "skill_id")) == skill_id
    ]
    assert len(matches) == 1, (
        f"AC-15: exactly one rejection per rejected skill, got {len(matches)} for {skill_id}"
    )
    return matches[0]


def _reasons(outcome: Any) -> dict[str, str]:
    return {
        str(_attr(item, "skill_id")): str(_attr(item, "reason_code"))
        for item in _attr(outcome, "rejected")
    }


def _dump(outcome: Any) -> str:
    def default(value: Any) -> Any:
        if hasattr(value, "model_dump"):
            return value.model_dump()
        try:
            return dict(vars(value))
        except TypeError:
            return repr(value)

    return json.dumps(
        {
            "selected": [_attr(item, "skill_id") for item in _attr(outcome, "selected")],
            "rejected": [
                {
                    "skill_id": _attr(item, "skill_id"),
                    "reason_code": _attr(item, "reason_code"),
                    "detail": _attr(item, "detail"),
                }
                for item in _attr(outcome, "rejected")
            ],
        },
        sort_keys=True,
        default=default,
    )


# -- fixtures ----------------------------------------------------------------


def _skill(
    ident: str,
    *,
    budget: int = 1000,
    requires_mcp: tuple[str, ...] = (),
    when: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": 1,
        "id": ident,
        "kind": "skill",
        "name": f"skill {ident}",
        "version": "1.0.0",
        "requires": {"mcp": list(requires_mcp)},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "prompt": f"prompt for {ident}",
        "token_budget": budget,
    }
    if when is not None:
        payload["when"] = when
    return payload


def _registry(tmp_path: Path, skills: list[dict[str, Any]]) -> Any:
    loader = _module("app.extensions.loader")
    root = tmp_path / "extensions"
    directory = root / "project" / "skills"
    directory.mkdir(parents=True, exist_ok=True)
    for index, payload in enumerate(skills):
        (directory / f"s{index}.json").write_text(json.dumps(payload), encoding="utf-8")
    outcome = loader.load_extensions(root)
    return _registry_module().SkillRegistry(outcome)


# -- AC-12: the when condition ----------------------------------------------


def test_ac12_when_mismatch_skips_skill_and_missing_when_is_eligible(tmp_path: Path) -> None:
    """AC-12 — a when that does not match skips with when_not_matched; no when is eligible."""
    registry = _registry(
        tmp_path,
        [
            _skill("SK-3", when={"intent": ["generate_tests"], "step": ["design"]}),
            _skill("SK-1"),
        ],
    )

    missed = _select(registry, ["SK-3", "SK-1"], intent="triage", step="analyse")
    assert "SK-1" in _selected_ids(missed)
    rejection = _rejection(missed, "SK-3")
    assert _attr(rejection, "reason_code") == "when_not_matched"
    detail = str(_attr(rejection, "detail"))
    assert "intent" in detail, "AC-12: the detail must name the condition that did not match"
    assert all(reason in SELECTION_REASONS for reason in _reasons(missed).values())

    matched = _select(registry, ["SK-3"], intent="generate_tests", step="design")
    assert _selected_ids(matched) == ["SK-3"], "AC-12: a matching when is eligible"

    plain = _select(registry, ["SK-1"], intent="anything", step="anything")
    assert _selected_ids(plain) == ["SK-1"], "AC-12: no when means always eligible"


# -- AC-13: requires.mcp, shipped behaviour preserved -----------------------


def test_ac13_unavailable_requires_mcp_is_rejected_with_server_name_and_no_charge(
    tmp_path: Path,
) -> None:
    """AC-13 — the rejected skill names the unhealthy server and charges no token."""
    registry = _registry(
        tmp_path,
        [
            _skill("SK-2", requires_mcp=("qa-runner-mcp",)),
            _skill("SK-1"),
        ],
    )

    outcome = _select(
        registry,
        ["SK-2", "SK-1"],
        mcp_states={"qa-runner-mcp": "failed"},
        charge=100,
        remaining_budget=5000,
    )

    rejection = _rejection(outcome, "SK-2")
    assert _attr(rejection, "reason_code") == "mcp_not_healthy"
    assert "qa-runner-mcp" in str(_attr(rejection, "detail")), (
        "AC-13: the detail must name the unhealthy server"
    )
    assert "SK-2" not in _selected_ids(outcome)
    charged = {str(_attr(item, "skill_id")): _attr(item, "charge") for item in _attr(outcome, "selected")}
    assert "SK-2" not in charged, "AC-13: a rejected skill is charged no token"

    healthy = _select(
        registry, ["SK-2"], mcp_states={"qa-runner-mcp": _healthy()}, charge=100
    )
    assert _selected_ids(healthy) == ["SK-2"], "AC-13: a healthy server selects the skill"


def test_ac13_shipped_prepare_still_refuses_before_the_llm(tmp_path: Path) -> None:
    """AC-13 — F-049's prepare still raises and no model call happens (frozen)."""
    registry = _registry(tmp_path, [_skill("SK-2", requires_mcp=("qa-runner-mcp",))])
    module = _registry_module()
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm, token_budget=5000)

    with pytest.raises(module.SkillUnavailable) as caught:
        registry.prepare(
            ["SK-2"], mcp_states={"qa-runner-mcp": "failed"}, charge=10, remaining_budget=5000
        )

    assert caught.value.reason == "mcp_not_healthy"
    assert llm.calls == [], "AC-13: the gate refuses before the model call"
    assert runtime.tokens_used == 0


# -- AC-14: token budget boundary -------------------------------------------


def test_ac14_token_budget_boundary_equal_selected_over_rejected(tmp_path: Path) -> None:
    """AC-14 — a charge equal to the skill budget is selected, one more is rejected."""
    registry = _registry(tmp_path, [_skill("SK-5", budget=500)])

    equal = _select(registry, ["SK-5"], charge=500, remaining_budget=10_000)
    assert _selected_ids(equal) == ["SK-5"], "AC-14: equal to the budget is allowed (>)"

    under = _select(registry, ["SK-5"], charge=499, remaining_budget=10_000)
    assert _selected_ids(under) == ["SK-5"]

    over = _select(registry, ["SK-5"], charge=501, remaining_budget=10_000)
    assert _selected_ids(over) == []
    rejection = _rejection(over, "SK-5")
    assert _attr(rejection, "reason_code") == "budget_exceeded"


# -- AC-15: the full decision table and unknown ids -------------------------


def test_ac15_decision_table_gives_every_skill_a_closed_reason(tmp_path: Path) -> None:
    """AC-15 — four candidates, one selection, one closed reason per rejection."""
    registry = _registry(
        tmp_path,
        [
            _skill("SK-1", budget=1000),
            _skill("SK-2", requires_mcp=("qa-runner-mcp",)),
            _skill("SK-3", when={"intent": ["generate_tests"]}),
            _skill("SK-4", requires_mcp=("qa-runner-mcp",), budget=100),
        ],
    )

    outcome = _select(
        registry,
        ["SK-1", "SK-2", "SK-3", "SK-4"],
        intent="triage",
        step="analyse",
        mcp_states={"qa-runner-mcp": "failed"},
        charge=500,
        remaining_budget=1000,
    )

    assert _selected_ids(outcome) == ["SK-1"], "AC-15: only the satisfiable skill is selected"
    assert _reasons(outcome) == {
        "SK-2": "mcp_not_healthy",
        "SK-3": "when_not_matched",
        "SK-4": "mcp_not_healthy",
    }, "AC-15: every rejection carries the reason the table names"
    assert set(_reasons(outcome).values()) <= set(SELECTION_REASONS), (
        "AC-15: the reason set is closed"
    )
    for item in _attr(outcome, "rejected"):
        assert str(_attr(item, "detail")), "AC-15: every rejection explains itself"


def test_ac15_unknown_skill_is_reported_not_raised(tmp_path: Path) -> None:
    """AC-15 — an unknown id is a rejection, never an exception out of the runtime."""
    registry = _registry(tmp_path, [_skill("SK-1")])

    outcome = _select(registry, ["SK-MISSING", "SK-1"])

    assert _selected_ids(outcome) == ["SK-1"]
    rejection = _rejection(outcome, "SK-MISSING")
    assert _attr(rejection, "reason_code") == "unknown_skill"


# -- AC-16: gate order ------------------------------------------------------


def test_ac16_when_wins_over_mcp_and_budget_when_several_violated(tmp_path: Path) -> None:
    """AC-16 — when, then requires.mcp, then token_budget; one reason per skill."""
    registry = _registry(
        tmp_path,
        [
            _skill(
                "SK-6",
                requires_mcp=("qa-runner-mcp",),
                budget=10,
                when={"intent": ["generate_tests"]},
            ),
            _skill("SK-7", requires_mcp=("qa-runner-mcp",), budget=10),
        ],
    )

    outcome = _select(
        registry,
        ["SK-6", "SK-7"],
        intent="triage",
        mcp_states={"qa-runner-mcp": "failed"},
        charge=500,
        remaining_budget=10_000,
    )

    assert _reasons(outcome) == {
        "SK-6": "when_not_matched",
        "SK-7": "mcp_not_healthy",
    }, "AC-16: the first violated condition in when -> mcp -> budget order wins"


# -- AC-17: the step still runs and the trace explains it ------------------


def _step_trace(runtime: Any, report: Any, step_key: str, skill_ids: tuple[str, ...], intent: str) -> Any:
    """Run one step, return its StepSelectionTrace through whichever seam exists."""
    context = _context(intent=intent, step=step_key)
    errors: list[str] = []
    try:
        runtime.run_step(
            step_key,
            system="s" * 40,
            user="u" * 40,
            schema=_Out,
            skills=skill_ids,
            context=context,
        )
        traces = getattr(runtime, "selection_traces", None)
        if traces:
            return traces[-1]
        errors.append("run_step accepted skills/context but recorded no selection_traces")
    except TypeError as exc:
        errors.append(str(exc))

    hooks = _module("app.extensions.hooks")
    try:
        outcome = hooks.before_step(
            runtime,
            report,
            step_key,
            skill_ids=skill_ids,
            context=context,
            system="s" * 40,
            user="u" * 40,
        )
    except TypeError as exc:
        pytest.fail(
            "missing implementation seam: neither AgentRuntime.run_step(skills=, context=) "
            f"nor hooks.before_step(context=) accepts the run context ({errors[-1]} / {exc})",
            pytrace=False,
        )
    trace = getattr(outcome, "trace", None) or getattr(outcome, "step_trace", None)
    if trace is None:
        pytest.fail(
            "missing implementation seam StepSelectionTrace on the before_step outcome",
            pytrace=False,
        )
    runtime.run_step(step_key, system="s" * 40, user="u" * 40, schema=_Out)
    return trace


def test_ac17_empty_selection_step_runs_and_traces_every_candidate(tmp_path: Path) -> None:
    """AC-17 — selected=[] still runs the step and the trace names each reason."""
    loader = _module("app.extensions.loader")
    root = tmp_path / "extensions"
    directory = root / "project" / "skills"
    directory.mkdir(parents=True, exist_ok=True)
    for index, payload in enumerate(
        [
            _skill("SK-3", when={"intent": ["generate_tests"]}),
            _skill("SK-4", requires_mcp=("qa-runner-mcp",)),
        ]
    ):
        (directory / f"s{index}.json").write_text(json.dumps(payload), encoding="utf-8")
    report = loader.load_extensions(root)

    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm, token_budget=10_000)
    trace = _step_trace(runtime, report, "plan.step", ("SK-3",), intent="triage")

    assert llm.calls != [], "AC-17: the step must still run when nothing is selected"
    assert list(_attr(trace, "selected")) == [], "AC-17: the trace records an empty selection"
    rejected = {str(_attr(item, "skill_id")): str(_attr(item, "reason_code")) for item in _attr(trace, "rejected")}
    assert rejected == {"SK-3": "when_not_matched"}
    assert _attr(trace, "tokens_charged") == 0, "AC-17: a skipped skill charges nothing"
    assert str(_attr(trace, "step_key")) == "plan.step"


def test_ac17_two_runs_with_same_context_are_identical(tmp_path: Path) -> None:
    """AC-17 — the same context twice yields the same selection and the same order."""
    registry = _registry(
        tmp_path,
        [
            _skill("SK-1"),
            _skill("SK-2", requires_mcp=("qa-runner-mcp",)),
            _skill("SK-3", when={"intent": ["generate_tests"]}),
        ],
    )

    first = _select(
        registry,
        ["SK-1", "SK-2", "SK-3"],
        intent="triage",
        mcp_states={"qa-runner-mcp": "failed"},
        charge=10,
    )
    second = _select(
        registry,
        ["SK-1", "SK-2", "SK-3"],
        intent="triage",
        mcp_states={"qa-runner-mcp": "failed"},
        charge=10,
    )

    assert _dump(first) == _dump(second), "AC-17: identical context gives an identical outcome"
    assert _selected_ids(first) == _selected_ids(second)
