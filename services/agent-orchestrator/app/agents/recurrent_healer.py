"""Recurrent-failure self-healing (M-013 / F-119, AC-61..AC-67).

Pure helpers for a case that FAILed at least three consecutive runs with the
same normalised signature (OD-1: N=3 over ``error_kind`` plus the F-046
normalised ``reason``):

* :func:`failure_signature` — the deterministic streak key;
* :func:`detect_recurrent` — the streak window guard (all labels and signatures
  equal, returning the latest run's verified evidence refs);
* :func:`classify` — ``locator`` / ``logic`` / ``data``; ``locator`` delegates
  to the F-045/F-046 path unchanged, anything unmappable fails closed with
  :class:`~app.agents.analyzer.InsufficientEvidence` (AC-66);
* :func:`build_repeat_patch` — validates a ``heal_provider(case_id, 1)``
  candidate and renders a masked unified diff over the case's ``steps`` /
  ``test_data`` JSON, persisted by ``Repository.insert_repeat_healing_patch``
  under the ``repeat:v1:`` envelope (OD-2, 0 DDL).
"""
from __future__ import annotations

import json
import math
from typing import Any, Mapping, Sequence

from app.agents.analyzer import InsufficientEvidence
from app.browser.self_healing import PERSIST_DIFF_THRESHOLD, unified_diff
from app.security.secret_masker import mask

#: OD-1: three consecutive FAIL runs with the same signature open a streak.
STREAK_THRESHOLD = 3
#: OD-2: ``healing_patches.new_selector`` envelope prefix (0 DDL).
ENVELOPE_PREFIX = "repeat:v1:"
#: Proposal kinds that carry a JSON-shaped diff stored in the envelope.
KINDS: tuple[str, ...] = ("logic", "data")

_MISSING = object()


def failure_signature(analysis: Mapping[str, Any]) -> str:
    """Normalised streak key: ``error_kind | collapsed, casefolded reason``."""
    error_kind = str(analysis.get("error_kind") or "").strip()
    reason = " ".join(str(analysis.get("reason") or "").split()).casefold()
    return f"{error_kind} | {reason}"


def detect_recurrent(
    analyses: Sequence[Mapping[str, Any]], payload: Mapping[str, Any]
) -> dict[str, Any] | None:
    """Return the classification seed for 3 identical consecutive FAIL runs.

    ``analyses`` are the Analyzer results of the case's latest runs, oldest
    first. The payload is accepted by contract but the streak guard reads only
    the Analyzer results: fewer than three runs, mixed labels or a drifting
    signature return ``None`` (AC-62).
    """
    window = list(analyses)[-STREAK_THRESHOLD:]
    if len(window) < STREAK_THRESHOLD:
        return None
    if len({str(item.get("label")) for item in window}) != 1:
        return None
    signatures = {failure_signature(item) for item in window}
    if len(signatures) != 1:
        return None
    latest = window[-1]
    return {
        "label": str(latest.get("label")),
        "signature": next(iter(signatures)),
        "evidence_refs": list(latest.get("evidence_refs") or []),
    }


def classify(label: str, analysis: Mapping[str, Any], payload: Mapping[str, Any]) -> str:
    """Route a recurrent failure to ``locator``, ``logic`` or ``data``.

    ``locator`` delegates to the F-045/F-046 path. Otherwise the failing step
    must exist in the case payload (AC-66: unknown step fails closed with
    :class:`InsufficientEvidence`); a test-data value that feeds the step
    (``{key}`` placeholder, equal ``input_data`` or literal occurrence in the
    failure reason) makes it ``data``, anything else is an automation ``logic``
    defect (AC-64 / AC-65).
    """
    if str(label) == "locator":
        return "locator"
    steps = payload.get("steps") if isinstance(payload, Mapping) else None
    if not isinstance(steps, list):
        raise InsufficientEvidence("case payload has no runnable step list")
    step_index = analysis.get("step_index")
    if isinstance(step_index, bool) or not isinstance(step_index, int):
        raise InsufficientEvidence("analysis does not name a failing step")
    failing = next(
        (
            step
            for step in steps
            if isinstance(step, Mapping) and step.get("step_no") == step_index
        ),
        None,
    )
    if failing is None:
        raise InsufficientEvidence(
            f"failing step {step_index!r} is not in the case payload"
        )
    test_data = payload.get("test_data", {})
    if not isinstance(test_data, Mapping):
        raise InsufficientEvidence("case payload test_data is not a mapping")
    input_data = str(failing.get("input_data") or "")
    expected = str(failing.get("expected_result") or "")
    reason = str(analysis.get("reason") or "")
    for key, value in test_data.items():
        placeholder = "{" + str(key) + "}"
        if placeholder in input_data or placeholder in expected:
            return "data"
        text = str(value)
        if not text:
            continue
        if text == input_data or text in reason:
            return "data"
    return "logic"


def _stable(document: Any) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _masked_refs(refs: Any) -> list[dict[str, Any]]:
    masked: list[dict[str, Any]] = []
    if not isinstance(refs, (list, tuple)):
        return masked
    for ref in refs:
        if not isinstance(ref, Mapping):
            continue
        masked.append(
            {
                str(key): mask(value) if isinstance(value, str) else value
                for key, value in ref.items()
            }
        )
    return masked


def _changed_step_target(old_steps: list[Any], new_steps: list[Any]) -> str | None:
    """``step:<n>`` when exactly one step object differs, else ``None``."""
    if len(old_steps) != len(new_steps):
        return None
    changed = [
        index
        for index, (old, new) in enumerate(zip(old_steps, new_steps))
        if old != new
    ]
    if len(changed) != 1:
        return None
    old_step = old_steps[changed[0]]
    new_step = new_steps[changed[0]]
    if not isinstance(old_step, Mapping) or not isinstance(new_step, Mapping):
        return None
    step_no = old_step.get("step_no", new_step.get("step_no"))
    if isinstance(step_no, bool) or not isinstance(step_no, int):
        return None
    return f"step:{step_no}"


def _changed_data_target(
    old_data: Mapping[str, Any], new_data: Mapping[str, Any]
) -> str | None:
    """``test_data:<key>`` when exactly one key differs, else ``None``."""
    changed = [
        key
        for key in {*old_data.keys(), *new_data.keys()}
        if old_data.get(key, _MISSING) != new_data.get(key, _MISSING)
    ]
    if len(changed) != 1:
        return None
    return f"test_data:{changed[0]}"


def build_repeat_patch(
    case_id: str,
    kind: str,
    payload: Mapping[str, Any],
    analysis: Mapping[str, Any],
    candidate: Any,
) -> dict[str, Any] | None:
    """Validate a provider candidate into a masked repeat-patch proposal.

    Returns ``None`` for anything the envelope cannot persist honestly: a
    malformed / low-confidence candidate, a document of the wrong JSON type, a
    target that names no single changed step or test-data key, or an empty diff
    (fail closed, AC-66). Every returned string goes through ``mask`` (NFR-8).
    """
    if kind not in KINDS:
        return None
    if not isinstance(candidate, Mapping) or not isinstance(payload, Mapping):
        return None
    confidence = candidate.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        return None
    try:
        score = float(confidence)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(score) or score < 0.0 or score > 1.0:
        return None
    if score < PERSIST_DIFF_THRESHOLD:
        return None
    target = candidate.get("target")
    new_source = candidate.get("new_source")
    if not isinstance(target, str) or not target.strip():
        return None
    if not isinstance(new_source, str):
        return None
    try:
        new_doc = json.loads(new_source)
    except (TypeError, ValueError):
        return None

    if kind == "logic":
        old_doc = payload.get("steps")
        if not isinstance(old_doc, list) or not isinstance(new_doc, list):
            return None
        expected_target = _changed_step_target(old_doc, new_doc)
        doc_name = "steps"
    else:
        old_doc = payload.get("test_data", {})
        if not isinstance(old_doc, Mapping) or not isinstance(new_doc, dict):
            return None
        expected_target = _changed_data_target(old_doc, new_doc)
        doc_name = "test_data"
    if expected_target is None or target != expected_target:
        return None

    diff = unified_diff(
        _stable(old_doc), _stable(new_doc), f"test_cases/{case_id}/{doc_name}.json"
    )
    diff = mask(diff)
    if not diff.strip():
        return None
    signature = analysis.get("signature")
    if not isinstance(signature, str) or not signature.strip():
        signature = failure_signature(analysis)
    return {
        "confidence": score,
        "patch_kind": kind,
        "target": mask(expected_target),
        "failure_signature": mask(signature),
        "evidence_refs": _masked_refs(analysis.get("evidence_refs")),
        "unified_diff": diff,
    }
