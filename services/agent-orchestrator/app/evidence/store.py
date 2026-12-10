"""Evidence store — screenshots, logs, a11y snapshots and diffs per run (M-006/F-022).

Layout (spec §13 Q-07, the ADO decision that replaced the in-repo default)::

    <root>/<project_id>/<run_id>/<case_id>/<file>
    <root>/<project_id>/<run_id>/<case_id>/manifest.json

``root`` is the app-data evidence directory, so runs never dirty the *target*
repository's ``git status`` unless a project explicitly points it inside one.
Every path segment is validated — a case id of ``../../etc`` is rejected instead
of being resolved.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class EvidenceError(ValueError):
    """Raised for an unsafe path segment or an unknown evidence entry."""


@dataclass(frozen=True)
class EvidenceRecord:
    kind: str
    filename: str
    relative_path: str
    sha256: str
    size: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "file": self.filename,
            "path": self.relative_path,
            "sha256": self.sha256,
            "size": self.size,
        }


def _segment(value: str, label: str) -> str:
    if not isinstance(value, str) or not _SEGMENT.match(value) or value in {".", ".."}:
        raise EvidenceError(f"unsafe {label}: {value!r}")
    return value


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


#: F-047 v2 bundle: a PASS is only reusable with all four artefacts present,
#: readable and hash-matching (BR-15/BR-16, AC-54).
V2_KINDS: tuple[str, ...] = ("screenshot", "trace", "video", "log")

#: SCR-2 evidence profile for a process case (`python -c` / pytest child, no
#: browser): it owes its log only — browser kinds are absent by design, not
#: missing.
PROCESS_EVIDENCE_KINDS: tuple[str, ...] = ("log",)


def _extension_entry(item: Any) -> dict[str, Any]:
    """One manifest/attempt as plain JSON (pydantic models included)."""
    dump = getattr(item, "model_dump", None)
    if callable(dump):
        payload = dump()
        if isinstance(payload, dict):
            return payload
    return {"value": str(item)}


#: F-047 v2 bundle: a PASS is only reusable with all four artefacts present,
#: readable and hash-matching (BR-15/BR-16, AC-54).
V2_KINDS: tuple[str, ...] = ("screenshot", "trace", "video", "log")

#: SCR-2 evidence profile for a process case (`python -c` / pytest child, no
#: browser): it owes its log only — browser kinds are absent by design, not
#: missing.
PROCESS_EVIDENCE_KINDS: tuple[str, ...] = ("log",)


class EvidenceStore:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()

    def case_dir(self, project_id: str, run_id: str, case_id: str) -> Path:
        parts = [
            _segment(project_id, "project_id"),
            _segment(run_id, "run_id"),
            _segment(case_id, "case_id"),
        ]
        target = self.root.joinpath(*parts)
        # Defence in depth: the resolved path must stay under the root.
        target.resolve().relative_to(self.root)
        target.mkdir(parents=True, exist_ok=True)
        return target

    def record(
        self,
        *,
        project_id: str,
        run_id: str,
        case_id: str,
        kind: str,
        filename: str,
        data: bytes,
    ) -> EvidenceRecord:
        directory = self.case_dir(project_id, run_id, case_id)
        safe_name = _segment(filename, "filename")
        destination = directory / safe_name
        # M-012 / F-044 (design S1): a bundle never carries a credential literal.
        # Text payloads are gated before the write; binary blobs are left as-is.
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = ""
        if text:
            from app.security.secrets import assert_clean_text

            relative = str(destination.relative_to(self.root)).replace("\\", "/")
            assert_clean_text(text, relative)
        destination.write_bytes(data)
        record = EvidenceRecord(
            kind=kind,
            filename=safe_name,
            relative_path=str(destination.relative_to(self.root)).replace("\\", "/"),
            sha256=_sha256(data),
            size=len(data),
        )
        self._append_manifest(directory, record)
        return record

    def record_text(self, *, kind: str, filename: str, text: str, **ids: str) -> EvidenceRecord:
        return self.record(kind=kind, filename=filename, data=text.encode("utf-8"), **ids)

    def _case_path(self, project_id: str, run_id: str, case_id: str) -> Path:
        """The case directory WITHOUT creating it (verification must not write)."""
        parts = [
            _segment(project_id, "project_id"),
            _segment(run_id, "run_id"),
            _segment(case_id, "case_id"),
        ]
        target = self.root.joinpath(*parts)
        target.resolve().relative_to(self.root)
        return target

    def verify_bundle(
        self,
        project_id: str,
        run_id: str,
        case_id: str,
        *,
        required: "tuple[str, ...] | None" = None,
    ) -> dict[str, Any]:
        """Re-hash every manifest entry and report the v2 completeness (AC-51/AC-54).

        An entry counts only when its file still exists with the recorded size
        and sha256; a missing or tampered artefact makes its kind missing.
        ``required`` is the case's evidence profile (SCR-2): the browser default
        :data:`V2_KINDS`, or :data:`PROCESS_EVIDENCE_KINDS` for a process case.
        ``missing`` is always a subset of ``required``.
        """
        return verify_bundle_dir(
            self._case_path(project_id, run_id, case_id), required=required
        )

    def render_report(self, project_id: str, run_id: str, case_id: str) -> Path:
        """Write ``<case_dir>/report.html`` — self-contained, opens offline (AC-52)."""
        from app.evidence.report import render_bundle_report

        directory = self.case_dir(project_id, run_id, case_id)
        bundle = self.verify_bundle(project_id, run_id, case_id)
        markup = render_bundle_report(
            case_id=case_id,
            case_dir=directory,
            entries=bundle["entries"],
            missing=bundle["missing"],
            status=bundle["status"],
        )
        target = directory / "report.html"
        target.write_text(markup, encoding="utf-8")
        return target

    def write_extension_report(
        self,
        *,
        project_id: str,
        run_id: str,
        case_id: str,
        report: Any,
        extra: Any = None,
    ) -> EvidenceRecord:
        """Post-run seam (M-014 C9/ADR-013): the extension load report as evidence.

        Provenance only — the digest binds the loaded manifest set to this run, so
        a later audit can prove which extensions produced it. Bounded to 200
        entries per side: a report is a receipt, not a data export.
        """
        loaded = tuple(getattr(report, "loaded", ()) or ())
        rejected = tuple(getattr(report, "rejected", ()) or ())
        payload = {
            "report_digest": getattr(report, "digest", ""),
            "status": getattr(report, "status", ""),
            "loaded": [_extension_entry(item) for item in loaded[:200]],
            "rejected": [_extension_entry(item) for item in rejected[:200]],
        }
        if extra is not None:
            payload["extra"] = extra
        return self.record_text(
            kind="extension",
            filename="extensions.json",
            text=json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True),
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
        )

    def list_evidence(self, *, project_id: str, run_id: str, case_id: str) -> list[dict[str, Any]]:
        directory = self.case_dir(project_id, run_id, case_id)
        manifest = directory / "manifest.json"
        if not manifest.exists():
            return []
        return json.loads(manifest.read_text(encoding="utf-8"))

    def _case_path(self, project_id: str, run_id: str, case_id: str) -> Path:
        """The case directory WITHOUT creating it (verification must not write)."""
        parts = [
            _segment(project_id, "project_id"),
            _segment(run_id, "run_id"),
            _segment(case_id, "case_id"),
        ]
        target = self.root.joinpath(*parts)
        target.resolve().relative_to(self.root)
        return target

    def verify_bundle(
        self,
        project_id: str,
        run_id: str,
        case_id: str,
        *,
        required: "tuple[str, ...] | None" = None,
    ) -> dict[str, Any]:
        """Re-hash every manifest entry and report the v2 completeness (AC-51/AC-54).

        An entry counts only when its file still exists with the recorded size
        and sha256; a missing or tampered artefact makes its kind missing.
        ``required`` is the case's evidence profile (SCR-2): the browser default
        :data:`V2_KINDS`, or :data:`PROCESS_EVIDENCE_KINDS` for a process case.
        ``missing`` is always a subset of ``required``.
        """
        return verify_bundle_dir(
            self._case_path(project_id, run_id, case_id), required=required
        )

    def render_report(self, project_id: str, run_id: str, case_id: str) -> Path:
        """Write ``<case_dir>/report.html`` — self-contained, opens offline (AC-52)."""
        from app.evidence.report import render_bundle_report

        directory = self.case_dir(project_id, run_id, case_id)
        bundle = self.verify_bundle(project_id, run_id, case_id)
        markup = render_bundle_report(
            case_id=case_id,
            case_dir=directory,
            entries=bundle["entries"],
            missing=bundle["missing"],
            status=bundle["status"],
        )
        target = directory / "report.html"
        target.write_text(markup, encoding="utf-8")
        return target

    def _append_manifest(self, directory: Path, record: EvidenceRecord) -> None:
        manifest = directory / "manifest.json"
        entries: list[dict[str, Any]] = []
        if manifest.exists():
            entries = json.loads(manifest.read_text(encoding="utf-8"))
        entry = record.as_dict()
        entry["created_at"] = datetime.now(timezone.utc).isoformat()
        entries.append(entry)
        manifest.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")


def verify_bundle_dir(
    directory: Path | str,
    *,
    required: "tuple[str, ...] | None" = None,
) -> dict[str, Any]:
    """Re-hash a bundle at ``<directory>/manifest.json`` (AC-51/AC-54, SCR-2).

    Same rule as :meth:`EvidenceStore.verify_bundle`, reachable from a
    ``evidence_dir`` the caller already holds (the campaign record path), so the
    write-time gate needs no second store instance.
    """
    kinds = V2_KINDS if required is None else tuple(required)
    directory = Path(directory)
    manifest = directory / "manifest.json"
    raw: list[dict[str, Any]] = []
    if manifest.is_file():
        try:
            parsed = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            parsed = []
        if isinstance(parsed, list):
            raw = parsed

    entries: list[dict[str, Any]] = []
    present: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        kind = item.get("kind")
        filename = item.get("file")
        if not isinstance(kind, str) or not isinstance(filename, str):
            continue
        # SEC-M13-03: a manifest filename is one path segment; a value that
        # escapes the case directory never becomes a report src/href.
        try:
            if _segment(filename, "file") != filename:
                continue
            data = (directory / filename).read_bytes()
        except (OSError, ValueError):
            continue
        digest = _sha256(data)
        if item.get("size") != len(data) or item.get("sha256") != digest:
            continue
        entries.append(
            {"kind": kind, "file": filename, "sha256": digest, "size": len(data)}
        )
        if kind in kinds:
            present.add(kind)

    missing = [kind for kind in kinds if kind not in present]
    return {
        "status": "complete" if not missing else "incomplete",
        "missing": missing,
        "entries": entries,
    }
