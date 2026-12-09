"""M-011 acceptance oracle (QA wave 1): the ``TestArchitect.generate_artifacts`` hook (F-039 /
security S4). The generator path is LLM-free by construction: the hook is handed a runtime whose
every entry point raises, and the chain must still complete and write files.
"""
from __future__ import annotations

import importlib


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:
        raise AssertionError(
            f"missing implementation seam: {name} ({type(exc).__name__}: {exc})"
        ) from exc


def _attr(mod, name: str):
    try:
        return getattr(mod, name)
    except AttributeError as exc:
        raise AssertionError(f"seam {mod.__name__}.{name} is not implemented yet") from exc


def _site_model(flows: int = 3) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


class _RaisingRuntime:
    """Any attribute access raises: the generator path must never touch AgentRuntime."""

    calls = 0

    def __getattr__(self, name):
        _RaisingRuntime.calls += 1
        raise AssertionError(f"AgentRuntime.{name} was reached on the generator path")

    def run_step(self, *args, **kwargs):
        _RaisingRuntime.calls += 1
        raise AssertionError("AgentRuntime.run_step was reached on the generator path")


def _architect_and_project(tmp_path):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    repository_module = _module("app.repository.repository")
    architect_module = _module("app.agents.test_architect")

    conn = db.open_connection(tmp_path / "studio.sqlite")
    db.initialize_schema(conn)
    migrations.migrate(conn)
    conn.execute(
        "INSERT INTO projects (id, name, workspace_path, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?)",
        ("project-1", "Project", str(tmp_path), "2026-12-09T00:00:00Z", "2026-12-09T00:00:00Z"),
    )
    conn.commit()
    repository = repository_module.Repository(conn)
    architect = _attr(architect_module, "TestArchitect")(_RaisingRuntime(), repository)
    return architect, repository, conn


def test_generate_artifacts_writes_the_artifact_chain_from_a_site_model(tmp_path):
    architect, repository, conn = _architect_and_project(tmp_path)
    try:
        model = _site_model(flows=3)
        result = _attr(architect, "generate_artifacts")("project-1", model)
        assert result is not None
        case_set = _attr(result, "case_set") if not isinstance(result, dict) else result["case_set"]
        assert list(getattr(case_set, "cases")), "the hook must emit cases from the SiteModel"

        root = tmp_path / "artifacts" / "project-1"
        files = sorted(p.name for p in root.rglob("*") if p.is_file())
        assert any(name.endswith("coverage.json") for name in files), files
        assert any(name.endswith(".feature") for name in files), files
        assert any(name.endswith(".json") and "case" in name for name in files), files
    finally:
        repository.close()
        conn.close()


def test_generate_artifacts_never_touches_agent_runtime(tmp_path):
    architect, repository, conn = _architect_and_project(tmp_path)
    _RaisingRuntime.calls = 0
    try:
        model = _site_model(flows=3)
        _attr(architect, "generate_artifacts")("project-1", model)
        assert _RaisingRuntime.calls == 0, "the generator path called into AgentRuntime"
    finally:
        repository.close()
        conn.close()
