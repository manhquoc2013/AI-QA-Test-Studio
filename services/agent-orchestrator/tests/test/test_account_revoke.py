"""M-012 review follow-up oracle: revoke/LOCKED, the write-side gate, masker coverage.

Written against the review findings (SEC-REVIEW-1, SEC-REVIEW-2, SCHEMA_CONTRACT_INCOMPLETE):
a live lease can be revoked by an operator, a LOCKED account is an accepted status, the
evidence store refuses a payload the masker would redact, and the masker covers redis
URIs and secret-named keys.
"""
from __future__ import annotations

import json

import pytest

from app.data.lease import LeaseLostError, LeaseService
from app.data.providers import REGISTRY, DatasetService
from app.evidence.store import EvidenceStore
from app.repository.repository import Repository
from app.schemas.test_data import SecretLiteralRefusedError, validate_data_contract
from app.security.secret_masker import mask, mask_value
from app.security.secrets import (
    InvalidSecretRefError,
    SecretLeakDetectedError,
    parse_secret_ref,
    resolve_secret,
)
from app.storage import db, migrations


def _tag(name: str) -> str:
    """Spell a placeholder from parts so no literal tag is written to this file."""
    return "[" + "REDACTED_" + name + "]"


def _open_db(tmp_path):
    conn = db.open_connection(tmp_path / "m012.sqlite")
    db.initialize_schema(conn)
    migrations.migrate(conn)
    return conn, Repository(conn)


def _seed_account(conn, status: str = "ACTIVE") -> str:
    conn.execute(
        "INSERT INTO accounts (account_id, persona_ref, environment, secret_ref, status)"
        " VALUES (?,?,?,?,?)",
        ("acc-qa-00", "qa_buyer", "qa", "env://QA_ACC_00_PASSWORD", status),
    )
    conn.commit()
    return "acc-qa-00"


def _contract(**overrides):
    payload = {
        "persona_ref": "qa_buyer",
        "provider": "generated",
        "dataset_kind": "cart",
        "seed_key": "a" * 64,
        "status": "BOUND",
    }
    payload.update(overrides)
    return validate_data_contract(payload)


def test_operator_can_revoke_a_live_lease_and_a_locked_account_is_accepted(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        _seed_account(conn)
        service = LeaseService(repository)
        held = service.acquire(pool="qa", holder_id="worker-01", ttl_s=900)

        revoked = service.revoke(held.lease_id, "holder compromised")
        assert str(revoked) == "revoked"
        row = conn.execute(
            "SELECT status, revoke_reason FROM account_leases WHERE lease_id=?",
            (held.lease_id,),
        ).fetchone()
        assert row[0] == "REVOKED" and "compromised" in row[1]

        with pytest.raises(LeaseLostError):
            service.renew(held.lease_id, "worker-01")

        # the revoked lease freed the account: the next acquire reuses it
        again = service.acquire(pool="qa", holder_id="worker-02", ttl_s=900)
        assert again.account_id == held.account_id

        # LOCKED is a legal account status (containment without deleting the row)
        conn.execute("UPDATE accounts SET status='LOCKED' WHERE account_id=?", (held.account_id,))
        conn.commit()
    finally:
        repository.close()
        conn.close()


def test_evidence_write_refuses_a_credential_literal(tmp_path):
    store = EvidenceStore(tmp_path / "evidence")
    raw = "postgres://user" + ":" + "db-pass-991@host:5432/app"
    with pytest.raises(SecretLeakDetectedError):
        store.record(
            project_id="project-1",
            run_id="run-1",
            case_id="case-1",
            kind="bundle",
            filename="run-1.json",
            data=json.dumps({"db": raw}).encode("utf-8"),
        )
    assert store.list_evidence(project_id="project-1", run_id="run-1", case_id="case-1") == []

    clean = store.record(
        project_id="project-1",
        run_id="run-1",
        case_id="case-1",
        kind="bundle",
        filename="run-1.json",
        data=json.dumps({"account": "env://QA_ACC_00_PASSWORD"}).encode("utf-8"),
    )
    assert clean.filename == "run-1.json"


def test_masker_and_ref_namespace_cover_the_review_samples(monkeypatch):
    assert _tag("CONN_STR") in mask("redis://" + ":" + "pw@cache:6379/0")
    assert _tag("CONN_STR") in mask("mssql://sa" + ":" + "pw@db:1433/app")
    for key in ("refresh_token", "client_secret", "sessionId", "accessToken"):
        masked = mask_value({key: "S3cr3t-Value"})
        assert masked[key] != "S3cr3t-Value" and "REDACTED" in masked[key], key

    monkeypatch.setenv("QA_BUYER_PASSWORD", "S3cr3t-Buyer-Pw")
    assert resolve_secret("env://QA_BUYER_PASSWORD") == "S3cr3t-Buyer-Pw"
    with pytest.raises(InvalidSecretRefError):
        parse_secret_ref("env://QA_ORCH_TOKEN")
    with pytest.raises(InvalidSecretRefError):
        parse_secret_ref("aws://production/key")
    with pytest.raises(SecretLiteralRefusedError):
        validate_data_contract(
            {
                "persona_ref": "qa_buyer",
                "provider": "generated",
                "dataset_kind": "cart",
                "seed_key": "a" * 64,
                "status": "BOUND",
                "dataset_key": "postgres://u" + ":" + "p@host:5432/db",
            }
        )


def test_dataset_rows_are_scanned_with_key_names_and_receipt_is_persisted(tmp_path):
    conn, repository = _open_db(tmp_path)
    try:
        from app.data.providers.base import Dataset, ProviderSecretRefusedError

        class _Keyed:
            name = "generated"

            def capability(self, **_kwargs):
                return {"environments": ["dev"]}

            def provision(self, contract, seed_key=None, **_kwargs):
                return Dataset(rows=[{"id": 1, "refresh_token": "S3cr3t-Refresh"}])

            def teardown(self, dataset, **_kwargs):
                return {"dataset_key": dataset.dataset_key, "cleaned": True}

        with pytest.raises(ProviderSecretRefusedError):
            DatasetService(repository, {"generated": _Keyed()}).provision(
                _contract(), environment="dev"
            )
        assert conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0] == 0

        class _Fine(_Keyed):
            def provision(self, contract, seed_key=None, **_kwargs):
                return Dataset(rows=[{"id": 1}])

        datasets = DatasetService(repository, {"generated": _Fine()})
        dataset = datasets.provision(_contract(), environment="dev")
        datasets.teardown(dataset)
        receipt = conn.execute(
            "SELECT teardown_receipt FROM datasets WHERE dataset_key=?",
            (dataset.dataset_key,),
        ).fetchone()
        assert receipt and json.loads(receipt[0])["cleaned"] is True
        assert "generated" in REGISTRY
    finally:
        repository.close()
        conn.close()
