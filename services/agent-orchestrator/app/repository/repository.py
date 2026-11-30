"""Repository layer: validate → submit to the single-writer queue → SQLite.

Reads run on the caller's connection and are never queued; writes are one
transaction per artifact, executed by the queue's single writer thread on this
repository's connection (§13, design-plan:11). ValidationError/IntegrityError
leave the database untouched (AC-10, AC-14); a duplicate save rolls back whole.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Optional, Sequence

from app.repository.queue import SingleWriterQueue
from app.schemas.sop_models import SopArtifact


@dataclass(frozen=True)
class SaveSummary:
    project_id: str
    stories: int
    scenarios: int
    cases: int


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_STORY_KEYS: tuple[str, ...] = (
    "id", "project_id", "code", "title", "description", "source_doc_id", "created_at")
_SCENARIO_KEYS: tuple[str, ...] = (
    "id", "story_id", "code", "title", "description", "created_at")
_CASE_KEYS: tuple[str, ...] = (
    "id", "scenario_id", "code", "title", "objective", "test_type", "priority",
    "binding_status", "review_flag", "payload_json", "script_path",
    "last_run_status", "heal_confidence", "updated_at")


class Repository:
    """CRUD + FTS5 search over one SQLite connection (WAL readers never queued)."""

    def __init__(
        self, connection: sqlite3.Connection, queue: Optional[SingleWriterQueue] = None
    ) -> None:
        self._conn = connection
        self._queue = queue if queue is not None else SingleWriterQueue()

    # -- writes (queued, one transaction per op) ---------------------------

    def save_artifact(self, artifact: SopArtifact) -> SaveSummary:
        """Validate, then queue ONE transactional write of the whole tree."""
        if not isinstance(artifact, SopArtifact):
            raise TypeError(f"expected SopArtifact, got {type(artifact).__name__}")
        return self._queue.submit(self._save_tree, artifact)

    def _save_tree(self, artifact: SopArtifact) -> SaveSummary:
        conn = self._conn
        now = _utcnow()
        n_stories = n_scenarios = n_cases = 0
        try:
            for story in artifact.stories:
                conn.execute(
                    "INSERT INTO test_stories (id, project_id, code, title,"
                    " description, source_doc_id, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (story.story_id, artifact.project_id, story.story_id, story.title,
                     story.description, story.source_doc_id, now),
                )
                n_stories += 1
                for scenario in story.scenarios:
                    conn.execute(
                        "INSERT INTO test_scenarios (id, story_id, code, title,"
                        " description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (scenario.scenario_id, story.story_id, scenario.scenario_id,
                         scenario.title, scenario.description, now),
                    )
                    n_scenarios += 1
                    for case in scenario.test_cases:
                        # §11 GĐ1: everything arrives UNBOUND — the DB projection
                        # overrides whatever the payload said (AC-13).
                        payload = case.model_dump(mode="json")
                        payload["binding_status"] = "UNBOUND"
                        conn.execute(
                            "INSERT INTO test_cases (id, scenario_id, code, title,"
                            " objective, test_type, priority, binding_status,"
                            " review_flag, payload_json, script_path, updated_at)"
                            " VALUES (?, ?, ?, ?, ?, ?, ?, 'UNBOUND', ?, ?, ?, ?)",
                            (case.case_id, scenario.scenario_id, case.case_id,
                             case.title, case.objective, case.test_type, case.priority,
                             case.review_flag,
                             json.dumps(payload, ensure_ascii=False),
                             case.script_path, now),
                        )
                        n_cases += 1
        except Exception:
            conn.rollback()  # one transaction per batch: nothing partial (AC-3)
            raise
        conn.commit()
        return SaveSummary(project_id=artifact.project_id, stories=n_stories,
                           scenarios=n_scenarios, cases=n_cases)

    def add_document_chunks(
        self, doc: Mapping[str, Any], chunks: Sequence[Mapping[str, Any]]
    ) -> None:
        """Queued write: document + chunks + ordinary FTS5 rows, never
        rebuild/optimize (AC-2, design-plan:24)."""
        self._queue.submit(self._add_chunks_tx, doc, chunks)

    def _add_chunks_tx(
        self, doc: Mapping[str, Any], chunks: Sequence[Mapping[str, Any]]
    ) -> None:
        conn = self._conn
        now = _utcnow()
        try:
            conn.execute(
                "INSERT INTO source_documents (id, project_id, title, source_type,"
                " file_path, checksum_sha256, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (doc["id"], doc["project_id"], doc["title"], doc["source_type"],
                 doc.get("file_path"), doc.get("checksum_sha256"), doc.get("created_at", now)),
            )
            for chunk in chunks:
                conn.execute(
                    "INSERT INTO document_chunks (id, doc_id, project_id,"
                    " section_path, content, token_estimate) VALUES (?, ?, ?, ?, ?, ?)",
                    (chunk["id"], doc["id"], doc["project_id"],
                     chunk.get("section_path"), chunk["content"],
                     chunk.get("token_estimate", 0)),
                )
                conn.execute(
                    "INSERT INTO document_chunks_fts (chunk_id, project_id,"
                    " section_path, content) VALUES (?, ?, ?, ?)",
                    (chunk["id"], doc["project_id"],
                     chunk.get("section_path"), chunk["content"]),
                )
        except Exception:
            conn.rollback()
            raise
        conn.commit()

    def load_tree(self, project_id: str) -> dict[str, Any]:
        """Reconstruct the Story → Scenario → TestCase hierarchy (AC-18)."""
        conn = self._conn
        stories: list[dict[str, Any]] = []
        for srow in conn.execute(
            "SELECT id, project_id, code, title, description, source_doc_id,"
            " created_at FROM test_stories WHERE project_id = ? ORDER BY rowid",
            (project_id,),
        ):
            story: dict[str, Any] = dict(zip(_STORY_KEYS, srow))
            story["scenarios"] = []
            for scrow in conn.execute(
                "SELECT id, story_id, code, title, description, created_at"
                " FROM test_scenarios WHERE story_id = ? ORDER BY rowid",
                (srow[0],),
            ):
                scenario: dict[str, Any] = dict(zip(_SCENARIO_KEYS, scrow))
                scenario["cases"] = []
                for crow in conn.execute(
                    "SELECT id, scenario_id, code, title, objective, test_type,"
                    " priority, binding_status, review_flag, payload_json,"
                    " script_path, last_run_status, heal_confidence, updated_at"
                    " FROM test_cases WHERE scenario_id = ? ORDER BY rowid",
                    (scrow[0],),
                ):
                    scenario["cases"].append(dict(zip(_CASE_KEYS, crow)))
                story["scenarios"].append(scenario)
            stories.append(story)
        return {"project_id": project_id, "stories": stories}

    def search_chunks(
        self, project_id: str, query: str, limit: int = 10
    ) -> list[dict[str, Any]]:
        """FTS5 MATCH + bm25 rank, diacritic-folded, scoped to one project (AC-17)."""
        rows = self._conn.execute(
            "SELECT chunk_id, content, section_path, bm25(document_chunks_fts) AS rank"
            " FROM document_chunks_fts"
            " WHERE document_chunks_fts MATCH ? AND project_id = ?"
            " ORDER BY rank LIMIT ?",
            (query, project_id, limit),
        ).fetchall()
        return [
            {"chunk_id": r[0], "content": r[1], "section_path": r[2], "rank": r[3]}
            for r in rows
        ]

    def close(self) -> None:
        self._queue.close()
