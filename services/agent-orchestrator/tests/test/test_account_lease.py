"""M-012 / F-043 acceptance oracle (QA wave 1): account pool and single-writer lease.

Authored from the F-043 feature brief (AC-13..AC-18) before ``app/data/lease.py``
exists. The 20-worker case is genuinely concurrent: 20 OS threads, each with its own
connection, all against ONE shared SQLite file — no sequential simulation.

Seams pinned by this file (designer must implement these names or QA re-pins):
``app.data.lease`` -> ``LeaseService(repository)`` with
``acquire(pool, holder_id, ttl_s=, wait_ms=)``, ``renew(lease_id, holder_id)``,
``release(lease_id, holder_id)`` and ``NoLeaseAvailableError`` / ``LeaseLostError`` /
``NotLeaseHolderError``; migration 3 tables ``accounts`` and ``account_leases``.
"""
from __future__ import annotations

import importlib
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

ISO = "%Y-%m-%dT%H:%M:%SZ"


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


def _iso(seconds_ago: int = 0) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).strftime(ISO)


# ---------------------------------------------------------------------------
# shared fixtures
# ---------------------------------------------------------------------------
def _open_db(db_path):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    conn = db.open_connection(db_path)
    db.initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_accounts(conn, count: int, environment: str = "qa") -> list[str]:
    account_ids = []
    for index in range(count):
        account_id = f"acc-{environment}-{index:02d}"
        conn.execute(
            "INSERT INTO accounts (account_id, persona_ref, environment, secret_ref, status)"
            " VALUES (?,?,?,?, 'ACTIVE')",
            (account_id, "qa_buyer", environment, f"env://QA_ACC_{index:02d}_PASSWORD"),
        )
        account_ids.append(account_id)
    conn.commit()
    return account_ids


def _service(repository):
    lease = _module("app.data.lease")
    return _attr(lease, "LeaseService")(repository)


def _repository(conn):
    return _module("app.repository.repository").Repository(conn)


def _lease_status(conn, lease_id: str) -> str:
    row = conn.execute("SELECT status FROM account_leases WHERE lease_id=?", (lease_id,)).fetchone()
    assert row is not None, f"lease {lease_id!r} was not persisted"
    return row[0]


# ---------------------------------------------------------------------------
# AC-13 — 20 concurrent workers, 24 accounts, zero shared account (real threads)
# ---------------------------------------------------------------------------
def test_twenty_concurrent_workers_never_share_an_account(tmp_path):
    db_path = tmp_path / "m012.sqlite"
    conn = _open_db(db_path)
    account_ids = _seed_accounts(conn, 24)
    conn.close()

    db = _module("app.storage.db")
    lease = _module("app.data.lease")
    NoLeaseAvailableError = _attr(lease, "NoLeaseAvailableError")
    repository_module = _module("app.repository.repository")

    workers = 20
    barrier = threading.Barrier(workers)
    lock = threading.Lock()
    granted: list[tuple[int, str]] = []
    refused: list[int] = []
    errors: list[tuple[int, str, str]] = []

    def worker(index: int) -> None:
        thread_conn = db.open_connection(db_path)
        repository = repository_module.Repository(thread_conn)
        try:
            service = _attr(lease, "LeaseService")(repository)
            barrier.wait(timeout=60)
            try:
                lease_row = service.acquire(pool="qa", holder_id=f"worker-{index:02d}", ttl_s=900)
            except NoLeaseAvailableError:
                with lock:
                    refused.append(index)
            except BaseException as exc:  # noqa: BLE001 - recorded, asserted below
                with lock:
                    errors.append((index, type(exc).__name__, str(exc)))
            else:
                with lock:
                    granted.append((index, _field(lease_row, "account_id")))
        finally:
            repository.close()
            thread_conn.close()

    threads = [threading.Thread(target=worker, args=(index,), name=f"w{index}") for index in range(workers)]
    started = time.monotonic()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=180)
    elapsed = time.monotonic() - started

    assert not [t for t in threads if t.is_alive()], "an acquire never returned (unbounded wait)"
    assert not errors, f"workers crashed instead of returning a lease decision: {errors}"
    assert not refused, f"24 accounts must serve 20 workers, refused: {refused}"
    assert len(granted) == workers, f"expected {workers} grants, got {len(granted)}: {granted}"
    handed_out = [account for _, account in granted]
    assert len(set(handed_out)) == len(handed_out), f"one account was handed to two workers: {handed_out}"
    assert set(handed_out) <= set(account_ids)
    assert elapsed < 120, f"the contended run took {elapsed:.1f}s"

    # second, independent oracle: the persisted state, not the return values
    check = db.open_connection(db_path)
    try:
        duplicates = check.execute(
            "SELECT account_id, COUNT(*) FROM account_leases WHERE status='LEASED'"
            " GROUP BY account_id HAVING COUNT(*) > 1"
        ).fetchall()
        assert duplicates == [], f"two LEASED leases on one account: {duplicates}"
        live = check.execute("SELECT COUNT(*) FROM account_leases WHERE status='LEASED'").fetchone()[0]
        assert live == workers, f"expected {workers} live leases, found {live}"

        # and the database itself refuses a duplicate, so the guard is not Python-only
        victim = handed_out[0]
        with pytest.raises(sqlite3.IntegrityError) as caught:
            check.execute(
                "INSERT INTO account_leases"
                " (lease_id, account_id, holder_id, status, acquired_at, expires_at, lease_ttl_s)"
                " VALUES (?,?,?,'LEASED',?,?,?)",
                ("lease-intruder", victim, "intruder", _iso(), _iso(-900), 900),
            )
        assert "unique" in str(caught.value).lower(), (
            f"the dupe was refused by something other than the unique partial index: {caught.value}"
        )
    finally:
        check.close()


# ---------------------------------------------------------------------------
# AC-14 — a small pool refuses with a typed, bounded-time error
# ---------------------------------------------------------------------------
def test_small_pool_returns_typed_bounded_failures(tmp_path):
    db_path = tmp_path / "m012.sqlite"
    conn = _open_db(db_path)
    repository = _repository(conn)
    try:
        seeded = _seed_accounts(conn, 5)
        service = _service(repository)
        lease = _module("app.data.lease")
        NoLeaseAvailableError = _attr(lease, "NoLeaseAvailableError")

        # NFR-2: an uncontended acquire answers inside the 250 ms target
        started = time.monotonic()
        first = service.acquire(pool="qa", holder_id="solo", ttl_s=900)
        uncontended_ms = (time.monotonic() - started) * 1000.0
        assert _field(first, "account_id") in seeded
        assert uncontended_ms < 250, f"uncontended acquire took {uncontended_ms:.0f} ms (NFR-2: < 250)"

        for index in range(4):
            service.acquire(pool="qa", holder_id=f"pre-{index}", ttl_s=900)

        started = time.monotonic()
        with pytest.raises(NoLeaseAvailableError):
            service.acquire(pool="qa", holder_id="late", ttl_s=900, wait_ms=200)
        waited_ms = (time.monotonic() - started) * 1000.0
        assert waited_ms < 5000, f"an exhausted pool blocked for {waited_ms:.0f} ms"

        rows = conn.execute("SELECT COUNT(*) FROM account_leases WHERE status='LEASED'").fetchone()[0]
        assert rows == 5, f"5 accounts must yield exactly 5 live leases, got {rows}"
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-15 — an expired lease is reclaimed by the next acquire, the old holder is lost
# ---------------------------------------------------------------------------
def test_expired_lease_is_reclaimed_and_old_holder_is_lost(tmp_path):
    conn = _open_db(tmp_path / "m012.sqlite")
    repository = _repository(conn)
    try:
        granted = _seed_accounts(conn, 1)
        service = _service(repository)
        LeaseLostError = _attr(_module("app.data.lease"), "LeaseLostError")

        first = service.acquire(pool="qa", holder_id="A", ttl_s=900)
        assert _field(first, "account_id") == granted[0]

        conn.execute(
            "UPDATE account_leases SET expires_at=? WHERE lease_id=?",
            (_iso(30), _field(first, "lease_id")),
        )
        conn.commit()

        second = service.acquire(pool="qa", holder_id="B", ttl_s=900)
        assert _field(second, "account_id") == granted[0], "an expired lease must free its account"
        assert _field(second, "lease_id") != _field(first, "lease_id")
        assert _lease_status(conn, _field(first, "lease_id")) == "EXPIRED"

        with pytest.raises(LeaseLostError):
            service.renew(_field(first, "lease_id"), "A")
        with pytest.raises(LeaseLostError):
            service.release(_field(first, "lease_id"), "A")
        assert _lease_status(conn, _field(second, "lease_id")) == "LEASED"
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-16 — a crashed holder (no heartbeat, no release) is reclaimed within grace
# ---------------------------------------------------------------------------
def test_crashed_holder_without_heartbeat_is_reclaimed(tmp_path):
    conn = _open_db(tmp_path / "m012.sqlite")
    repository = _repository(conn)
    try:
        granted = _seed_accounts(conn, 1)
        service = _service(repository)
        LeaseLostError = _attr(_module("app.data.lease"), "LeaseLostError")

        crashed = service.acquire(pool="qa", holder_id="crashed", ttl_s=60)
        assert _field(crashed, "account_id") == granted[0]

        # the holder died: no heartbeat for 300 s (2 x heartbeat 60 s + grace), lease past TTL
        conn.execute(
            "UPDATE account_leases SET expires_at=?, heartbeat_at=? WHERE lease_id=?",
            (_iso(300), _iso(300), _field(crashed, "lease_id")),
        )
        conn.commit()

        successor = service.acquire(pool="qa", holder_id="successor", ttl_s=900)
        assert _field(successor, "account_id") == granted[0], (
            "the pool must reclaim an account whose holder stopped heartbeating"
        )
        assert _lease_status(conn, _field(crashed, "lease_id")) == "EXPIRED"

        live = conn.execute(
            "SELECT COUNT(*) FROM account_leases WHERE account_id=? AND status='LEASED'",
            (granted[0],),
        ).fetchone()[0]
        assert live == 1, f"exactly one live lease must remain, found {live}"

        with pytest.raises(LeaseLostError):
            service.renew(_field(crashed, "lease_id"), "crashed")

        assert str(service.release(_field(successor, "lease_id"), "successor")).lower() == "released"
        third = service.acquire(pool="qa", holder_id="third", ttl_s=900)
        assert _field(third, "account_id") == granted[0], "the account must be reusable after release"
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-17 — renew/release are holder-scoped and release is idempotent
# ---------------------------------------------------------------------------
def test_renew_and_release_are_holder_scoped_and_release_is_idempotent(tmp_path):
    conn = _open_db(tmp_path / "m012.sqlite")
    repository = _repository(conn)
    try:
        granted = _seed_accounts(conn, 1)
        service = _service(repository)
        NotLeaseHolderError = _attr(_module("app.data.lease"), "NotLeaseHolderError")

        held = service.acquire(pool="qa", holder_id="A", ttl_s=900)
        lease_id = _field(held, "lease_id")
        before = conn.execute(
            "SELECT status, expires_at, released_at FROM account_leases WHERE lease_id=?", (lease_id,)
        ).fetchone()

        with pytest.raises(NotLeaseHolderError):
            service.release(lease_id, "B")
        with pytest.raises(NotLeaseHolderError):
            service.renew(lease_id, "B")

        after = conn.execute(
            "SELECT status, expires_at, released_at FROM account_leases WHERE lease_id=?", (lease_id,)
        ).fetchone()
        assert after == before, f"a foreign holder changed the lease: {before} -> {after}"

        assert str(service.release(lease_id, "A")).lower() == "released"
        released = conn.execute(
            "SELECT status, released_at FROM account_leases WHERE lease_id=?", (lease_id,)
        ).fetchone()
        assert released[0] == "RELEASED"

        assert str(service.release(lease_id, "A")).lower() == "already_released", (
            "a second release is a no-op that reports already_released"
        )
        again = conn.execute(
            "SELECT status, released_at FROM account_leases WHERE lease_id=?", (lease_id,)
        ).fetchone()
        assert again == released, "the second release must not unlock or re-stamp the account"

        nxt = service.acquire(pool="qa", holder_id="C", ttl_s=900)
        assert _field(nxt, "account_id") == granted[0]
    finally:
        repository.close()
        conn.close()


# ---------------------------------------------------------------------------
# AC-18 — migration 3 on the existing ladder: v1 -> v3 and v2 -> v3, one tx/step
# ---------------------------------------------------------------------------
TABLES = ("personas", "accounts", "account_leases", "datasets")


def _table_names(conn) -> set[str]:
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }


def _statements(conn) -> list[str]:
    seen: list[str] = []
    conn.set_trace_callback(seen.append)
    return seen


def test_migration_three_extends_the_ladder_without_if_not_exists(tmp_path):
    db = _module("app.storage.db")
    migrations = _module("app.storage.migrations")
    migrate = _attr(migrations, "migrate")

    # (a) an existing v2 database
    v2 = db.open_connection(tmp_path / "v2.sqlite")
    db.initialize_schema(v2)
    v2.execute("PRAGMA user_version = 2")
    v2.commit()
    statements: list[str] = []
    v2.set_trace_callback(statements.append)
    assert migrate(v2) == migrations.SCHEMA_VERSION, (
        "the ladder must bump an existing v2 database to the current schema version"
    )
    assert set(TABLES) <= _table_names(v2), f"missing tables: {set(TABLES) - _table_names(v2)}"

    begins = [i for i, s in enumerate(statements) if s.strip().upper().startswith("BEGIN IMMEDIATE")]
    # AC-18 is about migration 3 only. Later steps legitimately ship
    # `CREATE TABLE IF NOT EXISTS` (v4's `_CAMPAIGN_DDL`), so the guard is
    # scoped to the first step's statements rather than the whole trace.
    step_end = begins[1] if len(begins) > 1 else len(statements)
    v3_creates = [
        s
        for s in statements[begins[0] : step_end]
        if s.strip().upper().startswith("CREATE TABLE")
    ]
    assert v3_creates, "the v3 step issued no CREATE TABLE"
    assert not [s for s in v3_creates if "IF NOT EXISTS" in s.upper()], (
        f"migration 3 must not use CREATE TABLE IF NOT EXISTS: {v3_creates}"
    )
    assert len(begins) == migrations.SCHEMA_VERSION - 2, (
        f"each step after v2 must open exactly one explicit transaction, got {begins}"
    )
    first_create = next(i for i, s in enumerate(statements) if s.strip().upper().startswith("CREATE TABLE"))
    assert begins[0] < first_create, "the DDL must run inside the step's transaction"
    v2.close()

    # (b) a v1 database walks both remaining steps
    v1 = db.open_connection(tmp_path / "v1.sqlite")
    db.initialize_schema(v1)
    v1.execute("PRAGMA user_version = 1")
    v1.commit()
    walk: list[str] = []
    v1.set_trace_callback(walk.append)
    assert migrate(v1) == migrations.SCHEMA_VERSION
    assert set(TABLES) <= _table_names(v1)
    assert len([s for s in walk if s.strip().upper().startswith("BEGIN IMMEDIATE")]) == (
        migrations.SCHEMA_VERSION - 1
    ), "v1 -> current is one step per version bump, so one explicit transaction each"
    v1.close()

    # (c) re-running is a no-op
    at3 = db.open_connection(tmp_path / "v3.sqlite")
    db.initialize_schema(at3)
    assert migrate(at3) == migrations.SCHEMA_VERSION
    repeat: list[str] = []
    at3.set_trace_callback(repeat.append)
    assert migrate(at3) == migrations.SCHEMA_VERSION
    assert not [s for s in repeat if "CREATE TABLE" in s.upper()], "a second migrate must not re-run DDL"
    assert not [s for s in repeat if s.strip().upper().startswith("BEGIN IMMEDIATE")], (
        "a second migrate must not open a transaction"
    )
    at3.close()

    # (d) a newer database is refused, not silently downgraded
    newer = db.open_connection(tmp_path / "newer.sqlite")
    db.initialize_schema(newer)
    newer.execute(f"PRAGMA user_version = {migrations.SCHEMA_VERSION + 1}")
    newer.commit()
    with pytest.raises(RuntimeError):
        migrate(newer)
    newer.close()
