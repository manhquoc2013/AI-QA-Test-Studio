"""M-025/F-088 (B-1 rework): RunnerHealer vision_locator hook dispatch tests.

Covers the D2-shaped ``vision_context`` payload (``a11y_text`` + viewport
mapping ``{"width", "height"}``): RESOLVED yields HEALED with proposal None;
any other outcome falls through to the existing heal loop untouched; the
legacy 2-element viewport shape still parses.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from app.agents.runner_healer import RunnerHealer
from app.browser.playwright_binding import RunResult


class _Repo:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.recorded: list[dict] = []

    def record_case_result(self, **kwargs):
        self.recorded.append(kwargs)
        return {"run_id": kwargs["run_id"]}


class _Evidence:
    root = "evidence"

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def record_text(self, **kwargs):
        self.entries.append(kwargs)
        return Path("evidence") / str(kwargs.get("run_id")) / "runner_log.txt"

    def case_dir(self, project_id: str, run_id: str, case_id: str) -> Path:
        return Path("evidence") / project_id / run_id / case_id

    def render_report(self, *args, **kwargs) -> None:
        return None


class _Client:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def run_tests(self, **kwargs) -> RunResult:
        self.calls.append(kwargs)
        return RunResult(
            run_id=str(kwargs["run_id"]),
            timed_out=False,
            exit_code=1,
            passed=0,
            failed=1,
            skipped=0,
            stdout_tail="locator failure",
            duration_ms=7,
            evidence_dir="",
        )


def _conn_with_payload(payload: dict) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE test_cases (id TEXT PRIMARY KEY, payload_json TEXT)")
    conn.execute(
        "INSERT INTO test_cases (id, payload_json) VALUES (?, ?)",
        ("TC-HOOK", json.dumps(payload)),
    )
    conn.commit()
    return conn


def _healer(conn, *, vision_locator, heal_provider=None) -> tuple[Any, _Repo, _Evidence]:
    repo = _Repo(conn)
    evidence = _Evidence()
    healer = RunnerHealer(
        repo=repo,
        evidence=evidence,
        runner_binary=Path("C:/bin/qa-runner-mcp"),
        max_attempts=2,
        heal_provider=heal_provider,
        vision_locator=vision_locator,
    )
    return healer, repo, evidence


D2_PAYLOAD = {
    "command": "python",
    "args": ["-c", "pass"],
    "timeout_sec": 10,
    "error_kind": "locator",
    "vision_context": {
        "step_no": 2,
        "expected_role": "button",
        "expected_name": "Save",
        "a11y_matches": 0,
        "a11y_text": "button 'Save'",
        "viewport": {"width": 1280, "height": 720},
    },
}


def test_d2_payload_resolved_yields_healed_without_heal_provider_or_patch() -> None:
    requests: list = []
    heal_calls: list[int] = []

    def locator(request):
        requests.append(request)
        return SimpleNamespace(
            outcome="RESOLVED",
            candidate={"selector": "button:has-text('Save')"},
            unified_diff=None,
            confidence=None,
        )

    def heal_provider(case_id, attempt):
        heal_calls.append(attempt)
        return None

    conn = _conn_with_payload(D2_PAYLOAD)
    healer, repo, _ = _healer(conn, vision_locator=locator, heal_provider=heal_provider)
    result = healer._run_case(
        _Client(), {"project_id": "proj-hook", "campaign_id": "camp-hook"}, "TC-HOOK"
    )

    assert result["status"] == "HEALED"
    assert heal_calls == [], "existing heal loop must not run after RESOLVED"
    assert len(requests) == 1
    request = requests[0]
    assert request.text == "button 'Save'", "D2 a11y_text must reach the model"
    assert request.viewport == (1280, 720), "viewport mapping must normalize to (w, h)"
    assert request.step_no == 2
    assert request.expected_role == "button"
    assert request.expected_name == "Save"
    assert request.project_id == "proj-hook"
    assert request.case_id == "TC-HOOK"
    assert repo.recorded[-1]["case_status"] == "HEALED"
    assert "unified_diff" not in json.dumps(repo.recorded[-1], default=str).lower()


def test_refusal_falls_through_to_existing_heal_loop() -> None:
    requests: list = []
    heal_calls: list[int] = []

    def locator(request):
        requests.append(request)
        return SimpleNamespace(outcome="REJECTED", candidate=None)

    def heal_provider(case_id, attempt):
        heal_calls.append(attempt)
        return {
            "confidence": 0.7,
            "old_selector": "button#old",
            "new_selector": "button:has-text('Save')",
            "file_path": "pom/tc_hook.py",
            "old_source": "old",
            "new_source": "new",
        }

    conn = _conn_with_payload(D2_PAYLOAD)
    healer, repo, _ = _healer(conn, vision_locator=locator, heal_provider=heal_provider)
    result = healer._run_case(
        _Client(), {"project_id": "proj-hook", "campaign_id": "camp-hook"}, "TC-HOOK"
    )

    assert len(requests) == 1 and requests[0].text == "button 'Save'"
    assert heal_calls == [2], "refusal must fall through to the existing heal loop"
    assert result["status"] == "HEALED"
    assert repo.recorded[-1]["case_status"] == "HEALED"


def test_a11y_unique_match_skips_hook_and_legacy_shapes_still_parse() -> None:
    calls: list = []

    def locator(request):
        calls.append(request)
        return SimpleNamespace(outcome="RESOLVED", candidate={"selector": "x"})

    unique_payload = json.loads(json.dumps(D2_PAYLOAD))
    unique_payload["vision_context"]["a11y_matches"] = 1
    conn = _conn_with_payload(unique_payload)
    healer, _, _ = _healer(conn, vision_locator=locator)
    healer._run_case(
        _Client(), {"project_id": "proj-hook", "campaign_id": "camp-hook"}, "TC-HOOK"
    )
    assert calls == [], "a11y_matches == 1 must not enter the vision hook"

    legacy_payload = json.loads(json.dumps(D2_PAYLOAD))
    legacy_payload["vision_context"] = {
        "step_no": 1,
        "a11y_matches": 0,
        "text": "legacy a11y text",
        "viewport": [1024, 768],
    }
    conn2 = _conn_with_payload(legacy_payload)
    healer2, _, _ = _healer(conn2, vision_locator=locator)
    healer2._run_case(
        _Client(), {"project_id": "proj-hook", "campaign_id": "camp-hook"}, "TC-HOOK"
    )
    assert len(calls) == 1
    assert calls[0].text == "legacy a11y text"
    assert calls[0].viewport == (1024, 768)
