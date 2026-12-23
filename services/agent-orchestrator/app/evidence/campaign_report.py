"""Campaign-level report: one HTML page and one JSON summary per campaign (F-045).

The per-case page (``report.html``) answers "what happened in this case"; a
campaign needs the other question — "did the run pass, what failed, and where is
the evidence". Both files land beside each other::

    <root>/<project_id>/<campaign_id>/campaign-report.html
    <root>/<project_id>/<campaign_id>/campaign-summary.json

``write`` never raises into a campaign completion path: a report is a
deliverable, not something that may turn a finished run into a crash. Callers
still wrap the call, and a failure there is recorded by the caller.

The page is self-contained (no external asset, no script, CSP meta inherited
from the case report), so it opens offline from the evidence directory.
"""
from __future__ import annotations

import html
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote

from app.evidence.report import CSP, render_duration_diagram, render_status_diagram
from app.evidence.store import EvidenceError, _segment, verify_bundle_dir

#: Status words accepted from a runner summary, folded to one display label.
_STATUS = {
    "pass": "PASS",
    "passed": "PASS",
    "ok": "PASS",
    "fail": "FAIL",
    "failed": "FAIL",
    "unknown": "UNKNOWN",
    "skip": "SKIPPED",
    "skipped": "SKIPPED",
}
_COUNT_KEYS = ("total", "passed", "failed", "unknown", "skipped")


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _status(value: Any) -> str:
    return _STATUS.get(str(value or "").strip().lower(), "UNKNOWN")


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _cases(summary: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = summary.get("cases")
    if not isinstance(rows, (list, tuple)):
        return []
    return [dict(row) for row in rows if isinstance(row, Mapping)]


def _counts(summary: Mapping[str, Any], cases: list[dict[str, Any]]) -> dict[str, int]:
    declared = summary.get("counts")
    declared = declared if isinstance(declared, Mapping) else {}
    derived = {"passed": 0, "failed": 0, "unknown": 0, "skipped": 0}
    for row in cases:
        label = _status(row.get("status"))
        key = {"PASS": "passed", "FAIL": "failed", "SKIPPED": "skipped"}.get(label, "unknown")
        derived[key] += 1
    counts = {
        key: _int(declared.get(key), derived.get(key, 0)) for key in _COUNT_KEYS[1:]
    }
    counts["total"] = _int(declared.get("total"), sum(derived.values()))
    return counts


def _link(target: Path, *, start: Path) -> str:
    """A posix, per-segment quoted relative link from the campaign directory."""
    try:
        relative = Path(os.path.relpath(target, start)).as_posix()
    except ValueError:  # different drive: fall back to the absolute path
        relative = target.as_posix()
    if relative.startswith("/") or ":" in relative.split("/")[0]:
        parts = target.as_posix().split("/")
        return "file:///" + "/".join(
            # Keep the Windows drive colon (C:) in the first segment; encode the rest.
            quote(part, safe=":" if index == 0 else "")
            for index, part in enumerate(parts)
        )
    return "/".join(quote(part, safe="") for part in relative.split("/"))


def _case_dir(
    row: Mapping[str, Any], root: Path, project_id: str
) -> Path | None:
    root_resolved = root.resolve()
    try:
        project_seg = _segment(str(project_id), "project_id")
    except EvidenceError:
        return None
    run_id, case_id = row.get("run_id"), row.get("case_id")
    run_seg = case_seg = None
    try:
        if run_id:
            run_seg = _segment(str(run_id), "run_id")
        if case_id:
            case_seg = _segment(str(case_id), "case_id")
    except EvidenceError:
        return None
    evidence = row.get("evidence_dir")
    if evidence:
        if not isinstance(evidence, str):
            return None
        candidate = Path(str(evidence))
        if not candidate.is_absolute():
            candidate = root_resolved / candidate
        try:
            resolved = candidate.resolve()
            project_root = (root_resolved / project_seg).resolve()
            resolved.relative_to(project_root)
            if run_seg is None or case_seg is None:
                return None
            expected = (project_root / run_seg / case_seg).resolve()
        except (OSError, ValueError):
            return None
        if os.path.normcase(str(resolved)) != os.path.normcase(str(expected)):
            return None
        return resolved
    if not run_seg or not case_seg:
        return None
    return root / project_seg / run_seg / case_seg


def _verified_video(case_dir: Path) -> str | None:
    """Single-segment name of the case's verified non-empty video, or ``None``.

    Goes through ``verify_bundle_dir`` (same hash/size/segment/symlink guard
    as the case report), so tampered, zero-byte, or hostile-named videos never
    produce a campaign link (F-111 / AC-10, AC-11).
    """
    try:
        verified = verify_bundle_dir(case_dir)
    except Exception:  # noqa: BLE001 - a broken bundle must not break the page
        return None
    entries = verified.get("entries") if isinstance(verified, Mapping) else None
    if not isinstance(entries, (list, tuple)):
        return None
    for entry in entries:
        if not isinstance(entry, Mapping) or entry.get("kind") != "video":
            continue
        name = entry.get("file")
        size = entry.get("size")
        if not isinstance(name, str) or not name or "/" in name or "\\" in name:
            continue
        if name in (".", ".."):
            continue
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            continue
        return name
    return None


def _atomic_write(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".tmp-report-", suffix=".part")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def render(
    evidence_root: Path,
    *,
    project_id: str,
    campaign_id: str,
    summary: Mapping[str, Any],
) -> str:
    """The campaign page as markup; ``write`` is the on-disk entry point."""
    root = Path(evidence_root)
    directory = root / _segment(str(project_id), "project id") / _segment(
        str(campaign_id), "campaign id"
    )
    cases = _cases(summary)
    counts = _counts(summary, cases)
    failures = [row for row in cases if _status(row.get("status")) == "FAIL"]

    rows: list[str] = []
    for row in cases:
        case_dir = _case_dir(row, root, project_id)
        evidence_cell = "—"
        if case_dir is not None:
            evidence_cell = f'<a href="{_esc(_link(case_dir, start=directory))}">evidence</a>'
            report = case_dir / "report.html"
            has_report = report.is_file()
            if has_report:
                evidence_cell += (
                    f' · <a href="{_esc(_link(report, start=directory))}">report</a>'
                )
            video_file = _verified_video(case_dir)
            if video_file:
                if has_report:
                    evidence_cell += (
                        f' · <a href="{_esc(_link(report, start=directory))}#video">'
                        "video</a>"
                    )
                evidence_cell += (
                    f' · <a href="{_esc(_link(case_dir / video_file, start=directory))}">'
                    "video file</a>"
                )
        rows.append(
            "<tr>"
            f"<td>{_esc(row.get('case_id'))}</td>"
            f'<td class="s-{_status(row.get("status")).lower()}">{_status(row.get("status"))}</td>'
            f"<td>{_esc(_int(row.get('duration_ms')))} ms</td>"
            f"<td>{_esc(row.get('run_id'))}</td>"
            f"<td>{evidence_cell}</td>"
            "</tr>"
        )

    distribution = render_status_diagram(counts)
    timeline = render_duration_diagram(cases)
    distribution_block = (
        f"<h2>Phân bố trạng thái</h2>\n{distribution}\n" if distribution else ""
    )
    timeline_block = f"<h2>Thời lượng case</h2>\n{timeline}\n" if timeline else ""

    if failures:
        failed_items = "".join(
            f"<li><strong>{_esc(row.get('case_id'))}</strong> — run "
            f"{_esc(row.get('run_id') or 'không rõ')}</li>"
            for row in failures
        )
    else:
        failed_items = "<li>Không có case lỗi.</li>"

    scorecard = summary.get("scorecard")
    scorecard_block = ""
    if isinstance(scorecard, Mapping):
        score_lines = "".join(
            f"<tr><th>{_esc(key)}</th><td>{_esc(_scorecard_text(value))}</td></tr>"
            for key, value in scorecard.items()
        )
        scorecard_block = (
            "<h2>Scorecard chất lượng công việc</h2>\n"
            f"<table>\n<tbody>{score_lines}</tbody>\n</table>\n"
        )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>Campaign {_esc(campaign_id)} — {_esc(project_id)}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;line-height:1.45;color:#1b1b1b;background:#fff}}
h1{{font-size:1.35rem;margin:0 0 .25rem}}h2{{font-size:1.05rem;margin:1.75rem 0 .5rem}}
p.meta{{margin:.15rem 0;color:#555}}table{{border-collapse:collapse;width:100%;margin-top:.5rem}}
th,td{{border-bottom:1px solid #ddd;padding:.4rem .5rem;text-align:left;vertical-align:top}}
th{{background:#f6f6f6}}.s-pass{{color:#1a6b32}}.s-fail{{color:#a4161a}}.s-unknown{{color:#7a5b00}}
.s-skipped{{color:#555}}ul{{padding-left:1.2rem}}
</style>
</head>
<body>
<h1>Báo cáo campaign {_esc(campaign_id)}</h1>
<p class="meta">Dự án: {_esc(project_id)}</p>
<p class="meta">Bắt đầu: {_esc(summary.get("started_at") or "—")} · Kết thúc: {_esc(summary.get("finished_at") or "—")} · Tổng thời gian: {_esc(_int(summary.get("duration_ms")))} ms</p>
<p class="meta">Tổng: {counts["total"]} · Đạt: {counts["passed"]} · Lỗi: {counts["failed"]} · Chưa rõ: {counts["unknown"]} · Bỏ qua: {counts["skipped"]}</p>
{distribution_block}
<h2>Các case</h2>
<table>
<thead><tr><th>Case</th><th>Trạng thái</th><th>Thời gian</th><th>Run</th><th>Bằng chứng</th></tr></thead>
<tbody>
{"".join(rows) if rows else '<tr><td colspan="5">Không có case nào trong campaign này.</td></tr>'}
</tbody>
</table>
{timeline_block}
{scorecard_block}
<h2>Case lỗi</h2>
<ul>{failed_items}</ul>
</body>
</html>
"""


def _scorecard_text(value: Any) -> str:
    """Render one scorecard cell: structured values as canonical JSON, scalars raw."""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    return "" if value is None else str(value)


def write(
    evidence_root: Path,
    *,
    project_id: str,
    campaign_id: str,
    summary: Mapping[str, Any],
) -> Path:
    """Write the campaign page and its JSON summary; returns the HTML path."""
    root = Path(evidence_root)
    directory = root / _segment(str(project_id), "project id") / _segment(
        str(campaign_id), "campaign id"
    )
    markup = render(root, project_id=project_id, campaign_id=campaign_id, summary=summary)
    target = directory / "campaign-report.html"
    _atomic_write(target, markup)
    payload = {
        "project_id": project_id,
        "campaign_id": campaign_id,
        "started_at": summary.get("started_at"),
        "finished_at": summary.get("finished_at"),
        "duration_ms": _int(summary.get("duration_ms")),
        "counts": _counts(summary, _cases(summary)),
        "cases": [
            {
                "case_id": row.get("case_id"),
                "status": _status(row.get("status")),
                "run_id": row.get("run_id"),
                "duration_ms": _int(row.get("duration_ms")),
                "evidence_dir": row.get("evidence_dir"),
            }
            for row in _cases(summary)
        ],
        "failures": [
            row.get("case_id") for row in _cases(summary) if _status(row.get("status")) == "FAIL"
        ],
    }
    # F-100 AC-8: an optional scorecard block is copied verbatim; existing
    # summary fields are untouched when it is absent.
    if "scorecard" in summary:
        payload["scorecard"] = summary["scorecard"]
    _atomic_write(
        directory / "campaign-summary.json",
        json.dumps(payload, indent=2, ensure_ascii=False),
    )
    return target


__all__ = ["render", "write"]
