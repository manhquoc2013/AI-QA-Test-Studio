"""SQLite storage for M-002 Core Storage — WAL connections + §4.1 schema (F-006)."""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Any, Union

PathLike = Union[str, Path]

# §4.1:150-153 — applied on EVERY connect.
_PRAGMAS: tuple[tuple[str, str], ...] = (
    ("journal_mode", "WAL"),
    ("synchronous", "NORMAL"),
    ("foreign_keys", "ON"),
    ("busy_timeout", "5000"),
)

# §4.1:155-257 idempotent DDL; evidence_root_dir is the §13 Q-07 addition;
# the FTS5 `tokenize =` spacing is load-bearing (AC-8).
_DDL_STATEMENTS: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, name TEXT NOT"
    " NULL, target_url TEXT, target_framework TEXT DEFAULT 'playwright-python',"
    " workspace_path TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,"
    " evidence_root_dir TEXT)",
    "CREATE TABLE IF NOT EXISTS source_documents (id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " title TEXT NOT NULL, source_type TEXT NOT NULL CHECK (source_type IN"
    " ('chat','markdown','docx','pdf','xlsx','openapi','code','image')),"
    " file_path TEXT,"
    " checksum_sha256 TEXT, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS document_chunks (id TEXT PRIMARY KEY,"
    " doc_id TEXT NOT NULL REFERENCES source_documents(id) ON DELETE CASCADE,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " section_path TEXT, content TEXT NOT NULL, token_estimate INTEGER DEFAULT 0)",
    "CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5("
    " chunk_id UNINDEXED, project_id UNINDEXED, section_path, content,"
    " tokenize = 'unicode61 remove_diacritics 2')",
    "CREATE TABLE IF NOT EXISTS test_stories (id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " code TEXT NOT NULL, title TEXT NOT NULL, description TEXT,"
    " source_doc_id TEXT, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS test_scenarios (id TEXT PRIMARY KEY,"
    " story_id TEXT NOT NULL REFERENCES test_stories(id) ON DELETE CASCADE,"
    " code TEXT NOT NULL, title TEXT NOT NULL, description TEXT,"
    " created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS test_cases (id TEXT PRIMARY KEY,"
    " scenario_id TEXT NOT NULL REFERENCES test_scenarios(id) ON DELETE CASCADE,"
    " code TEXT NOT NULL, title TEXT NOT NULL, objective TEXT,"
    " test_type TEXT NOT NULL, priority TEXT NOT NULL,"
    " binding_status TEXT NOT NULL DEFAULT 'UNBOUND',"
    " review_flag TEXT NOT NULL DEFAULT 'VERIFIED',"
    " payload_json TEXT NOT NULL, script_path TEXT,"
    " last_run_status TEXT DEFAULT 'PENDING', heal_confidence REAL,"
    " updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS execution_runs (id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " case_id TEXT REFERENCES test_cases(id) ON DELETE SET NULL,"
    " runner_type TEXT NOT NULL, status TEXT NOT NULL, exit_code INTEGER,"
    " duration_ms INTEGER, summary_text TEXT, evidence_dir TEXT,"
    " created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS healing_patches (id TEXT PRIMARY KEY,"
    " run_id TEXT NOT NULL REFERENCES execution_runs(id) ON DELETE CASCADE,"
    " case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,"
    " confidence REAL NOT NULL, loop_tier TEXT NOT NULL,"
    " old_selector TEXT, new_selector TEXT, unified_diff TEXT NOT NULL,"
    " approval_status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',"
    " created_at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS idx_cases_scenario ON test_cases(scenario_id)",
    "CREATE INDEX IF NOT EXISTS idx_cases_binding ON test_cases(binding_status)",
    "CREATE INDEX IF NOT EXISTS idx_cases_run_status ON test_cases(last_run_status)",
    "CREATE INDEX IF NOT EXISTS idx_runs_project"
    " ON execution_runs(project_id, created_at DESC)",
)


class _NamedRow:
    """A result row readable by column name AND comparable to its value tuple.

    M-002 readers index positionally and compare ``fetchone() == (value,)``;
    the M-013 campaign/verdict readers need ``row["column"]``. This factory
    satisfies both without changing a single stored byte.
    """

    __slots__ = ("_keys", "_values")

    def __init__(self, cursor: sqlite3.Cursor, row: tuple) -> None:
        self._keys = tuple(column[0] for column in (cursor.description or ()))
        self._values = tuple(row)

    def __getitem__(self, key):
        if isinstance(key, str):
            return self._values[self._keys.index(key)]
        return self._values[key]

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def keys(self) -> list[str]:
        return list(self._keys)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, _NamedRow):
            return self._values == other._values
        if isinstance(other, (tuple, list)):
            return self._values == tuple(other)
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._values)

    def __repr__(self) -> str:
        return f"_NamedRow({self._values!r})"


class _LockedConnection(sqlite3.Connection):
    """The one connection the API shares between its worker threads.

    ``check_same_thread=False`` lets the single-writer queue run on its own
    thread over this connection, but SQLite still refuses *simultaneous* use of
    one connection: two overlapping ``execute`` calls raise
    ``InterfaceError("bad parameter or other API misuse")`` — the 500 a
    concurrent ``GET /settings`` produced. Every statement and transaction
    therefore takes one re-entrant lock. This is a local single-user service,
    so serialising the statements costs nothing it needs.

    H-07: the lock is also held across an *open* transaction. Python's sqlite3
    starts an implicit transaction on the first DML (and ``write_tx`` starts
    ``BEGIN IMMEDIATE``); while ``in_transaction`` is true the owning thread
    keeps an extra lock count, so a request-thread SELECT cannot slip between
    the writer's statements and observe uncommitted rows or interfere with a
    rollback. The PRAGMAs and WAL mode are unchanged.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._statement_lock = threading.RLock()
        self._tx_hold = False

    def _sync_tx_hold(self) -> None:
        """Keep the statement lock held while a transaction is open (H-07).

        Called with ``_statement_lock`` held. The extra acquisition is taken
        after a transaction starts and released only once ``in_transaction``
        turns false (commit/rollback), so concurrent readers block for the whole
        write transaction instead of reading its uncommitted state.
        """
        if self.in_transaction and not self._tx_hold:
            self._statement_lock.acquire()
            self._tx_hold = True
        elif not self.in_transaction and self._tx_hold:
            self._tx_hold = False
            self._statement_lock.release()

    def execute(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        with self._statement_lock:
            try:
                return super().execute(*args, **kwargs)
            finally:
                self._sync_tx_hold()

    def executemany(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        with self._statement_lock:
            try:
                return super().executemany(*args, **kwargs)
            finally:
                self._sync_tx_hold()

    def executescript(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        with self._statement_lock:
            try:
                return super().executescript(*args, **kwargs)
            finally:
                self._sync_tx_hold()

    def commit(self) -> None:  # type: ignore[override]
        with self._statement_lock:
            try:
                super().commit()
            finally:
                self._sync_tx_hold()

    def rollback(self) -> None:  # type: ignore[override]
        with self._statement_lock:
            try:
                super().rollback()
            finally:
                self._sync_tx_hold()


def open_connection(path: PathLike) -> sqlite3.Connection:
    """Open a connection with the §4.1 PRAGMAs applied on every connect.

    check_same_thread=False: the single-writer queue executes write operations
    on its own thread over the caller-created connection (§13, design-plan:11).
    The factory keeps every statement serialised, because SQLite refuses two
    threads inside one connection at the same time, and holds the lock for the
    lifetime of an open transaction so concurrent readers never see uncommitted
    write-tx state (H-07). PRAGMAs (WAL, NORMAL, foreign_keys, busy_timeout)
    are unchanged.
    """
    conn = sqlite3.connect(path, check_same_thread=False, factory=_LockedConnection)
    # Named access for every reader (``row["verdict"]``) while integer indexing
    # keeps working for ``_row(keys, row)``; the campaign/verdict readers rely on
    # it, and it changes no stored byte.
    conn.row_factory = _NamedRow
    try:
        for name, value in _PRAGMAS:
            conn.execute(f"PRAGMA {name} = {value}")
        return conn
    except Exception:
        conn.close()
        raise


def initialize_schema(conn: sqlite3.Connection) -> None:
    """Idempotent §4.1 DDL — safe to run on every startup (BR-4)."""
    for statement in _DDL_STATEMENTS:
        conn.execute(statement)
    # A freshly-created DB carries the campaign COLUMNS (M-013/F-052), so a
    # seeded execution_runs row can name its verdict without a separate migrate.
    # The campaign tables are created lazily by ensure_campaign_schema, keeping
    # this function's exact §4.1 table set unchanged.
    ensure_campaign_columns(conn)
    conn.commit()


init_schema = initialize_schema  # design-plan contract name
open = open_connection  # design-plan contract name


# -- M-013/F-052 campaign schema (design OD-3, ladder v4) ----------------------
# Additive over the §4.1 base: one table, one index, five execution_runs columns.
# Defined once here, re-exported by app.campaigns.service and called by
# storage/migrations.py v3, so a fresh DB, a migrated DB and a legacy DB converge.
_CAMPAIGN_DDL: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS campaigns ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " build_identity TEXT NOT NULL CHECK (build_identity IN"
    " ('git','caller_supplied','unresolved')),"
    " build_sha TEXT,"
    " case_set_hash TEXT NOT NULL,"
    " status TEXT NOT NULL CHECK (status IN"
    " ('designed','running','completed','cancelled')),"
    " started_at TEXT, ended_at TEXT, created_at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS idx_campaigns_project_status"
    " ON campaigns(project_id, status)",
    # The pinned case set lives beside the campaign: status()/resume() must know
    # which cases "missing" refers to, and record_case_result refuses a foreign
    # case. The campaign's case_set_hash is the canonical form of these rows.
    "CREATE TABLE IF NOT EXISTS campaign_cases ("
    " campaign_id TEXT NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,"
    " case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,"
    " PRIMARY KEY (campaign_id, case_id))",
)

#: ``(name, declaration)`` for the five additive execution_runs columns
#: (design OD-3). ``verdict DEFAULT 'UNKNOWN'`` makes every pre-campaign row
#: readable as "no verdict", never a guessed PASS/FAIL.
_CAMPAIGN_RUN_COLUMNS: tuple[tuple[str, str], ...] = (
    # No SQL FK here: initialize_schema must leave the exact §4.1 table set
    # (a base DB has no campaigns table, and SQLite rejects an insert whose
    # FK target is absent). Campaign membership and project equality are
    # enforced in Repository.record_case_result inside one transaction.
    ("campaign_id", "TEXT"),
    ("build_sha", "TEXT"),
    ("verdict", "TEXT NOT NULL DEFAULT 'UNKNOWN'"),
    ("check_results_json", "TEXT"),
    ("failure_branch", "TEXT"),
)


def ensure_campaign_columns(conn: sqlite3.Connection) -> None:
    """Add the five campaign columns to ``execution_runs`` exactly once.

    Kept separate from the table DDL so ``initialize_schema`` can give a fresh
    DB the columns without changing its exact §4.1 table set (M-002 baseline).
    """
    tables = {
        row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    if "execution_runs" not in tables:
        # A v0 database migrates straight to v3 before the §4.1 base exists;
        # initialize_schema adds execution_runs (and these columns) later.
        return
    present = {row[1] for row in conn.execute("PRAGMA table_info(execution_runs)")}
    for name, declaration in _CAMPAIGN_RUN_COLUMNS:
        if name not in present:
            conn.execute(f"ALTER TABLE execution_runs ADD COLUMN {name} {declaration}")


def ensure_campaign_schema(conn: sqlite3.Connection, *, commit: bool = True) -> None:
    """Idempotently expand a DB to the campaign schema (project scope free).

    Safe to run on every ``CampaignService.design`` and on a legacy v2 database:
    ``CREATE ... IF NOT EXISTS`` and a ``PRAGMA table_info`` guard mean a second
    call changes nothing and no existing row is reinterpreted (AC-35).

    Transaction contract: with ``commit=True`` this function begins and commits
    (or rolls back on error) ONLY the transaction it started itself. If the
    connection already has a caller-owned transaction open, the DDL joins that
    transaction and this function neither commits nor rolls back it; the caller
    keeps sole control (commit or rollback) of its transaction. With
    ``commit=False`` no transaction is started and no commit/rollback is issued,
    so the caller owns transaction boundaries entirely.
    """
    started = False
    try:
        if commit and not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
            started = True
        for statement in _CAMPAIGN_DDL:
            conn.execute(statement)
        ensure_campaign_columns(conn)
    except Exception:
        if started and conn.in_transaction:
            conn.rollback()
        raise
    if started:
        conn.commit()
