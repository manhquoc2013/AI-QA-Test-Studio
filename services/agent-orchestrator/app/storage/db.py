"""SQLite storage for M-002 Core Storage — WAL connections + §4.1 schema (F-006)."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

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


def open_connection(path: PathLike) -> sqlite3.Connection:
    """Open a connection with the §4.1 PRAGMAs applied on every connect.

    check_same_thread=False: the single-writer queue executes write operations
    on its own thread over the caller-created connection (§13, design-plan:11).
    """
    conn = sqlite3.connect(path, check_same_thread=False)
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
    conn.commit()


init_schema = initialize_schema  # design-plan contract name
open = open_connection  # design-plan contract name
