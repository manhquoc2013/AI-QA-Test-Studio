"""M-012 / F-042 acceptance oracle (QA wave 1): the four data providers.

Authored from the F-042 feature brief (AC-7..AC-12) before ``app/data/providers/**``
exists. A missing seam is a per-node ``AssertionError``, so the file collects cleanly
and every node is red for a stated cause.

Seams pinned by this file (designer must implement these names or QA re-pins):
``app.data.providers.base`` -> ``DataProvider``, ``Dataset``, ``TeardownReceipt``,
``REGISTRY`` (``PROVIDERS`` accepted), ``get_provider`` and the five typed errors;
``app.data.datasets`` -> ``DatasetService(repository, providers=None)`` with
``provision(contract, environment=...)`` / ``teardown(dataset)``.

A fake provider is injected only to make a *backend failure* reproducible; the
behaviour graded (the natural-key reuse, the LEAKED bookkeeping, the pre-write secret
refusal) is the service's real one.
"""
from __future__ import annotations

import importlib
import re
from collections.abc import Mapping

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


# ---------------------------------------------------------------------------
# seams
# ---------------------------------------------------------------------------
def _base():
    return _module("app.data.providers.base")


def _registry() -> dict:
    base = _base()
    for name in ("REGISTRY", "PROVIDERS"):
        value = getattr(base, name, None)
        if isinstance(value, Mapping):
            return dict(value)
    raise AssertionError(
        "app.data.providers.base must expose the closed provider registry as REGISTRY "
        "(or PROVIDERS)"
    )


def _dataset_service(repository, providers=None):
    datasets = _module("app.data.datasets")
    service = _attr(datasets, "DatasetService")
    return service(repository) if providers is None else service(repository, providers=providers)


def _contract(**overrides):
    schema = _module("app.schemas.test_data")
    payload = {
        "persona_ref": "qa_buyer",
        "provider": "generated",
        "dataset_kind": "cart",
        "seed_key": "a" * 64,
        "status": "BOUND",
    }
    payload.update(overrides)
    return _attr(schema, "validate_data_contract")(payload)


def _open_db(tmp_path):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    repository_module = _module("app.repository.repository")
    conn = db.open_connection(tmp_path / "m012.sqlite")
    db.initialize_schema(conn)
    migrations.migrate(conn)
    return conn, repository_module.Repository(conn)


def _rows(conn, sql: str, params=()):
    return conn.execute(sql, params).fetchall()


def _capability(provider):
    for call in (
        lambda: provider.capability(),
        lambda: provider.capability(environment="dev"),
        lambda: provider.capability("dev"),
    ):
        try:
            return call()
        except TypeError:
            continue
    raise AssertionError(f"{provider!r}.capability() accepts neither no-arg nor environment")


def _environments(capability) -> set[str]:
    """Environment names a capability advertises, tolerant of the mapping shape."""
    if isinstance(capability, Mapping):
        for key in ("environments", "environment", "envs", "allowed_environments", "allowed"):
            value = capability.get(key)
            if value is None:
                continue
            if isinstance(value, str):
                return {value}
            return {str(item) for item in value}
    return set(re.findall(r"\b(dev|staging|prod)\b", str(capability)))


# ---------------------------------------------------------------------------
# fake backends (reproduce a failure the real provider cannot produce on demand)
# ---------------------------------------------------------------------------
class _FailingTeardown:
    name = "generated"

    def capability(self, **_kwargs):
        return {"environments": ["dev", "staging", "prod"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        base = _base()
        return _attr(base, "Dataset")(
            dataset_key="ds-failing-teardown",
            rows=[{"id": 1, "kind": "cart"}],
            secret_refs=[],
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        raise RuntimeError("backend refused to clean the dataset")


class _SecretRows:
    name = "generated"

    def capability(self, **_kwargs):
        return {"environments": ["dev"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        base = _base()
        raw_secret = "hunter2"
        return _attr(base, "Dataset")(
            dataset_key="ds-secret-rows",
            rows=[{"id": 1, "note": "password=" + raw_secret}],
            secret_refs=[],
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        return {"dataset_key": _field(dataset, "dataset_key"), "cleaned": True}


class _RefRows:
    name = "generated"

    def capability(self, **_kwargs):
        return {"environments": ["dev"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        base = _base()
        return _attr(base, "Dataset")(
            dataset_key="ds-ref-rows",
            rows=[{"id": 1, "name": "Giỏ hàng QA"}],
            secret_refs=["env://QA_BUYER_PASSWORD"],
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        return {"dataset_key": _field(dataset, "dataset_key"), "cleaned": True}


# ---------------------------------------------------------------------------
# AC-7 — four implementations, one interface, one closed registry
# ---------------------------------------------------------------------------
def test_four_providers_share_the_interface_and_the_registry_is_closed():
    base = _base()
    registry = _registry()
    assert set(registry) == {"api_seed", "db_fixture", "static_fixture", "generated"}, (
        f"the closed registry must be exactly the four providers, got {sorted(registry)}"
    )

    interface = ("capability", "provision", "teardown")
    for name, provider in sorted(registry.items()):
        for operation in interface:
            assert callable(getattr(provider, operation, None)), (
                f"provider {name!r} does not implement {operation}()"
            )
        capability = _capability(provider)
        assert capability is not None, f"provider {name!r}.capability() returned nothing"

    # the same shared value types and the same typed error set for all four
    Dataset = _attr(base, "Dataset")
    TeardownReceipt = _attr(base, "TeardownReceipt")
    for error in (
        "UnknownProviderError",
        "ProviderNotAllowedError",
        "ProviderSecretRefusedError",
        "LeakedDatasetError",
    ):
        assert isinstance(_attr(base, error), type), f"{error} must be a class"
    assert Dataset is not None and TeardownReceipt is not None

    UnknownProviderError = _attr(base, "UnknownProviderError")
    with pytest.raises(UnknownProviderError):
        _attr(base, "get_provider")("ftp_seed")


# ---------------------------------------------------------------------------
# AC-8 — seed_key idempotency: one row, same dataset_key, reused = True
# ---------------------------------------------------------------------------
def test_second_provision_reuses_the_dataset_and_adds_no_row(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        service = _dataset_service(repository)
        contract = _contract(provider="generated")

        first = service.provision(contract, environment="dev")
        second = service.provision(contract, environment="dev")

        assert _field(first, "reused") is False, "the first provision creates the dataset"
        assert _field(second, "reused") is True, "the second provision must reuse it"
        assert _field(first, "dataset_key") == _field(second, "dataset_key")
        assert _field(first, "rows") == _field(second, "rows"), (
            "a reuse must not grow the provider-created rows"
        )

        rows = _rows(
            conn,
            "SELECT COUNT(*) FROM datasets"
            " WHERE provider=? AND dataset_kind=? AND seed_key=?",
            ("generated", "cart", "a" * 64),
        )
        assert rows[0][0] == 1, f"the natural key must collapse to one datasets row, got {rows[0][0]}"
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-9 — teardown is provable and idempotent
# ---------------------------------------------------------------------------
def test_teardown_receipt_proves_the_clean_and_second_call_is_noop(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        service = _dataset_service(repository)
        dataset = service.provision(_contract(provider="generated"), environment="dev")

        receipt = service.teardown(dataset)
        assert _field(receipt, "cleaned") is True, "a successful teardown reports cleaned"
        assert list(_field(receipt, "checked")), "the receipt must list the entities it probed"
        assert _field(receipt, "dataset_key") == _field(dataset, "dataset_key")
        status = _rows(
            conn,
            "SELECT status FROM datasets WHERE dataset_key=?",
            (_field(dataset, "dataset_key"),),
        )
        assert status == [("TORN_DOWN",)], f"the datasets row must be TORN_DOWN, got {status}"

        again = service.teardown(dataset)
        assert str(_field(again, "status")).lower() == "already_cleaned", (
            "a second teardown is a no-op that reports already_cleaned"
        )
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-10 — db_fixture is dev-only and never silently falls back
# ---------------------------------------------------------------------------
def test_db_fixture_is_refused_outside_dev_and_api_seed_is_allowed_everywhere(tmp_path):
    base = _base()
    ProviderNotAllowedError = _attr(base, "ProviderNotAllowedError")
    get_provider = _attr(base, "get_provider")

    registry = _registry()
    api_environments = _environments(_capability(get_provider("api_seed")))
    db_environments = _environments(_capability(get_provider("db_fixture")))
    assert "prod" in api_environments and "staging" in api_environments, (
        f"api_seed must serve every environment, capability says {sorted(api_environments)}"
    )
    assert "prod" not in db_environments and "staging" not in db_environments, (
        f"db_fixture is dev-only, capability says {sorted(db_environments)}"
    )
    assert "db_fixture" in registry and "api_seed" in registry

    # the service refuses on the policy, not by quietly switching provider
    conn, repository = _open_db(tmp_path)
    try:
        service = _dataset_service(repository)
        for environment in ("staging", "prod"):
            with pytest.raises(ProviderNotAllowedError):
                service.provision(_contract(provider="db_fixture"), environment=environment)
        assert _rows(conn, "SELECT COUNT(*) FROM datasets")[0][0] == 0, (
            "a refused provider must not leave a datasets row behind"
        )
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-11 — a failed teardown marks the dataset LEAKED and blocks the dirty reuse
# ---------------------------------------------------------------------------
def test_failed_teardown_marks_leaked_and_next_provision_refuses(tmp_path):
    base = _base()
    LeakedDatasetError = _attr(base, "LeakedDatasetError")

    conn, repository = _open_db(tmp_path)
    try:
        service = _dataset_service(repository, {"generated": _FailingTeardown()})
        contract = _contract(provider="generated", dataset_kind="leaky")

        dataset = service.provision(contract, environment="dev")
        receipt = service.teardown(dataset)

        assert _field(receipt, "cleaned") is False, (
            "a failed teardown must never report cleaned"
        )
        assert str(_field(receipt, "status")).lower() in {"failed", "leaked"}, (
            f"a failed teardown must report failed, got {_field(receipt, 'status')!r}"
        )
        row = _rows(
            conn,
            "SELECT status, leak_reason FROM datasets WHERE dataset_key=?",
            (_field(dataset, "dataset_key"),),
        )
        assert row and row[0][0] == "LEAKED", f"datasets must record LEAKED, got {row}"
        assert (row[0][1] or "").strip(), "LEAKED must carry the reason"

        with pytest.raises(LeakedDatasetError):
            service.provision(contract, environment="dev")
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-12 — a secret literal in provider rows is refused before the DB write
# ---------------------------------------------------------------------------
def test_secret_literal_in_rows_is_refused_before_any_write(tmp_path):
    base = _base()
    ProviderSecretRefusedError = _attr(base, "ProviderSecretRefusedError")

    conn, repository = _open_db(tmp_path)
    try:
        service = _dataset_service(repository, {"generated": _SecretRows()})
        with pytest.raises(ProviderSecretRefusedError):
            service.provision(_contract(provider="generated", dataset_kind="secret-rows"), environment="dev")
        assert _rows(conn, "SELECT COUNT(*) FROM datasets")[0][0] == 0, (
            "the refusal happens before the datasets row is written"
        )

        # a valid dataset carries non-secret values plus the ref, never a raw value
        raw_secret = "S3cr3t-Buyer-Pw"
        refs = _dataset_service(repository, {"generated": _RefRows()}).provision(
            _contract(provider="generated", dataset_kind="ref-rows"), environment="dev"
        )
        assert _field(refs, "secret_refs") == ["env://QA_BUYER_PASSWORD"]
        assert raw_secret not in str(_field(refs, "rows"))
        stored = _rows(
            conn,
            "SELECT rows_json FROM datasets WHERE dataset_key=?",
            (_field(refs, "dataset_key"),),
        )
        assert stored and raw_secret not in stored[0][0]
        assert "env://QA_BUYER_PASSWORD" in stored[0][0]
    finally:
        repository.close()
        conn.close()
