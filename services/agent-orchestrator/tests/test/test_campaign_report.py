"""Campaign report and parallel-safe evidence manifests (F-045 / F-047).

Two deliverables in one file because they answer the same requirement: a run
that reports what happened must also keep its evidence intact when the runner
executes independent cases at the same time.

* ``campaign_report.write`` produces the campaign page and its JSON summary.
* ``EvidenceStore.record`` appends to a per-case ``manifest.json``; twenty
  parallel writers in one case dir must all survive.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app.evidence import campaign_report
from app.evidence.store import EvidenceError, EvidenceStore


def _summary(**over: object) -> dict:
    payload: dict = {
        "campaign_id": "CMP-1",
        "project_id": "PRJ-1",
        "started_at": "2026-12-14T10:00:00Z",
        "finished_at": "2026-12-14T10:00:09Z",
        "duration_ms": 9000,
        "counts": {"total": 3, "passed": 1, "failed": 2, "unknown": 0, "skipped": 0},
        "cases": [
            {"case_id": "TC-1", "run_id": "RUN-1", "status": "pass", "duration_ms": 100},
            {"case_id": "TC-2", "run_id": "RUN-2", "status": "failed", "duration_ms": 200},
            {"case_id": "TC-3", "run_id": "RUN-3", "status": "failed", "duration_ms": 300},
        ],
    }
    payload.update(over)
    return payload


def test_the_report_and_summary_land_beside_each_other(tmp_path: Path) -> None:
    path = campaign_report.write(
        tmp_path, project_id="PRJ-1", campaign_id="CMP-1", summary=_summary()
    )

    assert path == tmp_path / "PRJ-1" / "CMP-1" / "campaign-report.html"
    markup = path.read_text(encoding="utf-8")
    for needle in ("PASS", "FAIL", "TC-1", "TC-3", "RUN-2"):
        assert needle in markup, needle
    data = json.loads(
        (tmp_path / "PRJ-1" / "CMP-1" / "campaign-summary.json").read_text(encoding="utf-8")
    )
    assert data["counts"] == {
        "total": 3,
        "passed": 1,
        "failed": 2,
        "unknown": 0,
        "skipped": 0,
    }
    assert data["failures"] == ["TC-2", "TC-3"]


def test_the_page_escapes_user_text_and_carries_no_external_asset(
    tmp_path: Path,
) -> None:
    payload = _summary(
        cases=[{"case_id": "<script>alert(1)</script>", "run_id": "RUN-1", "status": "pass"}],
        counts={"total": 1, "passed": 1, "failed": 0, "unknown": 0, "skipped": 0},
    )

    markup = campaign_report.write(
        tmp_path, project_id="PRJ-1", campaign_id="CMP-1", summary=payload
    ).read_text(encoding="utf-8")

    assert "<script>alert(1)</script>" not in markup
    assert "&lt;script&gt;" in markup
    assert "http://" not in markup and "https://" not in markup


def test_a_summary_without_fields_still_produces_a_page(tmp_path: Path) -> None:
    path = campaign_report.write(
        tmp_path, project_id="PRJ-1", campaign_id="CMP-1", summary={}
    )

    markup = path.read_text(encoding="utf-8")
    assert "Không có case" in markup
    data = json.loads(
        (tmp_path / "PRJ-1" / "CMP-1" / "campaign-summary.json").read_text(encoding="utf-8")
    )
    assert data["counts"]["total"] == 0


def test_an_unsafe_id_is_refused(tmp_path: Path) -> None:
    with pytest.raises(EvidenceError):
        campaign_report.write(
            tmp_path, project_id="../etc", campaign_id="CMP-1", summary=_summary()
        )


def test_twenty_parallel_appends_keep_every_manifest_entry(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)

    def add(index: int) -> int:
        store.record(
            project_id="PRJ-1",
            run_id="RUN-1",
            case_id="TC-1",
            kind="log",
            filename=f"part-{index}.txt",
            data=f"part {index}".encode("utf-8"),
        )
        return index

    with ThreadPoolExecutor(max_workers=20) as pool:
        assert sorted(pool.map(add, range(20))) == list(range(20))

    manifest = tmp_path / "PRJ-1" / "RUN-1" / "TC-1" / "manifest.json"
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    assert len(entries) == 20, entries
    assert {entry["file"] for entry in entries} == {f"part-{index}.txt" for index in range(20)}
    # No half-written temp file is left for the hash pass to trip over.
    assert not list(manifest.parent.glob("*.part"))
