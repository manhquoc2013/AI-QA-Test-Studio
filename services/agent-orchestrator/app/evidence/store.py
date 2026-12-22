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
import os
import re
import shutil
import sqlite3
import stat
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

#: One lock per evidence directory. ``_append_manifest`` is a read-modify-write,
#: so two parallel case writers in the same bundle would drop entries; the guard
#: below only protects the registry of locks, never the manifest itself.
_MANIFEST_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def _manifest_lock(directory: Path) -> threading.Lock:
    key = str(directory.resolve())
    with _LOCKS_GUARD:
        return _MANIFEST_LOCKS.setdefault(key, threading.Lock())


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


def _strip_win_prefix(path: str) -> str:
    for prefix in ("\\\\?\\", "//?/"):
        if path.startswith(prefix):
            return path[len(prefix):]
    return path


def _is_link_like(path: Path) -> bool:
    """True for a symlink, junction or any Windows reparse point (M-21)."""
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(path, "is_junction", None)
        if callable(is_junction) and is_junction():
            return True
        attributes = getattr(os.lstat(path), "st_file_attributes", 0)
        return bool(
            attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
        )
    except OSError:
        return False


def _leaf_escapes(directory: Path, name: str) -> bool:
    """M-21: reject a link/reparse leaf or one resolving outside ``directory``."""
    leaf = directory / name
    if _is_link_like(leaf):
        return True
    try:
        resolved = _strip_win_prefix(os.path.normcase(os.path.realpath(str(leaf))))
        base = _strip_win_prefix(os.path.normcase(os.path.realpath(str(directory))))
    except OSError:
        return True
    return not resolved.startswith(base + os.sep)


def _read_regular_leaf(directory: Path, name: str) -> bytes:
    if _leaf_escapes(directory, name):
        raise EvidenceError(f"evidence leaf escapes the case dir: {name!r}")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor = os.open(directory / name, flags)
    with os.fdopen(descriptor, "rb") as handle:
        return handle.read()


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


#: M-021 / F-077 (D-5): a mobile target case owes screenshot + log + ui_tree;
#: V2_KINDS is unchanged for browser cases.
MOBILE_TARGET_KINDS: tuple[str, ...] = ("screenshot", "log", "ui_tree")

#: M-022 / F-079: a desktop target case owes screenshot + log + ui_tree too;
#: V2_KINDS / PROCESS_EVIDENCE_KINDS / MOBILE_TARGET_KINDS stay unchanged.
DESKTOP_TARGET_KINDS: tuple[str, ...] = ("screenshot", "log", "ui_tree")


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
        resolved = os.path.normcase(os.path.realpath(str(target.resolve())))
        root = os.path.normcase(os.path.realpath(str(self.root)))
        for prefix in ("\\\\?\\", "//?/"):
            if resolved.startswith(prefix):
                resolved = resolved[len(prefix):]
            if root.startswith(prefix):
                root = root[len(prefix):]
        if not (resolved == root or resolved.startswith(root + os.sep)):
            raise EvidenceError(f"evidence path escapes the root: {target}")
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
        if safe_name.lower() == "manifest.json":
            raise EvidenceError("manifest.json is reserved for the evidence manifest")
        destination = directory / safe_name
        # M-21: a symlink/reparse leaf inside the case dir must never redirect
        # this write outside the bundle.
        if _leaf_escapes(directory, safe_name):
            raise EvidenceError(
                f"evidence leaf is a symlink/reparse point or escapes the case dir: "
                f"{safe_name!r}"
            )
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

    def record_masked_text(
        self, kind: str, filename: str, text: str, **ids: str
    ) -> EvidenceRecord:
        """Mask before write (AC-23): no credential literal ever reaches disk."""
        from app.security.secret_masker import mask

        masked = mask(text)
        return self.record_text(kind=kind, filename=filename, text=masked, **ids)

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
        loaded = json.loads(manifest.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            return loaded.get("entries", [])
        return loaded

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
        """Append one entry, serialised per bundle and written atomically.

        Campaign workers append to their own case dirs in parallel; an unlocked
        read-modify-write loses entries, and a half-written file makes
        ``verify_bundle`` demote a complete run to UNKNOWN. The temp file sits
        beside the manifest and is replaced in one step, so a reader never sees a
        partial array (and it is removed before the hash pass looks at the dir).
        """
        manifest = directory / "manifest.json"
        entry = record.as_dict()
        entry["created_at"] = datetime.now(timezone.utc).isoformat()
        with _manifest_lock(directory):
            entries: list[dict[str, Any]] = []
            if manifest.exists():
                loaded = json.loads(manifest.read_text(encoding="utf-8"))
                entries = loaded.get("entries", []) if isinstance(loaded, dict) else loaded
            entries.append(entry)
            temporary = manifest.with_suffix(".json.part")
            temporary.write_text(
                json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            os.replace(temporary, manifest)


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
        if isinstance(parsed, dict):
            parsed = parsed.get("entries")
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
            data = _read_regular_leaf(directory, filename)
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


# --------------------------------------------------------------- retention prune
# M-031 / F-103 (OD-3, OD-4). Deletes only depth-2 run bundles
# ``<root>/<project_id>/<run_id>`` that the database says are old (or beyond
# the per-project cap) and unprotected. Never deletes a DB row, never follows a
# link/reparse point and never touches a bundle with no ``execution_runs`` row.


def _parse_created_at(raw: Any) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _scan_run_dir(run_dir: Path) -> tuple[int, bool]:
    """(regular-file bytes, saw_link) without following any link/reparse point."""
    total = 0
    saw_link = False
    stack = [run_dir]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            path = Path(entry.path)
            if _is_link_like(path):
                saw_link = True
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    stack.append(path)
                    continue
                info = os.lstat(path)
                if stat.S_ISREG(info.st_mode):
                    total += int(info.st_size)
            except OSError:
                continue
    return total, saw_link


def _run_records(connection: Any) -> dict[tuple[str, str], dict[str, Any]]:
    try:
        rows = connection.execute(
            "SELECT id, project_id, case_id, created_at, verdict, campaign_id"
            " FROM execution_runs"
        ).fetchall()
    except Exception as exc:  # sqlite3.Error: unreadable table refuses the prune
        raise EvidenceError(f"execution_runs is unreadable: {exc}") from None
    records: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        run_id = str(row[0])
        project_id = str(row[1])
        records[(project_id, run_id)] = {
            "run_id": run_id,
            "project_id": project_id,
            "case_id": None if row[2] is None else str(row[2]),
            "created_at": row[3],
            "verdict": None if row[4] is None else str(row[4]),
            "campaign_id": None if row[5] is None else str(row[5]),
        }
    return records


def _running_campaign_ids(connection: Any) -> set[str]:
    """Ids of campaigns with ``status='running'``; fails closed on read errors.

    Only a lazy/absent ``campaigns`` table means "no running campaign" (same
    rule as ``app/api/skills_router.py:_registered_roots``). Any other read
    error (bad column, corrupt image, IO) raises so ``prune_evidence`` refuses
    before the deletion loop instead of silently dropping the running-campaign
    protection.
    """
    try:
        rows = connection.execute(
            "SELECT id FROM campaigns WHERE status = 'running'"
        ).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc).lower():
            raise EvidenceError(
                f"campaigns is unreadable; refusing to prune: {exc}"
            ) from None
        return set()
    return {str(row[0]) for row in rows}


def _latest_pass_runs(records: dict[tuple[str, str], dict[str, Any]]) -> set[tuple[str, str]]:
    """The newest ``verdict='PASS'`` run per (project_id, case_id)."""
    best: dict[tuple[str, str], tuple[datetime, str]] = {}
    for record in records.values():
        if record["verdict"] != "PASS" or record["case_id"] is None:
            continue
        created = _parse_created_at(record["created_at"])
        stamp = created or datetime.min.replace(tzinfo=timezone.utc)
        key = (record["project_id"], record["case_id"])
        candidate = (stamp, record["run_id"])
        if key not in best or candidate > best[key]:
            best[key] = candidate
    return {
        (key[0], stamp_and_id[1]) for key, stamp_and_id in best.items()
    }


def _project_ranking(
    records: dict[tuple[str, str], dict[str, Any]]
) -> dict[str, list[str]]:
    """Run ids per project, newest ``(created_at, id)`` first."""
    grouped: dict[str, list[tuple[datetime, str]]] = {}
    for (project_id, run_id), record in records.items():
        created = _parse_created_at(record["created_at"])
        stamp = created or datetime.min.replace(tzinfo=timezone.utc)
        grouped.setdefault(project_id, []).append((stamp, run_id))
    ranking: dict[str, list[str]] = {}
    for project_id, items in grouped.items():
        items.sort(reverse=True)
        ranking[project_id] = [run_id for _, run_id in items]
    return ranking


def _inside_root(root: Path, target: Path) -> bool:
    try:
        resolved = _strip_win_prefix(os.path.normcase(os.path.realpath(str(target))))
        base = _strip_win_prefix(os.path.normcase(os.path.realpath(str(root))))
    except OSError:
        return False
    return resolved.startswith(base + os.sep)


def prune_evidence(
    connection: Any,
    root: Path,
    *,
    days: int = 0,
    max_bundles_per_project: int = 0,
    apply: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Plan (dry-run) or perform (apply) the evidence retention prune.

    Returns ``{candidates, deleted, bytes_freed, skipped}``. Both thresholds at
    ``0`` (or absent) is a strict no-op that scans nothing. ``deleted`` is the
    number of run bundles removed (always ``0`` on dry-run); ``bytes_freed`` is
    the planned/actual sum of regular-file bytes in the candidates.
    """
    try:
        days = int(days)
        max_bundles = int(max_bundles_per_project)
    except (TypeError, ValueError) as exc:
        raise EvidenceError(f"retention thresholds must be integers: {exc}") from None
    if days < 0 or max_bundles < 0:
        raise EvidenceError("retention thresholds must be >= 0")
    empty = {"candidates": [], "deleted": 0, "bytes_freed": 0, "skipped": []}
    if days == 0 and max_bundles == 0:
        return empty
    root = Path(root)
    if not root.is_dir() or _is_link_like(root):
        return empty
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    records = _run_records(connection)
    running = _running_campaign_ids(connection)
    latest_pass = _latest_pass_runs(records)
    ranking = _project_ranking(records)

    planned: list[tuple[str, str, Path, int]] = []
    skipped: list[dict[str, str]] = []
    try:
        project_entries = sorted(os.scandir(root), key=lambda entry: entry.name)
    except OSError:
        return empty
    for project_entry in project_entries:
        project_id = project_entry.name
        project_path = Path(project_entry.path)
        if not _SEGMENT.match(project_id) or project_id in {".", ".."}:
            continue
        if not project_entry.is_dir(follow_symlinks=False):
            continue
        if _is_link_like(project_path) or not _inside_root(root, project_path):
            continue
        ranked = ranking.get(project_id, [])
        rank_of = {run_id: index for index, run_id in enumerate(ranked)}
        try:
            run_entries = sorted(os.scandir(project_path), key=lambda entry: entry.name)
        except OSError:
            continue
        for run_entry in run_entries:
            run_id = run_entry.name
            run_path = Path(run_entry.path)
            if not _SEGMENT.match(run_id) or run_id in {".", ".."}:
                continue
            if not run_entry.is_dir(follow_symlinks=False) or _is_link_like(run_path):
                continue
            record = records.get((project_id, run_id))
            if record is None:
                skipped.append(
                    {"project_id": project_id, "run_id": run_id, "reason": "no_run_record"}
                )
                continue
            if not _inside_root(root, run_path):
                skipped.append(
                    {"project_id": project_id, "run_id": run_id, "reason": "invalid_layout"}
                )
                continue
            size, saw_link = _scan_run_dir(run_path)
            if saw_link:
                skipped.append(
                    {"project_id": project_id, "run_id": run_id, "reason": "invalid_layout"}
                )
                continue
            created = _parse_created_at(record["created_at"])
            if created is None:
                skipped.append(
                    {
                        "project_id": project_id,
                        "run_id": run_id,
                        "reason": "invalid_timestamp",
                    }
                )
                continue
            expired = days > 0 and (moment - created) > timedelta(days=days)
            beyond_cap = max_bundles > 0 and rank_of.get(run_id, len(ranked)) >= max_bundles
            if not expired and not beyond_cap:
                continue
            if record["campaign_id"] is not None and record["campaign_id"] in running:
                skipped.append(
                    {"project_id": project_id, "run_id": run_id, "reason": "running_campaign"}
                )
                continue
            if (project_id, run_id) in latest_pass:
                skipped.append(
                    {"project_id": project_id, "run_id": run_id, "reason": "latest_pass"}
                )
                continue
            planned.append((project_id, run_id, run_path, size))

    planned.sort(key=lambda item: (item[0], item[1]))
    skipped.sort(key=lambda item: (item["project_id"], item["run_id"]))
    candidates = [
        {"project_id": project_id, "run_id": run_id, "bytes": size}
        for project_id, run_id, _, size in planned
    ]
    bytes_freed = sum(size for _, _, _, size in planned)
    deleted = 0
    if apply:
        for project_id, run_id, run_path, _ in planned:
            if (
                not _SEGMENT.match(project_id)
                or not _SEGMENT.match(run_id)
                or _is_link_like(run_path)
                or not _inside_root(root, run_path)
            ):
                raise EvidenceError(
                    f"refusing to delete evidence outside the root: {project_id}/{run_id}"
                )
            try:
                shutil.rmtree(run_path)
            except OSError as exc:
                raise EvidenceError(
                    f"could not delete {project_id}/{run_id}: {exc}"
                ) from None
            deleted += 1
    return {
        "candidates": candidates,
        "deleted": deleted,
        "bytes_freed": bytes_freed,
        "skipped": skipped,
    }
