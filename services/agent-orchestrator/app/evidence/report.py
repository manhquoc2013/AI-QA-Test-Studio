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
from pathlib import Path
from typing import Any, Sequence

#: No remote origin, no scripts; inline styles and data: images only.
CSP = "default-src 'none'; img-src data:; style-src 'unsafe-inline'"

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


def render_bundle_report(
    *,
    case_id: str,
    case_dir: Path,
    entries: Sequence[dict[str, Any]],
    missing: Sequence[str],
    status: str,
) -> str:
    """Build the report markup from already-verified manifest entries."""
    by_kind: dict[str, dict[str, Any]] = {}
    for entry in entries:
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

    if "video" in by_kind:
        video = by_kind["video"]
        parts.append("<h2>Video</h2>")
        parts.append(
            '<video controls preload="none">'
            f'<source src="{_esc(video["file"])}" type="video/webm">'
            "</video>"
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

    parts.append("</body></html>")
    return "\n".join(parts)
