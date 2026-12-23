"""Repository layer: validate → submit to the single-writer queue → SQLite.

Reads run on the caller's connection and are never queued; writes are one
transaction per artifact, executed by the queue's single writer thread on this
repository's connection (§13, design-plan:11). ValidationError/IntegrityError
leave the database untouched (AC-10, AC-14); a duplicate save rolls back whole.
"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Optional, Sequence

from app.agents.recurrent_healer import ENVELOPE_PREFIX, KINDS as REPEAT_PATCH_KINDS
from app.campaigns.verdict import VERDICTS
from app.repository.fts import quote_match_query
from app.repository.queue import SingleWriterQueue
from app.schemas.sop_models import SopArtifact

_LOGGER = logging.getLogger(__name__)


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

# M-006/F-021 closed sets. Both tables shipped with M-002 F-006 (storage/db.py):
# every method added below is additive-only, 0 DDL (design D3, one-way door).
HEALING_LOOP_TIERS: tuple[str, ...] = ("RUN_LOOP_065", "PERSIST_DIFF_085")
HEALING_APPROVAL_STATUSES: tuple[str, ...] = ("PENDING_APPROVAL", "APPLIED", "REJECTED")
PENDING_APPROVAL = "PENDING_APPROVAL"
CASE_BINDING_STATUSES: tuple[str, ...] = ("UNBOUND", "BOUND")

_HEALING_SELECT: str = (
    "id, run_id, case_id, confidence, loop_tier, old_selector,"
    " new_selector, unified_diff, approval_status, created_at"
)
_RUN_SELECT: str = (
    "id, project_id, case_id, runner_type, status, exit_code,"
    " duration_ms, summary_text, evidence_dir, created_at"
)
_HEALING_KEYS: tuple[str, ...] = (
    "patch_id", "run_id", "case_id", "confidence", "loop_tier", "old_selector",
    "new_selector", "unified_diff", "approval_status", "created_at")
# M-013/F-119 — recurrent healing rides the existing healing_patches columns
# (OD-2, 0 DDL): new_selector = ENVELOPE_PREFIX + canonical JSON envelope.
_REPEAT_STEP_TARGET = re.compile(r"step:[0-9]+")
_REPEAT_DATA_TARGET_PREFIX = "test_data:"
_RUN_KEYS: tuple[str, ...] = (
    "run_id", "project_id", "case_id", "runner_type", "status", "exit_code",
    "duration_ms", "summary_text", "evidence_dir", "created_at")

# M-013/F-052 — campaign lifecycle over the v3 schema (storage.db
# ensure_campaign_schema). Additive-only: the legacy _RUN_SELECT stays the M-006
# shape; campaign-aware reads use _RUN_SELECT_V2 on top of the five new columns.
BUILD_IDENTITIES: tuple[str, ...] = ("git", "caller_supplied", "unresolved")
CAMPAIGN_STATUSES: tuple[str, ...] = ("designed", "running", "completed", "cancelled")
_CAMPAIGN_SELECT: str = (
    "id, project_id, build_identity, build_sha, case_set_hash, status,"
    " started_at, ended_at, created_at"
)
_CAMPAIGN_KEYS: tuple[str, ...] = (
    "campaign_id", "project_id", "build_identity", "build_sha", "case_set_hash",
    "status", "started_at", "ended_at", "created_at")
_RUN_SELECT_V2: str = _RUN_SELECT + ", campaign_id, build_sha, verdict, check_results_json"
_RUN_KEYS_V2: tuple[str, ...] = _RUN_KEYS + (
    "campaign_id", "build_sha", "verdict", "check_results_json")

# M-008/F-027 — project lifecycle over the M-002 `projects` table (0 DDL), and
# F-028 — task_steps, the checkpoint table migrated in by storage/migrations.py v1.
_PROJECT_SELECT: str = (
    "id, name, target_url, target_framework, workspace_path, created_at,"
    " updated_at, evidence_root_dir"
)
_PROJECT_KEYS: tuple[str, ...] = (
    "project_id", "name", "target_url", "target_framework", "workspace_path",
    "created_at", "updated_at", "evidence_root_dir")
PROJECT_MUTABLE_FIELDS: tuple[str, ...] = (
    "name", "target_url", "target_framework", "workspace_path", "evidence_root_dir")
_TASK_STEP_SELECT: str = (
    "run_id, step_index, step_name, state, attempt, checkpoint, updated_at"
)
_TASK_STEP_KEYS: tuple[str, ...] = (
    "run_id", "step_index", "step_name", "state", "attempt", "checkpoint", "updated_at")
TASK_STEP_STATES: tuple[str, ...] = ("PENDING", "RUNNING", "DONE", "FAILED", "CANCELLED")

# M-002/F-106 — TestSuite storage (schema v10, migrations.py step 10). Suite
# writes go through the single-writer queue; reads use ``self._conn`` directly.
_SUITE_SELECT: str = (
    "id, project_id, name, description, criteria_json, created_at, updated_at"
)
_SUITE_KEYS: tuple[str, ...] = (
    "id", "project_id", "name", "description", "criteria_json", "created_at",
    "updated_at",
)
_SUITE_CASE_KEYS: tuple[str, ...] = ("suite_id", "case_id", "order_no")
_SUITE_MUTABLE_FIELDS: tuple[str, ...] = ("name", "description", "criteria_json")


# M-032/F-108 — typed refusals for the additive batch membership write
# (``add_suite_cases``). Existing single-row methods keep their KeyError /
# ValueError / sqlite3.IntegrityError contract (F-106 tests pin it).
class SuiteNotFoundError(LookupError):
    """Suite is unknown or not owned by the caller's project."""


class SuiteCaseAlreadyMemberError(ValueError):
    """At least one case id is already a member of the suite."""


class SuiteCaseNotInProjectError(ValueError):
    """At least one case id is unknown or belongs to another project."""


def is_unique_conflict(exc: BaseException) -> bool:
    """True when ``exc`` is a SQLite UNIQUE-constraint violation."""
    return isinstance(exc, sqlite3.IntegrityError) and "UNIQUE" in str(exc).upper()


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex}"


def _row(keys: Sequence[str], row: Optional[sqlite3.Row]) -> dict[str, Any]:
    if row is None:
        return {}
    return {key: row[index] for index, key in enumerate(keys)}


def _score(value: Any, label: str = "confidence") -> float:
    """Validate a [0, 1] score — the same bound ``self_healing.tier_for`` enforces."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a number within [0, 1], got {value!r}")
    if not 0.0 <= float(value) <= 1.0:
        raise ValueError(f"{label} must be within [0, 1], got {value!r}")
    return float(value)


def _encode_repeat_envelope(
    patch_kind: str, signature: str, evidence_refs: list[Any]
) -> str:
    """Canonical ``repeat:v1:`` envelope stored in ``healing_patches.new_selector``."""
    payload = json.dumps(
        {"kind": patch_kind, "signature": signature, "evidence_refs": evidence_refs},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return ENVELOPE_PREFIX + payload


def _decode_healing_patch(row: Mapping[str, Any]) -> dict[str, Any]:
    """Add the four repeat-healing keys to a row carrying the ``repeat:v1:`` envelope.

    Legacy rows (no envelope prefix, or an unreadable one) come back as exactly
    the ``_HEALING_KEYS`` dict — the 10-key shape is never widened.
    """
    decoded = dict(row)
    selector = decoded.get("new_selector")
    if not isinstance(selector, str) or not selector.startswith(ENVELOPE_PREFIX):
        return decoded
    try:
        envelope = json.loads(selector[len(ENVELOPE_PREFIX):])
    except (TypeError, ValueError):
        return decoded
    if not isinstance(envelope, Mapping):
        return decoded
    kind = envelope.get("kind")
    signature = envelope.get("signature")
    evidence_refs = envelope.get("evidence_refs")
    if (
        kind not in REPEAT_PATCH_KINDS
        or not isinstance(signature, str)
        or not isinstance(evidence_refs, list)
    ):
        return decoded
    decoded["patch_kind"] = kind
    decoded["target"] = decoded.get("old_selector")
    decoded["failure_signature"] = signature
    decoded["evidence_refs"] = evidence_refs
    return decoded


def _project_name(value: Any) -> str:
    """A project name is a non-empty string; surrounding blanks are trimmed."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"project name must be a non-empty string, got {value!r}")
    return value.strip()


def _project_id(value: Optional[str]) -> str:
    """Caller-supplied id is kept verbatim; default is ``P-<uuid4 hex>``."""
    if value is None:
        return _new_id("P")
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"project id must be a trimmed non-empty string, got {value!r}")
    return value


def _optional_text(value: Any, label: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string or None, got {value!r}")
    return value


def _task_state(state: Any) -> str:
    if state not in TASK_STEP_STATES:
        raise ValueError(f"task step state must be one of {TASK_STEP_STATES}, got {state!r}")
    return str(state)


def _verdict(value: Any) -> str:
    if value not in VERDICTS:
        raise ValueError(f"verdict must be one of {VERDICTS}, got {value!r}")
    return str(value)


def _checkpoint_text(checkpoint: Any) -> Optional[str]:
    """Checkpoints are stored as JSON text (sorted keys → stable bytes)."""
    if checkpoint is None or isinstance(checkpoint, str):
        return checkpoint
    return json.dumps(checkpoint, sort_keys=True, ensure_ascii=False)


def _suite_name(value: Any) -> str:
    """A suite name is a non-empty string; surrounding blanks are trimmed."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"suite name must be a non-empty string, got {value!r}")
    return value.strip()


def _suite_details(description: Any, criteria_json: Any) -> tuple[Optional[str], str]:
    """Validate the optional suite columns; criteria is stored as canonical JSON."""
    if description is not None and not isinstance(description, str):
        raise ValueError(f"suite description must be a string or None, got {description!r}")
    if criteria_json is None:
        criteria: dict[str, Any] = {}
    elif isinstance(criteria_json, Mapping):
        criteria = dict(criteria_json)
    else:
        raise ValueError(
            f"criteria_json must be a JSON object (Mapping) or None, got {criteria_json!r}"
        )
    try:
        return description, json.dumps(criteria, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"criteria_json is not JSON-serialisable: {exc}") from exc


def _suite_row(row: Optional[sqlite3.Row]) -> dict[str, Any]:
    """Suite row dict with ``criteria_json`` decoded back into a JSON object."""
    if row is None:
        return {}
    suite = _row(_SUITE_KEYS, row)
    raw = suite.get("criteria_json")
    try:
        decoded = json.loads(raw) if isinstance(raw, str) and raw else {}
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"suite {suite.get('id')!r} has corrupt criteria_json: {exc}"
        ) from exc
    if not isinstance(decoded, dict):
        raise ValueError(
            f"suite {suite.get('id')!r} criteria_json is not a JSON object"
        )
    suite["criteria_json"] = decoded
    return suite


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
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO test_stories (id, project_id, code, title,"
                    " description, source_doc_id, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (story.story_id, artifact.project_id, story.story_id, story.title,
                     story.description, story.source_doc_id, now),
                )
                n_stories += cursor.rowcount
                for scenario in story.scenarios:
                    cursor = conn.execute(
                        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title,"
                        " description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (scenario.scenario_id, story.story_id, scenario.scenario_id,
                         scenario.title, scenario.description, now),
                    )
                    n_scenarios += cursor.rowcount
                    for case in scenario.test_cases:
                        # §11 GĐ1: everything arrives UNBOUND — the DB projection
                        # overrides whatever the payload said (AC-13).
                        payload = case.model_dump(mode="json")
                        payload["binding_status"] = "UNBOUND"
                        cursor = conn.execute(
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
                        n_cases += cursor.rowcount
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

    def list_project_test_cases(self, project_id: str) -> list[dict[str, Any]]:
        """Every case of one project, flat and in tree order (M-020/F-071 read).

        Read-only and never queued. Same columns and order as the ``cases``
        lists inside :meth:`load_tree`, so a client that switches from the tree
        to this list sees identical rows; ``payload_json`` stays the stored
        text — decoding a payload belongs to the reader, not here.
        """
        rows = self._conn.execute(
            "SELECT c.id, c.scenario_id, c.code, c.title, c.objective, c.test_type,"
            " c.priority, c.binding_status, c.review_flag, c.payload_json,"
            " c.script_path, c.last_run_status, c.heal_confidence, c.updated_at"
            " FROM test_cases c"
            " JOIN test_scenarios s ON s.id = c.scenario_id"
            " JOIN test_stories t ON t.id = s.story_id"
            " WHERE t.project_id = ? ORDER BY t.rowid, s.rowid, c.rowid",
            (project_id,),
        ).fetchall()
        return [dict(zip(_CASE_KEYS, row)) for row in rows]

    def search_chunks(
        self, project_id: str, query: str, limit: int = 10
    ) -> list[dict[str, Any]]:
        """FTS5 MATCH + bm25 rank, diacritic-folded, scoped to one project (AC-17)."""
        match = quote_match_query(query)
        if not match:
            return []
        # quote_match_query quotes every token, so caller text cannot produce a
        # malformed MATCH; let real index/schema faults surface instead of [].
        rows = self._conn.execute(
            "SELECT chunk_id, content, section_path, bm25(document_chunks_fts) AS rank"
            " FROM document_chunks_fts"
            " WHERE document_chunks_fts MATCH ? AND project_id = ?"
            " ORDER BY rank LIMIT ?",
            (match, project_id, limit),
        ).fetchall()
        return [
            {"chunk_id": r[0], "content": r[1], "section_path": r[2], "rank": r[3]}
            for r in rows
        ]

    # -- M-006/F-021: healing patches, execution runs, case run state ---------
    # Writes go through the single-writer queue (one transaction per call);
    # reads stay on the caller's connection and are never queued (§13).

    def insert_healing_patch(
        self,
        *,
        run_id: str,
        case_id: str,
        confidence: float,
        loop_tier: str,
        old_selector: Optional[str],
        new_selector: Optional[str],
        unified_diff: str,
        patch_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Persist one healing patch, ALWAYS as ``PENDING_APPROVAL`` (D4, AC-20).

        No parameter can insert an approved patch: M-006 does not auto-apply, so
        every patch reaches a human through ``set_healing_patch_status``.
        ``ValueError`` on a confidence outside [0, 1], an empty diff or a tier
        outside :data:`HEALING_LOOP_TIERS`; the ``execution_runs``/``test_cases``
        foreign keys stay enforced by SQLite (``foreign_keys=ON``).
        """
        # ``self_healing.HealingTier`` is a str-Enum: unwrap it so both the enum
        # and its plain string value are accepted at the seam.
        tier = str(getattr(loop_tier, "value", loop_tier))
        if tier not in HEALING_LOOP_TIERS:
            raise ValueError(f"loop_tier must be one of {HEALING_LOOP_TIERS}, got {loop_tier!r}")
        score = _score(confidence)
        if not str(unified_diff or "").strip():
            raise ValueError("unified_diff must not be empty")
        target = patch_id or _new_id("HP")
        return self._queue.submit(
            self._insert_healing_patch_tx, target, run_id, case_id, score, tier,
            old_selector, new_selector, unified_diff, project_id,
        )

    def _insert_healing_patch_tx(
        self, patch_id: str, run_id: str, case_id: str, confidence: float, loop_tier: str,
        old_selector: Optional[str], new_selector: Optional[str], unified_diff: str,
        project_id: Optional[str] = None,
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            # F-3/F-7: resolve the run's project (and whether it is a campaign
            # run) and enforce ownership. For a campaign run the keyword is
            # required — omitting it may never skip the guard; it stays optional
            # only for a legacy M-006 run with no campaign_id.
            owner = conn.execute(
                "SELECT project_id, campaign_id FROM execution_runs WHERE id = ?", (run_id,)
            ).fetchone()
            if owner is None:
                raise KeyError(f"unknown run_id {run_id!r}")
            if project_id is None:
                if owner[1] is not None:
                    raise ValueError(
                        f"insert_healing_patch requires project_id for campaign run {run_id!r}"
                    )
            elif owner[0] != project_id:
                raise ValueError(f"run {run_id!r} belongs to another project")
            conn.execute(
                f"INSERT INTO healing_patches ({_HEALING_SELECT})"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (patch_id, run_id, case_id, confidence, loop_tier, old_selector,
                 new_selector, unified_diff, PENDING_APPROVAL, _utcnow()),
            )
            row = conn.execute(
                f"SELECT {_HEALING_SELECT} FROM healing_patches WHERE id = ?", (patch_id,)
            ).fetchone()
        except Exception:
            conn.rollback()  # one transaction per patch: nothing partial is left
            raise
        conn.commit()
        return _row(_HEALING_KEYS, row)

    def list_healing_patches(
        self,
        *,
        run_id: Optional[str] = None,
        case_id: Optional[str] = None,
        approval_status: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Read healing patches, filtered by any combination of the three keys."""
        clauses: list[str] = []
        params: list[Any] = []
        if approval_status is not None:
            status = str(approval_status)
            if status not in HEALING_APPROVAL_STATUSES:
                raise ValueError(
                    f"approval_status must be one of {HEALING_APPROVAL_STATUSES},"
                    f" got {approval_status!r}"
                )
            clauses.append("approval_status = ?")
            params.append(status)
        if run_id is not None:
            clauses.append("run_id = ?")
            params.append(str(run_id))
        if case_id is not None:
            clauses.append("case_id = ?")
            params.append(str(case_id))
        sql = f"SELECT {_HEALING_SELECT} FROM healing_patches"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY created_at, id"
        rows = self._conn.execute(sql, tuple(params)).fetchall()
        return [_decode_healing_patch(_row(_HEALING_KEYS, row)) for row in rows]

    def set_healing_patch_status(self, patch_id: str, status: str) -> dict[str, Any]:
        """Move one patch between approval states; nothing is applied implicitly.

        ``KeyError`` on an unknown ``patch_id``: the transaction rolls back, so the
        stored row keeps the status it already had.
        """
        target = str(getattr(status, "value", status))
        if target not in HEALING_APPROVAL_STATUSES:
            raise ValueError(
                f"status must be one of {HEALING_APPROVAL_STATUSES}, got {status!r}"
            )
        return self._queue.submit(self._set_healing_patch_status_tx, patch_id, target)

    def _set_healing_patch_status_tx(self, patch_id: str, status: str) -> dict[str, Any]:
        conn = self._conn
        try:
            cursor = conn.execute(
                "UPDATE healing_patches SET approval_status = ? WHERE id = ?",
                (status, patch_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"unknown patch_id {patch_id!r}")
            row = conn.execute(
                f"SELECT {_HEALING_SELECT} FROM healing_patches WHERE id = ?", (patch_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _decode_healing_patch(_row(_HEALING_KEYS, row))

    def latest_case_runs(self, project_id: str) -> dict[str, dict[str, Any]]:
        """Newest execution run per case of one project (read, never queued).

        One query ordered ``created_at DESC, rowid DESC`` — the same order as
        :meth:`list_case_runs` — so the first row seen per ``case_id`` is the
        latest run (a same-timestamp tie is broken by the later ``rowid``).
        Keys: ``run_id, status, verdict, evidence_dir, created_at``.
        """
        rows = self._conn.execute(
            "SELECT id, case_id, status, verdict, evidence_dir, created_at"
            " FROM execution_runs WHERE project_id = ?"
            " ORDER BY created_at DESC, rowid DESC",
            (project_id,),
        ).fetchall()
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            case_id = row[1]
            if case_id is None:
                continue
            key = str(case_id)
            if key in latest:
                continue
            latest[key] = {
                "run_id": row[0],
                "status": row[2],
                "verdict": row[3],
                "evidence_dir": row[4],
                "created_at": row[5],
            }
        return latest

    def list_case_runs(
        self, project_id: str, case_id: str, limit: int = 3
    ) -> list[dict[str, Any]]:
        """Latest ``limit`` execution runs of one case, returned oldest→newest.

        Read on the caller's connection (never queued); rows keep the
        ``_RUN_KEYS_V2`` shape so ``verdict`` / ``campaign_id`` are present.
        """
        size = int(limit)
        if size < 1:
            return []
        rows = self._conn.execute(
            f"SELECT {_RUN_SELECT_V2} FROM execution_runs"
            " WHERE project_id = ? AND case_id = ?"
            " ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (project_id, case_id, size),
        ).fetchall()
        return [_row(_RUN_KEYS_V2, row) for row in reversed(rows)]

    def insert_repeat_healing_patch(
        self,
        *,
        run_id: str,
        case_id: str,
        confidence: float,
        patch_kind: str,
        target: str,
        failure_signature: str,
        evidence_refs: Sequence[Mapping[str, Any]],
        unified_diff: str,
        project_id: Optional[str] = None,
        patch_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Persist one F-119 recurrent proposal as PENDING_APPROVAL (0 DDL).

        The proposal rides the existing ``healing_patches`` columns inside the
        ``repeat:v1:`` envelope. It is idempotent per case: an existing
        ``PENDING_APPROVAL`` row with the same ``(patch_kind, failure_signature)``
        comes back with ``deduplicated=True`` and nothing is written.
        """
        kind = str(getattr(patch_kind, "value", patch_kind))
        if kind not in REPEAT_PATCH_KINDS:
            raise ValueError(
                f"patch_kind must be one of {REPEAT_PATCH_KINDS}, got {patch_kind!r}"
            )
        name = target if isinstance(target, str) else ""
        if kind == "logic":
            target_ok = _REPEAT_STEP_TARGET.fullmatch(name) is not None
        else:
            target_ok = name.startswith(_REPEAT_DATA_TARGET_PREFIX) and bool(
                name[len(_REPEAT_DATA_TARGET_PREFIX):].strip()
            )
        if not target_ok:
            raise ValueError(f"repeat patch target is not valid for {kind}: {target!r}")
        signature = failure_signature if isinstance(failure_signature, str) else ""
        signature = signature.strip()
        if not signature:
            raise ValueError("failure_signature must not be empty")
        if not isinstance(evidence_refs, (list, tuple)):
            raise ValueError("evidence_refs must be a list of evidence references")
        refs = list(evidence_refs)
        score = _score(confidence)
        diff = unified_diff if isinstance(unified_diff, str) else ""
        if not diff.strip():
            raise ValueError("unified_diff must not be empty")
        envelope = _encode_repeat_envelope(kind, signature, refs)
        new_id = patch_id or _new_id("HP")
        return self._queue.submit(
            self._insert_repeat_healing_patch_tx,
            new_id, run_id, case_id, score, kind, name, signature, refs,
            envelope, diff, project_id,
        )

    def _insert_repeat_healing_patch_tx(
        self,
        patch_id: str,
        run_id: str,
        case_id: str,
        confidence: float,
        patch_kind: str,
        target: str,
        signature: str,
        refs: list[Any],
        envelope: str,
        unified_diff: str,
        project_id: Optional[str] = None,
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            owner = conn.execute(
                "SELECT project_id, campaign_id, case_id FROM execution_runs WHERE id = ?",
                (run_id,),
            ).fetchone()
            if owner is None:
                raise KeyError(f"unknown run_id {run_id!r}")
            if owner[2] is not None and owner[2] != case_id:
                raise ValueError(f"run {run_id!r} belongs to another case")
            if project_id is None:
                if owner[1] is not None:
                    raise ValueError(
                        f"insert_repeat_healing_patch requires project_id for campaign run {run_id!r}"
                    )
            elif owner[0] != project_id:
                raise ValueError(f"run {run_id!r} belongs to another project")
            existing = conn.execute(
                f"SELECT {_HEALING_SELECT} FROM healing_patches"
                " WHERE case_id = ? AND approval_status = ?",
                (case_id, PENDING_APPROVAL),
            ).fetchall()
            for row in existing:
                candidate = _decode_healing_patch(_row(_HEALING_KEYS, row))
                if candidate.get("patch_kind") == patch_kind and (
                    candidate.get("failure_signature") == signature
                ):
                    conn.rollback()  # read-only dedupe hit: nothing to commit
                    return {**candidate, "deduplicated": True}
            conn.execute(
                f"INSERT INTO healing_patches ({_HEALING_SELECT})"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (patch_id, run_id, case_id, confidence, "PERSIST_DIFF_085", target,
                 envelope, unified_diff, PENDING_APPROVAL, _utcnow()),
            )
            row = conn.execute(
                f"SELECT {_HEALING_SELECT} FROM healing_patches WHERE id = ?", (patch_id,)
            ).fetchone()
            stored = _decode_healing_patch(_row(_HEALING_KEYS, row))
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return {**stored, "deduplicated": False}

    def record_execution_run(
        self,
        *,
        run_id: str,
        project_id: str,
        case_id: Optional[str] = None,
        runner_type: str,
        status: str,
        exit_code: Optional[int] = None,
        duration_ms: Optional[int] = None,
        summary_text: Optional[str] = None,
        evidence_dir: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert one execution run — the parent row every healing patch points at."""
        return self._queue.submit(
            self._record_execution_run_tx, run_id, project_id, case_id, runner_type,
            status, exit_code, duration_ms, summary_text, evidence_dir,
        )

    def _record_execution_run_tx(
        self, run_id: str, project_id: str, case_id: Optional[str], runner_type: str,
        status: str, exit_code: Optional[int], duration_ms: Optional[int],
        summary_text: Optional[str], evidence_dir: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            conn.execute(
                f"INSERT INTO execution_runs ({_RUN_SELECT})"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, project_id, case_id, runner_type, status, exit_code, duration_ms,
                 summary_text, evidence_dir, _utcnow()),
            )
            row = conn.execute(
                f"SELECT {_RUN_SELECT} FROM execution_runs WHERE id = ?", (run_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_RUN_KEYS, row)

    def get_execution_run(self, run_id: str) -> dict[str, Any]:
        """One run, or ``{}`` when the id is unknown (read, never queued).

        Campaign-aware shape (v2 columns included), so a caller can read the
        authoritative ``verdict`` without a second query.
        """
        row = self._conn.execute(
            f"SELECT {_RUN_SELECT_V2} FROM execution_runs WHERE id = ?", (run_id,)
        ).fetchone()
        return _row(_RUN_KEYS_V2, row)

    # -- M-013/F-052: campaigns -------------------------------------------------
    # Every write goes through the single-writer queue (one transaction); each
    # method resolves project_id from the campaign row rather than trusting a
    # caller-supplied tenant key (F-3).

    def create_campaign(
        self,
        *,
        project_id: str,
        build_identity: str,
        build_sha: Optional[str],
        case_set_hash: str,
        case_ids: Sequence[str],
        status: str = "designed",
        campaign_id: Optional[str] = None,
        created_at: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert a campaign and its pinned case set in one transaction."""
        if build_identity not in BUILD_IDENTITIES:
            raise ValueError(
                f"build_identity must be one of {BUILD_IDENTITIES}, got {build_identity!r}"
            )
        if status not in CAMPAIGN_STATUSES:
            raise ValueError(f"status must be one of {CAMPAIGN_STATUSES}, got {status!r}")
        ids = tuple(str(case) for case in case_ids)
        if not ids:
            raise ValueError("a campaign pins at least one case")
        if len(set(ids)) != len(ids):
            raise ValueError("case_ids must be unique")
        target = campaign_id or _new_id("CMP")
        return self._queue.submit(
            self._create_campaign_tx, target, project_id, build_identity, build_sha,
            case_set_hash, ids, status, created_at or _utcnow(),
        )

    def _create_campaign_tx(
        self, campaign_id: str, project_id: str, build_identity: str,
        build_sha: Optional[str], case_set_hash: str, case_ids: tuple[str, ...],
        status: str, created_at: str,
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            conn.execute(
                "INSERT INTO campaigns (id, project_id, build_identity, build_sha,"
                " case_set_hash, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (campaign_id, project_id, build_identity, build_sha, case_set_hash,
                 status, created_at),
            )
            conn.executemany(
                "INSERT INTO campaign_cases (campaign_id, case_id) VALUES (?, ?)",
                [(campaign_id, case_id) for case_id in case_ids],
            )
            row = conn.execute(
                f"SELECT {_CAMPAIGN_SELECT} FROM campaigns WHERE id = ?", (campaign_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_CAMPAIGN_KEYS, row)

    def get_campaign(self, project_id: Optional[str], campaign_id: str) -> dict[str, Any]:
        """One campaign; resolves the tenant and enforces it when supplied.

        ``KeyError`` for an unknown id or a campaign owned by another project.
        """
        row = self._conn.execute(
            f"SELECT {_CAMPAIGN_SELECT} FROM campaigns WHERE id = ?", (campaign_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown campaign_id {campaign_id!r}")
        campaign = _row(_CAMPAIGN_KEYS, row)
        if project_id is not None and campaign["project_id"] != project_id:
            raise KeyError(f"campaign {campaign_id!r} belongs to another project")
        return campaign

    def list_campaign_case_ids(self, campaign_id: str) -> list[str]:
        """The campaign's pinned case set (read, never queued)."""
        rows = self._conn.execute(
            "SELECT case_id FROM campaign_cases WHERE campaign_id = ? ORDER BY case_id",
            (campaign_id,),
        ).fetchall()
        return [row[0] for row in rows]

    def update_campaign_status(
        self,
        campaign_id: str,
        status: str,
        *,
        project_id: Optional[str] = None,
        started_at: Optional[str] = None,
        ended_at: Optional[str] = None,
    ) -> dict[str, Any]:
        if status not in CAMPAIGN_STATUSES:
            raise ValueError(f"status must be one of {CAMPAIGN_STATUSES}, got {status!r}")
        return self._queue.submit(
            self._update_campaign_status_tx, campaign_id, status, project_id,
            started_at, ended_at,
        )

    def _update_campaign_status_tx(
        self, campaign_id: str, status: str, project_id: Optional[str],
        started_at: Optional[str], ended_at: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            owner = conn.execute(
                "SELECT project_id FROM campaigns WHERE id = ?", (campaign_id,)
            ).fetchone()
            if owner is None:
                raise KeyError(f"unknown campaign_id {campaign_id!r}")
            if project_id is not None and owner[0] != project_id:
                raise KeyError(f"campaign {campaign_id!r} belongs to another project")
            sets = ["status = ?"]
            params: list[Any] = [status]
            if started_at is not None:
                sets.append("started_at = ?")
                params.append(started_at)
            if ended_at is not None:
                sets.append("ended_at = ?")
                params.append(ended_at)
            params.append(campaign_id)
            conn.execute(
                f"UPDATE campaigns SET {', '.join(sets)} WHERE id = ?", tuple(params)
            )
            row = conn.execute(
                f"SELECT {_CAMPAIGN_SELECT} FROM campaigns WHERE id = ?", (campaign_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_CAMPAIGN_KEYS, row)

    def record_case_result(
        self,
        *,
        project_id: str,
        campaign_id: str,
        case_id: str,
        verdict: str,
        run_id: Optional[str] = None,
        exit_code: Optional[int] = None,
        duration_ms: Optional[int] = None,
        summary_text: Optional[str] = None,
        evidence_dir: Optional[str] = None,
        check_results_json: Optional[str] = None,
        failure_branch: Optional[str] = None,
        runner_type: str = "playwright",
        case_status: Optional[str] = None,
        gate: Optional[Callable[[sqlite3.Connection, dict[str, Any]], tuple[str, str, Optional[str]]]] = None,
    ) -> dict[str, Any]:
        """One case result, one transaction: run row + ``test_cases.last_run_status``.

        Refuses a foreign case (not pinned to the campaign) with the DB
        untouched. A second result for the same ``(campaign, case)`` UPSERTs
        that row (last write wins), so a re-run can flip the case verdict.
        """
        _verdict(verdict)
        target = run_id or _new_id("RUN")
        return self._queue.submit(
            self._record_case_result_tx, target, project_id, campaign_id, case_id,
            verdict, exit_code, duration_ms, summary_text, evidence_dir,
            check_results_json, failure_branch, runner_type, case_status, gate,
        )

    def _record_case_result_tx(
        self, run_id: str, project_id: str, campaign_id: str, case_id: str,
        verdict: str, exit_code: Optional[int], duration_ms: Optional[int],
        summary_text: Optional[str], evidence_dir: Optional[str],
        check_results_json: Optional[str], failure_branch: Optional[str],
        runner_type: str, case_status: Optional[str], gate: Any = None,
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            campaign = conn.execute(
                "SELECT project_id, build_sha, id, build_identity, case_set_hash, status"
                " FROM campaigns WHERE id = ?", (campaign_id,)
            ).fetchone()
            if campaign is None:
                raise KeyError(f"unknown campaign_id {campaign_id!r}")
            if campaign[0] != project_id:
                raise KeyError(f"campaign {campaign_id!r} belongs to another project")
            pinned = conn.execute(
                "SELECT 1 FROM campaign_cases WHERE campaign_id = ? AND case_id = ?",
                (campaign_id, case_id),
            ).fetchone()
            if pinned is None:
                raise KeyError(
                    f"case {case_id!r} is not pinned to campaign {campaign_id!r}"
                )
            if gate is not None:
                verdict, summary_text, evidence_dir = gate(conn, {
                    "id": campaign[2],
                    "campaign_id": campaign[2],
                    "project_id": campaign[0],
                    "build_identity": campaign[3],
                    "build_sha": campaign[1],
                    "case_set_hash": campaign[4],
                    "status": campaign[5],
                })
            verdict = _verdict(verdict)
            case_status = case_status or verdict
            # One row per (campaign, case): a re-record REPLACES that row's
            # outcome rather than appending a second one (AC-34: a case flips
            # FAIL→PASS on re-record and status() sees the last result).
            existing = conn.execute(
                "SELECT id FROM execution_runs WHERE campaign_id = ? AND case_id = ?",
                (campaign_id, case_id),
            ).fetchone()
            if existing is not None:
                stored_run_id = existing[0]
                conn.execute(
                    "UPDATE execution_runs SET runner_type = ?, status = ?, exit_code = ?,"
                    " duration_ms = ?, summary_text = ?, evidence_dir = ?, verdict = ?,"
                    " check_results_json = ?, failure_branch = ? WHERE id = ?",
                    (runner_type, verdict, exit_code, duration_ms, summary_text,
                     evidence_dir, verdict, check_results_json, failure_branch,
                     stored_run_id),
                )
            else:
                stored_run_id = run_id
                conn.execute(
                    "INSERT INTO execution_runs (id, project_id, case_id, runner_type,"
                    " status, exit_code, duration_ms, summary_text, evidence_dir,"
                    " created_at, campaign_id, build_sha, verdict, check_results_json,"
                    " failure_branch) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (stored_run_id, project_id, case_id, runner_type, verdict, exit_code,
                     duration_ms, summary_text, evidence_dir, _utcnow(), campaign_id,
                     campaign[1], verdict, check_results_json, failure_branch),
                )
            conn.execute(
                "UPDATE test_cases SET last_run_status = ? WHERE id = ?",
                (case_status, case_id),
            )
            row = conn.execute(
                f"SELECT {_RUN_SELECT_V2} FROM execution_runs WHERE id = ?",
                (stored_run_id,),
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_RUN_KEYS_V2, row)

    def list_campaign_runs(self, project_id: str, campaign_id: str) -> list[dict[str, Any]]:
        """This campaign's runs in evaluation order (read, never queued)."""
        rows = self._conn.execute(
            f"SELECT {_RUN_SELECT_V2} FROM execution_runs"
            " WHERE campaign_id = ? AND project_id = ? ORDER BY created_at, id",
            (campaign_id, project_id),
        ).fetchall()
        return [_row(_RUN_KEYS_V2, row) for row in rows]

    def list_project_case_runs(self, project_id: str) -> list[dict[str, Any]]:
        """Every campaign run in a project, with its campaign's ``case_set_hash``.

        The join is what lets resume/optimizer decide "same pinned set" without
        trusting a caller-supplied hash.
        """
        rows = self._conn.execute(
            "SELECT r.id, r.project_id, r.case_id, r.runner_type, r.status,"
            " r.exit_code, r.duration_ms, r.summary_text, r.evidence_dir, r.created_at,"
            " r.campaign_id, r.build_sha, r.verdict, r.check_results_json,"
            " c.case_set_hash, c.build_identity"
            " FROM execution_runs r JOIN campaigns c ON c.id = r.campaign_id"
            " WHERE c.project_id = ? ORDER BY r.created_at, r.rowid",
            (project_id,),
        ).fetchall()
        keys = _RUN_KEYS_V2 + ("case_set_hash", "build_identity")
        return [_row(keys, row) for row in rows]

    def update_execution_run(
        self,
        run_id: str,
        *,
        status: Optional[str] = None,
        exit_code: Optional[int] = None,
        duration_ms: Optional[int] = None,
        summary_text: Optional[str] = None,
        evidence_dir: Optional[str] = None,
    ) -> dict[str, Any]:
        """Patch the mutable fields of one run; ``ValueError`` when nothing is given."""
        given = {
            key: value
            for key, value in (
                ("status", status), ("exit_code", exit_code), ("duration_ms", duration_ms),
                ("summary_text", summary_text), ("evidence_dir", evidence_dir),
            )
            if value is not None
        }
        if not given:
            raise ValueError("update_execution_run needs at least one field to change")
        return self._queue.submit(self._update_execution_run_tx, run_id, given)

    def _update_execution_run_tx(self, run_id: str, given: dict[str, Any]) -> dict[str, Any]:
        # Keys are closed: ``given`` only ever holds the five declared parameters
        # of ``update_execution_run``, so the whitelist re-check could never fire
        # and no column name is caller-controlled. The validation that matters
        # (at least one field) lives in ``update_execution_run``.
        conn = self._conn
        params: list[Any] = list(given.values())
        params.append(run_id)
        try:
            cursor = conn.execute(
                "UPDATE execution_runs SET "
                + ", ".join(f"{column} = ?" for column in given)
                + " WHERE id = ?",
                tuple(params),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"unknown run_id {run_id!r}")
            row = conn.execute(
                f"SELECT {_RUN_SELECT} FROM execution_runs WHERE id = ?", (run_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_RUN_KEYS, row)

    def update_case_binding(
        self,
        case_id: str,
        *,
        payload: Mapping[str, Any],
        binding_status: str = "BOUND",
        script_path: Optional[str] = None,
    ) -> dict[str, Any]:
        """The BOUND path: ``save_artifact`` forces UNBOUND (§11 GĐ1, repository.py:83).

        Merges ``payload`` into the stored ``payload_json`` so ``binding_notes`` and
        ``automation_ref`` survive a later re-save, and moves ``binding_status`` /
        ``script_path`` in the same transaction. ``KeyError`` on an unknown case.
        """
        binding = str(getattr(binding_status, "value", binding_status))
        if binding not in CASE_BINDING_STATUSES:
            raise ValueError(
                f"binding_status must be one of {CASE_BINDING_STATUSES},"
                f" got {binding_status!r}"
            )
        if not isinstance(payload, Mapping):
            raise ValueError(f"payload must be a mapping, got {type(payload).__name__}")
        return self._queue.submit(
            self._update_case_binding_tx, case_id, dict(payload), binding, script_path
        )

    def _update_case_binding_tx(
        self,
        case_id: str,
        payload: dict[str, Any],
        binding_status: str,
        script_path: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            stored_row = conn.execute(
                "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
            ).fetchone()
            if stored_row is None:
                raise KeyError(f"unknown case_id {case_id!r}")
            stored = json.loads(stored_row[0]) if stored_row[0] else {}
            if not isinstance(stored, dict):
                stored = {}
            stored.update(payload)
            conn.execute(
                "UPDATE test_cases SET binding_status = ?, script_path = ?,"
                " payload_json = ?, updated_at = ? WHERE id = ?",
                (binding_status, script_path, json.dumps(stored, ensure_ascii=False),
                 _utcnow(), case_id),
            )
            updated = conn.execute(
                f"SELECT {', '.join(_CASE_KEYS)} FROM test_cases WHERE id = ?", (case_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_CASE_KEYS, updated)

    def update_case_run_state(
        self,
        case_id: str,
        *,
        last_run_status: str,
        heal_confidence: Optional[float] = None,
    ) -> dict[str, Any]:
        """Record how the case last ran and the confidence of its last heal (AC-21)."""
        status = str(last_run_status)
        if not status.strip():
            raise ValueError("last_run_status must not be empty")
        score = None if heal_confidence is None else _score(heal_confidence, "heal_confidence")
        return self._queue.submit(self._update_case_run_state_tx, case_id, status, score)

    def _update_case_run_state_tx(
        self, case_id: str, last_run_status: str, heal_confidence: Optional[float]
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            cursor = conn.execute(
                "UPDATE test_cases SET last_run_status = ?, heal_confidence = ?,"
                " updated_at = ? WHERE id = ?",
                (last_run_status, heal_confidence, _utcnow(), case_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"unknown case_id {case_id!r}")
            row = conn.execute(
                f"SELECT {', '.join(_CASE_KEYS)} FROM test_cases WHERE id = ?", (case_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _row(_CASE_KEYS, row)

    # ------------------------------------------------------------------
    # M-030/F-127 — cross-model review flags (AC-17). One transaction for
    # the whole batch: an unknown case id rolls every flag back. No DDL.
    # ------------------------------------------------------------------
    def flag_cases_for_review(self, project_id: str, case_ids: Sequence[str]) -> int:
        """Set ``review_flag = ASSUMPTION_NEEDS_REVIEW`` on each project case.

        All-or-nothing inside one ``write_tx``: an id that is not a case of
        ``project_id`` raises ``KeyError`` and nothing is written. The stored
        payload's ``review_flag`` is kept in sync; ``updated_at`` and the case
        text are never touched. Repeating the call is idempotent.
        """
        project = str(project_id or "").strip()
        if not project:
            raise ValueError("project_id must not be empty")
        ids = list(dict.fromkeys(str(case_id) for case_id in case_ids))
        if not ids:
            return 0

        def _apply(conn: sqlite3.Connection) -> int:
            updated = 0
            for case_id in ids:
                row = conn.execute(
                    "SELECT c.payload_json FROM test_cases c"
                    " JOIN test_scenarios s ON s.id = c.scenario_id"
                    " JOIN test_stories t ON t.id = s.story_id"
                    " WHERE c.id = ? AND t.project_id = ?",
                    (case_id, project),
                ).fetchone()
                if row is None:
                    raise KeyError(
                        f"unknown case_id {case_id!r} in project {project!r}"
                    )
                payload: dict[str, Any] = {}
                raw = row[0]
                if isinstance(raw, str) and raw.strip():
                    try:
                        decoded = json.loads(raw)
                    except (TypeError, ValueError):
                        decoded = None
                    if isinstance(decoded, dict):
                        payload = decoded
                payload["review_flag"] = "ASSUMPTION_NEEDS_REVIEW"
                conn.execute(
                    "UPDATE test_cases SET review_flag = ?, payload_json = ?"
                    " WHERE id = ?",
                    (
                        "ASSUMPTION_NEEDS_REVIEW",
                        json.dumps(payload, ensure_ascii=False),
                        case_id,
                    ),
                )
                updated += 1
            return updated

        return int(self.write_tx(_apply))

    # ------------------------------------------------------------------
    # M-008/F-027 — project lifecycle (0 DDL: the M-002 `projects` table).
    # Writes go through the single-writer queue; reads use the caller's
    # connection and are never queued (§13, design-plan:11).
    # ------------------------------------------------------------------
    def create_project(
        self,
        *,
        name: str,
        project_id: Optional[str] = None,
        target_url: Optional[str] = None,
        target_framework: Optional[str] = None,
        workspace_path: Optional[str] = None,
        evidence_root_dir: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert one project with ISO-8601 UTC timestamps; id defaults to ``P-<hex>``."""
        clean_name = _project_name(name)
        identifier = _project_id(project_id)
        return self._queue.submit(
            self._create_project_tx,
            identifier,
            clean_name,
            _optional_text(target_url, "target_url"),
            _optional_text(target_framework, "target_framework"),
            _optional_text(workspace_path, "workspace_path"),
            _optional_text(evidence_root_dir, "evidence_root_dir"),
        )

    def get_project(self, project_id: str) -> dict[str, Any]:
        """One project, or ``{}`` when the id is unknown (read, never queued)."""
        row = self._conn.execute(
            f"SELECT {_PROJECT_SELECT} FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return _row(_PROJECT_KEYS, row)

    def list_projects(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            f"SELECT {_PROJECT_SELECT} FROM projects ORDER BY created_at, id"
        ).fetchall()
        return [_row(_PROJECT_KEYS, row) for row in rows]

    def update_project(self, project_id: str, **fields: Any) -> dict[str, Any]:
        """Patch the whitelisted columns; unknown project → KeyError."""
        unknown = set(fields) - set(PROJECT_MUTABLE_FIELDS)
        if unknown:
            raise ValueError(f"unknown project fields: {sorted(unknown)}")
        if not fields:
            raise ValueError("update_project needs at least one field")
        values: dict[str, Any] = {}
        for key, value in fields.items():
            if key == "name":
                values[key] = _project_name(value)
            else:
                values[key] = _optional_text(value, key)
        return self._queue.submit(self._update_project_tx, project_id, values)

    def delete_project(self, project_id: str) -> bool:
        """Delete a project; FK ON DELETE CASCADE drops its stories/cases/runs."""
        return self._queue.submit(self._delete_project_tx, project_id)

    def _create_project_tx(
        self,
        project_id: str,
        name: str,
        target_url: Optional[str],
        target_framework: Optional[str],
        workspace_path: Optional[str],
        evidence_root_dir: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        now = _utcnow()
        try:
            conn.execute(
                "INSERT INTO projects (id, name, target_url, target_framework,"
                " workspace_path, created_at, updated_at, evidence_root_dir)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    project_id, name, target_url, target_framework,
                    workspace_path, now, now, evidence_root_dir,
                ),
            )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        row = conn.execute(
            f"SELECT {_PROJECT_SELECT} FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return _row(_PROJECT_KEYS, row)

    def _update_project_tx(self, project_id: str, values: dict[str, Any]) -> dict[str, Any]:
        conn = self._conn
        columns = ", ".join(f"{key} = ?" for key in values)
        params = list(values.values()) + [_utcnow(), project_id]
        try:
            cursor = conn.execute(
                f"UPDATE projects SET {columns}, updated_at = ? WHERE id = ?", params
            )
            if cursor.rowcount == 0:
                raise KeyError(f"unknown project {project_id!r}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        row = conn.execute(
            f"SELECT {_PROJECT_SELECT} FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return _row(_PROJECT_KEYS, row)

    def _delete_project_tx(self, project_id: str) -> bool:
        conn = self._conn
        try:
            cursor = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            if cursor.rowcount == 0:
                raise KeyError(f"unknown project {project_id!r}")
            conn.execute(
                "DELETE FROM document_chunks_fts WHERE project_id = ?", (project_id,)
            )
            conn.execute(
                "DELETE FROM document_chunks_fts WHERE chunk_id NOT IN"
                " (SELECT id FROM document_chunks)"
            )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return True

    # ------------------------------------------------------------------
    # M-008/F-028 — task_steps (migrated v1 by storage/migrations.py).
    # The upsert never regresses a row: a DONE or CANCELLED step keeps its
    # state and attempt when a resumed run re-seeds the plan, which is the
    # durable half of the runtime idempotency contract (step keys +
    # step_already_done).
    # ------------------------------------------------------------------
    def upsert_task_step(
        self,
        *,
        run_id: str,
        step_index: int,
        step_name: str,
        state: str = "PENDING",
        attempt: int = 0,
        checkpoint: Any = None,
    ) -> dict[str, Any]:
        _task_state(state)
        return self._queue.submit(
            self._upsert_task_step_tx,
            run_id, int(step_index), step_name, state, int(attempt),
            _checkpoint_text(checkpoint),
        )

    def set_task_step_state(
        self,
        run_id: str,
        step_index: int,
        *,
        state: str,
        attempt: Optional[int] = None,
        checkpoint: Any = None,
    ) -> dict[str, Any]:
        _task_state(state)
        return self._queue.submit(
            self._set_task_step_state_tx,
            run_id, int(step_index), state, attempt, _checkpoint_text(checkpoint),
        )

    def get_task_step(self, run_id: str, step_index: int) -> dict[str, Any]:
        """One step row, or ``{}`` when it was never seeded."""
        row = self._conn.execute(
            f"SELECT {_TASK_STEP_SELECT} FROM task_steps"
            " WHERE run_id = ? AND step_index = ?",
            (run_id, int(step_index)),
        ).fetchone()
        return _row(_TASK_STEP_KEYS, row)

    def get_task_steps(self, run_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            f"SELECT {_TASK_STEP_SELECT} FROM task_steps"
            " WHERE run_id = ? ORDER BY step_index",
            (run_id,),
        ).fetchall()
        return [_row(_TASK_STEP_KEYS, row) for row in rows]

    def cancel_open_task_steps(self, run_id: str) -> int:
        """Cancel every not-yet-DONE step of a run; returns the rows touched."""
        return self._queue.submit(self._cancel_open_task_steps_tx, run_id)

    def _upsert_task_step_tx(
        self,
        run_id: str,
        step_index: int,
        step_name: str,
        state: str,
        attempt: int,
        checkpoint: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            conn.execute(
                "INSERT INTO task_steps (run_id, step_index, step_name, state,"
                " attempt, checkpoint, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(run_id, step_index) DO UPDATE SET"
                "  step_name = excluded.step_name,"
                "  state = CASE WHEN task_steps.state IN ('DONE', 'CANCELLED')"
                "    THEN task_steps.state ELSE excluded.state END,"
                "  attempt = CASE WHEN task_steps.state IN ('DONE', 'CANCELLED')"
                "    THEN task_steps.attempt ELSE excluded.attempt END,"
                "  checkpoint = COALESCE(excluded.checkpoint, task_steps.checkpoint),"
                "  updated_at = CASE WHEN task_steps.state IN ('DONE', 'CANCELLED')"
                "    THEN task_steps.updated_at ELSE excluded.updated_at END",
                (run_id, step_index, step_name, state, attempt, checkpoint, _utcnow()),
            )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        row = conn.execute(
            f"SELECT {_TASK_STEP_SELECT} FROM task_steps"
            " WHERE run_id = ? AND step_index = ?",
            (run_id, step_index),
        ).fetchone()
        return _row(_TASK_STEP_KEYS, row)

    def _set_task_step_state_tx(
        self,
        run_id: str,
        step_index: int,
        state: str,
        attempt: Optional[int],
        checkpoint: Optional[str],
    ) -> dict[str, Any]:
        conn = self._conn
        clauses = ["state = ?", "updated_at = ?"]
        params: list[Any] = [state, _utcnow()]
        if attempt is not None:
            clauses.append("attempt = ?")
            params.append(int(attempt))
        if checkpoint is not None:
            clauses.append("checkpoint = ?")
            params.append(checkpoint)
        params.extend([run_id, step_index])
        try:
            cursor = conn.execute(
                f"UPDATE task_steps SET {', '.join(clauses)}"
                " WHERE run_id = ? AND step_index = ? AND state != 'CANCELLED'",
                params,
            )
            if cursor.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM task_steps WHERE run_id = ? AND step_index = ?",
                    (run_id, step_index),
                ).fetchone()
                if exists is None:
                    raise KeyError(f"unknown task step {run_id!r}/{step_index}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        row = conn.execute(
            f"SELECT {_TASK_STEP_SELECT} FROM task_steps"
            " WHERE run_id = ? AND step_index = ?",
            (run_id, step_index),
        ).fetchone()
        return _row(_TASK_STEP_KEYS, row)

    def _cancel_open_task_steps_tx(self, run_id: str) -> int:
        conn = self._conn
        try:
            cursor = conn.execute(
                "UPDATE task_steps SET state = 'CANCELLED', updated_at = ?"
                " WHERE run_id = ? AND state IN ('PENDING', 'RUNNING')",
                (_utcnow(), run_id),
            )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return cursor.rowcount

    # ------------------------------------------------------------------
    # M-002/F-106 — TestSuite storage (schema v10).
    # Writes go through the single-writer queue (one transaction per op);
    # reads use ``self._conn`` and are never queued. ``project_id`` is an
    # optional ownership guard on reads/mutations; ``add_suite_case`` resolves
    # the suite and case projects inside the transaction instead of trusting
    # caller ids (BR-3).
    # ------------------------------------------------------------------

    def create_suite(
        self,
        *,
        project_id: str,
        name: str,
        description: Optional[str] = None,
        criteria_json: Optional[Mapping[str, Any]] = None,
        suite_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert one suite; id defaults to ``SUITE-<uuid4 hex>``."""
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("project_id must be a non-empty string")
        clean_name = _suite_name(name)
        clean_description, criteria_text = _suite_details(description, criteria_json)
        if suite_id is not None:
            if not isinstance(suite_id, str) or not suite_id.strip():
                raise ValueError(f"suite_id must be a non-empty string, got {suite_id!r}")
            identifier = suite_id.strip()
        else:
            identifier = _new_id("SUITE")
        return self._queue.submit(
            self._create_suite_tx,
            identifier,
            project_id,
            clean_name,
            clean_description,
            criteria_text,
        )

    def _create_suite_tx(
        self,
        suite_id: str,
        project_id: str,
        name: str,
        description: Optional[str],
        criteria_text: str,
    ) -> dict[str, Any]:
        conn = self._conn
        now = _utcnow()
        try:
            conn.execute(
                "INSERT INTO test_suites (id, project_id, name, description,"
                " criteria_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (suite_id, project_id, name, description, criteria_text, now, now),
            )
            row = conn.execute(
                f"SELECT {_SUITE_SELECT} FROM test_suites WHERE id = ?", (suite_id,)
            ).fetchone()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return _suite_row(row)

    def get_suite(
        self, suite_id: str, *, project_id: Optional[str] = None
    ) -> dict[str, Any]:
        """One suite with its ordered ``cases``; unknown or foreign → KeyError."""
        row = self._conn.execute(
            f"SELECT {_SUITE_SELECT} FROM test_suites WHERE id = ?", (suite_id,)
        ).fetchone()
        suite = _suite_row(row)
        if not suite or (project_id is not None and suite["project_id"] != project_id):
            raise KeyError(f"unknown suite {suite_id!r}")
        suite["cases"] = self.list_suite_cases(suite_id)
        return suite

    def list_suites(self, project_id: str) -> list[dict[str, Any]]:
        """Suites of one project ordered by ``created_at, id``, each with ``cases``."""
        rows = self._conn.execute(
            f"SELECT {_SUITE_SELECT} FROM test_suites WHERE project_id = ?"
            " ORDER BY created_at, id",
            (project_id,),
        ).fetchall()
        suites: list[dict[str, Any]] = []
        for row in rows:
            suite = _suite_row(row)
            suite["cases"] = self.list_suite_cases(suite["id"])
            suites.append(suite)
        return suites

    def list_suite_cases(self, suite_id: str) -> list[dict[str, Any]]:
        """Membership rows of one suite ordered by ``order_no, case_id``."""
        conn = self._conn
        exists = conn.execute(
            "SELECT 1 FROM test_suites WHERE id = ?", (suite_id,)
        ).fetchone()
        if exists is None:
            raise KeyError(f"unknown suite {suite_id!r}")
        rows = conn.execute(
            "SELECT suite_id, case_id, order_no FROM suite_cases"
            " WHERE suite_id = ? ORDER BY order_no, case_id",
            (suite_id,),
        ).fetchall()
        return [_row(_SUITE_CASE_KEYS, row) for row in rows]

    def update_suite(
        self, suite_id: str, *, project_id: Optional[str] = None, **fields: Any
    ) -> dict[str, Any]:
        """Patch ``name``/``description``/``criteria_json`` and bump ``updated_at``."""
        unknown = set(fields) - set(_SUITE_MUTABLE_FIELDS)
        if unknown:
            raise ValueError(f"unknown suite fields: {sorted(unknown)}")
        if not fields:
            raise ValueError("update_suite needs at least one field")
        values: dict[str, Any] = {}
        if "name" in fields:
            values["name"] = _suite_name(fields["name"])
        current_description = fields.get("description")
        if "description" in fields or "criteria_json" in fields:
            description, criteria_text = _suite_details(
                current_description, fields.get("criteria_json")
            )
            if "description" in fields:
                values["description"] = description
            if "criteria_json" in fields:
                values["criteria_json"] = criteria_text
        return self._queue.submit(self._update_suite_tx, suite_id, project_id, values)

    def _update_suite_tx(
        self, suite_id: str, project_id: Optional[str], values: dict[str, Any]
    ) -> dict[str, Any]:
        conn = self._conn
        columns = ", ".join(f"{key} = ?" for key in values)
        params: list[Any] = list(values.values()) + [_utcnow(), suite_id]
        sql = f"UPDATE test_suites SET {columns}, updated_at = ? WHERE id = ?"
        if project_id is not None:
            sql += " AND project_id = ?"
            params.append(project_id)
        try:
            cursor = conn.execute(sql, params)
            if cursor.rowcount == 0:
                raise KeyError(f"unknown suite {suite_id!r}")
            row = conn.execute(
                f"SELECT {_SUITE_SELECT} FROM test_suites WHERE id = ?", (suite_id,)
            ).fetchone()
            # Decode before commit: a corrupt stored row raises ValueError and
            # rolls the UPDATE back instead of persisting it.
            suite = _suite_row(row)
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return suite

    def delete_suite(self, suite_id: str, *, project_id: Optional[str] = None) -> bool:
        """Delete one suite; FK CASCADE removes its ``suite_cases`` memberships."""
        return self._queue.submit(self._delete_suite_tx, suite_id, project_id)

    def _delete_suite_tx(self, suite_id: str, project_id: Optional[str]) -> bool:
        conn = self._conn
        sql = "DELETE FROM test_suites WHERE id = ?"
        params: list[Any] = [suite_id]
        if project_id is not None:
            sql += " AND project_id = ?"
            params.append(project_id)
        try:
            cursor = conn.execute(sql, params)
            if cursor.rowcount == 0:
                raise KeyError(f"unknown suite {suite_id!r}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return True

    def add_suite_case(
        self, suite_id: str, case_id: str, *, order_no: Optional[int] = None
    ) -> dict[str, Any]:
        """Add a same-project case to a suite; ``order_no`` defaults to max+1."""
        if order_no is not None and (
            isinstance(order_no, bool) or not isinstance(order_no, int) or order_no < 0
        ):
            raise ValueError(
                f"order_no must be a non-negative integer or None, got {order_no!r}"
            )
        return self._queue.submit(self._add_suite_case_tx, suite_id, case_id, order_no)

    def _add_suite_case_tx(
        self, suite_id: str, case_id: str, order_no: Optional[int]
    ) -> dict[str, Any]:
        conn = self._conn
        try:
            suite = conn.execute(
                "SELECT project_id FROM test_suites WHERE id = ?", (suite_id,)
            ).fetchone()
            if suite is None:
                raise KeyError(f"unknown suite {suite_id!r}")
            suite_project = str(suite[0])
            case = conn.execute(
                "SELECT st.project_id FROM test_cases tc"
                " JOIN test_scenarios sc ON sc.id = tc.scenario_id"
                " JOIN test_stories st ON st.id = sc.story_id"
                " WHERE tc.id = ?",
                (case_id,),
            ).fetchone()
            if case is None or str(case[0]) != suite_project:
                raise KeyError(
                    f"case {case_id!r} is not a case of project {suite_project!r}"
                )
            if order_no is None:
                row = conn.execute(
                    "SELECT COALESCE(MAX(order_no), -1) + 1 FROM suite_cases"
                    " WHERE suite_id = ?",
                    (suite_id,),
                ).fetchone()
                next_order = int(row[0])
            else:
                next_order = order_no
            conn.execute(
                "INSERT INTO suite_cases (suite_id, case_id, order_no) VALUES (?, ?, ?)",
                (suite_id, case_id, next_order),
            )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return {"suite_id": suite_id, "case_id": case_id, "order_no": next_order}

    def add_suite_cases(
        self,
        *,
        suite_id: str,
        case_ids: Sequence[str],
        project_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Append ``case_ids`` in order, all-or-nothing in one write transaction.

        Ownership and duplicate checks run inside the same transaction that
        inserts, so a refusal leaves zero new membership rows. Raises
        ``SuiteNotFoundError`` / ``SuiteCaseAlreadyMemberError`` /
        ``SuiteCaseNotInProjectError``.
        """
        ordered = list(case_ids)
        if not ordered or any(not isinstance(case_id, str) or not case_id for case_id in ordered):
            raise ValueError("case_ids must be a non-empty list of strings")
        if len(ordered) != len(set(ordered)):
            raise ValueError("case_ids must not repeat a case id")
        return self._queue.submit(self._add_suite_cases_tx, suite_id, ordered, project_id)

    def _add_suite_cases_tx(
        self, suite_id: str, case_ids: list[str], project_id: Optional[str]
    ) -> list[dict[str, Any]]:
        conn = self._conn
        try:
            suite = conn.execute(
                "SELECT project_id FROM test_suites WHERE id = ?", (suite_id,)
            ).fetchone()
            if suite is None or (
                project_id is not None and str(suite[0]) != project_id
            ):
                raise SuiteNotFoundError("suite not found")
            suite_project = str(suite[0])
            current = {
                str(row[0])
                for row in conn.execute(
                    "SELECT case_id FROM suite_cases WHERE suite_id = ?", (suite_id,)
                ).fetchall()
            }
            if any(case_id in current for case_id in case_ids):
                raise SuiteCaseAlreadyMemberError("case already in suite")
            for case_id in case_ids:
                case = conn.execute(
                    "SELECT st.project_id FROM test_cases tc"
                    " JOIN test_scenarios sc ON sc.id = tc.scenario_id"
                    " JOIN test_stories st ON st.id = sc.story_id"
                    " WHERE tc.id = ?",
                    (case_id,),
                ).fetchone()
                if case is None or str(case[0]) != suite_project:
                    raise SuiteCaseNotInProjectError("case not in suite project")
            row = conn.execute(
                "SELECT COALESCE(MAX(order_no), -1) + 1 FROM suite_cases"
                " WHERE suite_id = ?",
                (suite_id,),
            ).fetchone()
            next_order = int(row[0])
            added: list[dict[str, Any]] = []
            for offset, case_id in enumerate(case_ids):
                conn.execute(
                    "INSERT INTO suite_cases (suite_id, case_id, order_no) VALUES (?, ?, ?)",
                    (suite_id, case_id, next_order + offset),
                )
                added.append(
                    {"suite_id": suite_id, "case_id": case_id, "order_no": next_order + offset}
                )
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return added

    def remove_suite_case(self, suite_id: str, case_id: str) -> bool:
        """Remove one membership; unknown suite/case/membership → KeyError."""
        return self._queue.submit(self._remove_suite_case_tx, suite_id, case_id)

    def _remove_suite_case_tx(self, suite_id: str, case_id: str) -> bool:
        conn = self._conn
        try:
            cursor = conn.execute(
                "DELETE FROM suite_cases WHERE suite_id = ? AND case_id = ?",
                (suite_id, case_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"unknown membership ({suite_id!r}, {case_id!r})")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return True

    def reorder_suite_cases(
        self, suite_id: str, case_ids: Sequence[str]
    ) -> list[dict[str, Any]]:
        """Rewrite ``order_no`` to 0..n-1 for exactly the current membership."""
        ordered = list(case_ids)
        return self._queue.submit(self._reorder_suite_cases_tx, suite_id, ordered)

    def _reorder_suite_cases_tx(
        self, suite_id: str, case_ids: list[Any]
    ) -> list[dict[str, Any]]:
        conn = self._conn
        try:
            exists = conn.execute(
                "SELECT 1 FROM test_suites WHERE id = ?", (suite_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"unknown suite {suite_id!r}")
            if any(not isinstance(case_id, str) for case_id in case_ids):
                raise ValueError("case_ids must be strings")
            current = {
                str(row[0])
                for row in conn.execute(
                    "SELECT case_id FROM suite_cases WHERE suite_id = ?", (suite_id,)
                ).fetchall()
            }
            if len(case_ids) != len(set(case_ids)) or set(case_ids) != current:
                raise ValueError(
                    "case_ids must list every current suite case exactly once"
                )
            for index, case_id in enumerate(case_ids):
                conn.execute(
                    "UPDATE suite_cases SET order_no = ?"
                    " WHERE suite_id = ? AND case_id = ?",
                    (index, suite_id, case_id),
                )
            rows = conn.execute(
                "SELECT suite_id, case_id, order_no FROM suite_cases"
                " WHERE suite_id = ? ORDER BY order_no, case_id",
                (suite_id,),
            ).fetchall()
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return [_row(_SUITE_CASE_KEYS, row) for row in rows]

    def close(self) -> None:
        self._queue.close()

    # -- generic seams (M-012): one explicit transaction on the writer thread --

    @property
    def connection(self) -> sqlite3.Connection:
        """The connection reads run on (writes still go through ``write_tx``).

        H-07: reads share the writer's connection, but ``_LockedConnection``
        holds its transaction-level lock until commit/rollback, so a request
        thread's SELECT cannot run inside an in-flight write transaction or see
        its uncommitted rows. The single-writer queue is unchanged.
        """
        return self._conn

    def write_tx(self, fn: Callable[[sqlite3.Connection], Any]) -> Any:
        """Run ``fn(conn)`` inside ONE ``BEGIN IMMEDIATE`` … COMMIT on the writer."""
        return self._queue.submit(self._write_tx, fn)

    def _write_tx(self, fn: Callable[[sqlite3.Connection], Any]) -> Any:
        conn = self._conn
        if conn.in_transaction:
            conn.rollback()
        conn.execute("BEGIN IMMEDIATE")
        try:
            result = fn(conn)
            conn.commit()
        except BaseException:
            try:
                conn.rollback()
            except Exception as rollback_error:
                # Never swallow a rollback failure silently; the original
                # exception still propagates after it is logged.
                _LOGGER.warning(
                    "rollback failed after write transaction error: %s",
                    rollback_error,
                )
            raise
        return result
