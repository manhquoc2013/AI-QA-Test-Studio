"""M-012 / F-041 acceptance oracle (QA wave 1): data contract, persona, binding pass.

Authored from ``ba/00-lean-spec.md`` + the F-041 feature brief (AC-1..AC-6) before any
``app/data/**`` or ``app/schemas/test_data.py`` exists. Expected red until the wave-1
developer lands the seams; every node fails with a stated cause (missing seam or a
missing attribute), never with a skip.

Seams pinned by this file (the designer must implement these names or QA re-pins):
``app.schemas.test_data`` -> ``DataContract``, ``validate_data_contract``,
``InvalidDataContractError``, ``SecretLiteralRefusedError``, ``PROVIDERS``;
``app.data.binding`` -> ``bind_case_set(case_set, personas)``, ``UnknownPersonaError``;
``app.data.personas`` -> ``PersonaStore(repository)`` with ``upsert`` / ``get``;
``TestCaseArtifact.data_contract`` (raw mapping, validated at bind) and
``CaseSet.data_contract_counts``.
"""
from __future__ import annotations

import importlib
import json
import time

import pytest


# ---------------------------------------------------------------------------
# seam helpers: a missing seam is a per-node red, never a collection error
# ---------------------------------------------------------------------------
def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:  # ModuleNotFoundError today, anything else later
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


def _contract_dict(case) -> dict:
    contract = _field(case, "data_contract")
    if contract is None:
        return {}
    dump = getattr(contract, "model_dump", None)
    return dict(dump()) if callable(dump) else dict(contract)


# ---------------------------------------------------------------------------
# fixtures owned by the oracle (no dependency on a developer fixture module)
# ---------------------------------------------------------------------------
PERSONA = {
    "persona_key": "qa_buyer",
    "display_name": "Người mua QA",
    "tenant": "tenant-1",
    "environment": "dev",
    "roles": ["buyer"],
    "secret_ref": "env://QA_BUYER_PASSWORD",
}


def _case(key: str, contract=None, **overrides):
    schema = _module("app.schemas.test_artifact")
    TestCaseArtifact = _attr(schema, "TestCaseArtifact")
    payload = {
        "case_id": "case_" + key,
        "title": f"case {key}",
        "objective": "prove the data-contract binding pass",
        "test_type": "functional",
        "priority": "Medium",
        "test_data": {
            "scenario_id": "scn_" + key,
            "flow_id": "flow_00_checkout",
            "step_no": 1,
        },
        "steps": [
            {"step_no": 1, "action": "mở giỏ hàng", "input_data": "", "expected_result": "hiện giỏ"}
        ],
        "requirement_ref": "flow:checkout",
        "assertions": [{"kind": "visible", "target": "flow:checkout", "expected": "hiện giỏ"}],
        "case_key": key * 8,
        "data_contract": contract,
    }
    payload.update(overrides)
    return TestCaseArtifact(**payload)


def _case_set(*cases):
    schema = _module("app.schemas.test_artifact")
    CaseSet = _attr(schema, "CaseSet")
    return CaseSet(project_id="project-1", site_hash="hash-1", cases=list(cases))


def _bind(case_set, personas):
    binding = _module("app.data.binding")
    return _attr(binding, "bind_case_set")(case_set, personas)


def _site_model(flows: int = 2) -> dict:
    fixtures = _module("tests.test.generator_fixtures")
    return _attr(fixtures, "build_site_model")(flows=flows)


def _generated_case_set():
    """The real M-011 path: SiteModel -> Gherkin documents -> case set."""
    scenario_mod = _module("app.generator.scenario")
    case_mod = _module("app.generator.case")
    model = _site_model(2)
    docs = [_attr(scenario_mod, "generate_scenarios")(flow, model) for flow in model["flows"]]
    return _attr(case_mod, "generate_cases")(docs, model, site_hash=model["site_hash"])


def _open_project_db(tmp_path):
    """A migrated (v3) database plus a Repository over it."""
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    repository_module = _module("app.repository.repository")
    conn = db.open_connection(tmp_path / "m012.sqlite")
    db.initialize_schema(conn)
    migrations.migrate(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?,?,?,?)",
        ("project-1", "Project", "2026-12-09T00:00:00Z", "2026-12-09T00:00:00Z"),
    )
    conn.commit()
    return conn, repository_module.Repository(conn)


def _persona_store(repository):
    personas = _module("app.data.personas")
    return _attr(personas, "PersonaStore")(repository)


# ---------------------------------------------------------------------------
# AC-1 — 100% of cases carry a data decision; counts per status in the summary
# ---------------------------------------------------------------------------
def test_bind_pass_leaves_no_case_without_a_data_decision():
    generated = _generated_case_set()
    assert generated.cases, "the 2-flow fixture must yield cases"

    for item in generated.cases:
        contract = _field(item, "data_contract")
        assert contract is not None, (
            f"case {_field(item, 'case_id')} left the generator with data_contract=None "
            "(F-041: 100% case bind contract)"
        )
        status = _field(contract, "status")
        assert status in {"BOUND", "CONTRACT_ONLY", "MISSING_CONTRACT"}, (
            f"case {_field(item, 'case_id')} carries status {status!r} outside the closed set"
        )
        if status == "MISSING_CONTRACT":
            assert _field(item, "review_flag") == "ASSUMPTION_NEEDS_REVIEW", (
                "a case with no contract must be flagged for review"
            )

    counts = getattr(generated, "data_contract_counts", None)
    assert counts is not None, "CaseSet must expose data_contract_counts (AC-1 summary)"
    assert sum(dict(counts).values()) == len(generated.cases), (
        f"per-status counts {dict(counts)} do not add up to {len(generated.cases)} cases"
    )

    # the three-way decision table through the binding pass itself
    bound = _bind(
        _case_set(
            _case(
                "a",
                {
                    "persona_ref": "qa_buyer",
                    "provider": "generated",
                    "dataset_kind": "cart",
                    "dataset_key": "ds-cart-1",
                },
            ),
            _case(
                "b",
                {"persona_ref": "qa_buyer", "provider": "generated", "dataset_kind": "cart"},
            ),
            _case("c", None),
        ),
        {"qa_buyer": PERSONA},
    )
    statuses = [_field(_field(case, "data_contract"), "status") for case in bound.cases]
    assert statuses == ["BOUND", "CONTRACT_ONLY", "MISSING_CONTRACT"], statuses
    assert dict(getattr(bound, "data_contract_counts", {})) == {
        "BOUND": 1,
        "CONTRACT_ONLY": 1,
        "MISSING_CONTRACT": 1,
    }


# ---------------------------------------------------------------------------
# AC-2 — an unknown persona_ref refuses the whole pass (all-or-nothing)
# ---------------------------------------------------------------------------
def test_unknown_persona_refuses_the_whole_binding_pass(tmp_path):
    binding = _module("app.data.binding")
    UnknownPersonaError = _attr(binding, "UnknownPersonaError")

    conn, repository = _open_project_db(tmp_path)
    try:
        store = _persona_store(repository)
        store.upsert(dict(PERSONA))

        good = _case(
            "good", {"persona_ref": "qa_buyer", "provider": "generated", "dataset_kind": "cart"}
        )
        bad = _case(
            "bad", {"persona_ref": "ghost_persona", "provider": "generated", "dataset_kind": "cart"}
        )
        with pytest.raises(UnknownPersonaError):
            _bind(_case_set(good, bad), store)

        # all-or-nothing: the case before the bad one must not be half-bound either
        for case in (good, bad):
            assert "status" not in _contract_dict(case), (
                f"case {_field(case, 'case_id')} was partially bound before the refusal"
            )
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 0
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-3 — a missing contract is flagged, never invented, never dropped
# ---------------------------------------------------------------------------
def test_missing_contract_is_flagged_and_invents_no_data():
    bound = _bind(_case_set(_case("n", None)), {"qa_buyer": PERSONA})
    assert len(bound.cases) == 1, "a contract-less case must stay in the set for the reviewer"

    case = bound.cases[0]
    contract = _field(case, "data_contract")
    assert _field(contract, "status") == "MISSING_CONTRACT"
    assert _field(contract, "missing_reason"), "MISSING_CONTRACT must say why"
    assert _field(case, "review_flag") == "ASSUMPTION_NEEDS_REVIEW"

    data = dict(_field(case, "test_data") or {})
    assert set(data) <= {"scenario_id", "flow_id", "step_no"}, (
        f"a missing contract must not invent data values, found {sorted(data)}"
    )


# ---------------------------------------------------------------------------
# AC-4 — determinism: same input => byte-identical JSON, no clock, no dict order
# ---------------------------------------------------------------------------
def test_binding_is_deterministic_across_runs_and_dict_order():
    render_case_json = _attr(_module("app.generator.case"), "render_case_json")

    def build(reverse_keys: bool) -> object:
        contract = {"persona_ref": "qa_buyer", "provider": "generated", "dataset_kind": "cart"}
        if reverse_keys:
            contract = dict(reversed(list(contract.items())))
        return _case_set(_case("d", contract))

    first = _bind(build(False), {"qa_buyer": PERSONA})
    time.sleep(0.02)  # a wall-clock or RNG dependency would diverge across the sleep
    second = _bind(build(True), {"qa_buyer": PERSONA})

    assert render_case_json(first) == render_case_json(second), (
        "two binds of the same input must render byte-identical cases/case_set.json"
    )
    first_contract, second_contract = (
        _field(first.cases[0], "data_contract"),
        _field(second.cases[0], "data_contract"),
    )
    seed = _field(first_contract, "seed_key")
    assert seed, "a bound contract must carry a derived seed_key"
    assert seed == _field(second_contract, "seed_key")

    variant = _bind(
        _case_set(
            _case(
                "d", {"persona_ref": "qa_buyer", "provider": "generated", "dataset_kind": "order"}
            )
        ),
        {"qa_buyer": PERSONA},
    )
    assert _field(_field(variant.cases[0], "data_contract"), "seed_key") != seed, (
        "a different dataset_kind must derive a different seed_key"
    )


# ---------------------------------------------------------------------------
# AC-5 — closed schema: unknown field, unknown provider, empty ref, secret literal
# ---------------------------------------------------------------------------
def test_invalid_contracts_are_refused_with_named_errors_and_write_nothing(tmp_path):
    schema = _module("app.schemas.test_data")
    validate = _attr(schema, "validate_data_contract")
    InvalidDataContractError = _attr(schema, "InvalidDataContractError")
    SecretLiteralRefusedError = _attr(schema, "SecretLiteralRefusedError")

    good = {
        "persona_ref": "qa_buyer",
        "provider": "api_seed",
        "dataset_kind": "cart",
        "seed_key": "s" * 64,
        "status": "BOUND",
    }
    assert _field(validate(good), "status") == "BOUND"  # control: the valid shape passes

    refused = [
        ({**good, "totally_unknown_field": 1}, InvalidDataContractError),
        ({**good, "provider": "ftp_seed"}, InvalidDataContractError),
        ({**good, "persona_ref": ""}, InvalidDataContractError),
        ({**good, "dataset_kind": "password=" + "hunter2"}, SecretLiteralRefusedError),
        ({**good, "dataset_kind": "Bearer " + "abcdef123456"}, SecretLiteralRefusedError),
        ({**good, "dataset_kind": "postgres://u" + ":" + "p@host:5432/db"}, SecretLiteralRefusedError),
    ]
    for payload, error in refused:
        with pytest.raises(error) as caught:
            validate(payload)
        assert type(caught.value).__name__ == error.__name__

    # the binder raises the same named errors and writes nothing to the database
    conn, repository = _open_project_db(tmp_path)
    try:
        store = _persona_store(repository)
        store.upsert(dict(PERSONA))
        bad_case = _case(
            "bad", {"persona_ref": "qa_buyer", "provider": "ftp_seed", "dataset_kind": "cart"}
        )
        with pytest.raises(InvalidDataContractError):
            _bind(_case_set(bad_case), store)
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM personas").fetchone()[0] == 1
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-6 — persona upsert is idempotent and never returns a raw secret
# ---------------------------------------------------------------------------
def test_persona_upsert_is_idempotent_and_returns_only_secret_ref(tmp_path, monkeypatch):
    raw_secret = "S3cr3t-Buyer-Pw"
    monkeypatch.setenv("QA_BUYER_PASSWORD", raw_secret)

    conn, repository = _open_project_db(tmp_path)
    try:
        store = _persona_store(repository)
        first = store.upsert(dict(PERSONA))
        second = store.upsert(dict(PERSONA))

        assert conn.execute("SELECT COUNT(*) FROM personas").fetchone()[0] == 1, (
            "persona_key is a natural key: a repeated upsert must not add a row"
        )
        assert _field(first, "version") == _field(second, "version"), (
            "version must not move when the content did not change"
        )

        record = store.get("qa_buyer")
        assert record is not None
        assert _field(record, "secret_ref") == "env://QA_BUYER_PASSWORD", (
            "the record must carry the ref, never the value"
        )
        dumped = json.dumps(
            getattr(record, "model_dump", lambda: dict(record))()
            if hasattr(record, "model_dump")
            else dict(record),
            ensure_ascii=False,
            default=str,
        )
        assert raw_secret not in dumped and raw_secret not in repr(record), (
            "a persona read through the API must never expose the raw secret"
        )

        changed = store.upsert({**PERSONA, "display_name": "Người mua QA (đổi tên)"})
        assert _field(changed, "version") > _field(second, "version"), (
            "a changed payload must bump the version"
        )
    finally:
        repository.close()
        conn.close()
