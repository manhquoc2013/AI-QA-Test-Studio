"""Ordered schema ladder over ``PRAGMA user_version`` (F-027, module M-009).

M-002 shipped the base schema (``app/storage/db.py``); this module evolves a
database that already exists on disk. Every step runs as its own **explicit**
transaction (DR-4): ``BEGIN IMMEDIATE`` … DDL … ``PRAGMA user_version`` …
``COMMIT``, so the DDL and the version bump commit together and a raise rolls
both back. CPython's legacy sqlite3 control autocommits DDL, which is why the
step opens the transaction itself instead of relying on the implicit BEGIN
around DML only (defect M-009-F027-01: a crash inside v1 used to strand a
partial ``task_steps`` at v0).

Ladder:

- v0 → v1: ``task_steps``, the orchestrator's durable step checkpoint table
  (F-028). Both DONE-skip and resume read this table, so it must exist before
  an orchestrator run starts.
- v1 → v2: the six M-010 SiteModel tables (F-035). Plain ``CREATE TABLE`` on
  purpose: a pre-existing wrong-shaped table must fail the step instead of being
  silently skipped, so an older writer cannot leave a half-shaped database.
- v2 → v3: the M-011 account-lease tables.
- v3 → v4: the M-013 campaign tables and the five additive ``execution_runs``
  columns (F-052). Delegated to ``storage.db.ensure_campaign_schema`` so a fresh
  DB and a migrated one converge; it is idempotent by design (AC-35).
- v4 → v5: ``plugin_audit``, the append-only plugin event log (F-051 / ADR-011).
  Additive only — no reader of the new table exists yet, so there is no
  expand/migrate/contract phase. UPDATE and DELETE are refused by triggers.
- v9 → v10: ``test_suites``, ``suite_cases`` and ``idx_suite_cases_order``
  (M-002 / F-106). Additive only, plain ``CREATE`` (no ``IF NOT EXISTS``), so a
  wrong-shaped pre-existing object fails the step and rolls back to v9.

``migrate`` is idempotent and additive: running it at the head version does nothing.
"""
from __future__ import annotations

import sqlite3
from typing import Callable

#: Highest version this build knows how to reach.
SCHEMA_VERSION = 10

# Brief DDL plus two integrity clauses the ladder needs: NOT NULL on the keys a
# step row is meaningless without, and ON DELETE CASCADE so dropping a project
# (which drops its execution_runs) cannot be blocked by leftover step rows.
_TASK_STEPS_V1 = (
    "CREATE TABLE IF NOT EXISTS task_steps ("
    " run_id TEXT NOT NULL,"
    " step_index INTEGER NOT NULL,"
    " step_name TEXT NOT NULL,"
    " state TEXT NOT NULL CHECK(state IN"
    " ('PENDING','RUNNING','DONE','FAILED','CANCELLED')),"
    " attempt INTEGER DEFAULT 0,"
    " checkpoint TEXT,"
    " updated_at TEXT,"
    " PRIMARY KEY(run_id, step_index),"
    " FOREIGN KEY(run_id) REFERENCES execution_runs(id) ON DELETE CASCADE)"
)

#: The exact columns v1 guarantees — resume/cancel read every one of them.
_TASK_STEPS_V1_COLUMNS: tuple[str, ...] = (
    "run_id",
    "step_index",
    "step_name",
    "state",
    "attempt",
    "checkpoint",
    "updated_at",
)


def _column_names(conn: sqlite3.Connection, table: str) -> tuple[str, ...]:
    return tuple(row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall())


def _v1_task_steps(conn: sqlite3.Connection) -> None:
    """Create ``task_steps``; repair a partial table stranded by a pre-atomic v0."""
    existing = _column_names(conn, "task_steps")
    required = set(_TASK_STEPS_V1_COLUMNS)
    if existing and not required.issubset(existing):
        # Reachable only at user_version 0: migrate() dispatches v0 -> v1, so a
        # wrong-shaped table here is the M-009-F027-01 strand, not a shipped
        # shape. Rebuild it — a partial table cannot answer a resume.
        conn.execute("DROP TABLE task_steps")
    conn.execute(_TASK_STEPS_V1)
    columns = _column_names(conn, "task_steps")
    if not required.issubset(columns):
        raise RuntimeError(
            f"task_steps has columns {columns!r}, missing {sorted(required - set(columns))!r}"
        )


# SiteModel tables (M-010 / F-035). No IF NOT EXISTS: the ladder step either
# creates the exact shape or fails loudly.
_SITE_MODEL_V2 = (
    "CREATE TABLE site_models ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL,"
    " site_hash TEXT NOT NULL,"
    " entry_url TEXT NOT NULL,"
    " schema_version INTEGER NOT NULL,"
    " created_at TEXT NOT NULL,"
    " UNIQUE(project_id, site_hash),"
    " FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE)",
    "CREATE TABLE pages ("
    " id TEXT PRIMARY KEY,"
    " site_model_id TEXT NOT NULL,"
    " url TEXT NOT NULL,"
    " canonical_url TEXT NOT NULL,"
    " title TEXT,"
    " depth INTEGER NOT NULL DEFAULT 0,"
    " state TEXT NOT NULL CHECK(state IN ('ok','error','duplicate')),"
    " status_code INTEGER,"
    " content_hash TEXT,"
    " duplicate_of TEXT,"
    " parent_url TEXT,"
    " l0_abstract TEXT,"
    " l1_overview TEXT,"
    " truncated_reason TEXT,"
    " UNIQUE(site_model_id, url),"
    " UNIQUE(site_model_id, id),"
    " FOREIGN KEY(site_model_id) REFERENCES site_models(id) ON DELETE CASCADE,"
    " FOREIGN KEY(site_model_id, duplicate_of)"
    " REFERENCES pages(site_model_id, id) DEFERRABLE INITIALLY DEFERRED)",
    "CREATE TABLE elements ("
    " id TEXT PRIMARY KEY,"
    " site_model_id TEXT NOT NULL,"
    " page_id TEXT NOT NULL,"
    " ref TEXT,"
    " ordinal INTEGER NOT NULL DEFAULT 0,"
    " role TEXT NOT NULL,"
    " name TEXT NOT NULL,"
    " name_source TEXT,"
    " locators TEXT NOT NULL DEFAULT '[]',"
    " stable INTEGER NOT NULL CHECK(stable IN (0,1)),"
    " ambiguous INTEGER NOT NULL CHECK(ambiguous IN (0,1)),"
    " review_flag INTEGER NOT NULL CHECK(review_flag IN (0,1)),"
    " required INTEGER NOT NULL CHECK(required IN (0,1)),"
    " pattern TEXT,"
    " maxlength INTEGER,"
    " input_type TEXT,"
    " options TEXT,"
    " UNIQUE(page_id, ordinal),"
    " FOREIGN KEY(site_model_id) REFERENCES site_models(id) ON DELETE CASCADE,"
    " FOREIGN KEY(page_id) REFERENCES pages(id) ON DELETE CASCADE)",
    "CREATE TABLE flows ("
    " id TEXT PRIMARY KEY,"
    " site_model_id TEXT NOT NULL,"
    " name TEXT NOT NULL,"
    " entry_page_id TEXT,"
    " UNIQUE(site_model_id, name),"
    " FOREIGN KEY(site_model_id) REFERENCES site_models(id) ON DELETE CASCADE,"
    " FOREIGN KEY(entry_page_id) REFERENCES pages(id))",
    "CREATE TABLE flow_edges ("
    " id TEXT PRIMARY KEY,"
    " site_model_id TEXT NOT NULL,"
    " flow_id TEXT NOT NULL,"
    " from_page_id TEXT NOT NULL,"
    " to_page_id TEXT,"
    " to_url TEXT NOT NULL,"
    " trigger_element_id TEXT,"
    " external INTEGER NOT NULL DEFAULT 0 CHECK(external IN (0,1)),"
    " UNIQUE(flow_id, from_page_id, trigger_element_id, to_url),"
    " FOREIGN KEY(site_model_id) REFERENCES site_models(id) ON DELETE CASCADE,"
    " FOREIGN KEY(flow_id) REFERENCES flows(id) ON DELETE CASCADE,"
    " FOREIGN KEY(from_page_id) REFERENCES pages(id),"
    " FOREIGN KEY(to_page_id) REFERENCES pages(id),"
    " FOREIGN KEY(trigger_element_id) REFERENCES elements(id))",
    "CREATE TABLE api_ops ("
    " id TEXT PRIMARY KEY,"
    " site_model_id TEXT NOT NULL,"
    " method TEXT NOT NULL,"
    " path_template TEXT NOT NULL,"
    " statuses TEXT NOT NULL DEFAULT '[]',"
    " call_count INTEGER NOT NULL DEFAULT 0,"
    " request_schema TEXT,"
    " response_schema TEXT,"
    " source TEXT NOT NULL CHECK(source IN ('har','openapi','merged')),"
    " truncated INTEGER NOT NULL DEFAULT 0 CHECK(truncated IN (0,1)),"
    " UNIQUE(site_model_id, method, path_template),"
    " FOREIGN KEY(site_model_id) REFERENCES site_models(id) ON DELETE CASCADE)",
)


def _v2_site_model(conn: sqlite3.Connection) -> None:
    # DDL does not open an implicit transaction, so group the six tables (and
    # the version bump in ``migrate``) into one explicit transaction.
    started = False
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        started = True
    try:
        for statement in _SITE_MODEL_V2:
            conn.execute(statement)
    except Exception:
        if started:
            conn.rollback()
        raise


#: version → the step that reaches it. Ordered ladder, one entry per version.
#: Migration 3 (M-012 / F-043): personas, accounts, the single-live-lease index
#: and datasets. No ``IF NOT EXISTS``: a partially applied step must fail loudly.
_ACCOUNT_DATA_V3: tuple[str, ...] = (
    "CREATE TABLE personas ("
    " persona_key TEXT PRIMARY KEY,"
    " display_name TEXT NOT NULL,"
    " tenant TEXT NOT NULL,"
    " environment TEXT NOT NULL,"
    " roles_json TEXT NOT NULL DEFAULT '[]',"
    " secret_ref TEXT NOT NULL,"
    " version INTEGER NOT NULL DEFAULT 1,"
    " created_at TEXT,"
    " updated_at TEXT)",
    "CREATE TABLE accounts ("
    " account_id TEXT PRIMARY KEY,"
    " persona_ref TEXT NOT NULL,"
    " environment TEXT NOT NULL,"
    " secret_ref TEXT NOT NULL,"
    " status TEXT NOT NULL CHECK(status IN ('ACTIVE','LOCKED','DISABLED','RETIRED')),"
    " created_at TEXT,"
    " updated_at TEXT)",
    "CREATE TABLE account_leases ("
    " lease_id TEXT PRIMARY KEY,"
    " account_id TEXT NOT NULL,"
    " holder_id TEXT NOT NULL,"
    " status TEXT NOT NULL CHECK(status IN ('LEASED','RELEASED','EXPIRED','REVOKED')),"
    " acquired_at TEXT NOT NULL,"
    " expires_at TEXT NOT NULL,"
    " heartbeat_at TEXT,"
    " lease_ttl_s INTEGER NOT NULL DEFAULT 900,"
    " released_at TEXT,"
    " revoke_reason TEXT,"
    " FOREIGN KEY(account_id) REFERENCES accounts(account_id) ON DELETE CASCADE)",
    "CREATE UNIQUE INDEX one_live_lease"
    " ON account_leases(account_id) WHERE status = 'LEASED'",
    "CREATE TABLE datasets ("
    " dataset_key TEXT PRIMARY KEY,"
    " provider TEXT NOT NULL,"
    " dataset_kind TEXT NOT NULL,"
    " seed_key TEXT NOT NULL,"
    " rows_json TEXT NOT NULL DEFAULT '[]',"
    " secret_refs_json TEXT NOT NULL DEFAULT '[]',"
    " status TEXT NOT NULL CHECK(status IN ('ACTIVE','TORN_DOWN','LEAKED')),"
    " leak_reason TEXT,"
    " teardown_receipt TEXT,"
    " created_at TEXT,"
    " torn_down_at TEXT,"
    " UNIQUE(provider, dataset_kind, seed_key))",
)


def _v3_account_data(conn: sqlite3.Connection) -> None:
    # ``migrate`` already opened the step's BEGIN IMMEDIATE; a direct call keeps
    # the same one-transaction guarantee for tests that use the step alone.
    started = False
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        started = True
    try:
        for statement in _ACCOUNT_DATA_V3:
            conn.execute(statement)
    except Exception:
        if started:
            conn.rollback()
        raise


# Append-only plugin event log (ADR-011). ``seq`` is the monotonic row id the
# audit writer reads back; ``at``/``actor`` carry SQL defaults so a direct
# ``INSERT`` that omits them (tests, manual forensics) still records who/when
# while staying NOT NULL. ``plugin_id``/``kind``/``level`` are nullable on
# purpose: a manifest rejected at the edge may have neither.
_PLUGIN_AUDIT_V4 = (
    "CREATE TABLE plugin_audit ("
    " seq INTEGER PRIMARY KEY AUTOINCREMENT,"
    " plugin_id TEXT,"
    " plugin_version TEXT,"
    " event TEXT NOT NULL CHECK(event IN"
    " ('loaded','rejected','override','deny','restart','failed')),"
    " level TEXT CHECK(level IS NULL OR level IN ('builtin','workspace','project')),"
    " kind TEXT CHECK(kind IS NULL OR kind IN ('rule','skill','mcp')),"
    " target TEXT,"
    " decision TEXT,"
    " detail TEXT,"
    " project_id TEXT,"
    " manifest_sha256 TEXT,"
    " actor TEXT NOT NULL DEFAULT 'system:loader',"
    " at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')))",
    "CREATE INDEX plugin_audit_event_at ON plugin_audit(event, at)",
    "CREATE INDEX plugin_audit_plugin_event ON plugin_audit(plugin_id, event)",
    # T-11: the event log is append-only; SQLite refuses the mutation itself so
    # no product code path can rewrite history.
    "CREATE TRIGGER plugin_audit_no_update BEFORE UPDATE ON plugin_audit"
    " BEGIN SELECT RAISE(ABORT, 'plugin_audit is append-only'); END",
    "CREATE TRIGGER plugin_audit_no_delete BEFORE DELETE ON plugin_audit"
    " BEGIN SELECT RAISE(ABORT, 'plugin_audit is append-only'); END",
)


def _v4_campaigns(conn: sqlite3.Connection) -> None:
    # M-013 / F-052: the campaign tables and the five execution_runs columns are
    # defined once beside the §4.1 base schema (design OD-3), so the step only
    # delegates. The helper is idempotent (CREATE ... IF NOT EXISTS + a
    # PRAGMA table_info guard), which is what lets a legacy v2 database and a
    # fresh one converge on the same shape (AC-35).
    from app.storage import db as _db

    started = False
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        started = True
    try:
        # commit=False: stay inside migrate()'s step transaction so the DDL and
        # PRAGMA user_version=4 commit (or roll back) together.
        _db.ensure_campaign_schema(conn, commit=False)
    except Exception:
        if started:
            conn.rollback()
        raise


def _v5_plugin_audit(conn: sqlite3.Connection) -> None:
    # Same one-transaction contract as v3: ``migrate`` already opened the step's
    # BEGIN IMMEDIATE; a direct call opens its own so the DDL never half-commits.
    started = False
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        started = True
    try:
        for statement in _PLUGIN_AUDIT_V4:
            conn.execute(statement)
    except Exception:
        if started:
            conn.rollback()
        raise


#: M-015 / F-054: typed settings, their three-layer rows and the append-only audit
#: sink (design §3). ``projects_clear_app_settings`` is TM-4: deleting a project
#: drops that project's layer only — the workspace layer it shares survives.
_APP_SETTINGS_V6: tuple[str, ...] = (
    "CREATE TABLE app_settings ("
    " key TEXT NOT NULL,"
    " scope TEXT NOT NULL CHECK(scope IN ('global','workspace','project')),"
    " scope_id TEXT NOT NULL DEFAULT '',"
    " value_json TEXT NOT NULL,"
    " revision INTEGER NOT NULL CHECK(revision >= 1),"
    " updated_at TEXT NOT NULL,"
    " updated_by TEXT NOT NULL,"
    " CHECK((scope = 'global') = (scope_id = '')),"
    " PRIMARY KEY (key, scope, scope_id))",
    "CREATE INDEX app_settings_scope ON app_settings(scope, scope_id)",
    "CREATE TABLE app_settings_audit ("
    " id INTEGER PRIMARY KEY AUTOINCREMENT,"
    " key TEXT NOT NULL,"
    " scope TEXT NOT NULL,"
    " scope_id TEXT NOT NULL,"
    " revision INTEGER NOT NULL,"
    " old_value_json TEXT,"
    " new_value_json TEXT,"
    " actor TEXT NOT NULL,"
    " at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))",
    "CREATE INDEX app_settings_audit_key_at ON app_settings_audit(key, at)",
    "CREATE TRIGGER app_settings_audit_no_update BEFORE UPDATE ON app_settings_audit"
    " BEGIN SELECT RAISE(ABORT, 'app_settings_audit is append-only'); END",
    "CREATE TRIGGER app_settings_audit_no_delete BEFORE DELETE ON app_settings_audit"
    " BEGIN SELECT RAISE(ABORT, 'app_settings_audit is append-only'); END",
    # Last on purpose: a trigger resolves its table at creation time, so
    # ``_ensure_projects`` runs before this tuple on every ladder path.
    "CREATE TRIGGER projects_clear_app_settings AFTER DELETE ON projects"
    " BEGIN DELETE FROM app_settings WHERE scope = 'project' AND scope_id = OLD.id; END",
)


def _ensure_projects(conn: sqlite3.Connection) -> None:
    """Bring §4.1 ``projects`` into existence before v6 names it in a trigger.

    ``CREATE TRIGGER ... ON projects`` fails with ``no such table: main.projects``
    when the ladder is walked without ``initialize_schema`` (v0/v1/v2 -> v6: the
    ladder-only path ``_v4_campaigns`` already tolerates). The DDL is read from
    ``storage.db`` rather than re-typed, so a ladder-created table is identical to
    a fresh one and the later ``initialize_schema`` (``IF NOT EXISTS``) is a no-op.
    """
    existing = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projects'"
    ).fetchone()
    if existing is not None:
        return
    from app.storage import db as _db

    for statement in _db._DDL_STATEMENTS:
        if "TABLE IF NOT EXISTS projects " in statement:
            conn.execute(statement)
            return
    raise RuntimeError("storage.db no longer declares the §4.1 projects table")


def _v6_app_settings(conn: sqlite3.Connection) -> None:
    # Same one-transaction contract as v3/v5: ``migrate`` already opened the step's
    # BEGIN IMMEDIATE; a direct call opens its own so the DDL never half-commits.
    started = False
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        started = True
    try:
        # Ordering fix (F-054): the trigger in the tuple below needs ``projects``
        # to exist on THIS path, not merely on a freshly initialized database.
        _ensure_projects(conn)
        for statement in _APP_SETTINGS_V6:
            conn.execute(statement)
    except Exception:
        if started:
            conn.rollback()
        raise


_V7_DDL: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS target_profiles ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " kind TEXT NOT NULL CHECK(kind IN ('android','ios','desktop')),"
    " name TEXT NOT NULL,"
    " config_json TEXT NOT NULL DEFAULT '{}',"
    " created_at TEXT NOT NULL,"
    " UNIQUE(project_id, name))",
    "CREATE TABLE IF NOT EXISTS target_snapshots ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " run_id TEXT NOT NULL,"
    " case_id TEXT NOT NULL,"
    " target_kind TEXT NOT NULL CHECK(target_kind IN ('android','ios','desktop')),"
    " snapshot_id TEXT NOT NULL,"
    " app_ref TEXT,"
    " device_ref TEXT,"
    " evidence_path TEXT,"
    " node_count INTEGER NOT NULL DEFAULT 0,"
    " truncated INTEGER NOT NULL DEFAULT 0,"
    " complete INTEGER NOT NULL DEFAULT 1,"
    " created_at TEXT NOT NULL,"
    " UNIQUE(project_id, run_id, case_id, snapshot_id))",
    "CREATE TABLE IF NOT EXISTS target_bindings ("
    " case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,"
    " step_no INTEGER NOT NULL DEFAULT 0,"
    " target_kind TEXT NOT NULL CHECK(target_kind IN ('web','android','ios','desktop')),"
    " role TEXT,"
    " name TEXT,"
    " locator_json TEXT NOT NULL DEFAULT '{}',"
    " updated_at TEXT NOT NULL,"
    " PRIMARY KEY(case_id, step_no))",
    "CREATE TABLE IF NOT EXISTS project_memories ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " kind TEXT NOT NULL,"
    " content TEXT NOT NULL,"
    " fingerprint TEXT NOT NULL,"
    " source_kind TEXT NOT NULL DEFAULT 'manual',"
    " provenance_json TEXT NOT NULL DEFAULT '{}',"
    " created_at TEXT NOT NULL,"
    " updated_at TEXT NOT NULL)",
    "CREATE VIRTUAL TABLE IF NOT EXISTS project_memories_fts USING fts5("
    " memory_id UNINDEXED, project_id UNINDEXED, content, tokenize='unicode61')",
    "CREATE TABLE IF NOT EXISTS scan_scopes ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " origin TEXT NOT NULL,"
    " opt_in INTEGER NOT NULL DEFAULT 0 CHECK(opt_in IN (0,1)),"
    " created_at TEXT NOT NULL,"
    " updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS scan_runs ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " scope_id TEXT REFERENCES scan_scopes(id) ON DELETE CASCADE,"
    " mode TEXT NOT NULL CHECK(mode IN ('passive','active')),"
    " status TEXT NOT NULL,"
    " budget INTEGER NOT NULL DEFAULT 0,"
    " created_at TEXT NOT NULL DEFAULT '',"
    " finished_at TEXT)",
    "CREATE TABLE IF NOT EXISTS security_findings ("
    " id TEXT PRIMARY KEY,"
    " scan_run_id TEXT NOT NULL REFERENCES scan_runs(id) ON DELETE CASCADE,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " rule_id TEXT NOT NULL,"
    " title TEXT NOT NULL,"
    " severity TEXT NOT NULL,"
    " confidence TEXT NOT NULL,"
    " target_url TEXT,"
    " dedupe_key TEXT NOT NULL,"
    " created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS vision_traces ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT REFERENCES projects(id) ON DELETE CASCADE,"
    " run_id TEXT,"
    " case_id TEXT,"
    " step_no INTEGER,"
    " provider TEXT,"
    " model TEXT,"
    " image_hash TEXT,"
    " redacted INTEGER NOT NULL DEFAULT 1,"
    " outcome TEXT,"
    " reason TEXT,"
    " created_at TEXT NOT NULL DEFAULT '')",
)


def _v7_targets_and_p7_tables(conn: sqlite3.Connection) -> None:
    """M-021 / F-074: one additive v6→v7 step for target + P7.2 tables."""
    for statement in _V7_DDL:
        conn.execute(statement)


# M-029 / F-096 AC-1: the single v7→v8 step, DDL verbatim from phu-luc-P8 §E.
# Three tables (``llm_usage``, ``eval_scorecards``, ``campaign_scorecards``) and
# one index (``idx_runs_case_created``); no v1..v7 table is altered.
_V8_DDL: tuple[str, ...] = (
    "CREATE TABLE llm_usage ("
    " id TEXT PRIMARY KEY,"
    " run_id TEXT,"
    " step_key TEXT NOT NULL,"
    " role TEXT NOT NULL,"
    " provider_id TEXT NOT NULL,"
    " model TEXT NOT NULL,"
    " prompt_id TEXT,"
    " prompt_version TEXT,"
    " tokens_in INTEGER NOT NULL DEFAULT 0,"
    " tokens_out INTEGER NOT NULL DEFAULT 0,"
    " tokens_estimated INTEGER NOT NULL DEFAULT 0 CHECK(tokens_estimated IN (0,1)),"
    " latency_ms INTEGER,"
    " fallback_used INTEGER NOT NULL DEFAULT 0 CHECK(fallback_used IN (0,1)),"
    " status TEXT NOT NULL CHECK(status IN ('OK','FAILED')),"
    " created_at TEXT NOT NULL)",
    "CREATE INDEX idx_llm_usage_run ON llm_usage(run_id)",
    "CREATE INDEX idx_llm_usage_role_created ON llm_usage(role, created_at)",
    "CREATE TABLE eval_scorecards ("
    " id TEXT PRIMARY KEY,"
    " suite TEXT NOT NULL,"
    " variant TEXT NOT NULL,"
    " prompt_version TEXT,"
    " model_key TEXT,"
    " policy_version TEXT,"
    " score REAL NOT NULL,"
    " passed INTEGER NOT NULL,"
    " total INTEGER NOT NULL,"
    " details_json TEXT NOT NULL,"
    " created_at TEXT NOT NULL)",
    "CREATE INDEX idx_eval_suite_created ON eval_scorecards(suite, created_at)",
    "CREATE TABLE campaign_scorecards ("
    " campaign_id TEXT PRIMARY KEY REFERENCES campaigns(id) ON DELETE CASCADE,"
    " summary_json TEXT NOT NULL,"
    " computed_at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS idx_runs_case_created ON execution_runs(case_id, created_at)",
)


def _v8_usage_and_scorecards(conn: sqlite3.Connection) -> None:
    """M-029 / F-096: one additive v7→v8 step for the usage ledger + scorecards.

    The whole step runs inside the ladder's ``BEGIN IMMEDIATE`` transaction, so a
    failure on the first statement (a pre-existing broken object) rolls back every
    object created here and leaves ``user_version`` at 7.
    """
    for statement in _V8_DDL:
        if "idx_runs_case_created" in statement:
            # §E adds an index on a base table; a ladder-only database (one that
            # never ran ``initialize_schema``) has no ``execution_runs`` yet, so the
            # index is skipped there instead of failing the whole v8 step.
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_runs'"
            ).fetchone()
            if exists is None:
                continue
        conn.execute(statement)


# M-023 / F-081 AC-10: the single additive v8→v9 step for project memory.
# ``project_memories`` (v7) has 9 columns; v9 adds 7 more in AC-10 order so old
# 9-column INSERTs keep working (every new column has a DEFAULT or is nullable),
# rebuilds the FTS5 index with Vietnamese diacritic folding and adds the two
# indexes the store relies on. Every action is guarded so the step is re-entrant.
_V9_PROJECT_MEMORY_CREATE = (
    "CREATE TABLE IF NOT EXISTS project_memories ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " kind TEXT NOT NULL,"
    " content TEXT NOT NULL,"
    " fingerprint TEXT NOT NULL,"
    " source_kind TEXT NOT NULL DEFAULT 'manual',"
    " provenance_json TEXT NOT NULL DEFAULT '{}',"
    " created_at TEXT NOT NULL,"
    " updated_at TEXT NOT NULL)"
)

_V9_PROJECT_MEMORY_COLUMNS: tuple[tuple[str, str], ...] = (
    (
        "status",
        "status TEXT NOT NULL DEFAULT 'active'"
        " CHECK(status IN ('active','superseded','expired'))",
    ),
    (
        "superseded_by",
        "superseded_by TEXT REFERENCES project_memories(id) ON DELETE SET NULL",
    ),
    ("expires_at", "expires_at TEXT"),
    (
        "confidence",
        "confidence INTEGER NOT NULL DEFAULT 5 CHECK(confidence BETWEEN 1 AND 10)",
    ),
    ("source_id", "source_id TEXT"),
    ("use_count", "use_count INTEGER NOT NULL DEFAULT 0"),
    ("last_used_at", "last_used_at TEXT"),
)

_V9_PROJECT_MEMORY_FTS = (
    "CREATE VIRTUAL TABLE project_memories_fts USING fts5("
    " memory_id UNINDEXED, project_id UNINDEXED, content,"
    " tokenize='unicode61 remove_diacritics 2')"
)


def _v9_project_memory(conn: sqlite3.Connection) -> None:
    """M-023 / F-081: additive v8→v9 step for the project memory store.

    Runs inside ``migrate()``'s ``BEGIN IMMEDIATE`` transaction: a failure rolls
    back the columns, the FTS rebuild and both indexes and leaves ``user_version``
    at 8. Each piece is guarded (table, column, tokenizer, ``IF NOT EXISTS``) so
    a retry after a partial manual state converges instead of duplicating rows.
    """
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_memories'"
    ).fetchone()
    if exists is None:
        conn.execute(_V9_PROJECT_MEMORY_CREATE)
    present = set(_column_names(conn, "project_memories"))
    for name, ddl in _V9_PROJECT_MEMORY_COLUMNS:
        if name not in present:
            conn.execute(f"ALTER TABLE project_memories ADD COLUMN {ddl}")
    fts = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='project_memories_fts'"
    ).fetchone()
    fts_sql = str(fts[0] or "").lower() if fts is not None else ""
    if "remove_diacritics" not in fts_sql:
        conn.execute("DROP TABLE IF EXISTS project_memories_fts")
        conn.execute(_V9_PROJECT_MEMORY_FTS)
        conn.execute(
            "INSERT INTO project_memories_fts (memory_id, project_id, content)"
            " SELECT id, project_id, content FROM project_memories"
        )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_pm_active"
        " ON project_memories(project_id, fingerprint) WHERE status = 'active'"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS ix_pm_scope"
        " ON project_memories(project_id, status, kind)"
    )


# M-002 / F-106: the single additive v9→v10 step for TestSuite storage.
# Plain ``CREATE TABLE`` on purpose (no ``IF NOT EXISTS``): a wrong-shaped
# pre-existing object must fail the step and roll the whole step back to v9.
_V10_DDL: tuple[str, ...] = (
    "CREATE TABLE test_suites ("
    " id TEXT PRIMARY KEY,"
    " project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,"
    " name TEXT NOT NULL,"
    " description TEXT,"
    " criteria_json TEXT NOT NULL DEFAULT '{}',"
    " created_at TEXT NOT NULL,"
    " updated_at TEXT NOT NULL,"
    " UNIQUE(project_id, name))",
    "CREATE TABLE suite_cases ("
    " suite_id TEXT NOT NULL REFERENCES test_suites(id) ON DELETE CASCADE,"
    " case_id TEXT NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,"
    " order_no INTEGER NOT NULL DEFAULT 0,"
    " PRIMARY KEY(suite_id, case_id))",
    "CREATE INDEX idx_suite_cases_order ON suite_cases(suite_id, order_no)",
)


def _v10_test_suites(conn: sqlite3.Connection) -> None:
    """M-002 / F-106: additive v9→v10 step for TestSuite storage.

    Runs inside ``migrate()``'s ``BEGIN IMMEDIATE`` transaction: a failure rolls
    back every v10 object and leaves ``user_version`` at 9. No inner BEGIN (the
    caller owns it, same as v8).
    """
    for statement in _V10_DDL:
        conn.execute(statement)


_LADDER: dict[int, Callable[[sqlite3.Connection], None]] = {
    1: _v1_task_steps,
    2: _v2_site_model,
    3: _v3_account_data,
    4: _v4_campaigns,
    5: _v5_plugin_audit,
    6: _v6_app_settings,
    7: _v7_targets_and_p7_tables,
    8: _v8_usage_and_scorecards,
    9: _v9_project_memory,
    10: _v10_test_suites,
}


def current_version(conn: sqlite3.Connection) -> int:
    """The database's ``user_version`` (0 for a pre-ladder database)."""
    row = conn.execute("PRAGMA user_version").fetchone()
    return int(row[0]) if row is not None else 0


def migrate(conn: sqlite3.Connection) -> int:
    """Run every pending step in order; returns the version reached.

    Each step is one explicit transaction (DR-4): a raise rolls the DDL and the
    version bump back together, so the retry starts from the last good version.
    The caller's connection must be idle — a step cannot own a transaction the
    caller already opened.
    """
    if conn.in_transaction:
        raise RuntimeError("migrate() requires an idle connection; commit or roll back first")
    version = current_version(conn)
    if version > SCHEMA_VERSION:
        raise RuntimeError(
            f"database schema v{version} is newer than this build (v{SCHEMA_VERSION})"
        )
    while version < SCHEMA_VERSION:
        target = version + 1
        step = _LADDER.get(target)
        if step is None:  # unreachable while the ladder is contiguous
            raise RuntimeError(f"no migration registered for v{target}")
        # BEGIN IMMEDIATE makes the DDL transactional: without it sqlite3's
        # legacy control autocommits each CREATE and a failed step strands it.
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            # PRAGMA cannot take a bound parameter; target is our own int.
            conn.execute(f"PRAGMA user_version = {target}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        version = target
    return version
