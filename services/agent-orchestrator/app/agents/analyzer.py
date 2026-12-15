"""Failure triage: product defect vs locator defect (M-013 / F-046).

The Analyzer reads one case's evidence bundle, re-hashes every reference, and
labels the failure from the recorded error log. It never writes a patch and
never flips a product FAIL — it only classifies (AC-47..AC-50).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from app.evidence.store import EvidenceStore

_PRODUCT = "product"
_LOCATOR = "locator"
_LABELS = frozenset({_PRODUCT, _LOCATOR})

_STEP_RE = re.compile(r"step=(\d+)")
_EXC_RE = re.compile(r"step=\d+\s+([A-Za-z_][\w.]*)")
_SELECTOR_RE = re.compile(
    r"Locator not found:\s*selector=(.+?)(?:\s+after\s+\d+ms)?\s*(?:\n|$)"
)
_METADATA_PREFIXES = ("run_id=", "case_id=", "exit_code=", "timed_out=")
_ERROR_HINT_RE = re.compile(
    r"(?i)(AssertionError|Error|Exception|Locator not found|Traceback|FAILED|timed out)"
)


class InsufficientEvidence(RuntimeError):
    """The bundle is missing, unreadable or tampered — no label is honest."""

    code = "insufficient_evidence"

    def __init__(self, message: str, *, refs: list[dict[str, str]] | None = None) -> None:
        super().__init__(message)
        self.code = "insufficient_evidence"
        self.refs = refs or []


class Analyzer:
    """Classify one failing case from its evidence bundle."""

    def __init__(self, evidence: EvidenceStore) -> None:
        self.evidence = evidence

    def analyze(self, project_id: str, run_id: str, case_id: str) -> dict[str, Any]:
        directory = self.evidence.case_dir(project_id, run_id, case_id)
        manifest = self.evidence.list_evidence(
            project_id=project_id, run_id=run_id, case_id=case_id
        )
        if not manifest:
            raise InsufficientEvidence(f"no evidence recorded for case {case_id!r}")

        refs: list[dict[str, str]] = []
        log_texts: list[str] = []
        for entry in manifest:
            kind = entry.get("kind")
            filename = entry.get("file")
            if not isinstance(filename, str):
                raise InsufficientEvidence(f"manifest entry without a file: {entry!r}")
            target: Path = directory / filename
            try:
                data = target.read_bytes()
            except OSError as exc:
                raise InsufficientEvidence(
                    f"evidence file {filename!r} is missing", refs=refs
                ) from exc
            digest = hashlib.sha256(data).hexdigest()
            if entry.get("sha256") != digest or entry.get("size") != len(data):
                raise InsufficientEvidence(
                    f"evidence file {filename!r} fails its sha256/size check", refs=refs
                )
            refs.append({"file": filename, "sha256": digest})
            if kind == "log":
                log_texts.append(data.decode("utf-8", errors="replace"))

        if not log_texts:
            raise InsufficientEvidence(f"no log in the bundle for {case_id!r}", refs=refs)

        text = "\n".join(log_texts)
        label, old_selector = self._classify(text)
        step_match = _STEP_RE.search(text)
        exc_match = _EXC_RE.search(text)
        return {
            "label": label,
            "step_index": int(step_match.group(1)) if step_match else None,
            "error_kind": exc_match.group(1) if exc_match else (
                "AssertionError" if label == _PRODUCT else "LocatorError"
            ),
            "reason": self._reason(text),
            "evidence_refs": refs,
            "old_selector": old_selector,
        }

    @staticmethod
    def _classify(text: str) -> tuple[str, str | None]:
        if "Locator not found" in text:
            match = _SELECTOR_RE.search(text)
            selector = match.group(1).strip() if match else None
            return _LOCATOR, selector
        # A failure that is not a locator miss is a product/assertion defect;
        # the Analyzer never turns it into a locator fix.
        return _PRODUCT, None

    @staticmethod
    def _reason(text: str) -> str:
        """A human reason: skip runner header/metadata lines and prefer the
        first error or assertion line over the surrounding log body."""
        candidates: list[str] = []
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("---"):
                continue
            lowered = stripped.lower()
            if any(lowered.startswith(prefix) for prefix in _METADATA_PREFIXES):
                continue
            candidates.append(re.sub(r"^step=\d+\s+", "", stripped))
        for line in candidates:
            if _ERROR_HINT_RE.search(line):
                return line
        if candidates:
            return candidates[0]
        return text.strip()
