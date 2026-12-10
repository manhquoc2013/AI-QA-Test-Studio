"""F-052 acceptance oracles — campaign lifecycle + resume rules (AC-29..AC-35).

Wave 1: authored from ``ba/00-lean-spec.md`` + the F-052 feature brief before
implementation; expected red until ``app.campaigns`` ships.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    from app.campaigns.service import CampaignService, ensure_campaign_schema

    CampaignService(repo)                       # repo: app.repository.repository.Repository
    service.resolve_build_sha(path) -> str | None
    service.design(project_id, case_ids, *, build_path=None) -> campaign_id
    service.start(campaign_id) -> None            # ValueError on a second start
    service.record_case_result(campaign_id, case_id, *, passed, failed, skipped,
                               exit_code, duration_ms=0, check_results=None)
    service.resume(campaign_id) -> {"reused": [...], "stale": [...], "missing": [...]}
    service.status(campaign_id) -> {"campaign": {...}, "counts": {...}, "verdict": str}
    ensure_campaign_schema(conn) -> None          # idempotent, additive ladder step

DB: ``campaigns`` table + five additive ``execution_runs`` columns
(``campaign_id``, ``build_sha``, ``verdict``, ``check_results_json``, ``created_at``-adjacent
``attempts``). Legacy databases keep every pre-existing row.
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest

from app.campaigns.service import CampaignService, ensure_campaign_schema
from app.evidence.store import V2_KINDS, EvidenceStore
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "proj-campaign"


def _seed(conn: sqlite3.Connection, case_ids: list[str]) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Campaign fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    for case_id in case_ids:
        conn.execute(
            "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority,"
            " payload_json, updated_at) VALUES (?, 'SC1', ?, 'case', 'e2e', 'P1', '{}',"
            " '2026-01-01T00:00:00Z')",
            (case_id, case_id),
        )
    conn.commit()


@pytest.fixture()
def db(tmp_path):
    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    _seed(conn, ["TC-01", "TC-02", "TC-03"])
    yield conn
    conn.close()


@pytest.fixture()
def service(db):
    return CampaignService(Repository(db))


@pytest.fixture()
def evidence(tmp_path):
    """A real evidence store, so a seeded PASS can carry a complete bundle."""
    return EvidenceStore(tmp_path / "evidence")


def _bundle(store: EvidenceStore, case_id: str, run_id: str) -> str:
    """Record a complete v2 bundle for one PASS and return its ``evidence_dir``.

    SEC-M13-02 / AC-54: ``record_case_result`` writes PASS only when the bundle
    at ``evidence_dir`` covers the case's profile. A fixture case carries an
    empty payload, so its profile is the full browser set.
    """
    for kind in V2_KINDS:
        store.record_text(
            project_id=PROJECT_ID,
            run_id=run_id,
            case_id=case_id,
            kind=kind,
            filename=f"{kind}.txt",
            text=f"{kind} for {case_id}",
        )
    return str(store.case_dir(PROJECT_ID, run_id, case_id))


def _row(db: sqlite3.Connection, campaign_id: str) -> sqlite3.Row:
    found = db.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
    assert found is not None, f"campaign {campaign_id} not persisted"
    return found


def _expected_case_set_hash(case_ids, versions=None) -> str:
    versions = versions or {case_id: "1" for case_id in case_ids}
    canonical = "\n".join(sorted(f"{case_id}@{versions[case_id]}" for case_id in case_ids))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# AC-29 — design() pins the case set
# --------------------------------------------------------------------------

def test_ac29_design_persists_campaign_with_sorted_case_set_hash(db, service):
    campaign_id = service.design(PROJECT_ID, ["TC-01", "TC-02", "TC-03"])

    row = _row(db, campaign_id)
    assert row["project_id"] == PROJECT_ID
    assert row["status"] == "designed"
    assert row["build_identity"] in {"git", "unresolved"}
    assert row["case_set_hash"] == _expected_case_set_hash(["TC-01", "TC-02", "TC-03"])


def test_ac29_case_set_hash_is_order_insensitive(tmp_path):
    conn = open_connection(tmp_path / "order.sqlite")
    initialize_schema(conn)
    _seed(conn, ["TC-01", "TC-02", "TC-03"])
    service = CampaignService(Repository(conn))

    forward = service.design(PROJECT_ID, ["TC-01", "TC-02", "TC-03"])
    reverse = service.design(PROJECT_ID, ["TC-03", "TC-01", "TC-02"])

    assert _row(conn, forward)["case_set_hash"] == _row(conn, reverse)["case_set_hash"]
    narrowed = service.design(PROJECT_ID, ["TC-01", "TC-02"])
    assert _row(conn, narrowed)["case_set_hash"] != _row(conn, forward)["case_set_hash"]
    conn.close()


# --------------------------------------------------------------------------
# AC-30 — start() is a one-way transition
# --------------------------------------------------------------------------

def test_ac30_start_moves_designed_to_running_and_rejects_a_second_start(db, service):
    campaign_id = service.design(PROJECT_ID, ["TC-01"])
    service.start(campaign_id)

    row = _row(db, campaign_id)
    assert row["status"] == "running"
    assert row["started_at"], "started_at must be stamped by start()"

    with pytest.raises(ValueError):
        service.start(campaign_id)
    assert _row(db, campaign_id)["status"] == "running", "a refused start must not mutate state"


def test_ac30_start_on_an_unknown_campaign_is_loud(service):
    with pytest.raises(KeyError):
        service.start("CMP-does-not-exist")


# --------------------------------------------------------------------------
# AC-31 — record_case_result writes the run row and refreshes the case state
# --------------------------------------------------------------------------

def test_ac31_record_case_result_pins_build_and_derives_verdict(db, service, evidence):
    from app.campaigns.verdict import derive_verdict

    campaign_id = service.design(PROJECT_ID, ["TC-01", "TC-02"])
    service.start(campaign_id)
    run_id = "RUN-ac31-tc-01"
    service.record_case_result(
        campaign_id, "TC-01", passed=4, failed=0, skipped=0, exit_code=0,
        duration_ms=321, run_id=run_id,
        evidence_dir=_bundle(evidence, "TC-01", run_id),
    )

    run = db.execute(
        "SELECT * FROM execution_runs WHERE campaign_id = ? AND case_id = 'TC-01'", (campaign_id,)
    ).fetchone()
    assert run is not None, "record_case_result must persist one execution_runs row per case"
    assert run["build_sha"] == _row(db, campaign_id)["build_sha"]
    assert run["exit_code"] == 0
    assert run["duration_ms"] == 321
    assert run["verdict"] == derive_verdict(passed=4, failed=0, skipped=0, exit_code=0) == "PASS"
    assert run["check_results_json"] is None, "no checks sent means no check_results at all"

    case = db.execute("SELECT last_run_status FROM test_cases WHERE id = 'TC-01'").fetchone()
    assert case["last_run_status"] == "PASS"


def test_ac31_exit_zero_with_failed_count_is_fail_not_pass(db, service):
    """Negative control (BR-6): the exit code is not the truth of the product."""
    campaign_id = service.design(PROJECT_ID, ["TC-01"])
    service.start(campaign_id)
    service.record_case_result(
        campaign_id, "TC-01", passed=2, failed=1, skipped=0, exit_code=0, duration_ms=50
    )

    run = db.execute(
        "SELECT verdict FROM execution_runs WHERE campaign_id = ? AND case_id = 'TC-01'",
        (campaign_id,),
    ).fetchone()
    assert run["verdict"] == "FAIL"


def test_ac31_unknown_record_field_is_rejected_not_silently_dropped(db, service):
    campaign_id = service.design(PROJECT_ID, ["TC-01"])
    service.start(campaign_id)
    with pytest.raises(TypeError):
        service.record_case_result(
            campaign_id, "TC-01", passed=1, failed=0, skipped=0, exit_code=0, duration_ms=1,
            flaky_magic=True,
        )
    assert db.execute(
        "SELECT COUNT(*) AS n FROM execution_runs WHERE campaign_id = ?", (campaign_id,)
    ).fetchone()["n"] == 0


# --------------------------------------------------------------------------
# AC-32 — build identity
# --------------------------------------------------------------------------

def test_ac32_resolve_build_sha_reads_this_git_workspace(service):
    sha = service.resolve_build_sha(WORKSPACE_ROOT)
    assert isinstance(sha, str) and len(sha) == 40 and int(sha, 16) >= 0


def test_ac32_resolve_build_sha_on_a_non_git_directory_is_unresolved(service, tmp_path):
    plain = tmp_path / "not-a-repo"
    plain.mkdir()
    assert service.resolve_build_sha(plain) is None


# --------------------------------------------------------------------------
# AC-33 — resume reuses only PASS on the same build and the same case set
# --------------------------------------------------------------------------

def _history(service, db, case_ids, verdicts, build_path, evidence):
    campaign_id = service.design(PROJECT_ID, case_ids, build_path=build_path)
    service.start(campaign_id)
    for index, (case_id, counts) in enumerate(verdicts.items()):
        bundle = {}
        if counts == PASS:
            run_id = f"RUN-history-{index}-{case_id}"
            bundle = {
                "run_id": run_id,
                "evidence_dir": _bundle(evidence, case_id, run_id),
            }
        service.record_case_result(
            campaign_id, case_id, duration_ms=10, **counts, **bundle
        )
    return campaign_id


PASS = {"passed": 2, "failed": 0, "skipped": 0, "exit_code": 0}
FAIL = {"passed": 0, "failed": 1, "skipped": 0, "exit_code": 1}


def test_ac33_resume_reuses_pass_and_flags_fail_as_missing(db, service, evidence):
    _history(service, db, ["TC-01", "TC-02", "TC-03"],
             {"TC-01": PASS, "TC-02": FAIL, "TC-03": PASS}, build_path=WORKSPACE_ROOT,
             evidence=evidence)
    fresh = service.design(PROJECT_ID, ["TC-01", "TC-02", "TC-03"], build_path=WORKSPACE_ROOT)

    plan = service.resume(fresh)
    assert set(plan["reused"]) == {"TC-01", "TC-03"}
    assert plan["stale"] == []
    assert set(plan["missing"]) == {"TC-02"}


def test_ac33_resume_marks_every_pass_stale_when_the_build_changed(db, service, evidence):
    _history(service, db, ["TC-01", "TC-02", "TC-03"],
             {"TC-01": PASS, "TC-02": FAIL, "TC-03": PASS}, build_path=WORKSPACE_ROOT,
             evidence=evidence)
    # Same case set, different build: nothing is reusable (BR-3).
    fresh = service.design(PROJECT_ID, ["TC-01", "TC-02", "TC-03"], build_sha="b" * 40)

    plan = service.resume(fresh)
    assert plan["reused"] == []
    assert set(plan["stale"]) == {"TC-01", "TC-03"}
    assert set(plan["missing"]) == {"TC-02"}
    assert set(plan["reused"]) | set(plan["stale"]) | set(plan["missing"]) == {"TC-01", "TC-02", "TC-03"}


def test_ac33_resume_with_an_unresolved_build_reuses_nothing(db, service, evidence):
    _history(service, db, ["TC-01"], {"TC-01": PASS}, build_path=WORKSPACE_ROOT,
             evidence=evidence)
    fresh = service.design(PROJECT_ID, ["TC-01"], build_sha=None)

    plan = service.resume(fresh)
    assert plan["reused"] == [], "BR-4: a NULL/unresolved build must never reuse a PASS"
    assert plan["stale"] == ["TC-01"]


def test_ac33_resume_ignores_history_from_a_different_case_set(db, service, evidence):
    _history(service, db, ["TC-01", "TC-02"], {"TC-01": PASS, "TC-02": PASS},
             build_path=WORKSPACE_ROOT, evidence=evidence)
    fresh = service.design(PROJECT_ID, ["TC-01"], build_path=WORKSPACE_ROOT)

    plan = service.resume(fresh)
    assert plan["reused"] == []
    assert plan["stale"] == ["TC-01"], "a different case_set_hash invalidates every PASS"


# --------------------------------------------------------------------------
# AC-34 — status() aggregates counts and the campaign verdict
# --------------------------------------------------------------------------

def test_ac34_status_reports_counts_and_aggregate_verdict(db, service, evidence):
    campaign_id = _history(
        service, db, ["TC-01", "TC-02", "TC-03"],
        {"TC-01": PASS, "TC-02": FAIL, "TC-03": PASS}, build_path=WORKSPACE_ROOT,
        evidence=evidence,
    )

    status = service.status(campaign_id)
    counts = status["counts"]
    # AC-34 mandates all seven counters, `stale` included (review R1 / M2).
    assert set(counts) == {
        "pass", "fail", "blocked", "indeterminate", "unknown", "stale", "missing",
    }, "status() must always emit all seven verdict counters"
    assert counts == {
        "pass": 2,
        "fail": 1,
        "blocked": 0,
        "indeterminate": 0,
        "unknown": 0,
        "stale": 0,
        "missing": 0,
    }
    assert status["verdict"] == "FAIL"
    assert status["campaign"]["status"] == "running"

    rerun = "RUN-ac34-tc-02-rerun"
    service.record_case_result(
        campaign_id, "TC-02", run_id=rerun,
        evidence_dir=_bundle(evidence, "TC-02", rerun), **PASS,
    )
    assert service.status(campaign_id)["verdict"] == "PASS"


def test_ac34_pass_on_a_non_git_build_increments_the_stale_counter(db, service, evidence):
    """AC-34's seventh counter is observed, not merely emitted (review R1 / M2).

    A PASS recorded on a campaign with no resolved git build counts as `stale`
    — it can never be reused — while the campaign verdict stays PASS.
    """
    campaign_id = _history(
        service, db, ["TC-01"], {"TC-01": PASS}, build_path=None, evidence=evidence,
    )
    assert _row(db, campaign_id)["build_identity"] != "git"

    status = service.status(campaign_id)
    assert status["counts"]["pass"] == 1
    assert status["counts"]["stale"] == 1, (
        "a PASS on a non-git build must increment counts['stale']"
    )
    assert status["verdict"] == "PASS"


def test_ac34_case_without_any_run_blocks_the_campaign_verdict(db, service, evidence):
    campaign_id = service.design(PROJECT_ID, ["TC-01", "TC-02"])
    service.start(campaign_id)
    run_id = "RUN-ac34-tc-01"
    service.record_case_result(
        campaign_id, "TC-01", duration_ms=1, run_id=run_id,
        evidence_dir=_bundle(evidence, "TC-01", run_id), **PASS,
    )

    status = service.status(campaign_id)
    assert status["counts"]["missing"] == 1
    assert status["verdict"] == "BLOCKED", "a designed-but-unrun case must block, not pass"


def test_sec_m13_02_pass_without_evidence_records_unknown_and_is_not_reused(db, service):
    """SEC-M13-02 closure: the PASS gate is unconditional.

    A PASS recorded with no ``evidence_dir`` must land as UNKNOWN and must never
    be reused by ``resume`` — the old ``and evidence_dir`` short-circuit let a
    bundle-less PASS stay reusable forever.
    """
    campaign_id = service.design(PROJECT_ID, ["TC-01"], build_path=WORKSPACE_ROOT)
    service.start(campaign_id)
    run = service.record_case_result(
        campaign_id, "TC-01", passed=2, failed=0, skipped=0, exit_code=0, duration_ms=5,
    )

    assert run["verdict"] == "UNKNOWN", (
        "SEC-M13-02: a PASS with no evidence_dir must be recorded UNKNOWN"
    )
    stored = db.execute(
        "SELECT verdict, summary_text FROM execution_runs"
        " WHERE campaign_id = ? AND case_id = 'TC-01'",
        (campaign_id,),
    ).fetchone()
    assert stored["verdict"] == "UNKNOWN", "the stored row, not just the return, is UNKNOWN"
    assert "evidence" in (stored["summary_text"] or "").lower(), (
        "the UNKNOWN row must say why it was refused"
    )

    fresh = service.design(PROJECT_ID, ["TC-01"], build_path=WORKSPACE_ROOT)
    plan = service.resume(fresh)
    assert plan["reused"] == [], "an UNKNOWN run must never be reused as a PASS"
    assert plan["missing"] == ["TC-01"]


# --------------------------------------------------------------------------
# AC-35 — additive, idempotent migration over a legacy database
# --------------------------------------------------------------------------

LEGACY_DDL = """
CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL, target_url TEXT,
  target_framework TEXT DEFAULT 'playwright-python', workspace_path TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, evidence_root_dir TEXT);
CREATE TABLE test_cases (id TEXT PRIMARY KEY, scenario_id TEXT NOT NULL, code TEXT NOT NULL,
  title TEXT NOT NULL, objective TEXT, test_type TEXT NOT NULL, priority TEXT NOT NULL,
  binding_status TEXT NOT NULL DEFAULT 'UNBOUND', review_flag TEXT NOT NULL DEFAULT 'VERIFIED',
  payload_json TEXT NOT NULL, script_path TEXT, last_run_status TEXT DEFAULT 'PENDING',
  heal_confidence REAL, updated_at TEXT NOT NULL);
CREATE TABLE execution_runs (id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
  case_id TEXT, runner_type TEXT NOT NULL, status TEXT NOT NULL, exit_code INTEGER,
  duration_ms INTEGER, summary_text TEXT, evidence_dir TEXT, created_at TEXT NOT NULL);
INSERT INTO projects VALUES ('proj-legacy', 'legacy', NULL, 'playwright-python', NULL,
  '2025-01-01T00:00:00Z', '2025-01-01T00:00:00Z', NULL);
INSERT INTO test_cases VALUES ('TC-LEGACY', 'SC-OLD', 'TC-LEGACY', 'old case', NULL, 'e2e',
  'P1', 'BOUND', 'VERIFIED', '{}', NULL, 'FAIL', NULL, '2025-01-01T00:00:00Z');
INSERT INTO execution_runs VALUES ('RUN-LEGACY', 'proj-legacy', 'TC-LEGACY', 'playwright',
  'completed', 1, 42, 'boom', 'evidence/old', '2025-01-01T00:00:00Z');
"""

NEW_RUN_COLUMNS = ("campaign_id", "build_sha", "verdict", "check_results_json")


def test_ac35_legacy_database_upgrades_in_place_without_losing_rows(tmp_path):
    conn = open_connection(tmp_path / "legacy.sqlite")
    conn.executescript(LEGACY_DDL)
    conn.commit()

    ensure_campaign_schema(conn)
    ensure_campaign_schema(conn)  # idempotent: a second run changes nothing

    columns = [row[1] for row in conn.execute("PRAGMA table_info(execution_runs)").fetchall()]
    for column in NEW_RUN_COLUMNS:
        assert columns.count(column) == 1, f"{column} must be added exactly once"

    campaigns = conn.execute(
        "SELECT COUNT(*) AS n FROM sqlite_master WHERE type='table' AND name='campaigns'"
    ).fetchone()
    assert campaigns["n"] == 1

    legacy = conn.execute("SELECT * FROM execution_runs WHERE id = 'RUN-LEGACY'").fetchone()
    assert legacy["summary_text"] == "boom" and legacy["exit_code"] == 1
    assert legacy["verdict"] == "UNKNOWN", "a pre-campaign run has no verdict: UNKNOWN, not a guess"
    conn.close()


# --------------------------------------------------------------------------
# F-3 (security closure, WO-1/WO-2) — tenant boundaries on all three writes
# --------------------------------------------------------------------------

def _add_second_tenant(conn) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("proj-other", "Other tenant", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S2', 'proj-other', 'S2', 'other story', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC2', 'S2', 'SC2', 'other scenario', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json,"
        " updated_at) VALUES ('TC-B', 'SC2', 'TC-B', 'other case', 'e2e', 'P1', '{}',"
        " '2026-01-01T00:00:00Z')"
    )
    conn.commit()


def test_f3_cross_project_case_is_refused_by_design(tmp_path):
    conn = open_connection(tmp_path / "tenancy.sqlite")
    initialize_schema(conn)
    _seed(conn, ["TC-A"])
    _add_second_tenant(conn)
    service = CampaignService(Repository(conn))

    with pytest.raises(KeyError):
        service.design(PROJECT_ID, ["TC-B"])
    assert conn.execute("SELECT COUNT(*) AS n FROM campaigns").fetchone()["n"] == 0, (
        "a refused design must not leave a campaign row behind"
    )
    conn.close()


def test_f3_case_outside_the_pinned_set_is_refused_by_record(tmp_path):
    conn = open_connection(tmp_path / "tenancy-record.sqlite")
    initialize_schema(conn)
    _seed(conn, ["TC-A"])
    _add_second_tenant(conn)
    service = CampaignService(Repository(conn))
    campaign_id = service.design(PROJECT_ID, ["TC-A"])
    service.start(campaign_id)

    with pytest.raises(KeyError):
        service.record_case_result(
            campaign_id, "TC-B", passed=1, failed=0, skipped=0, exit_code=0, duration_ms=1
        )
    assert conn.execute(
        "SELECT COUNT(*) AS n FROM execution_runs WHERE campaign_id = ?", (campaign_id,)
    ).fetchone()["n"] == 0
    conn.close()


def test_f3_foreign_run_is_refused_by_insert_healing_patch(tmp_path):
    conn = open_connection(tmp_path / "tenancy-patch.sqlite")
    initialize_schema(conn)
    _seed(conn, ["TC-A"])
    _add_second_tenant(conn)
    repo = Repository(conn)
    service = CampaignService(repo)
    campaign_id = service.design(PROJECT_ID, ["TC-A"])
    service.start(campaign_id)
    run = service.record_case_result(
        campaign_id, "TC-A", passed=1, failed=0, skipped=0, exit_code=0, duration_ms=1
    )

    with pytest.raises(ValueError):
        repo.insert_healing_patch(
            run_id=run["run_id"], case_id="TC-A", confidence=0.91,
            loop_tier="PERSIST_DIFF_085", old_selector="#a", new_selector="#b",
            unified_diff="--- a/x.py\n+++ b/x.py\n", project_id="proj-other",
        )
    assert conn.execute("SELECT COUNT(*) AS n FROM healing_patches").fetchone()["n"] == 0
    conn.close()
