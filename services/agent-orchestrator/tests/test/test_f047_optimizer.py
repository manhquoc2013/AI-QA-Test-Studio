"""F-047 acceptance oracle — minimal-suite optimizer (AC-53).

Wave 1: authored before implementation; expected red until
``app.agents.optimizer`` ships.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    from app.agents.optimizer import Optimizer
    Optimizer(repo).select(campaign_id, case_ids) -> {"selected": [...], "deferred": [...]}

Rules (BR-3, OD-2): every case whose latest verdict is not PASS is selected;
a case stays selected when it never ran; a PASS is deferred only when it ran on
the same build and the same case_set_hash as the campaign being optimised.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from app.agents.optimizer import Optimizer
from app.campaigns.service import CampaignService
from app.evidence.store import V2_KINDS, EvidenceStore
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection

PROJECT_ID = "proj-optimizer"
CASE_IDS = [f"TC-{index:02d}" for index in range(1, 51)]


def _seed(conn, case_ids) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Optimizer fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')", (PROJECT_ID,),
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


def _git_repo(path: Path) -> Path:
    """A real one-commit git work tree.

    ``design(build_path=...)`` resolves its HEAD through ``git rev-parse`` so
    the campaign carries ``build_identity == "git"`` — the only identity that
    may defer a PASS (F-8 / design:25). A caller-supplied sha defers nothing.
    """
    path.mkdir(parents=True, exist_ok=True)
    config = ["-c", "user.email=qa@example.test", "-c", "user.name=QA"]

    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(path), *config, *args],
            check=True, capture_output=True, text=True,
        )

    git("init", "-q")
    # The marker carries the directory name so two fixture repos never collide
    # on one commit sha (same tree + author + timestamp + message would).
    (path / "marker.txt").write_text(f"build {path.name}\n", encoding="utf-8")
    git("add", "marker.txt")
    git("commit", "-q", "-m", "build")
    return path


@pytest.fixture()
def env(tmp_path):
    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    _seed(conn, CASE_IDS)
    service = CampaignService(Repository(conn))
    return conn, service, _git_repo(tmp_path / "build-a")


@pytest.fixture()
def evidence(tmp_path):
    """A real evidence store, so a seeded PASS can carry a complete bundle."""
    return EvidenceStore(tmp_path / "evidence")


def _bundle(store: EvidenceStore, case_id: str, run_id: str) -> str:
    """Record a complete v2 bundle for one PASS and return its ``evidence_dir``.

    SEC-M13-02: ``record_case_result`` writes PASS only with a complete bundle,
    so a fixture that seeds PASS must produce one. The fixture cases carry an
    empty payload, so their profile is the full browser set.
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


def _history(service, case_ids, verdicts, *, build_path, evidence):
    campaign_id = service.design(PROJECT_ID, case_ids, build_path=build_path)
    service.start(campaign_id)
    for index, (case_id, counts) in enumerate(verdicts.items()):
        bundle = {}
        if counts == PASS:
            run_id = f"RUN-opt-{index}-{case_id}"
            bundle = {
                "run_id": run_id,
                "evidence_dir": _bundle(evidence, case_id, run_id),
            }
        service.record_case_result(
            campaign_id, case_id, duration_ms=5, **counts, **bundle
        )
    return campaign_id


PASS = {"passed": 1, "failed": 0, "skipped": 0, "exit_code": 0}
FAIL = {"passed": 0, "failed": 1, "skipped": 0, "exit_code": 1}


# --------------------------------------------------------------------------
# AC-53 — 30 PASS + 20 failures selects every failure and shrinks the suite
# --------------------------------------------------------------------------

def test_ac53_selected_contains_every_failure_and_is_smaller_than_the_full_set(env, evidence):
    conn, service, build = env
    passing = CASE_IDS[:30]
    failing = CASE_IDS[30:]
    verdicts = {case_id: PASS for case_id in passing}
    verdicts.update({case_id: FAIL for case_id in failing})
    _history(service, CASE_IDS, verdicts, build_path=build, evidence=evidence)

    target = service.design(PROJECT_ID, CASE_IDS, build_path=build)
    plan = Optimizer(Repository(conn)).select(target, CASE_IDS)

    assert set(failing) <= set(plan["selected"]), "every non-PASS case must be selected"
    assert len(plan["selected"]) < 50, "the minimal suite must be smaller than the full set"
    assert set(plan["deferred"]) == set(passing), "PASS on the same build may be deferred"
    assert set(plan["selected"]) | set(plan["deferred"]) == set(CASE_IDS), "no case may be lost"
    assert set(plan["selected"]) & set(plan["deferred"]) == set()


def test_ac53_without_history_the_whole_set_is_selected(env):
    conn, service, build = env
    target = service.design(PROJECT_ID, CASE_IDS, build_path=build)

    plan = Optimizer(Repository(conn)).select(target, CASE_IDS)
    assert plan["selected"] == CASE_IDS
    assert plan["deferred"] == []


def test_ac53_pass_on_a_different_build_is_not_deferred(env, evidence, tmp_path):
    conn, service, build = env
    other = _git_repo(tmp_path / "build-b")
    _history(service, CASE_IDS, {case_id: PASS for case_id in CASE_IDS},
             build_path=build, evidence=evidence)
    target = service.design(PROJECT_ID, CASE_IDS, build_path=other)

    plan = Optimizer(Repository(conn)).select(target, CASE_IDS)
    assert plan["deferred"] == [], "BR-3: PASS is reusable only on the same build"
    assert len(plan["selected"]) == 50


def test_ac53_selection_order_is_deterministic(env, evidence):
    conn, service, build = env
    verdicts = {case_id: (PASS if index % 2 else FAIL) for index, case_id in enumerate(CASE_IDS)}
    _history(service, CASE_IDS, verdicts, build_path=build, evidence=evidence)
    target = service.design(PROJECT_ID, CASE_IDS, build_path=build)
    optimizer = Optimizer(Repository(conn))

    first = optimizer.select(target, CASE_IDS)
    second = optimizer.select(target, CASE_IDS)
    assert first["selected"] == second["selected"]
    assert first["deferred"] == second["deferred"]


def test_ac53_caller_supplied_sha_defers_nothing(env, evidence):
    """F-8: an equal caller-supplied sha is unverified, so it buys no reuse.

    Two-sided oracle — the same history produces zero deferral both for a
    caller-supplied target and for a git target, because the *producing* run's
    identity is caller_supplied. Only the positive test above (git producer and
    git consumer at one HEAD) may defer.
    """
    conn, service, build = env
    history = service.design(PROJECT_ID, CASE_IDS, build_sha="a" * 40)
    service.start(history)
    for index, case_id in enumerate(CASE_IDS):
        run_id = f"RUN-sha-{index}-{case_id}"
        service.record_case_result(
            history, case_id, duration_ms=5, run_id=run_id,
            evidence_dir=_bundle(evidence, case_id, run_id), **PASS,
        )

    optimizer = Optimizer(Repository(conn))
    supplied = service.design(PROJECT_ID, CASE_IDS, build_sha="a" * 40)
    assert optimizer.select(supplied, CASE_IDS)["deferred"] == [], (
        "F-8: a caller_supplied build is unverified and may never defer a PASS"
    )

    git_target = service.design(PROJECT_ID, CASE_IDS, build_path=build)
    assert optimizer.select(git_target, CASE_IDS)["deferred"] == [], (
        "the producing run is caller_supplied, so even a git consumer defers nothing"
    )
