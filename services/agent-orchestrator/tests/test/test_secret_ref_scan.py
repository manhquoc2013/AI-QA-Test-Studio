"""M-012 / F-044 acceptance oracle (QA wave 1): secret refs, leak scan, masking, evidence.

Authored from the F-044 feature brief (AC-19..AC-24) before ``app/security/secrets.py``
and ``app/data/secrets.py`` exist. Secret fixtures are assembled from fragments so the
repository's own scanner does not flag this file.

Seams pinned by this file (designer must implement these names or QA re-pins):
``app.security.secrets`` -> ``SecretRef``, ``parse_secret_ref``, ``resolve_secret``,
``scan_db``, ``scan_paths``, ``InvalidSecretRefError``, ``UnresolvableSecretRefError``,
``SecretLeakDetectedError`` (carrying ``findings`` with ``location``);
``app.data.secrets`` -> ``EnvSecretStore``, ``InMemorySecretStore``;
``app.data.accounts`` -> ``AccountStore(repository)`` with ``upsert`` / ``get``.
"""
from __future__ import annotations

import dataclasses
import importlib
import json
import re

import pytest


def _placeholder(name: str) -> str:
    """The standard mask placeholder, spelled from parts so no literal tag lands here."""
    return "[" + "REDACTED_" + name + "]"


PLACEHOLDERS = {
    _placeholder(name) for name in ("API_KEY", "JWT", "PASSWORD", "CONN_STR", "PRIVATE_KEY")
}
PLACEHOLDER_RE = r"\[" + "REDACTED_" + r"[A-Z_]+\]"
RAW = "S3cr3t-Acc-Pw"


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


def _dump(obj) -> dict:
    if hasattr(obj, "model_dump"):
        return dict(obj.model_dump())
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {item.name: getattr(obj, item.name) for item in dataclasses.fields(obj)}
    if isinstance(obj, dict):
        return dict(obj)
    return dict(vars(obj))


def _secrets():
    return _module("app.security.secrets")


def _mask(sample: str) -> str:
    return _attr(_module("app.security.secret_masker"), "mask")(sample)


def _open_db(tmp_path, name: str = "m012.sqlite"):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    repository_module = _module("app.repository.repository")
    conn = db.open_connection(tmp_path / name)
    db.initialize_schema(conn)
    migrations.migrate(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?,?,?,?)",
        ("project-1", "Project", "2026-12-09T00:00:00Z", "2026-12-09T00:00:00Z"),
    )
    conn.commit()
    return conn, repository_module.Repository(conn)


def _seed_account(conn, account_id: str = "acc-qa-00") -> str:
    ref = f"env://QA_ACC_{account_id[-2:]}_PASSWORD"
    conn.execute(
        "INSERT INTO accounts (account_id, persona_ref, environment, secret_ref, status)"
        " VALUES (?,?,?,?, 'ACTIVE')",
        (account_id, "qa_buyer", "qa", ref),
    )
    conn.commit()
    return ref


def _seed_persona(conn) -> None:
    conn.execute(
        "INSERT INTO personas (persona_key, display_name, tenant, environment, secret_ref, version)"
        " VALUES (?,?,?,?,?, 1)",
        ("qa_buyer", "Người mua QA", "tenant-1", "dev", "env://QA_BUYER_PASSWORD"),
    )
    conn.commit()


def _seed_lease(conn, account_id: str = "acc-qa-00") -> str:
    conn.execute(
        "INSERT INTO account_leases"
        " (lease_id, account_id, holder_id, status, acquired_at, expires_at, heartbeat_at, lease_ttl_s)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (
            "lease-0001",
            account_id,
            "worker-01",
            "RELEASED",
            "2026-12-09T00:00:00Z",
            "2026-12-09T00:15:00Z",
            "2026-12-09T00:01:00Z",
            900,
        ),
    )
    conn.commit()
    return "lease-0001"


def _persist_cases(repository) -> int:
    scenario = _module("app.generator.scenario")
    generator = _module("app.generator.case")
    model = _attr(_module("tests.test.generator_fixtures"), "build_site_model")(flows=1)
    docs = [_attr(scenario, "generate_scenarios")(flow, model) for flow in model["flows"]]
    case_set = _attr(generator, "generate_cases")(docs, model, site_hash=model["site_hash"])
    _attr(generator, "persist_case_set")(repository, case_set)
    return len(case_set.cases)


def _seed_dataset(conn) -> None:
    conn.execute(
        "INSERT INTO datasets (dataset_key, provider, dataset_kind, seed_key, rows_json,"
        " secret_refs_json, status, created_at)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (
            "ds-cart-1",
            "generated",
            "cart",
            "a" * 64,
            json.dumps([{"id": 1, "name": "Giỏ hàng QA"}]),
            json.dumps(["env://QA_ACC_00_PASSWORD"]),
            "ACTIVE",
            "2026-12-09T00:00:00Z",
        ),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# AC-19 — a clean database scans clean; every planted leak is found with a location
# ---------------------------------------------------------------------------
def test_clean_database_scans_clean_and_planted_leaks_are_found(tmp_path):
    secrets = _secrets()
    scan_db = _attr(secrets, "scan_db")
    SecretLeakDetectedError = _attr(secrets, "SecretLeakDetectedError")

    conn, repository = _open_db(tmp_path)
    try:
        _seed_persona(conn)
        _seed_account(conn)
        _seed_lease(conn)
        _seed_dataset(conn)
        case_count = _persist_cases(repository)
        assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == case_count

        receipt = scan_db(conn)
        assert _field(receipt, "clean") is True, (
            "env:// refs and benign rows must scan clean, findings: "
            f"{getattr(receipt, 'findings', None)}"
        )

        # four literal secrets, one per text column family, all written to disk
        jwt = "eyJhbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxMjM0In0" + "." + "c2lnbmF0dXJlLXZhbHVl"
        conn.execute(
            "UPDATE personas SET display_name = ? WHERE persona_key = ?",
            ("password=" + "hunter2", "qa_buyer"),
        )
        conn.execute(
            "UPDATE datasets SET rows_json = ? WHERE dataset_key = ?",
            (json.dumps([{"token": "Bearer " + jwt}]), "ds-cart-1"),
        )
        conn.execute(
            "UPDATE account_leases SET holder_id = ? WHERE lease_id = ?",
            ("Cookie: sessionid=" + "abc123def456", "lease-0001"),
        )
        conn.execute(
            "UPDATE test_cases SET payload_json = ?",
            (json.dumps({"db": "postgres://user" + ":" + "db-pass-991@host:5432/app"}),),
        )
        conn.commit()

        with pytest.raises(SecretLeakDetectedError) as caught:
            scan_db(conn)
        findings = list(getattr(caught.value, "findings", []))
        locations = " ".join(str(_field(finding, "location")) for finding in findings)
        assert len(findings) >= 4, f"expected 4 findings, got {len(findings)}: {locations}"
        for table, column in (
            ("personas", "display_name"),
            ("datasets", "rows_json"),
            ("account_leases", "holder_id"),
            ("test_cases", "payload_json"),
        ):
            assert table in locations and column in locations, (
                f"no finding names {table}.{column}: {locations}"
            )
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-20 — an account stores only the ref; the raw credential never leaves the store
# ---------------------------------------------------------------------------
def test_account_row_keeps_the_ref_and_never_the_raw_credential(tmp_path, monkeypatch):
    monkeypatch.setenv("QA_ACC_00_PASSWORD", RAW)
    accounts = _module("app.data.accounts")
    AccountStore = _attr(accounts, "AccountStore")

    conn, repository = _open_db(tmp_path)
    try:
        store = AccountStore(repository)
        store.upsert(
            {
                "account_id": "acc-qa-00",
                "persona_ref": "qa_buyer",
                "environment": "qa",
                "secret_ref": "env://QA_ACC_00_PASSWORD",
                "status": "ACTIVE",
            }
        )
        record = store.get("acc-qa-00")
        assert _field(record, "secret_ref") == "env://QA_ACC_00_PASSWORD"

        row = conn.execute(
            "SELECT secret_ref FROM accounts WHERE account_id = ?", ("acc-qa-00",)
        ).fetchone()
        assert row == ("env://QA_ACC_00_PASSWORD",), "the accounts row must store the ref only"

        resolved = _attr(_secrets(), "resolve_secret")("env://QA_ACC_00_PASSWORD")
        assert resolved == RAW, "the credential resolves only in process, from the store"

        serialized = json.dumps(_dump(record), ensure_ascii=False, default=str)
        assert RAW not in serialized and RAW not in repr(record), (
            "representing an account must never carry the raw credential"
        )
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-21 — a leak in the evidence bundle blocks the scan and reports path + offset
# ---------------------------------------------------------------------------
def test_evidence_scan_reports_path_and_offset_and_writes_nothing(tmp_path):
    secrets = _secrets()
    scan_paths = _attr(secrets, "scan_paths")
    SecretLeakDetectedError = _attr(secrets, "SecretLeakDetectedError")

    evidence = tmp_path / "evidence"
    evidence.mkdir()
    clean = evidence / "run-1.json"
    clean.write_text(json.dumps({"status": "passed", "account": "env://QA_ACC_00_PASSWORD"}), "utf-8")

    receipt = scan_paths([evidence])
    assert _field(receipt, "clean") is True

    jwt = "eyJhbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxMjM0In0" + "." + "c2lnbmF0dXJlLXZhbHVl"
    leaky = evidence / "run-2.json"
    leaky.write_text(json.dumps({"headers": {"authorization": "Bearer " + jwt}}), "utf-8")
    before = {path.name: path.read_bytes() for path in evidence.iterdir()}

    with pytest.raises(SecretLeakDetectedError) as caught:
        scan_paths([evidence])
    findings = list(getattr(caught.value, "findings", []))
    assert findings, "the leak must produce at least one finding"
    locations = " ".join(str(_field(finding, "location")) for finding in findings)
    assert "run-2.json" in locations, f"the finding must name the file: {locations}"
    assert re.search(r"run-2\.json[^\s]*#\d+", locations), (
        f"the finding must carry the offset in the file: {locations}"
    )

    after = {path.name: path.read_bytes() for path in evidence.iterdir()}
    assert after == before, "a refused scan must not publish or modify the bundle"


# ---------------------------------------------------------------------------
# AC-22 — masking gains cookie/session and header forms, still exactly five placeholders
# ---------------------------------------------------------------------------
def test_masking_covers_new_secret_forms_without_new_placeholders():
    for label, sample, leaked in (
        ("cookie-header", "Cookie: sessionid=" + "abc123def456", "abc123def456"),
        ("set-cookie", "Set-Cookie: session=" + "zzz999yyy888" + "; HttpOnly", "zzz999yyy888"),
        ("api-key-header", "X-API-Key: " + "sk-live-abc123", "sk-live-abc123"),
        ("bearer", "Authorization: Bearer " + "abcdef1234567890", "abcdef1234567890"),
        ("connection-string", "postgres://user" + ":" + "db-pass-991@host:5432/app", "db-pass-991"),
    ):
        masked = _mask(sample)
        assert masked != sample, f"{label} was not masked at all"
        assert leaked not in masked, f"{label} leaked through: {masked}"
        found = set(re.findall(PLACEHOLDER_RE, masked))
        assert found, f"{label} produced no placeholder: {masked}"
        assert found <= PLACEHOLDERS, f"{label} invented a placeholder: {found}"
        assert _mask(masked) == masked, f"{label} masking is not idempotent"


# ---------------------------------------------------------------------------
# AC-22 — the leak scan reuses the masker, so new key forms are detected too
# ---------------------------------------------------------------------------
def test_leak_scan_detects_new_key_forms(tmp_path):
    secrets = _secrets()
    scan_paths = _attr(secrets, "scan_paths")
    SecretLeakDetectedError = _attr(secrets, "SecretLeakDetectedError")

    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "colon.txt").write_text("password: " + "hunter2", "utf-8")
    (evidence / "quoted.json").write_text(
        json.dumps({"password": "hunter2"}), "utf-8"
    )
    (evidence / "camel.json").write_text(
        json.dumps({"csrfToken": "tok-abc-123"}), "utf-8"
    )
    (evidence / "basic.txt").write_text(
        "Authorization: Basic " + "dXNlcjpwYXNz", "utf-8"
    )

    with pytest.raises(SecretLeakDetectedError) as caught:
        scan_paths([evidence])
    findings = list(getattr(caught.value, "findings", []))
    locations = " ".join(str(_field(finding, "location")) for finding in findings)
    for name in ("colon.txt", "quoted.json", "camel.json", "basic.txt"):
        assert name in locations, f"leak scan missed {name}: {locations}"
        assert re.search(re.escape(name) + r"[^\s]*#\d+", locations), (
            f"the finding for {name} must carry the offset: {locations}"
        )
    # A finding must never echo the planted secret back (message or preview).
    message = str(caught.value)
    previews = " ".join(str(_field(finding, "preview")) for finding in findings)
    for planted in ("hunter2", "tok-abc-123", "dXNlcjpwYXNz"):
        assert planted not in message, "error message echoed a planted secret"
        assert planted not in previews, "finding preview echoed a planted secret"


def test_finding_rule_is_the_placeholder_at_the_offset(tmp_path):
    secrets = _secrets()
    scan_paths = _attr(secrets, "scan_paths")
    SecretLeakDetectedError = _attr(secrets, "SecretLeakDetectedError")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    # A literal placeholder token before the real leak must not be reported as
    # the rule of this finding.
    earlier = "[" + "REDACTED_" + "JWT" + "]"
    (evidence / "later.txt").write_text(earlier + " password: " + "hunter2", "utf-8")
    with pytest.raises(SecretLeakDetectedError) as caught:
        scan_paths([evidence])
    findings = list(getattr(caught.value, "findings", []))
    assert findings, "the leak must produce a finding"
    assert _field(findings[0], "rule") == "REDACTED_PASSWORD"


def test_finding_rule_when_value_starts_with_bracket(tmp_path):
    secrets = _secrets()
    scan_paths = _attr(secrets, "scan_paths")
    SecretLeakDetectedError = _attr(secrets, "SecretLeakDetectedError")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    # The raw value starts with '[', so the first differing char sits inside
    # the inserted placeholder; the rule must still name that placeholder.
    (evidence / "bracket.json").write_text(
        json.dumps({"password": "[secret]"}), "utf-8"
    )
    with pytest.raises(SecretLeakDetectedError) as caught:
        scan_paths([evidence])
    findings = list(getattr(caught.value, "findings", []))
    assert findings, "the leak must produce a finding"
    assert _field(findings[0], "rule") == "REDACTED_PASSWORD"


# ---------------------------------------------------------------------------
# AC-23 — ref format errors are typed and never echo a value
# ---------------------------------------------------------------------------
def test_secret_ref_errors_are_typed_and_never_echo_the_value(tmp_path, monkeypatch):
    secrets = _secrets()
    data_secrets = _module("app.data.secrets")
    InvalidSecretRefError = _attr(secrets, "InvalidSecretRefError")
    UnresolvableSecretRefError = _attr(secrets, "UnresolvableSecretRefError")

    monkeypatch.setenv("QA_BUYER_PASSWORD", RAW)

    ref = _attr(secrets, "parse_secret_ref")("env://QA_BUYER_PASSWORD")
    assert _field(ref, "scheme") == "env"
    assert _field(ref, "key") == "QA_BUYER_PASSWORD"

    with pytest.raises(InvalidSecretRefError) as invalid:
        _attr(secrets, "resolve_secret")("plain-text-credential")
    assert "plain-text-credential" in str(invalid.value), "the error must name the bad input"

    with pytest.raises(InvalidSecretRefError) as dsn_ref:
        _attr(secrets, "resolve_secret")(
            "postgres://u" + ":" + "TopSecret-Pw-77" + "@h:5432/db"
        )
    assert "TopSecret-Pw-77" not in str(dsn_ref.value), (
        "a raw credential pasted into the ref position must be redacted in the message"
    )

    with pytest.raises(UnresolvableSecretRefError) as missing:
        _attr(secrets, "resolve_secret")("env://QA_ACC_MISSING_PASSWORD")
    assert "env://QA_ACC_MISSING_PASSWORD" in str(missing.value)
    assert RAW not in str(missing.value), "an error must never echo another secret's value"

    store = _attr(data_secrets, "InMemorySecretStore")({"qa/buyer": RAW})
    assert _field(store, "get")("qa/buyer") == RAW
    assert _attr(secrets, "resolve_secret")("keyring://qa/buyer", store=store) == RAW


# ---------------------------------------------------------------------------
# AC-24 — evidence serialization keeps refs and drops raw values
# ---------------------------------------------------------------------------
def test_lease_evidence_serialization_keeps_refs_and_drops_raw_values(tmp_path, monkeypatch):
    monkeypatch.setenv("QA_ACC_00_PASSWORD", RAW)
    lease_mod = _module("app.data.lease")

    conn, repository = _open_db(tmp_path)
    try:
        _seed_persona(conn)
        ref = _seed_account(conn)
        service = _attr(lease_mod, "LeaseService")(repository)
        lease = service.acquire(pool="qa", holder_id="worker-01", ttl_s=900)
        assert _field(lease, "secret_ref") == ref

        payload = json.dumps(_dump(lease), ensure_ascii=False, default=str)
        assert ref in payload, f"the evidence must keep the secret_ref, got {payload}"
        assert RAW not in payload, "the evidence payload must never carry the raw credential"
        assert RAW not in repr(lease)
    finally:
        repository.close()
        conn.close()
