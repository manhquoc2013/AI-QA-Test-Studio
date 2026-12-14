"""A step that names no skill still gets the declared one that fits (F-069).

The product predeclares its skills at the system level (the ``builtin/skills``
manifests). Before this, such a skill could only be used when a caller spelled
its id out; the request itself never decided anything. Now the runtime asks the
declared set which of its own descriptions the request talks about, and the
existing gate still accepts or refuses each pick with a closed reason.

Two things are pinned here: the matcher is deterministic and diacritics-blind,
and the runtime reaches it without a model call.
"""
from __future__ import annotations

import importlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.llm.adapter import ScriptedLLM

BUILTIN = Path(__file__).resolve().parents[2] / "app" / "extensions" / "builtin"


def _auto() -> Any:
    try:
        return importlib.import_module("app.skills.auto")
    except ModuleNotFoundError as exc:  # pragma: no cover - seam missing
        pytest.fail(f"missing implementation seam app.skills.auto: {exc}")


def _report() -> Any:
    from app.extensions.loader import load_extensions

    return load_extensions(BUILTIN)


def _skill(ident: str, description: str, **extra: Any) -> SimpleNamespace:
    return SimpleNamespace(
        id=ident,
        kind="skill",
        name=ident,
        description=description,
        prompt=f"prompt for {ident}",
        token_budget=1800,
        requires={},
        **extra,
    )


class _Out(BaseModel):
    ok: bool


# -- the matcher -------------------------------------------------------------


def test_a_diagram_request_picks_the_archify_declaration() -> None:
    auto = _auto()
    declared = [SimpleNamespace(**item) for item in _declared_payloads()]

    assert auto.match_skills(declared, "vẽ sơ đồ kiến trúc cho module M-014") == ("S-ARCHIFY",)


def test_diacritics_do_not_change_the_pick() -> None:
    auto = _auto()
    declared = [SimpleNamespace(**item) for item in _declared_payloads()]

    accented = auto.match_skills(declared, "vẽ sơ đồ kiến trúc cho module M-014")
    plain = auto.match_skills(declared, "ve so do kien truc cho module M-014")
    assert accented == plain == ("S-ARCHIFY",)


def test_a_request_no_declaration_covers_picks_nothing() -> None:
    auto = _auto()
    declared = [SimpleNamespace(**item) for item in _declared_payloads()]

    assert auto.match_skills(declared, "chạy test đăng nhập") == ()


def test_a_word_two_skills_publish_cannot_decide_between_them() -> None:
    auto = _auto()
    declared = [
        _skill("SK-A", "bảo mật và kiểm thử"),
        _skill("SK-B", "bảo mật và tài liệu"),
    ]

    # "bảo mật" is in both vocabularies, so it carries no decision; one shared
    # word is never enough on its own.
    assert auto.match_skills(declared, "rà bảo mật") == ()


def test_the_best_two_are_returned_in_a_stable_order() -> None:
    auto = _auto()
    declared = [
        _skill("SK-B", "gamma delta"),
        _skill("SK-A", "alpha beta"),
        _skill("SK-C", "epsilon zeta"),
    ]

    # All three match on two unique words each; the cap keeps two and the tie on
    # score is broken by id, so one request always appends the same prompt.
    assert auto.match_skills(declared, "alpha beta gamma delta epsilon zeta", limit=2) == (
        "SK-A",
        "SK-B",
    )


# -- the runtime -------------------------------------------------------------


def test_a_step_that_names_no_skill_gets_the_declared_match(monkeypatch: pytest.MonkeyPatch) -> None:
    report = _report()
    monkeypatch.setattr(AgentRuntime, "_selection_source", lambda self, pins=None: report)
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm)

    runtime.run_step(
        "auto-skill-step",
        system="bạn là trợ lý",
        user="vẽ sơ đồ kiến trúc cho module M-014",
        schema=_Out,
    )

    assert len(runtime.selection_traces) == 1, runtime.selection_traces
    trace = runtime.selection_traces[0]
    assert [entry.skill_id for entry in trace.selected] == ["S-ARCHIFY"], trace
    # The declaration's own prompt reached the model, not just the trace.
    assert "mỗi nút ghi đường dẫn/symbol" in llm.calls[0]["system"], llm.calls[0]["system"]


def test_a_step_with_no_match_writes_no_trace(monkeypatch: pytest.MonkeyPatch) -> None:
    report = _report()
    monkeypatch.setattr(AgentRuntime, "_selection_source", lambda self, pins=None: report)
    runtime = AgentRuntime(ScriptedLLM(['{"ok": true}']))

    runtime.run_step(
        "plain-step", system="sys", user="chạy test đăng nhập", schema=_Out
    )

    # The trail store is process-wide, so the assertion is per step: this step
    # wrote no row, exactly the pre-M-019 behaviour.
    assert [row for row in runtime.selection_traces if row.step_key == "plain-step"] == []


def test_auto_selection_can_be_switched_off_per_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = _report()
    monkeypatch.setattr(AgentRuntime, "_selection_source", lambda self, pins=None: report)

    class _Settings:
        def resolve(self, *, key: str, scope: str, scope_id: str) -> Any:
            if key == AgentRuntime.AUTO_SKILLS_KEY:
                return SimpleNamespace(is_set=True, value={"auto": False})
            return SimpleNamespace(is_set=False, value=None)

    runtime = AgentRuntime(ScriptedLLM(['{"ok": true}']), settings=_Settings())
    runtime.run_step(
        "auto-off-step",
        system="sys",
        user="vẽ sơ đồ kiến trúc cho module M-014",
        schema=_Out,
    )

    assert [row for row in runtime.selection_traces if row.step_key == "auto-off-step"] == []


def _declared_payloads() -> list[dict[str, Any]]:
    import json

    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((BUILTIN / "skills").glob("*.json"))
    ]
