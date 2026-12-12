"""F-069: the builtin skills are attached to the agent steps that should use them.

Four builtin skill manifests shipped with the service and none of them reached a
model call: ``run_step(..., skills=())`` is the default and no production call
site passed an id, so ``_select_skills`` returned ``None`` on every real step and
the templates were dead weight. These pins hold the wiring: each step names the
skill it wants, and that skill ships with the service and needs no MCP server.
"""
from __future__ import annotations

import json
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"
BUILTIN = APP / "extensions" / "builtin" / "skills"


def _src(rel: str) -> str:
    return (APP / rel).read_text(encoding="utf-8")


def _manifest(ident: str) -> dict:
    payload = json.loads((BUILTIN / f"{ident[2:].lower()}.json").read_text(encoding="utf-8"))
    assert payload["id"] == ident, payload.get("id")
    return payload


def test_the_agent_steps_request_their_builtin_skill():
    architect = _src("agents/test_architect.py")
    assert architect.count('skills=("S-EVIDENCE-FIRST",)') == 2, (
        "both the chat step and the document step must ask for the evidence-first skill"
    )
    coder = _src("browser/browser_coder.py")
    assert 'skills=("S-HEADROOM",)' in coder, "the binding step must ask for the budget skill"


def test_the_requested_skills_ship_with_the_service():
    for ident in ("S-EVIDENCE-FIRST", "S-HEADROOM"):
        manifest = _manifest(ident)
        assert manifest["kind"] == "skill", manifest
        assert manifest["prompt"].strip(), f"{ident} carries no prompt to inject"
        assert manifest["requires"]["mcp"] == [], (
            f"{ident} must not wait on an MCP server: the gate refuses it until that "
            "server is healthy, which an offline install never is"
        )


def test_the_shipped_skill_ids_are_unique():
    ids = [json.loads(path.read_text(encoding="utf-8"))["id"] for path in BUILTIN.glob("*.json")]
    assert len(ids) == len(set(ids)), ids
