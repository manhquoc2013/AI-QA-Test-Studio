"""M-011 acceptance oracle (QA wave 1): case generator + schema — ``app.generator.case``,
``app.schemas.test_artifact`` (F-038).

Covers AC-13..AC-19 plus the design-D1 upsert guarantee of ``persist_case_set`` (a second run must
update, never re-INSERT and never raise ``IntegrityError``).

Every document fed to ``generate_cases`` comes out of ``app.generator.scenario`` so the oracle never
hand-builds the scenario shape it is grading.
"""
from __future__ import annotations

import copy
import importlib
import json

import pytest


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
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


def _set_field(obj, name: str, value) -> None:
    if isinstance(obj, dict):
        obj[name] = value
    else:
        setattr(obj, name, value)


def _site_model(flows: int = 10) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


# ---------------------------------------------------------------------------
# reference resolver (no element id / no flow id in the released load() contract)
# ---------------------------------------------------------------------------
def _element_key(element: dict) -> str:
    return f"{element.get('page_url')}#{element.get('role')}:{element.get('name')}"


def _trigger_key(edge: dict) -> str:
    trigger = edge.get("trigger") or {}
    if not trigger:
        return ""
    return f"{trigger.get('page_url')}#{trigger.get('role')}:{trigger.get('name')}"


def _expected_ids(model: dict) -> set[str]:
    ids: set[str] = set()
    for element in model["elements"]:
        element_key = _element_key(element)
        if element.get("required"):
            ids.add(f"{element_key}#required")
        if element.get("pattern"):
            ids.add(f"{element_key}#pattern")
        if isinstance(element.get("maxlength"), int):
            ids.add(f"{element_key}#maxlength")
        if element.get("input_type"):
            ids.add(f"{element_key}#input_type")
        if element.get("options"):
            ids.add(f"{element_key}#options")
    for flow in model["flows"]:
        ids.add(str(flow.get("name") or ""))
    for edge in model["flow_edges"]:
        ids.add(f"{edge.get('from_url')}>{edge.get('to_url')}|{_trigger_key(edge)}")
    for op in model["api_ops"]:
        path = op.get("path_template") or op.get("path") or ""
        ids.add(f"{str(op.get('method') or '').upper()} {path}")
    return ids


def _docs(model: dict) -> list:
    scenario = _module("app.generator.scenario")
    return [_attr(scenario, "generate_scenarios")(flow, model) for flow in model["flows"]]


def _generate(model: dict, docs=None):
    case = _module("app.generator.case")
    return _attr(case, "generate_cases")(
        docs if docs is not None else _docs(model),
        model,
        site_hash=str(model.get("site_hash") or ""),
    )


def _trace_and_scenario(doc):
    scenario_doc = list(_field(doc, "scenarios"))[0]
    tags = [str(t) for t in _field(scenario_doc, "tags")]
    trace = next((t.split(":", 1)[1] for t in tags if t.startswith("trace:")), None)
    assert trace, f"scenario {_field(scenario_doc, 'scenario_id')} has no @trace: {tags!r}"
    return str(_field(scenario_doc, "scenario_id")), trace


# ---------------------------------------------------------------------------
# AC-13 — negative control
# ---------------------------------------------------------------------------
def test_case_without_assertion_is_rejected_never_padded_with_skip():
    model = _site_model(flows=10)
    docs = _docs(model)
    doc = docs[0]
    first = list(_field(doc, "scenarios"))[0]
    kept = [s for s in _field(first, "steps") if str(_field(s, "keyword")) != "Then"]
    _set_field(first, "steps", kept)

    case_set = _generate(model, [doc])
    rejected = list(case_set.rejected)
    assert any(str(_field(r, "code")) == "no_assertion" for r in rejected), (
        f"an assertion-less scenario must be rejected as no_assertion, got "
        f"{[_field(r, 'code') for r in rejected]}"
    )
    scenario_id = str(_field(first, "scenario_id"))
    assert any(str(_field(r, "scenario_id")) == scenario_id for r in rejected)
    assert sum(1 for c in case_set.cases if not _field(c, "assertions")) == 0


# ---------------------------------------------------------------------------
# AC-14
# ---------------------------------------------------------------------------
def _valid_case_payload(**overrides) -> dict:
    sop = _module("app.schemas.sop_models")
    payload = {
        "case_id": "case_schema_1",
        "title": "Hợp lệ",
        "objective": "prove the schema",
        "test_type": "functional",
        "priority": "High",
        "steps": [sop.TestStep(step_no=1, action="mở", input_data="", expected_result="ok")],
        "requirement_ref": "flow:login",
        "assertions": [{"kind": "visible", "target": "flow:login", "expected": "hiện"}],
        "case_key": "a" * 64,
    }
    payload.update(overrides)
    return payload


def test_schema_refuses_missing_ref_objective_steps_and_unknown_type():
    from pydantic import ValidationError

    schema = _module("app.schemas.test_artifact")
    TestCaseArtifact = _attr(schema, "TestCaseArtifact")

    valid = TestCaseArtifact(**_valid_case_payload())
    assert valid.binding_status == "UNBOUND"
    assert valid.review_flag == "VERIFIED"
    assert len(valid.assertions) == 1

    bad_cases = {
        "requirement_ref": _valid_case_payload(requirement_ref=""),
        "objective": _valid_case_payload(objective=""),
        "steps": _valid_case_payload(steps=[]),
        "test_type": _valid_case_payload(test_type="khong-ton-tai"),
    }
    for field_name, payload in bad_cases.items():
        with pytest.raises(ValidationError) as caught:
            TestCaseArtifact(**payload)
        assert field_name in str(caught.value), (field_name, str(caught.value))

    with pytest.raises(ValidationError):
        TestCaseArtifact(**_valid_case_payload(assertions=[]))
    with pytest.raises(ValidationError):
        _attr(schema, "Assertion")(kind="visible", target="x", expected="")


# ---------------------------------------------------------------------------
# AC-15
# ---------------------------------------------------------------------------
def test_duplicate_case_keys_collapse_and_different_expectations_survive():
    model = _site_model(flows=10)
    docs = _docs(model)
    single = _generate(model, [docs[0]])
    doubled = _generate(model, [docs[0], copy.deepcopy(docs[0])])

    keys_single = [str(_field(c, "case_key")) for c in single.cases]
    assert keys_single, "one flow must yield cases"
    keys_doubled = [str(_field(c, "case_key")) for c in doubled.cases]
    assert len(keys_doubled) == len(set(keys_doubled)), "case_key must be UNIQUE in a CaseSet"
    assert len(keys_doubled) == len(keys_single), "the same scenario twice must not add cases"
    assert doubled.duplicates_dropped == len(keys_single)

    variant = copy.deepcopy(docs[0])
    variant_scenario = list(_field(variant, "scenarios"))[0]
    last_then = [s for s in _field(variant_scenario, "steps") if str(_field(s, "keyword")) == "Then"][-1]
    _set_field(last_then, "expected", str(_field(last_then, "expected")) + " (khác)")
    changed = _generate(model, [docs[0], variant])
    assert len(changed.cases) > len(single.cases), "a different expectation is a different case"
    assert changed.duplicates_dropped < len(changed.cases)


# ---------------------------------------------------------------------------
# AC-16 — negative control
# ---------------------------------------------------------------------------
def test_every_case_has_a_resolvable_requirement_ref():
    model = _site_model(flows=10)
    expected = _expected_ids(model)
    case_set = _generate(model)
    case = _module("app.generator.case")

    assert case_set.cases, "the 10-flow fixture must yield cases"
    for item in case_set.cases:
        ref = str(_field(item, "requirement_ref"))
        assert ref.strip(), f"case {_field(item, 'case_id')} has an empty requirement_ref"
        assert ref in expected, f"requirement_ref {ref!r} does not resolve to a SiteModel item"

    docs = _docs(model)
    dangling_doc = copy.deepcopy(docs[0])
    dangling_scenario = list(_field(dangling_doc, "scenarios"))[0]
    tags = [str(t) for t in _field(dangling_scenario, "tags") if not str(t).startswith("trace:")]
    _set_field(dangling_scenario, "tags", tags + ["trace:khong-he-ton-tai"])
    dangling = _generate(model, [dangling_doc])
    assert any(str(_field(r, "code")) == "dangling_ref" for r in dangling.rejected), (
        f"a trace that resolves to no item must be rejected as dangling_ref, got "
        f"{[_field(r, 'code') for r in dangling.rejected]}"
    )
    assert all(
        str(_field(c, "requirement_ref")) != "khong-he-ton-tai" for c in dangling.cases
    )

    empty_doc = copy.deepcopy(docs[0])
    empty_scenario = list(_field(empty_doc, "scenarios"))[0]
    empty_tags = [str(t) for t in _field(empty_scenario, "tags") if not str(t).startswith("trace:")]
    _set_field(empty_scenario, "tags", empty_tags + ["trace:"])
    try:
        empty = _generate(model, [empty_doc])
    except Exception as exc:
        assert type(exc).__name__ == "MissingRequirementRefError", (
            f"an empty @trace must raise MissingRequirementRefError, got {type(exc).__name__}"
        )
    else:
        assert any(
            str(_field(r, "code")) in {"missing_requirement_ref", "dangling_ref"}
            for r in empty.rejected
        )
    assert _attr(case, "MissingRequirementRefError") is not None


# ---------------------------------------------------------------------------
# AC-17
# ---------------------------------------------------------------------------
def test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow():
    model = _site_model(flows=10)
    assert len(model["flows"]) == 10
    case_set = _generate(model)

    total = len(case_set.cases)
    assert total >= 50, f"10 flows must yield >= 50 cases, got {total}"
    counts = dict(case_set.per_flow_counts)
    assert counts, "per_flow_counts must be reported"
    for flow in model["flows"]:
        name = str(flow.get("name"))
        assert counts.get(name, 0) >= 5, f"flow {name!r} yields {counts.get(name, 0)} cases (< 5)"
    assert sum(counts.values()) >= total, (
        f"per_flow_counts sums to {sum(counts.values())} < {total} emitted cases"
    )
    assert list(case_set.shortfalls) == [], f"no flow may fall short: {case_set.shortfalls}"


# ---------------------------------------------------------------------------
# AC-18
# ---------------------------------------------------------------------------
def test_regenerating_unchanged_input_gives_zero_byte_diff(tmp_path):
    generator = _module("app.generator")
    generate_all = _attr(generator, "generate_all")
    model = _site_model(flows=10)

    first_root = tmp_path / "run-1"
    second_root = tmp_path / "run-2"
    first_root.mkdir()
    second_root.mkdir()
    generate_all(model, project_id="project-1", artifact_root=first_root)
    generate_all(model, project_id="project-1", artifact_root=second_root)

    def _tree(root):
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    first = _tree(first_root)
    assert first, "the chain must write at least one artifact"
    for relative, payload in first.items():
        assert relative in _tree(second_root), f"second run lost {relative}"
        assert _tree(second_root)[relative] == payload, (
            f"{relative} is not byte-identical between two runs on the same SiteModel"
        )
    assert set(_tree(second_root)) == set(first)
    assert any(name.endswith("coverage.json") for name in first), first.keys()
    assert any(name.endswith(".feature") for name in first), first.keys()


# ---------------------------------------------------------------------------
# AC-19 — the DB column is the forced UNBOUND projection (repository.py:179-192)
# ---------------------------------------------------------------------------
def test_case_round_trips_through_repository_with_ref_and_assertions(tmp_path):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    repository_module = _module("app.repository.repository")
    case = _module("app.generator.case")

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
    try:
        model = _site_model(flows=1)
        case_set = _generate(model)
        assert case_set.cases, "one flow must yield cases"
        _attr(case, "persist_case_set")(repository, case_set)

        tree = repository.load_tree("project-1")
        stored = {
            row["id"]: row
            for story in tree["stories"]
            for scenario in story["scenarios"]
            for row in scenario["cases"]
        }
        assert len(stored) == len(case_set.cases), "every case must reach the DB exactly once"
        for emitted in case_set.cases:
            row = stored[str(_field(emitted, "case_id"))]
            payload = json.loads(row["payload_json"])
            assert payload["requirement_ref"] == str(_field(emitted, "requirement_ref"))
            assert len(payload["assertions"]) == len(_field(emitted, "assertions"))
            assert payload["case_key"] == str(_field(emitted, "case_key"))
            # save_artifact forces the UNBOUND projection; review_flag survives untouched
            assert row["binding_status"] == "UNBOUND"
            assert row["review_flag"] == str(_field(emitted, "review_flag")) == "VERIFIED"
            assert row["script_path"] is None

        # D1: a second persist is an upsert — no IntegrityError, no duplicate row
        _attr(case, "persist_case_set")(repository, case_set)
        again = repository.load_tree("project-1")
        rows = [row for story in again["stories"] for s in story["scenarios"] for row in s["cases"]]
        assert len(rows) == len(case_set.cases)
        assert len({row["id"] for row in rows}) == len(rows)
    finally:
        repository.close()
        conn.close()
