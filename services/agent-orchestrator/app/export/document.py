"""Shared ISO/IEC/IEEE 29119-3 test-document model (M-033 / F-110).

Every export format renders from the one :class:`Document` built here from
the project's test tree, its latest execution run per case, and the verified
evidence entries of that run's bundle. Read-only: this module only reads the
database through the repository and hashes bundle entries via
:func:`app.evidence.store.verify_bundle_dir`; it never writes a row or a file.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.evidence.store import EvidenceError, _segment, verify_bundle_dir

STANDARD = "ISO/IEC/IEEE 29119-3"
EVIDENCE_KINDS: tuple[str, ...] = ("screenshot", "video", "trace", "log")
STATUS_ORDER: tuple[str, ...] = ("PASS", "FAIL", "NOT_RUN")
NO_RUN = "no run"
NO_EVIDENCE = "no evidence"

#: Baseline tag-opener neutralization: user text must never reconstruct a
#: script element in any target format; every other ``<`` stays verbatim so
#: ordinary text such as ``A & B < C > D`` round-trips unchanged.
_SCRIPT_TAG = re.compile(r"<(?=/script|script)", re.IGNORECASE)


def _xml_safe(ch: str) -> bool:
    code = ord(ch)
    if code in (0x9, 0xA, 0xD):
        return True
    if code < 0x20:
        return False
    if 0xD800 <= code <= 0xDFFF:
        return False
    return code not in (0xFFFE, 0xFFFF)


def clean_text(value: Any) -> str:
    """String form with XML-1.0-illegal controls dropped and script tags neutralized."""
    if value is None:
        return ""
    text = "".join(ch for ch in str(value) if _xml_safe(ch))
    return _SCRIPT_TAG.sub("&lt;", text)


def normalize_status(raw: Any) -> str:
    """Display status: ``PENDING``/empty becomes ``NOT_RUN``."""
    value = str(raw or "").strip().upper()
    if not value or value == "PENDING":
        return "NOT_RUN"
    return value


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class StepDoc:
    step_no: int
    action: str
    expected: str


@dataclass(frozen=True)
class RunDoc:
    run_id: str
    status: str
    verdict: str
    run_at: str
    evidence: tuple[str, ...]

    @property
    def evidence_label(self) -> str:
        return ", ".join(self.evidence) if self.evidence else NO_EVIDENCE


@dataclass(frozen=True)
class CaseDoc:
    case_id: str
    code: str
    title: str
    objective: str
    test_type: str
    priority: str
    preconditions: tuple[str, ...]
    steps: tuple[StepDoc, ...]
    postconditions: tuple[str, ...]
    status: str
    run: RunDoc | None

    @property
    def run_id_label(self) -> str:
        return self.run.run_id if self.run is not None else NO_RUN

    @property
    def run_at_label(self) -> str:
        return self.run.run_at if self.run is not None else "—"

    @property
    def evidence_label(self) -> str:
        return self.run.evidence_label if self.run is not None else NO_EVIDENCE


@dataclass(frozen=True)
class ScenarioDoc:
    scenario_id: str
    code: str
    title: str
    description: str
    cases: tuple[CaseDoc, ...]


@dataclass(frozen=True)
class StoryDoc:
    story_id: str
    code: str
    title: str
    description: str
    scenarios: tuple[ScenarioDoc, ...]


@dataclass(frozen=True)
class Document:
    project_id: str
    project_name: str
    generated_at: str
    standard: str
    stories: tuple[StoryDoc, ...]
    cases: tuple[CaseDoc, ...]

    @property
    def total(self) -> int:
        return len(self.cases)

    def status_counts(self) -> list[tuple[str, int]]:
        counts: dict[str, int] = {key: 0 for key in STATUS_ORDER}
        for case in self.cases:
            counts[case.status] = counts.get(case.status, 0) + 1
        ordered = list(STATUS_ORDER)
        ordered += sorted(key for key in counts if key not in STATUS_ORDER)
        return [(key, counts[key]) for key in ordered]


def steps_summary(steps: Sequence[StepDoc]) -> str:
    """One-line step sequence for tabular cells (shared across formats)."""
    return "; ".join(
        f"{step.step_no}. {step.action} -> {step.expected}" for step in steps
    )


def _payload(raw: Any) -> dict[str, Any]:
    if isinstance(raw, Mapping):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except ValueError:
            return {}
        if isinstance(parsed, dict):
            return parsed
    return {}


def _text_list(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        text = clean_text(value)
        return (text,) if text else ()
    if isinstance(value, (list, tuple)):
        items: list[str] = []
        for item in value:
            if isinstance(item, Mapping):
                item = item.get("text") or item.get("description") or ""
            text = clean_text(item)
            if text:
                items.append(text)
        return tuple(items)
    text = clean_text(value)
    return (text,) if text else ()


def _steps(value: Any) -> tuple[StepDoc, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    steps: list[StepDoc] = []
    for index, item in enumerate(value, start=1):
        if not isinstance(item, Mapping):
            continue
        raw_number = item.get("step_no", index)
        try:
            step_no = int(raw_number)
        except (TypeError, ValueError):
            step_no = index
        action = clean_text(item.get("action") or item.get("description") or "")
        expected = clean_text(
            item.get("expected_result") or item.get("expected") or ""
        )
        steps.append(StepDoc(step_no=step_no, action=action, expected=expected))
    return tuple(steps)


def _evidence_root(project: Mapping[str, Any]) -> Path:
    """Mirror ``targets/core.py``: project column → env → app-data default."""
    raw = project.get("evidence_root_dir")
    if isinstance(raw, str) and raw.strip():
        return Path(raw).expanduser()
    for env_name in ("AI_QA_EVIDENCE_ROOT", "QA_EVIDENCE_ROOT"):
        value = os.environ.get(env_name)
        if value and value.strip():
            return Path(value).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "evidence"


def _bundle_dir(
    root: Path, project_id: str, run_id: str, case_id: str, evidence_dir: Any
) -> Path | None:
    """Run's recorded ``evidence_dir`` when it resolves inside the root, else canonical."""
    if isinstance(evidence_dir, str) and evidence_dir.strip():
        candidate = Path(evidence_dir).expanduser()
        try:
            if candidate.resolve().is_relative_to(root.resolve()):
                return candidate
        except (OSError, ValueError, RuntimeError):
            pass
    try:
        return root.joinpath(
            _segment(str(project_id), "project_id"),
            _segment(str(run_id), "run_id"),
            _segment(str(case_id), "case_id"),
        )
    except EvidenceError:
        return None


def _verified_evidence_names(
    root: Path,
    project_id: str,
    run_id: str,
    case_id: str,
    evidence_dir: Any = "",
) -> tuple[str, ...]:
    """Single-segment names of verified, non-empty bundle entries, ``(kind, file)`` sorted."""
    directory = _bundle_dir(root, project_id, run_id, case_id, evidence_dir)
    if directory is None:
        return ()
    try:
        verified = verify_bundle_dir(directory)
    except (EvidenceError, OSError, ValueError):
        return ()
    except Exception:  # noqa: BLE001 - a broken bundle must never fail the export
        return ()
    entries = verified.get("entries") if isinstance(verified, dict) else None
    if not isinstance(entries, list):
        return ()
    found: list[tuple[str, str]] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        kind = entry.get("kind")
        name = entry.get("file")
        size = entry.get("size")
        if kind not in EVIDENCE_KINDS or not isinstance(name, str):
            continue
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            continue
        try:
            if _segment(name, "file") != name:
                continue
        except EvidenceError:
            continue
        found.append((str(kind), name))
    found.sort(key=lambda item: (item[0], item[1]))
    return tuple(name for _, name in found)


def _case_doc(
    row: Mapping[str, Any],
    project_id: str,
    root: Path,
    runs: Mapping[str, Any],
) -> CaseDoc:
    payload = _payload(row.get("payload_json"))
    case_id = clean_text(row.get("id") or "")
    code = clean_text(row.get("code") or case_id)
    title = clean_text(row.get("title") or "")
    objective = clean_text(row.get("objective") or payload.get("objective") or "")
    test_type = clean_text(row.get("test_type") or payload.get("test_type") or "")
    priority = clean_text(row.get("priority") or payload.get("priority") or "")
    run_row = runs.get(case_id) if isinstance(runs, Mapping) else None
    run: RunDoc | None = None
    if isinstance(run_row, Mapping):
        run_id = clean_text(run_row.get("run_id") or "")
        if run_id:
            run = RunDoc(
                run_id=run_id,
                status=normalize_status(run_row.get("status")),
                verdict=clean_text(run_row.get("verdict") or ""),
                run_at=clean_text(run_row.get("created_at") or ""),
                evidence=_verified_evidence_names(
                    root,
                    project_id,
                    run_id,
                    case_id,
                    run_row.get("evidence_dir"),
                ),
            )
    return CaseDoc(
        case_id=case_id,
        code=code,
        title=title,
        objective=objective,
        test_type=test_type,
        priority=priority,
        preconditions=_text_list(payload.get("preconditions")),
        steps=_steps(payload.get("steps")),
        postconditions=_text_list(payload.get("postconditions")),
        status=normalize_status(row.get("last_run_status")),
        run=run,
    )


def build_document(repository: Any, project_id: str) -> Document | None:
    """Build the shared document from DB + verified bundles; ``None`` = unknown project.

    Reads stay on the repository's read-only connection (never queued, never a write).
    """
    project = repository.get_project(project_id)
    if not project:
        return None
    tree = repository.load_tree(project_id) or {}
    runs = repository.latest_case_runs(project_id) or {}
    root = _evidence_root(project)
    stories: list[StoryDoc] = []
    flat: list[CaseDoc] = []
    for story in tree.get("stories") or []:
        scenarios: list[ScenarioDoc] = []
        for scenario in story.get("scenarios") or []:
            cases: list[CaseDoc] = []
            for row in scenario.get("cases") or []:
                case = _case_doc(row, project_id, root, runs)
                cases.append(case)
                flat.append(case)
            scenarios.append(
                ScenarioDoc(
                    scenario_id=clean_text(scenario.get("id") or ""),
                    code=clean_text(scenario.get("code") or scenario.get("id") or ""),
                    title=clean_text(scenario.get("title") or ""),
                    description=clean_text(scenario.get("description") or ""),
                    cases=tuple(cases),
                )
            )
        stories.append(
            StoryDoc(
                story_id=clean_text(story.get("id") or ""),
                code=clean_text(story.get("code") or story.get("id") or ""),
                title=clean_text(story.get("title") or ""),
                description=clean_text(story.get("description") or ""),
                scenarios=tuple(scenarios),
            )
        )
    return Document(
        project_id=clean_text(project_id),
        project_name=clean_text(project.get("name") or project_id),
        generated_at=_utcnow(),
        standard=STANDARD,
        stories=tuple(stories),
        cases=tuple(flat),
    )
