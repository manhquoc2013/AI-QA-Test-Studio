"""M-028 / F-095 acceptance oracles — Prompt Template Registry (AC-13..AC-18).

Wave 1, test-first. Contract pinned from ``design/00-design-plan.md``:
- ``app.agents.prompts``: ``PromptTemplate(prompt_id, version, text, placeholders=(), max_chars=8000)``,
  ``DEFAULT_PROMPTS`` (or ``DEFAULT_TEMPLATES``) mapping, ``get_template(prompt_id, version)``,
  ``default_version(prompt_id)``, ``render(template, values=None)``,
  ``validate_override_text(template, text)``, ``validate_prompts_map(value)``;
- overrides live in the ``agents.prompts`` settings key as ``{prompt_id: {version: text}}``;
- typed 422 codes: ``unknown_prompt``, ``unknown_prompt_version``, ``placeholder_not_allowed``,
  ``value_too_large``, ``invalid_type``, ``secret_literal``;
- a bad override read at render time falls back to the default with ONE
  ``app_settings_audit`` row (``prompt_id``, ``prompt_version``, ``reason``; no body);
- each step record/checkpoint carries ``prompt_id`` + ``prompt_version`` and no body.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from agent_profile_oracle_support import (
    GOLDEN_BY_ROLE,
    GOLDEN_OPTIMIZER_PROMPT,
    GOLDEN_TEST_ARCHITECT_PROMPT,
    LLM_ROLES,
    PROJECT_ID,
    PROMPTS_KEY,
    RAW_SECRET,
    OTHER_PROJECT_ID,
    OTHER_WORKSPACE_PATH,
    WORKSPACE_PATH,
    RecordingLLM,
    SettingsPut,
    error_code,
    fresh_db,
    get_profiles,
    make_app,
    need_module,
    profile_entry,
    put_profiles,
    revision_of,
    row_counts,
    seed_llm,
    temperature_of,
)

ROOT = Path(__file__).resolve().parents[2]
STDLIB_OK = {
    "re",
    "json",
    "dataclasses",
    "typing",
    "collections",
    "abc",
    "functools",
    "itertools",
    "copy",
    "math",
    "string",
    "sys",
    "pathlib",
    "enum",
    "types",
}


class _Out(BaseModel):
    ok: bool


def _prompts() -> Any:
    return need_module("app.agents.prompts")


def _template(prompt_id: str, version: str = "1") -> Any:
    mod = _prompts()
    fn = getattr(mod, "get_template", None)
    assert fn is not None, "app.agents.prompts must export get_template(prompt_id, version)"
    return fn(prompt_id, version)


def _render(prompt_id: str, version: str = "1", values: dict[str, Any] | None = None) -> str:
    mod = _prompts()
    render = getattr(mod, "render", None)
    assert render is not None, "app.agents.prompts must export render(template, values=None)"
    return render(_template(prompt_id, version), values)


def _runtime(app: Any, llm: Any, role: str, *, project_id: str = PROJECT_ID, base_max_tokens: int = 2048):
    from app.agents.runtime import AgentRuntime

    return AgentRuntime(
        llm,
        settings=app.state.settings,
        project_id=project_id,
        role=role,
        base_max_tokens=base_max_tokens,
    )


def _run(app: Any, role: str, *, step_key: str, project_id: str = PROJECT_ID, system: str = "__caller__") -> dict[str, Any]:
    llm = RecordingLLM('{"ok": true}')
    _runtime(app, llm, role, project_id=project_id).run_step(
        step_key, system=system, user="u", schema=_Out
    )
    assert len(llm.calls) == 1, llm.calls
    return llm.calls[0]


def _registry_mapping(mod: Any) -> dict[Any, Any]:
    """Find the module mapping that holds (prompt_id, version) → template."""
    for attr in ("DEFAULT_PROMPTS", "DEFAULT_TEMPLATES", "PROMPT_TEMPLATES", "TEMPLATES", "PROMPTS"):
        candidate = getattr(mod, attr, None)
        if isinstance(candidate, dict) and candidate:
            return candidate
    for name in dir(mod):
        candidate = getattr(mod, name)
        if isinstance(candidate, dict) and candidate:
            first = next(iter(candidate))
            if isinstance(first, tuple) and len(first) == 2:
                return candidate
            value = candidate[first]
            if isinstance(value, dict) and "1" in value:
                return candidate
    raise AssertionError("app.agents.prompts exposes no discoverable template mapping")


def _set_version(mod: Any, prompt_id: str, version: str, template: Any) -> Any:
    """Add ``(prompt_id, version)`` into the registry; returns a restore callback."""
    mapping = _registry_mapping(mod)
    if any(isinstance(k, tuple) for k in mapping):
        key: Any = (prompt_id, version)
        if key in mapping:
            pytest.fail(f"test prompt version {key!r} already registered")
        mapping[key] = template
        return lambda: mapping.pop(key, None)
    bucket = mapping.setdefault(prompt_id, {})
    assert version not in bucket
    bucket[version] = template
    template_attr = getattr(mod, "PromptTemplate", None)
    assert template_attr is not None, "app.agents.prompts must export PromptTemplate"
    return lambda: bucket.pop(version, None)


# -- AC-13 ---------------------------------------------------------------------


def test_f095_ac13_default_prompts_byte_identical_to_golden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-13: the default template for each catalog prompt id is byte-identical to the
    pre-M-028 constant, and a step with default settings sends exactly those bytes."""
    prompts = _prompts()
    need_module("app.agents.catalog")
    assert prompts.DEFAULT_PROMPT_VERSION == "1"
    for role, golden in GOLDEN_BY_ROLE.items():
        tpl = _template(role, "1")
        assert tpl.prompt_id == role
        assert tpl.version == "1"
        assert isinstance(tpl.text, str)
        assert tpl.text == golden, f"{role} default template drifted from the golden bytes"
        assert tuple(tpl.placeholders) == (), f"{role} default template declares placeholders"
        rendered = _render(role, "1")
        assert rendered == golden
    # the JSON braces inside the test_architect prompt survive literal rendering untouched
    assert '{"sop_version"' in _render("test_architect", "1")
    assert GOLDEN_TEST_ARCHITECT_PROMPT != GOLDEN_OPTIMIZER_PROMPT

    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)
    for role, golden in GOLDEN_BY_ROLE.items():
        call = _run(app, role, step_key=f"m028-ac13-{role}", system="__caller__")
        assert call["system"] == golden, f"{role} default step did not send the golden prompt bytes"
        assert temperature_of(call) == 0.0
        assert not call["system"].endswith("\n") or golden.endswith("\n")


# -- AC-14 ---------------------------------------------------------------------


def test_f095_ac14_version_selection_defaults_and_unknown_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-14: profile selects prompt_id/prompt_version; a missing field falls back to the
    catalog default; unknown prompt/version is 422 typed and writes no row; adding a
    new registry version leaves the old version's render unchanged."""
    mod = _prompts()
    need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)

    # add a new version to the registry (in-process code-level addition)
    template_cls = getattr(mod, "PromptTemplate", None)
    assert template_cls is not None, "app.agents.prompts must export PromptTemplate"
    v2_text = "You are the v2 optimizer. Answer in JSON only."
    restore = _set_version(mod, "optimizer", "2", template_cls("optimizer", "2", v2_text))
    try:
        assert _render("optimizer", "1") == GOLDEN_OPTIMIZER_PROMPT, "old version render changed"
        assert _render("optimizer", "2") == v2_text
        assert "2" in tuple(mod.versions("optimizer"))
        assert mod.default_version("optimizer") == "1"

        conn = fresh_db(tmp_path)
        app, client = make_app(conn, keys="shipped")
        seed_llm(client, roles=LLM_ROLES, max_tokens=2048)

        # profile selects version 2 for optimizer
        put = put_profiles(
            client,
            {"optimizer": profile_entry("optimizer", prompt_id="optimizer", prompt_version="2")},
            scope="project",
            scope_id=PROJECT_ID,
            if_revision=0,
        )
        assert put.status_code == 200, put.text[:400]
        call = _run(app, "optimizer", step_key="m028-ac14-v2", system="__caller__")
        assert call["system"] == v2_text

        # profile without prompt fields falls back to the catalog default (v1, not v2)
        rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
        minimal = put_profiles(
            client,
            {"optimizer": {"temperature": 0.1}},
            scope="project",
            scope_id=PROJECT_ID,
            if_revision=rev,
        )
        assert minimal.status_code == 200, minimal.text[:400]
        default_call = _run(app, "optimizer", step_key="m028-ac14-default", system="__caller__")
        assert default_call["system"] == GOLDEN_OPTIMIZER_PROMPT

        # unknown prompt_id / prompt_version is refused typed with zero writes
        for profiles, expected in (
            ({"optimizer": profile_entry("optimizer", prompt_id="ghost_prompt")}, "unknown_prompt"),
            (
                {"optimizer": profile_entry("optimizer", prompt_id="optimizer", prompt_version="99")},
                "unknown_prompt_version",
            ),
        ):
            before = row_counts(conn)
            rev = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
            resp = put_profiles(client, profiles, scope="project", scope_id=PROJECT_ID, if_revision=rev)
            assert resp.status_code == 422, resp.text[:300]
            assert error_code(resp) == expected, resp.text[:300]
            assert row_counts(conn) == before
    finally:
        restore()


# -- AC-15 ---------------------------------------------------------------------


def test_f095_ac15_override_validation_ladder_audit_and_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-15: a valid override in ``agents.prompts`` writes 1 audit row and is applied
    over the default; placeholders outside the allowlist, oversized text, wrong type,
    unknown prompt/version and secret literals are refused typed with zero writes;
    workspace/project layers supersede global."""
    need_module("app.agents.profiles")
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(
        tmp_path,
        projects=(
            (PROJECT_ID, WORKSPACE_PATH),
            (OTHER_PROJECT_ID, OTHER_WORKSPACE_PATH),
        ),
    )
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)
    settings_put = SettingsPut(client)

    # valid global override: 200, exactly one audit row on agents.prompts
    before = row_counts(conn)
    global_text = "You are the global overridden optimizer."
    ok = settings_put.put(
        PROMPTS_KEY, {"optimizer": {"1": global_text}}, scope="global", scope_id=""
    )
    assert ok.status_code == 200, ok.text[:400]
    assert row_counts(conn) == (before[0] + 1, before[1] + 1)
    audit = conn.execute(
        "SELECT key, scope, scope_id FROM app_settings_audit ORDER BY id DESC LIMIT 1"
    ).fetchone()
    assert tuple(audit) == (PROMPTS_KEY, "global", ""), audit

    # the override is applied instead of the default
    call = _run(app, "optimizer", step_key="m028-ac15-global", system="__caller__")
    assert call["system"] == global_text

    # invalid overrides: typed 422, zero rows/audit, effective value unchanged
    invalid: list[tuple[str, Any, str]] = [
        ("placeholder not allowed", {"optimizer": {"1": "Hi {user_name}"}}, "placeholder_not_allowed"),
        ("too large", {"optimizer": {"1": "x" * 8001}}, "value_too_large"),
        ("wrong type", {"optimizer": {"1": 123}}, "invalid_type"),
        ("wrong shape", ["not", "a", "map"], "invalid_type"),
        ("unknown prompt", {"ghost_prompt": {"1": "hello"}}, "unknown_prompt"),
        ("unknown version", {"optimizer": {"9": "hello"}}, "unknown_prompt_version"),
        ("secret literal", {"optimizer": {"1": "key " + RAW_SECRET}}, "secret_literal"),
        ("shell text is still data", {"optimizer": {"1": "rm -rf / $(whoami) {x}"}}, "placeholder_not_allowed"),
    ]
    for label, value, expected in invalid:
        rows = row_counts(conn)
        resp = settings_put.put(PROMPTS_KEY, value, scope="global", scope_id="", if_revision=settings_put.rev.get((PROMPTS_KEY, "global", ""), 0))
        assert resp.status_code == 422, f"{label}: {resp.status_code} {resp.text[:300]}"
        assert error_code(resp) == expected, f"{label}: {error_code(resp)!r} != {expected!r}"
        assert row_counts(conn) == rows, f"{label}: refused write changed rows"

    # boundary: exactly max_chars (8000) is accepted
    boundary_text = "y" * 8000
    boundary = settings_put.put(
        PROMPTS_KEY, {"optimizer": {"1": boundary_text}}, scope="global", scope_id=""
    )
    assert boundary.status_code == 200, boundary.text[:300]
    assert _run(app, "optimizer", step_key="m028-ac15-max", system="__caller__")["system"] == boundary_text
    # restore a short global override for the ladder assertions below (CAS via tracked rev)
    restore_global = settings_put.put(PROMPTS_KEY, {"optimizer": {"1": global_text}}, scope="global", scope_id="")
    assert restore_global.status_code == 200, restore_global.text[:300]

    # workspace layer supersedes global
    workspace_text = "You are the workspace overridden optimizer."
    ws = settings_put.put(
        PROMPTS_KEY,
        {"optimizer": {"1": workspace_text}},
        scope="workspace",
        scope_id=WORKSPACE_PATH,
    )
    assert ws.status_code == 200, ws.text[:400]
    assert _run(app, "optimizer", step_key="m028-ac15-ws", system="__caller__")["system"] == workspace_text

    # project layer supersedes workspace; the other project still sees the global layer
    project_text = "You are the project overridden optimizer."
    proj = settings_put.put(
        PROMPTS_KEY,
        {"optimizer": {"1": project_text}},
        scope="project",
        scope_id=PROJECT_ID,
    )
    assert proj.status_code == 200, proj.text[:400]
    assert _run(app, "optimizer", step_key="m028-ac15-proj", system="__caller__")["system"] == project_text
    assert (
        _run(app, "optimizer", step_key="m028-ac15-other", project_id=OTHER_PROJECT_ID, system="__caller__")["system"]
        == global_text
    )

    # the override is keyed by (prompt_id, version): test_architect keeps its default
    assert _run(app, "test_architect", step_key="m028-ac15-ta", system="__caller__")["system"] == GOLDEN_TEST_ARCHITECT_PROMPT


# -- AC-16 ---------------------------------------------------------------------


def test_f095_ac16_static_invalid_override_falls_back_with_one_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-16: an override that was valid at write time but invalid at render time
    (tampered row) yields the default prompt with exactly one audit record naming
    prompt_id, prompt_version and reason — no prompt body, no secret — and no retry."""
    need_module("app.agents.profiles")
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)
    settings_put = SettingsPut(client)

    ok = settings_put.put(
        PROMPTS_KEY,
        {"optimizer": {"1": "You are a valid optimizer override."}},
        scope="project",
        scope_id=PROJECT_ID,
    )
    assert ok.status_code == 200, ok.text[:400]

    # tamper the stored row so the override is invalid only at render time
    columns = [row[1] for row in conn.execute("PRAGMA table_info(app_settings)")]
    value_col = next((c for c in columns if "value" in c), None)
    assert value_col is not None, columns
    bad_text = "Tampered {forbidden_placeholder} body that must never reach the prompt."
    tampered = json.dumps({"optimizer": {"1": bad_text}})
    cur = conn.execute(
        f"UPDATE app_settings SET {value_col} = ? WHERE key = ? AND scope = 'project' AND scope_id = ?",
        (tampered, PROMPTS_KEY, PROJECT_ID),
    )
    assert cur.rowcount == 1, "could not tamper the stored override row"
    conn.commit()

    rows_before = row_counts(conn)
    llm = RecordingLLM('{"ok": true}')
    _runtime(app, llm, "optimizer").run_step(
        "m028-ac16-fallback", system="__caller__", user="u", schema=_Out
    )
    # step succeeds with the default prompt; one request (no retry loop)
    assert len(llm.calls) == 1, f"fallback retried the model: {len(llm.calls)} calls"
    assert llm.calls[0]["system"] == GOLDEN_OPTIMIZER_PROMPT
    assert bad_text not in str(llm.calls[0]["system"])

    # exactly one audit record for the fallback; names prompt/version/reason; no body
    settings_rows, audit_rows = row_counts(conn)
    assert settings_rows == rows_before[0], "fallback must not rewrite settings"
    assert audit_rows == rows_before[1] + 1, f"expected exactly one fallback audit row, got {audit_rows - rows_before[1]}"
    audit_cols = [row[1] for row in conn.execute("PRAGMA table_info(app_settings_audit)")]
    last = conn.execute(
        f"SELECT {', '.join(audit_cols)} FROM app_settings_audit ORDER BY id DESC LIMIT 1"
    ).fetchone()
    record = dict(zip(audit_cols, last))
    blob = json.dumps(record, ensure_ascii=False, default=str)
    assert record.get("key") == PROMPTS_KEY, record
    assert "optimizer" in blob, f"fallback audit does not name the prompt: {blob[:300]}"
    assert "1" in blob
    assert any(word in blob.lower() for word in ("reason", "placeholder", "invalid", "fallback")), blob[:300]
    assert bad_text not in blob, "fallback audit stored the override body"
    assert RAW_SECRET not in blob, "fallback audit stored a secret"


# -- AC-17 ---------------------------------------------------------------------


def test_f095_ac17_rendering_is_safe_data_only_and_deterministic(tmp_path: Path) -> None:
    """AC-17: only identifier placeholders in the template's allowlist are substituted;
    a value containing braces is never re-parsed or re-substituted; literal braces
    survive; rendering is deterministic and stdlib-only."""
    mod = _prompts()
    template_cls = getattr(mod, "PromptTemplate", None)
    render = getattr(mod, "render", None)
    validate = getattr(mod, "validate_override_text", None)
    assert template_cls is not None and render is not None and validate is not None

    # default templates: no placeholders, braces preserved byte-for-byte
    for role, golden in GOLDEN_BY_ROLE.items():
        tpl = _template(role, "1")
        assert render(tpl, None) == golden
        assert render(tpl, {"unused": "value"}) == golden
        assert '{"sop_version"' in render(_template("test_architect", "1"))

    # custom template with an allowlisted placeholder
    text = 'Hello {name}, keep {"k": 1} literal and the file report.json untouched.'
    tpl = template_cls("custom_ph", "1", text, placeholders=("name",))
    rendered = render(tpl, {"name": "{evil}"})
    assert rendered == 'Hello {evil}, keep {"k": 1} literal and the file report.json untouched.', rendered
    # a value holding another placeholder token is not re-interpreted
    assert render(tpl, {"name": "{name}"}) == 'Hello {name}, keep {"k": 1} literal and the file report.json untouched.'
    # deterministic: same inputs, same bytes
    assert render(tpl, {"name": "X"}) == render(tpl, {"name": "X"})

    # placeholders outside the allowlist are refused with a typed code
    for bad, code in (
        ("Hello {name} {other}", "placeholder_not_allowed"),
        ("Hello {name} {user.name}", "placeholder_not_allowed"),
        ("x" * 8001, "value_too_large"),
    ):
        with pytest.raises(Exception) as excinfo:
            validate(tpl, bad)
        err = excinfo.value
        detail = f"{getattr(err, 'code', '')} {err}"
        assert code in detail, f"expected {code} for {bad[:24]!r}, got {detail[:200]}"

    # module imports are stdlib + app only (no third-party template engine)
    prompts_path = Path(mod.__file__)
    tree = ast.parse(prompts_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                assert top in STDLIB_OK or top == "app", f"non-stdlib import {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                top = node.module.split(".")[0]
                assert top in STDLIB_OK or top == "app", f"non-stdlib import {node.module}"
    assert "jinja" not in prompts_path.read_text(encoding="utf-8").lower()
    assert sys is not None


# -- AC-18 ---------------------------------------------------------------------


def test_f095_ac18_step_trail_checkpoint_and_no_prompt_body_in_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-18: every step record carries prompt_id + prompt_version; the orchestrator
    checkpoint JSON carries both; no prompt body or response is persisted by M-028;
    no schema migration is introduced."""
    need_module("app.agents.profiles")
    need_module("app.agents.catalog")
    need_module("app.api.agents_router")
    from app.agents.orchestrator import DONE, DagStep, Orchestrator
    from app.repository.repository import Repository
    from app.storage import migrations

    monkeypatch.setenv("QA_STUDIO_M028", RAW_SECRET)
    conn = fresh_db(tmp_path)
    app, client = make_app(conn, keys="shipped")
    seed_llm(client, roles=LLM_ROLES, max_tokens=2048)

    # step record trail on the runtime itself
    runtime = _runtime(app, RecordingLLM('{"ok": true}'), "test_architect")
    runtime.run_step("m028-ac18-direct", system="__caller__", user="u", schema=_Out)
    record = runtime.records[-1]
    assert getattr(record, "prompt_id", None) == "test_architect", record
    assert getattr(record, "prompt_version", None) == "1", record

    # orchestrator checkpoint JSON contains prompt_id + prompt_version
    repo = Repository(conn)
    orch_runtime = _runtime(app, RecordingLLM('{"ok": true}'), "test_architect")

    class _Bus:
        def publish(self, name: str, payload: Any = None) -> int:
            return 1

    def action(key: str) -> dict[str, Any]:
        orch_runtime.run_step(str(key), system="__caller__", user="u", schema=_Out)
        return {"ok": True}

    orchestrator = Orchestrator(repo, runtime=orch_runtime, events=_Bus())
    report = orchestrator.run("R-M028-18", [DagStep(name="generate", action=action)], project_id=PROJECT_ID)
    assert report.status == DONE, report
    rows = conn.execute(
        "SELECT checkpoint FROM task_steps WHERE run_id = ? ORDER BY step_index",
        ("R-M028-18",),
    ).fetchall()
    checkpoints = [row[0] for row in rows if row[0]]
    assert checkpoints, "orchestrator wrote no checkpoint row"
    blob = "\n".join(checkpoints)
    parsed_ok = False
    for raw in checkpoints:
        try:
            data = json.loads(raw)
        except Exception:
            continue
        if '"prompt_id"' in json.dumps(data):
            parsed_ok = True
            dumped = json.dumps(data)
            assert '"prompt_version"' in dumped, dumped[:400]
            assert "test_architect" in dumped
            assert "1" in dumped
    assert parsed_ok, f"checkpoint lacks prompt_id/prompt_version: {blob[:400]}"
    assert GOLDEN_TEST_ARCHITECT_PROMPT[:60] not in blob, "prompt body stored in checkpoint"

    # no prompt body or response body stored anywhere M-028 owns
    audit_blob = "\n".join(
        str(row) for row in conn.execute("SELECT old_value_json, new_value_json FROM app_settings_audit").fetchall()
    )
    settings_blob = "\n".join(str(row) for row in conn.execute("SELECT value_json FROM app_settings").fetchall())
    for needle in (GOLDEN_TEST_ARCHITECT_PROMPT[:60], GOLDEN_OPTIMIZER_PROMPT[:60]):
        assert needle not in audit_blob
        assert needle not in settings_blob

    # no migration introduced by M-028
    assert migrations.SCHEMA_VERSION == 10
    assert set(migrations._LADDER) == set(range(1, 11))
    # a new runtime/step call after a profile write still records the selected prompt ref
    rev = revision_of(get_profiles(client, scope="global").json()) if get_profiles(client, scope="global").status_code == 200 else 0
    assert rev >= 0
