"""M-011 acceptance oracle (QA wave 1): the module release gate (design D2/D5, security S4).

One node per release condition of PLAN §2 P2 over the 10-flow fixture:
10 flows ⇒ ≥50 cases (≥5/flow), bind ≥0.95, naive regeneration 0-byte diff, no assertion-less
case, 0 skip on BOUND, 100% ``requirement_ref``, and the whole chain completes with a raising
``AgentRuntime`` stub installed and the generator package importing no agent runtime at all.
"""
from __future__ import annotations

import importlib
import json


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


def _field(obj, name: str):
    return obj[name] if isinstance(obj, dict) else getattr(obj, name)


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


def _docs(model):
    scenario = _module("app.generator.scenario")
    return [_attr(scenario, "generate_scenarios")(flow, model) for flow in model["flows"]]


def _case_set(model):
    case_module = _module("app.generator.case")
    return _attr(case_module, "generate_cases")(
        _docs(model), model, site_hash=str(model.get("site_hash") or "")
    )


# ---------------------------------------------------------------------------
# volume + per-flow floor
# ---------------------------------------------------------------------------
def test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow():
    model = _site_model(flows=10)
    case_set = _case_set(model)
    assert len(case_set.cases) >= 50
    for flow in model["flows"]:
        assert dict(case_set.per_flow_counts).get(str(flow.get("name")), 0) >= 5


# ---------------------------------------------------------------------------
# bind >= 0.95
# ---------------------------------------------------------------------------
def test_bind_ratio_is_at_least_ninety_five_percent(tmp_path):
    api = _module("app.generator.api_test")
    script = _module("app.generator.script")
    canonical = _module("app.generator.canonical")
    model = _site_model(flows=10)
    case_set = _case_set(model)
    api_set = _attr(api, "generate_api_tests")(model)
    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    scripts = [
        _attr(script, "write_bound_script")(
            case, root=root, flow_id="f", page_class="GeneratedPage", page_module="generated_page"
        )
        for case in case_set.cases
    ]
    report = _attr(api, "compute_bind_report")(list(case_set.cases), scripts, api_set, model)
    ratio = getattr(report, "ratio", None)
    if ratio is None:
        ratio = getattr(report, "bind_ratio")
    assert float(ratio) >= 0.95, f"bind ratio {ratio} is under the 0.95 release floor"
    assert bool(_field(report, "passes")) is True


# ---------------------------------------------------------------------------
# determinism
# ---------------------------------------------------------------------------
def test_naive_regeneration_is_zero_byte_diff(tmp_path):
    generator = _module("app.generator")
    generate_all = _attr(generator, "generate_all")
    model = _site_model(flows=10)
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    generate_all(model, project_id="project-1", artifact_root=first)
    generate_all(model, project_id="project-1", artifact_root=second)

    def _tree(root):
        return {
            p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file()
        }

    one, two = _tree(first), _tree(second)
    assert one, "the chain wrote nothing"
    assert set(one) == set(two)
    for relative in one:
        assert one[relative] == two[relative], f"{relative} drifted between two identical runs"


# ---------------------------------------------------------------------------
# assertion floor + skip ceiling
# ---------------------------------------------------------------------------
def test_no_case_without_assertions_and_no_skip_on_bound(tmp_path):
    script = _module("app.generator.script")
    canonical = _module("app.generator.canonical")
    model = _site_model(flows=10)
    case_set = _case_set(model)
    assert sum(1 for c in case_set.cases if not _field(c, "assertions")) == 0

    root = _attr(canonical, "artifact_root")(str(tmp_path), "project-1")
    for case in case_set.cases:
        result = _attr(script, "write_bound_script")(
            case, root=root, flow_id="f", page_class="GeneratedPage", page_module="generated_page"
        )
        assert int(_field(result, "skip_count")) == 0, f"{_field(case, 'case_id')} emitted a skip"
        assert int(_field(result, "assert_count")) >= 1
        assert "pytest.skip" not in str(_field(result, "source"))


# ---------------------------------------------------------------------------
# traceability
# ---------------------------------------------------------------------------
def test_every_case_has_a_requirement_ref():
    model = _site_model(flows=10)
    case_set = _case_set(model)
    for case in case_set.cases:
        assert str(_field(case, "requirement_ref")).strip()
        assert str(_field(case, "case_key")).strip()


# ---------------------------------------------------------------------------
# S4 — no LLM on the generator path
# ---------------------------------------------------------------------------
def test_generator_package_never_imports_agents_or_eval():
    import inspect
    import pkgutil

    generator = _module("app.generator")
    forbidden = ("app.agents", "AgentRuntime", "eval(", "exec(", "subprocess")
    for info in pkgutil.iter_modules(list(generator.__path__)):
        module = _module(f"app.generator.{info.name}")
        source = inspect.getsource(module)
        for needle in forbidden:
            assert needle not in source, f"app.generator.{info.name} references {needle!r}"


def test_chain_completes_with_a_raising_agent_runtime_stub(tmp_path, monkeypatch):
    runtime_module = _module("app.agents.runtime")
    AgentRuntime = _attr(runtime_module, "AgentRuntime")

    def _boom(self, *args, **kwargs):
        raise AssertionError("AgentRuntime.run_step ran on the generator path")

    monkeypatch.setattr(AgentRuntime, "run_step", _boom, raising=True)

    generator = _module("app.generator")
    model = _site_model(flows=10)
    root = tmp_path / "artifacts" / "project-1"
    root.mkdir(parents=True)
    result = _attr(generator, "generate_all")(model, project_id="project-1", artifact_root=root)
    assert result is not None
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    assert files, "the chain must write artifacts with no runtime available"
    for name in files:
        if name.endswith(".json"):
            json.loads((root / name).read_text(encoding="utf-8"))
