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


def _extension_entry(item: Any) -> dict[str, Any]:
    """One manifest/attempt as plain JSON (pydantic models included)."""
    dump = getattr(item, "model_dump", None)
    if callable(dump):
        payload = dump()
        if isinstance(payload, dict):
            return payload
    return {"value": str(item)}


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

    def _append_manifest(self, directory: Path, record: EvidenceRecord) -> None:
        manifest = directory / "manifest.json"
        entries: list[dict[str, Any]] = []
        if manifest.exists():
            entries = json.loads(manifest.read_text(encoding="utf-8"))
        entry = record.as_dict()
        entry["created_at"] = datetime.now(timezone.utc).isoformat()
        entries.append(entry)
        manifest.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
