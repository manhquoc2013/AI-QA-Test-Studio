"""Gap tests (full-system-review-20261217): provider ``secret_refs`` zero-leak gate.

The existing provider oracle proves a credential literal in ``rows`` is refused
before the DB write. The spec (MASTER_SPECIFICATION.md §7.1) also forbids a raw
secret in the dataset's ``secret_refs`` metadata, which is persisted verbatim in
``datasets.secret_refs_json``.
"""
from __future__ import annotations

import json

import pytest

from app.data.datasets import DatasetService
from app.data.providers import _scan_rows
from app.data.providers.base import Dataset, ProviderSecretRefusedError
from app.repository.repository import Repository
from app.schemas.test_data import validate_data_contract
from app.storage import db as storage_db
from app.storage import migrations as storage_migrations


class _SecretRefsProvider:
    name = "generated"

    def capability(self, **_kwargs):
        return {"environments": ["dev"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        return Dataset(
            dataset_key="",
            rows=[{"id": 1, "kind": "cart"}],
            secret_refs=["sk-" + "providerref-" + "9f8e7d6c5b4a"],
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        return None


class _ConfigurableRefsProvider:
    name = "generated"

    def __init__(self, secret_refs):
        self._secret_refs = secret_refs

    def capability(self, **_kwargs):
        return {"environments": ["dev"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        return Dataset(
            dataset_key="",
            rows=[{"id": 1, "kind": "cart"}],
            secret_refs=self._secret_refs,
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        return None


class _ConfigurableRowsProvider:
    name = "generated"

    def __init__(self, rows):
        self._rows = rows

    def capability(self, **_kwargs):
        return {"environments": ["dev"]}

    def provision(self, contract, seed_key=None, **_kwargs):
        return Dataset(
            dataset_key="",
            rows=self._rows,
            secret_refs=[],
            reused=False,
        )

    def teardown(self, dataset, **_kwargs):
        return None


def _contract():
    return validate_data_contract(
        {
            "persona_ref": "qa_buyer",
            "provider": "generated",
            "dataset_kind": "cart",
            "seed_key": "b" * 64,
            "status": "BOUND",
        }
    )


def test_literal_secret_in_provider_secret_refs_is_refused_before_write(tmp_path):
    conn = storage_db.open_connection(tmp_path / "provider-refs.db")
    storage_db.initialize_schema(conn)
    storage_migrations.migrate(conn)
    repository = Repository(conn)
    try:
        service = DatasetService(repository, providers={"generated": _SecretRefsProvider()})
        contract = validate_data_contract(
            {
                "persona_ref": "qa_buyer",
                "provider": "generated",
                "dataset_kind": "cart",
                "seed_key": "b" * 64,
                "status": "BOUND",
            }
        )
        with pytest.raises(ProviderSecretRefusedError):
            service.provision(contract, environment="dev")
        assert conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0] == 0
    finally:
        repository.close()
        conn.close()


@pytest.mark.parametrize(
    "secret_refs",
    [
        ["hunter2"],
        "sk-" + "providerref-" + "9f8e7d6c5b4a",
        "http://user:" + "pass" + "@host/path",
        ["http://user:" + "pass" + "@host/path"],
        "env://QA_GAP_SECRET_REF",
        123,
        {"ref": "env://QA_GAP_SECRET_REF"},
    ],
)
def test_non_list_literal_and_url_userinfo_secret_refs_are_refused(tmp_path, secret_refs):
    conn = storage_db.open_connection(tmp_path / "provider-refs-refuse.db")
    storage_db.initialize_schema(conn)
    storage_migrations.migrate(conn)
    repository = Repository(conn)
    try:
        service = DatasetService(
            repository,
            providers={"generated": _ConfigurableRefsProvider(secret_refs)},
        )
        with pytest.raises(ProviderSecretRefusedError):
            service.provision(_contract(), environment="dev")
        assert conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0] == 0
    finally:
        repository.close()
        conn.close()


def test_env_and_keyring_secret_refs_are_accepted(tmp_path):
    conn = storage_db.open_connection(tmp_path / "provider-refs-ok.db")
    storage_db.initialize_schema(conn)
    storage_migrations.migrate(conn)
    repository = Repository(conn)
    refs = ["env://QA_GAP_SECRET_REF", "keyring://qa/service"]
    try:
        service = DatasetService(
            repository,
            providers={"generated": _ConfigurableRefsProvider(refs)},
        )
        service.provision(_contract(), environment="dev")
        stored = conn.execute("SELECT secret_refs_json FROM datasets").fetchone()[0]
        assert json.loads(stored) == refs
    finally:
        repository.close()
        conn.close()


def test_scan_rows_refuses_literal_under_secret_wrapper():
    with pytest.raises(ProviderSecretRefusedError):
        _scan_rows([{"$secret": "hunter2"}])


def test_none_secret_refs_is_accepted_as_empty(tmp_path):
    conn = storage_db.open_connection(tmp_path / "provider-refs-none.db")
    storage_db.initialize_schema(conn)
    storage_migrations.migrate(conn)
    repository = Repository(conn)
    try:
        service = DatasetService(
            repository,
            providers={"generated": _ConfigurableRefsProvider(None)},
        )
        dataset = service.provision(_contract(), environment="dev")
        assert list(dataset.secret_refs) == []
        stored = conn.execute("SELECT secret_refs_json FROM datasets").fetchone()[0]
        assert json.loads(stored) == []
    finally:
        repository.close()
        conn.close()


@pytest.mark.parametrize(
    "rows",
    [
        [{"$secret": {"hint": "hunter2"}}],
        [{"$secret": ["hunter2"]}],
        "sk-" + "abcdefghijkl",
        {"password": "hunter2"},
        [["hunter2"]],
        ["sk-" + "abcdefghijkl"],
    ],
)
def test_scan_rows_refuses_non_ref_wrapper_and_malformed_rows(rows):
    with pytest.raises(ProviderSecretRefusedError):
        _scan_rows(rows)


def test_scan_rows_accepts_secret_ref_wrapper():
    _scan_rows([{"$secret": "env://QA_STUDIO_MODEL"}])


@pytest.mark.parametrize(
    "rows",
    [
        "sk-" + "abcdefghijkl",
        {"password": "hunter2"},
        [["hunter2"]],
        [{"$secret": {"hint": "hunter2"}}],
        [{"$secret": ["hunter2"]}],
    ],
)
def test_provider_rows_non_list_or_raw_secret_refused_before_insert(tmp_path, rows):
    conn = storage_db.open_connection(tmp_path / "provider-rows-refuse.db")
    storage_db.initialize_schema(conn)
    storage_migrations.migrate(conn)
    repository = Repository(conn)
    try:
        service = DatasetService(
            repository,
            providers={"generated": _ConfigurableRowsProvider(rows)},
        )
        with pytest.raises(ProviderSecretRefusedError):
            service.provision(_contract(), environment="dev")
        assert conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0] == 0
    finally:
        repository.close()
        conn.close()
