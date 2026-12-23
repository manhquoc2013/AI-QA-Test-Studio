"""Developer slice test for M-035 / F-116 recurrent failure optimizer.

Drives ``ingest_recurrent_failure``/``ingest_project_recurrent_failures`` over
the ``repeat:v1:`` healing rows and the route mount. The frozen acceptance
oracle stays ``test_f116_recurrent_failure_optimizer.py`` (QA-owned).
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.learning_recurrent_router import RecurrentIngestBody, router
from app.learning.guidance import guidance_block
from app.learning.hooks import after_recurrent_heal
from app.learning.recurrent import (
    KIND_BY_PATCH_KIND,
    ingest_project_recurrent_failures,
    ingest_recurrent_failure,
)
from app.memory.store import MemoryStore
from learning_oracle_support import (
    API_KEY_SENTINEL,
    MASKED_API_KEY,
    PROJECT_ID,
    enabled_app,
    fresh_db,
    insert_case,
    insert_repeat_patch,
    insert_run,
    learning_rows,
    parse_provenance,
    seed_project,
    snapshot_counts,
)

ROUTE = "/learning/recurrent-failures/ingest"


def _seed(tmp_path: Path) -> tuple[Any, Any, Any, str, str, list[dict[str, str]]]:
    conn = fresh_db(tmp_path, "slice.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    case_id, run_id = "TC-S1", "RUN-S1"
    insert_case(
        conn,
        case_id=case_id,
        title="Slice case",
        project_id=PROJECT_ID,
        steps=[{"step_no": 1, "action": "open", "expected_result": "ok"}],
    )
    evidence_dir = tmp_path / "ev"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    log = evidence_dir / "runner_log.txt"
    log.write_text("log for slice\n", encoding="utf-8")
    import hashlib

    digest = hashlib.sha256(log.read_bytes()).hexdigest()
    insert_run(conn, run_id, case_id, project_id=PROJECT_ID, evidence_dir=str(evidence_dir))
    return conn, app.state.repository, settings, case_id, run_id, [{"file": "runner_log.txt", "sha256": digest}]


def test_slice_patch_ingest_maps_masks_and_dedupes(tmp_path):
    conn, repo, settings, case_id, run_id, refs = _seed(tmp_path)
    sig = f"sig-slice-{API_KEY_SENTINEL}"
    insert_repeat_patch(
        conn,
        patch_id="P-S1",
        run_id=run_id,
        case_id=case_id,
        kind="locator",
        signature=sig,
        target="#login",
        evidence_refs=refs,
    )
    first = ingest_recurrent_failure(
        conn, settings, repo, project_id=PROJECT_ID, patch_id="P-S1"
    )
    assert first["status"] == "ok" and first["created"] is True, first
    rows = learning_rows(conn, PROJECT_ID)
    assert len(rows) == 1
    row = rows[0]
    assert KIND_BY_PATCH_KIND["locator"] == row["kind"] == "selector"
    assert row["source_kind"] == "learning.recurrent_failure"
    assert API_KEY_SENTINEL not in row["content"] and MASKED_API_KEY in row["content"]
    prov = parse_provenance(row)
    assert prov["patch_kind"] == "locator" and prov["case_id"] == case_id
    assert prov["key"]["patch_kind"] == "locator"

    again = ingest_recurrent_failure(
        conn, settings, repo, project_id=PROJECT_ID, patch_id="P-S1"
    )
    assert again["status"] == "ok" and again["created"] is False
    assert again["entry"]["id"] == first["entry"]["id"]
    assert len(learning_rows(conn, PROJECT_ID)) == 1

    outcome = {
        "case_id": case_id,
        "run_id": run_id,
        "patch_kind": "logic",
        "signature": "sig-slice-logic",
        "target": "step:2",
        "evidence_refs": refs,
    }
    second = ingest_recurrent_failure(
        conn, settings, repo, project_id=PROJECT_ID, outcome=outcome
    )
    assert second["created"] is True and second["entry"]["kind"] == "convention"
    assert len(learning_rows(conn, PROJECT_ID)) == 2


def test_slice_disabled_and_invalid_inputs_write_nothing(tmp_path):
    conn, repo, settings, case_id, run_id, refs = _seed(tmp_path)
    disabled = SimpleNamespace(
        resolve=lambda **kwargs: SimpleNamespace(
            value=False, source={"scope": kwargs.get("scope")}
        )
    )
    counts = snapshot_counts(conn)
    result = ingest_recurrent_failure(
        conn, disabled, repo, project_id=PROJECT_ID, patch_id="missing"
    )
    assert result == {
        "status": "disabled",
        "project_id": PROJECT_ID,
        "created": False,
        "entry": None,
    }
    project_result = ingest_project_recurrent_failures(
        conn, disabled, repo, project_id=PROJECT_ID
    )
    assert project_result["status"] == "disabled"
    assert learning_rows(conn) == []
    assert snapshot_counts(conn) == counts

    bad = ingest_recurrent_failure(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome={
            "case_id": case_id,
            "run_id": run_id,
            "evidence_refs": [{"file": "missing.log", "sha256": "0" * 64}],
        },
    )
    assert bad["status"] == "insufficient_evidence" and bad["created"] is False
    assert snapshot_counts(conn) == counts


def test_slice_guidance_admits_only_learning_source_kinds(tmp_path):
    conn, repo, settings, _case_id, _run_id, _refs = _seed(tmp_path)
    store = MemoryStore(conn, repository=repo)
    learned, learned_created = store.create(
        PROJECT_ID,
        "convention",
        "token-slice-kind learned entry",
        source_kind="learning.recurrent_failure",
        provenance={"failure_signature": "sig-kind-1"},
    )
    assert learned_created, learned
    excluded, excluded_created = store.create(
        PROJECT_ID,
        "convention",
        "token-slice-kind guidance entry",
        source_kind="learning.guidance",
        provenance={"failure_signature": "sig-kind-2"},
    )
    assert excluded_created, excluded
    block = guidance_block(
        conn, settings, project_id=PROJECT_ID, query="token-slice-kind"
    )
    assert "learned entry" in block, block
    assert "guidance entry" not in block, block


def test_slice_recurrent_heal_hook_takes_case_and_run_id_for_producer_outcome(tmp_path):
    conn, repo, settings, case_id, run_id, refs = _seed(tmp_path)
    outcome = {
        "status": "patch_persisted",
        "label": "logic",
        "signature": "sig-slice-hook",
        "evidence_refs": refs,
        "target": "step:2",
        "patch_id": None,
    }
    # The real F-119 outcome omits case_id/run_id: without them nothing is written.
    missing = after_recurrent_heal(
        conn, settings, repo, project_id=PROJECT_ID, outcome=outcome
    )
    assert missing["status"] == "insufficient_evidence", missing
    assert missing["created"] is False
    assert learning_rows(conn, PROJECT_ID) == []

    result = after_recurrent_heal(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome=outcome,
        case_id=case_id,
        run_id=run_id,
    )
    assert result["status"] == "ok" and result["created"] is True, result
    rows = learning_rows(conn, PROJECT_ID)
    assert len(rows) == 1 and rows[0]["kind"] == "convention"
    prov = parse_provenance(rows[0])
    assert prov["case_id"] == case_id and prov["run_id"] == run_id


def test_slice_route_mounted_and_body_forbids_extra():
    paths: dict[str, set[str]] = {}
    for route in router.routes:
        path = getattr(route, "path", None)
        if isinstance(path, str):
            paths[path] = set(getattr(route, "methods", set()) or set())
    assert "POST" in paths[ROUTE]
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    resp = client.post(ROUTE, json={"project_id": "p1", "unexpected": True})
    assert resp.status_code == 422
    try:
        RecurrentIngestBody.model_validate({"project_id": ""})
    except Exception:
        pass
    else:  # pragma: no cover
        raise AssertionError("empty project_id must be rejected")
    assert json.dumps({"ok": True})
