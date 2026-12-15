"""Evidence-root binding for CampaignService callers.

`_evidence_dir_bound` validates the evidence path's last three segments
(project/run/case) and, when a root is known, that the path lies inside it.
The root comes from the project row, an injected `evidence_root`, or — for
callers that do not inject the store — the process's configured evidence root
environment (`AI_QA_EVIDENCE_ROOT` / `QA_EVIDENCE_ROOT`). With no root
configured the historical tail-only check remains (the F-052 oracle writes
bundles under tmp_path with no project root).
"""
from __future__ import annotations

import sqlite3

from app.campaigns.service import CampaignService


def _conn(project_root: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE projects (id TEXT PRIMARY KEY, evidence_root_dir TEXT)")
    conn.execute("INSERT INTO projects VALUES ('P-1', ?)", (project_root,))
    return conn


def _service(evidence_root=None) -> CampaignService:
    return CampaignService(object(), evidence_root=evidence_root)


def test_env_evidence_root_binds_when_caller_does_not_inject(tmp_path, monkeypatch):
    root = tmp_path / "evidence"
    in_bundle = root / "P-1" / "RUN-1" / "TC-1"
    outside = tmp_path / "elsewhere" / "P-1" / "RUN-1" / "TC-1"
    in_bundle.mkdir(parents=True)
    outside.mkdir(parents=True)
    monkeypatch.setenv("AI_QA_EVIDENCE_ROOT", str(root))
    service = _service()
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(in_bundle))
        is True
    )
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(outside))
        is False
    )


def test_qa_evidence_root_env_is_also_honoured(tmp_path, monkeypatch):
    root = tmp_path / "evidence"
    outside = tmp_path / "elsewhere" / "P-1" / "RUN-2" / "TC-1"
    outside.mkdir(parents=True)
    monkeypatch.delenv("AI_QA_EVIDENCE_ROOT", raising=False)
    monkeypatch.setenv("QA_EVIDENCE_ROOT", str(root))
    assert (
        _service()._evidence_dir_bound(
            _conn(), "P-1", "TC-1", "RUN-2", str(outside)
        )
        is False
    )


def test_blank_env_evidence_root_fails_closed(tmp_path, monkeypatch):
    bundle = tmp_path / "anywhere" / "P-1" / "RUN-1" / "TC-1"
    bundle.mkdir(parents=True)
    monkeypatch.setenv("AI_QA_EVIDENCE_ROOT", "   ")
    monkeypatch.delenv("QA_EVIDENCE_ROOT", raising=False)
    service = _service()
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(bundle))
        is False
    )


def test_explicit_evidence_root_wins_over_env(tmp_path, monkeypatch):
    explicit = tmp_path / "explicit"
    env_root = tmp_path / "envroot"
    in_bundle = explicit / "P-1" / "RUN-1" / "TC-1"
    in_bundle.mkdir(parents=True)
    monkeypatch.setenv("AI_QA_EVIDENCE_ROOT", str(env_root))
    service = _service(evidence_root=explicit)
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(in_bundle))
        is True
    )


def test_no_root_configured_keeps_tail_only_compatibility(tmp_path, monkeypatch):
    monkeypatch.delenv("AI_QA_EVIDENCE_ROOT", raising=False)
    monkeypatch.delenv("QA_EVIDENCE_ROOT", raising=False)
    good = tmp_path / "anywhere" / "P-1" / "RUN-1" / "TC-1"
    bad = tmp_path / "anywhere" / "P-1" / "RUN-1" / "TC-OTHER"
    good.mkdir(parents=True)
    bad.mkdir(parents=True)
    service = _service()
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(good)) is True
    )
    assert (
        service._evidence_dir_bound(_conn(), "P-1", "TC-1", "RUN-1", str(bad)) is False
    )


def test_project_configured_root_is_checked_even_without_env(tmp_path, monkeypatch):
    monkeypatch.delenv("AI_QA_EVIDENCE_ROOT", raising=False)
    monkeypatch.delenv("QA_EVIDENCE_ROOT", raising=False)
    project_root = tmp_path / "project-evidence"
    inside = project_root / "P-1" / "RUN-1" / "TC-1"
    outside = tmp_path / "other" / "P-1" / "RUN-1" / "TC-1"
    inside.mkdir(parents=True)
    outside.mkdir(parents=True)
    service = _service()
    assert (
        service._evidence_dir_bound(
            _conn(str(project_root)), "P-1", "TC-1", "RUN-1", str(inside)
        )
        is True
    )
    assert (
        service._evidence_dir_bound(
            _conn(str(project_root)), "P-1", "TC-1", "RUN-1", str(outside)
        )
        is False
    )
