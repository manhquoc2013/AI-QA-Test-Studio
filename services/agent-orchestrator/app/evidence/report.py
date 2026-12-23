"""Self-contained HTML report for an evidence bundle (M-013 / F-047, WO-7).

The report must open offline: no remote URL, no remote asset, no script. Every
interpolated value is HTML-escaped, the screenshot is inlined as a ``data:``
URI, and trace/video are referenced by a bundle-relative path that the caller
has already verified exists. A Content-Security-Policy meta tag restates the
rule for the browser.
"""
from __future__ import annotations

import base64
import html
import mimetypes
import os
import stat
from pathlib import Path
from typing import Any, Sequence

from app.evidence.store import EvidenceError, _leaf_escapes, _segment

#: No remote origin, no scripts; inline styles, data: images and bundle-local
#: media only (``file:`` is required because ``'self'`` is opaque on ``file://``).
CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
    "media-src 'self' file:"
)

#: Extension-derived video MIME (BR-8); unknown extensions omit ``type``.
_VIDEO_MIME = {".webm": "video/webm", ".mp4": "video/mp4"}

_STYLE = (
    "body{font-family:system-ui,sans-serif;margin:1.5rem;max-width:60rem;color:#1f2328}"
    "h1{font-size:1.25rem}pre{background:#f6f8fa;padding:.75rem;overflow:auto;"
    "white-space:pre-wrap;word-break:break-word}"
    ".incomplete{color:#b42318;font-weight:600}.complete{color:#1a7f37;font-weight:600}"
    "img{max-width:100%;height:auto}"
)


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _data_uri(path: Path, filename: str) -> str:
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


#: Extensions recovered for static sections when ``manifest.json`` is
#: unreadable (AC-9); ``video`` is never recovered without a verified entry.
_FALLBACK_KINDS = (
    (".png", "screenshot"),
    (".jpg", "screenshot"),
    (".jpeg", "screenshot"),
    (".webp", "screenshot"),
    (".zip", "trace"),
    (".har", "trace"),
    (".log", "log"),
    (".txt", "log"),
)


def _fallback_entries(case_dir: Path) -> list[dict[str, Any]]:
    """Static sections from regular leaves when the manifest is unusable.

    Only known screenshot/trace/log extensions are recovered, never video
    (BR-5), and every leaf goes through ``_leaf_escapes`` + ``lstat`` so a
    symlink or reparse point escaping ``case_dir`` is skipped and the size is
    read without loading the file into memory.
    """
    try:
        names = sorted(os.listdir(case_dir))
    except OSError:
        return []
    found: list[dict[str, Any]] = []
    for name in names:
        try:
            if _segment(name, "file") != name:
                continue
        except EvidenceError:
            continue
        lower = name.lower()
        if lower in ("manifest.json", "report.html"):
            continue
        kind = next(
            (kind for suffix, kind in _FALLBACK_KINDS if lower.endswith(suffix)),
            None,
        )
        if kind is None:
            continue
        try:
            if _leaf_escapes(case_dir, name):
                continue
            info = os.lstat(case_dir / name)
        except OSError:
            continue
        if not stat.S_ISREG(info.st_mode):
            continue
        found.append({"kind": kind, "file": name, "size": int(info.st_size)})
    found.sort(key=lambda entry: (entry["kind"], entry["file"]))
    return found


def _valid_video(entries: Sequence[dict[str, Any]]) -> dict[str, Any] | None:
    """First verified video entry that is a non-empty file (F-111 / AC-9).

    A zero-byte or tampered video is never emitted as ``<video>``: the entry
    must come from the already-verified list, carry a single-segment name and
    a positive integer size.
    """
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") != "video":
            continue
        name = entry.get("file")
        size = entry.get("size")
        if not isinstance(name, str) or not name or "/" in name or "\\" in name:
            continue
        if name in (".", ".."):
            continue
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            continue
        return entry
    return None


# -- F-092: inline SVG diagrams (no script, no external asset, fixed whitelist) --
#: AC-7: the only elements a report diagram may emit. No ``<script>``, no
#: ``<foreignObject>``, no ``href``/``xlink`` and no ``on*`` attribute; the
#: markup is inline HTML5 SVG, so no ``xmlns`` URL is emitted either (AC-6).
SVG_TAGS = ("svg", "rect", "path", "text")
DIAGRAM_WIDTH = 600
DIAGRAM_COLORS = {
    "PASS": "#1f883d",
    "FAIL": "#cf222e",
    "UNKNOWN": "#9a6700",
    "SKIPPED": "#6e7781",
}


def _diagram_text(value: Any) -> str:
    """Collapse whitespace/control chars to one line, then XML-escape (AC-7)."""
    collapsed = "".join(
        " " if (ch.isspace() or ord(ch) < 0x20) else ch
        for ch in ("" if value is None else str(value))
    )
    return html.escape(" ".join(collapsed.split()), quote=True)


def render_status_diagram(counts: Any) -> str:
    """A stacked status bar from campaign counts; ``""`` when there are none."""
    source = counts if isinstance(counts, dict) else {}
    values: list[tuple[str, int]] = []
    for label, key in (
        ("PASS", "passed"),
        ("FAIL", "failed"),
        ("UNKNOWN", "unknown"),
        ("SKIPPED", "skipped"),
    ):
        try:
            number = max(int(source.get(key, 0) or 0), 0)
        except (TypeError, ValueError):
            number = 0
        values.append((label, number))
    total = sum(number for _, number in values)
    if total <= 0:
        return ""
    width, height, bar_y, bar_h = DIAGRAM_WIDTH, 64, 8, 24
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        'role="img" aria-label="status distribution">'
    ]
    cumulative = 0
    for label, number in values:
        if number <= 0:
            continue
        x0 = cumulative * width // total
        cumulative += number
        x1 = cumulative * width // total
        span = max(x1 - x0, 1)
        parts.append(
            f'<rect x="{x0}" y="{bar_y}" width="{span}" height="{bar_h}" '
            f'fill="{DIAGRAM_COLORS[label]}"/>'
        )
    legend = " · ".join(f"{label} {number}" for label, number in values)
    parts.append(
        f'<text x="0" y="54" fill="#1f2328" font-size="12">{_diagram_text(legend)}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def render_duration_diagram(cases: Sequence[dict[str, Any]]) -> str:
    """One horizontal bar per case duration, in input order; ``""`` if no data."""
    rows: list[tuple[str, int]] = []
    for row in cases:
        if not isinstance(row, dict):
            continue
        raw = row.get("duration_ms")
        try:
            duration = 0 if raw is None else max(int(raw), 0)
        except (TypeError, ValueError):
            duration = 0
        rows.append((str(row.get("case_id") or ""), duration))
    if not rows:
        return ""
    peak = max(duration for _, duration in rows)
    if peak <= 0:
        return ""
    label_width, bar_span, top, row_height = 160, 380, 16, 16
    height = top + row_height * len(rows) + 8
    parts = [
        f'<svg viewBox="0 0 {DIAGRAM_WIDTH} {height}" width="{DIAGRAM_WIDTH}" '
        f'height="{height}" role="img" aria-label="case durations">',
        '<text x="0" y="11" fill="#1f2328" font-size="11">duration (ms)</text>',
    ]
    for index, (case_id, duration) in enumerate(rows):
        y = top + index * row_height
        bar = duration * bar_span // peak if duration > 0 else 0
        label = case_id if len(case_id) <= 24 else case_id[:23] + "…"
        parts.append(
            f'<text x="0" y="{y + 11}" fill="#1f2328" font-size="11">'
            f"{_diagram_text(label)}</text>"
        )
        if bar > 0:
            parts.append(
                f'<rect x="{label_width}" y="{y + 2}" width="{bar}" height="10" '
                'fill="#1f2328"/>'
            )
        parts.append(
            f'<text x="{label_width + bar + 4}" y="{y + 11}" fill="#57606a" '
            f'font-size="11">{duration}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_bundle_diagram(
    *,
    entries: Sequence[dict[str, Any]],
    missing: Sequence[str],
    status: str,
) -> str:
    """Evidence-kind chips for a case bundle; bounded, sorted, ``""`` if empty."""
    present = sorted(
        {
            str(entry.get("kind"))
            for entry in entries
            if isinstance(entry, dict) and entry.get("kind")
        }
    )
    absent = sorted({str(kind) for kind in missing if str(kind)})
    chips = [(kind, True) for kind in present] + [(kind, False) for kind in absent]
    if not chips:
        return ""
    chips = chips[:4]
    width, height, box_w = DIAGRAM_WIDTH, 48, 132
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        'role="img" aria-label="evidence bundle">'
    ]
    x = 0
    for kind, is_present in chips:
        fill = "#1f883d" if is_present else "#cf222e"
        label = kind if len(kind) <= 16 else kind[:15] + "…"
        state = "present" if is_present else "missing"
        parts.append(f'<rect x="{x}" y="8" width="{box_w}" height="24" fill="{fill}"/>')
        parts.append(
            f'<text x="{x + 8}" y="25" fill="#ffffff" font-size="12">'
            f"{_diagram_text(f'{label}: {state}')}</text>"
        )
        x += box_w + 8
    parts.append("</svg>")
    return "".join(parts)


def render_bundle_report(
    *,
    case_id: str,
    case_dir: Path,
    entries: Sequence[dict[str, Any]],
    missing: Sequence[str],
    status: str,
) -> str:
    """Build the report markup from already-verified manifest entries."""
    effective = list(entries)
    if not effective and status != "complete":
        effective = _fallback_entries(case_dir)
    by_kind: dict[str, dict[str, Any]] = {}
    for entry in effective:
        by_kind.setdefault(str(entry["kind"]), entry)

    parts: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">',
        f"<title>Evidence report — {_esc(case_id)}</title>",
        f"<style>{_STYLE}</style>",
        "</head><body>",
        f"<h1>Evidence report — {_esc(case_id)}</h1>",
    ]

    if status == "complete":
        parts.append('<p class="complete">status: complete</p>')
    else:
        missing_text = ", ".join(_esc(kind) for kind in missing) or "unknown"
        parts.append(
            f'<p class="incomplete">status: incomplete — missing: {missing_text}</p>'
        )

    if "screenshot" in by_kind:
        shot = by_kind["screenshot"]
        source = case_dir / str(shot["file"])
        parts.append("<h2>Screenshot</h2>")
        parts.append(
            f'<img alt="screenshot" src="{_data_uri(source, str(shot["file"]))}">'
        )

    video = _valid_video(entries)
    if video is not None:
        filename = str(video["file"])
        parts.append('<h2 id="video">Video</h2>')
        source = f'<source src="{_esc(filename)}"'
        mime = _VIDEO_MIME.get(Path(filename).suffix.lower())
        if mime:
            source += f' type="{mime}"'
        source += ">"
        parts.append(f'<video controls preload="none">{source}</video>')
        parts.append(
            f'<p><a href="{_esc(filename)}" download>Download video</a></p>'
        )

    if "trace" in by_kind:
        trace = by_kind["trace"]
        parts.append("<h2>Trace</h2>")
        parts.append(f'<p><a href="{_esc(trace["file"])}">download trace</a></p>')

    if "log" in by_kind:
        log = by_kind["log"]
        try:
            text = (case_dir / str(log["file"])).read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = "(log unreadable)"
        parts.append("<h2>Log</h2>")
        parts.append(f"<pre>{_esc(text)}</pre>")

    diagram = render_bundle_diagram(entries=effective, missing=missing, status=status)
    if diagram:
        parts.append("<h2>Evidence</h2>")
        parts.append(diagram)

    parts.append("</body></html>")
    return "\n".join(parts)
