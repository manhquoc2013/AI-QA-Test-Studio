"""Developer slice test for M-035 / F-115 misunderstanding detection.

Drives ``scan_misunderstandings`` through a stubbed F-127 seam and the route
body model. The frozen acceptance oracle stays
``test_f115_misunderstanding_detector.py`` (QA-owned).
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from app.api.learning_router import MisunderstandingScanBody, router
from app.evaluation.cross_model import CrossModelError
from app.learning import misunderstanding as mis
from work_evaluation_oracle_support import fresh_db, seed_project

PROJECT_ID = "P-SLICE-115"
API_KEY_SENTINEL = "sk-" + "proj-SliceSentinelAbCdEf1234567890xyz"
MASKED_KEY = "[REDACTED_" + "API_KEY]"


class _Settings:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def resolve(self, *, key: str, scope: str, scope_id: str = "") -> Any:
        if scope == "global":
            return SimpleNamespace(
                value=self.enabled, source={"scope": "global", "scope_id": ""}
            )
        return SimpleNamespace(value=False, source={"scope": "default"})


class _Repo:
    def __init__(self, conn: Any, cases: list[dict[str, Any]] | None = None) -> None:
        self._conn = conn
        self._cases = cases or []

    def list_project_test_cases(self, project_id: str) -> list[dict[str, Any]]:
        return [c for c in self._cases if c.get("project_id") == project_id]

    def write_tx(self, fn: Any) -> Any:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            value = fn(self._conn)
            self._conn.commit()
            return value
        except BaseException:
            self._conn.rollback()
            raise


def _memory_rows(conn: Any) -> list[dict[str, Any]]:
    conn.commit()
    rows = conn.execute("SELECT * FROM project_memories").fetchall()
    keys = [d[0] for d in conn.execute("SELECT * FROM project_memories LIMIT 1").description]
    return [dict(zip(keys, tuple(row))) for row in rows]


def _patch_eval(monkeypatch: pytest.MonkeyPatch, handler: Any) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def fake(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return handler(**kwargs)

    monkeypatch.setattr(mis, "evaluate_cases", fake)
    return calls


def _result(case_id: str, status: str, verdict: str | None = None, **extra: Any) -> dict[str, Any]:
    base = {
        "case_id": case_id,
        "status": status,
        "verdict": verdict,
        "confidence": extra.pop("confidence", None),
        "requirement_chunk_ids": extra.pop("requirement_chunk_ids", []),
        "regeneration_hint": extra.pop("regeneration_hint", ""),
        "generator_model": "gpt-4o-mini",
        "evaluator_model": "gpt-4o",
    }
    base.update(extra)
    return base


@pytest.fixture()
def db(tmp_path: Path) -> Any:
    conn = fresh_db(tmp_path, "slice115.db")
    seed_project(conn, PROJECT_ID)
    yield conn
    conn.close()


def test_flagged_only_writes_entry_with_provenance_and_masked_hint(
    db: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _Repo(db)
    _patch_eval(
        monkeypatch,
        lambda **_: {
            "status": "ok",
            "generator_model": "gpt-4o-mini",
            "evaluator_model": "gpt-4o",
            "results": [
                _result(
                    "TC-1",
                    "flagged",
                    "misunderstood",
                    confidence=0.85,
                    requirement_chunk_ids=["CH-2", "CH-1"],
                    regeneration_hint=f"fix locator with {API_KEY_SENTINEL}",
                ),
                _result(
                    "TC-2", "ok", "aligned", confidence=0.95,
                    requirement_chunk_ids=["CH-3"],
                ),
                _result("TC-3", "no_requirement_context"),
            ],
        },
    )
    out = mis.scan_misunderstandings(
        db, _Settings(True), repo, None,
        project_id=PROJECT_ID, case_ids=["TC-1", "TC-2", "TC-3"],
    )
    assert out["status"] == "ok"
    assert out["scanned"] == 3
    assert sum(out["counts"].values()) == 3
    assert len(out["entries"]) == 1 and len(out["proposals"]) == 1
    entry = out["entries"][0]
    assert entry["case_id"] == "TC-1" and entry["created"] is True
    assert entry["verdict"] == "misunderstood"
    assert entry["confidence"] == pytest.approx(0.85)

    proposal = out["proposals"][0]
    assert proposal["requirement_chunk_ids"] == ["CH-2", "CH-1"]
    assert MASKED_KEY in proposal["regeneration_hint"]
    assert API_KEY_SENTINEL not in str(out)
    assert "gpt-4o-mini" not in str(proposal)

    rows = _memory_rows(db)
    assert len(rows) == 1
    row = rows[0]
    assert row["kind"] == "decision"
    assert row["source_kind"] == "learning.misunderstanding"
    assert row["content"].startswith("[misunderstanding]")
    assert "case=TC-1" in row["content"]
    assert "verdict=misunderstood" in row["content"]
    assert "CH-1,CH-2" in row["content"]
    assert MASKED_KEY in row["content"] and API_KEY_SENTINEL not in row["content"]
    for field in ("case_id", "verdict", "generator_model", "evaluator_model", "key"):
        assert f'"{field}"' in row["provenance_json"]
    assert "CH-1" in row["provenance_json"] and "gpt-4o-mini" in row["provenance_json"]


def test_repeat_scan_is_idempotent_by_key(
    db: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _Repo(db)

    def scan_verdict(verdict: str, confidence: float, hint: str) -> dict[str, Any]:
        _patch_eval(
            monkeypatch,
            lambda **_: {
                "status": "ok",
                "results": [
                    _result(
                        "TC-9", "flagged", verdict,
                        confidence=confidence, requirement_chunk_ids=["CH-9"],
                        regeneration_hint=hint,
                    )
                ],
            },
        )
        return mis.scan_misunderstandings(
            db, _Settings(True), repo, None,
            project_id=PROJECT_ID, case_ids=["TC-9"],
        )

    first = scan_verdict("misunderstood", 0.8, "hint-a")
    second = scan_verdict("misunderstood", 0.72, "hint-b")
    assert first["entries"][0]["created"] is True
    assert second["entries"][0]["created"] is False
    assert second["entries"][0]["memory_id"] == first["entries"][0]["memory_id"]
    assert len(_memory_rows(db)) == 1

    third = scan_verdict("uncertain", 0.55, "hint-c")
    assert third["entries"][0]["created"] is True
    assert third["entries"][0]["memory_id"] != first["entries"][0]["memory_id"]
    assert len(_memory_rows(db)) == 2


def test_disabled_and_error_paths_write_nothing(
    db: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _Repo(db)

    calls = _patch_eval(monkeypatch, lambda **_: pytest.fail("must not call F-127"))
    off = mis.scan_misunderstandings(
        db, _Settings(False), repo, None,
        project_id=PROJECT_ID, case_ids=["TC-1"],
    )
    assert off["status"] == "disabled"
    assert off["entries"] == [] and off["proposals"] == []
    assert calls == []
    assert _memory_rows(db) == []

    _patch_eval(
        monkeypatch,
        lambda **_: {"status": "disabled", "results": [_result("TC-1", "disabled")]},
    )
    downstream_off = mis.scan_misunderstandings(
        db, _Settings(True), repo, None,
        project_id=PROJECT_ID, case_ids=["TC-1"],
    )
    assert downstream_off["status"] == "disabled"
    assert _memory_rows(db) == []

    def boom(**_: Any) -> Any:
        raise CrossModelError("same_model", "single-model provider", status=409)

    _patch_eval(monkeypatch, boom)
    with pytest.raises(CrossModelError) as excinfo:
        mis.scan_misunderstandings(
            db, _Settings(True), repo, None,
            project_id=PROJECT_ID, case_ids=["TC-1"],
        )
    assert excinfo.value.code == "same_model"
    assert _memory_rows(db) == []


def test_case_ids_default_and_empty_project(
    db: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _Repo(
        db,
        [
            {"id": "TC-A", "project_id": PROJECT_ID},
            {"id": "TC-B", "project_id": PROJECT_ID},
            {"id": "TC-X", "project_id": "OTHER"},
        ],
    )
    calls = _patch_eval(
        monkeypatch,
        lambda **_: {"status": "ok", "results": [_result("TC-A", "ok", "aligned")]},
    )
    mis.scan_misunderstandings(
        db, _Settings(True), repo, None, project_id=PROJECT_ID
    )
    assert calls and calls[0]["case_ids"] == ["TC-A", "TC-B"]

    empty = _Repo(db, [])
    calls = _patch_eval(monkeypatch, lambda **_: pytest.fail("must not call F-127"))
    out = mis.scan_misunderstandings(
        db, _Settings(True), empty, None, project_id=PROJECT_ID
    )
    assert out["status"] == "no_cases"
    assert calls == []
    assert _memory_rows(db) == []


def test_route_body_contract_and_router_registration() -> None:
    body = MisunderstandingScanBody(project_id=PROJECT_ID)
    assert body.case_ids is None
    assert MisunderstandingScanBody(project_id=PROJECT_ID, case_ids=["TC-1"]).case_ids == ["TC-1"]
    with pytest.raises(ValidationError):
        MisunderstandingScanBody.model_validate({"project_id": PROJECT_ID, "unexpected": True})
    with pytest.raises(ValidationError):
        MisunderstandingScanBody(project_id="")
    routes: dict[str, set[str]] = {}
    pending: list[object] = list(router.routes)
    while pending:
        route = pending.pop()
        path = getattr(route, "path", None)
        methods = getattr(route, "methods", None)
        if isinstance(path, str) and methods:
            routes[path] = set(methods)
            continue
        nested = getattr(route, "routes", None)
        if nested is None:
            inner = getattr(route, "router", None)
            nested = getattr(inner, "routes", None) if inner is not None else None
        if nested:
            pending.extend(nested)
    assert "POST" in routes["/learning/misunderstanding-scan"]
