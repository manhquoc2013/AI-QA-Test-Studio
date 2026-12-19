"""M-027 / F-092 wave-1 acceptance oracle — inline SVG report diagrams.

Covers F-092 AC-6..AC-10: one self-contained HTML page with 0 external URL and
CSP base ``default-src 'none'`` (AC-6); XML escape + SVG whitelist
``svg/rect/path/text`` with no script, ``on*``, ``href`` or ``foreignObject``
(AC-7); deterministic golden diagrams (AC-8); 50-case campaign renders in
<=200 ms and its file stays <=200 KB (AC-9); empty input renders a valid page
with no broken SVG and no temp leftovers (AC-10).
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path
from typing import Any

from app.evidence import campaign_report
from app.evidence.report import (
    CSP,
    render_bundle_diagram,
    render_bundle_report,
    render_duration_diagram,
    render_status_diagram,
)

ALLOWED_TAGS = {"svg", "rect", "path", "text"}
ALLOWED_ATTRS = {"viewBox", "width", "height", "role", "aria-label", "x", "y", "fill", "font-size"}
_TAG_RE = re.compile(r"</?([a-zA-Z][a-zA-Z0-9]*)")
_ATTR_RE = re.compile(r'\s([a-zA-Z_:][-a-zA-Z0-9_:.]*)="')
_SVG_BLOCK_RE = re.compile(r"<svg\b.*?</svg>", flags=re.DOTALL)
_URL_ATTR_RE = re.compile(r'\s(?:src|href)="([^"]*)"')
_CSP_META_RE = re.compile(
    r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">'
)

#: AC-8 golden snapshots pinned here (byte-for-byte).
GOLDEN_STATUS = (
    '<svg viewBox="0 0 600 64" width="600" height="64" role="img" '
    'aria-label="status distribution">'
    '<rect x="0" y="8" width="150" height="24" fill="#1f883d"/>'
    '<rect x="150" y="8" width="300" height="24" fill="#cf222e"/>'
    '<rect x="450" y="8" width="150" height="24" fill="#6e7781"/>'
    '<text x="0" y="54" fill="#1f2328" font-size="12">'
    "PASS 1 · FAIL 2 · UNKNOWN 0 · SKIPPED 1</text>"
    "</svg>"
)
GOLDEN_DURATION = (
    '<svg viewBox="0 0 600 56" width="600" height="56" role="img" '
    'aria-label="case durations">'
    '<text x="0" y="11" fill="#1f2328" font-size="11">duration (ms)</text>'
    '<text x="0" y="27" fill="#1f2328" font-size="11">TC-1</text>'
    '<rect x="160" y="18" width="126" height="10" fill="#1f2328"/>'
    '<text x="290" y="27" fill="#57606a" font-size="11">100</text>'
    '<text x="0" y="43" fill="#1f2328" font-size="11">TC-2</text>'
    '<rect x="160" y="34" width="380" height="10" fill="#1f2328"/>'
    '<text x="544" y="43" fill="#57606a" font-size="11">300</text>'
    "</svg>"
)
GOLDEN_BUNDLE = (
    '<svg viewBox="0 0 600 48" width="600" height="48" role="img" '
    'aria-label="evidence bundle">'
    '<rect x="0" y="8" width="132" height="24" fill="#1f883d"/>'
    '<text x="8" y="25" fill="#ffffff" font-size="12">log: present</text>'
    '<rect x="140" y="8" width="132" height="24" fill="#cf222e"/>'
    '<text x="148" y="25" fill="#ffffff" font-size="12">screenshot: missing</text>'
    '<rect x="280" y="8" width="132" height="24" fill="#cf222e"/>'
    '<text x="288" y="25" fill="#ffffff" font-size="12">trace: missing</text>'
    "</svg>"
)


def _summary(count: int) -> dict[str, Any]:
    statuses = ("pass", "fail", "unknown", "skip")
    cases = [
        {
            "case_id": f"TC-{index:04d}",
            "status": statuses[index % len(statuses)],
            "run_id": f"RUN-{index:03d}",
            "duration_ms": 100 + (index * 37) % 900,
        }
        for index in range(count)
    ]
    return {
        "started_at": "2026-12-19T00:00:00Z",
        "finished_at": "2026-12-19T00:01:00Z",
        "duration_ms": 60000,
        "cases": cases,
    }


def _svg_blocks(markup: str) -> list[str]:
    return _SVG_BLOCK_RE.findall(markup)


def _assert_svg_whitelist(markup: str) -> None:
    blocks = _svg_blocks(markup)
    assert blocks, "expected at least one inline SVG diagram"
    for block in blocks:
        assert "<!" not in block, "no declaration/CDATA inside svg"
        assert not re.search(r"<script", block, re.IGNORECASE)
        assert not re.search(r"<foreignObject", block, re.IGNORECASE)
        tags = {match.lower() for match in _TAG_RE.findall(block)}
        assert tags <= ALLOWED_TAGS, f"unexpected svg tag: {tags - ALLOWED_TAGS}"
        for raw_tag in re.findall(r"<[^>]*>", block):
            attrs = {match for match in _ATTR_RE.findall(raw_tag)}
            assert attrs <= ALLOWED_ATTRS, (
                f"unexpected svg attribute in {raw_tag!r}: {attrs - ALLOWED_ATTRS}"
            )
            assert not any(attr.lower().startswith("on") for attr in attrs)
            assert "href" not in {attr.lower() for attr in attrs}
            assert "src" not in {attr.lower() for attr in attrs}


def _meta_csp(markup: str) -> str:
    match = _CSP_META_RE.search(markup)
    assert match, "CSP meta tag is missing"
    return html.unescape(match.group(1))


# -- AC-6: self-contained page, 0 external URL, CSP base default-src 'none' -


def test_f092_ac6_single_html_without_external_assets_and_base_csp(
    tmp_path: Path,
) -> None:
    campaign = campaign_report.render(
        tmp_path / "ev", project_id="PRJ-1", campaign_id="CMP-1", summary=_summary(3)
    )
    assert campaign.count("<!DOCTYPE html>") == 1
    assert campaign.startswith("<!DOCTYPE html>") and campaign.rstrip().endswith("</html>")
    csp = _meta_csp(campaign)
    assert csp.startswith("default-src 'none'")
    assert csp == CSP
    assert "script-src" not in csp and "http:" not in csp and "https:" not in csp
    assert "http://" not in campaign and "https://" not in campaign
    assert "javascript:" not in campaign.lower()
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", campaign, re.IGNORECASE)
    for url in _URL_ATTR_RE.findall(campaign):
        assert not url.startswith("//"), url
        assert not url.lower().startswith(("http:", "https:", "javascript:")), url
    _assert_svg_whitelist(campaign)

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "screen.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    (case_dir / "run.log").write_text("ok", encoding="utf-8")
    bundle = render_bundle_report(
        case_id="TC-1",
        case_dir=case_dir,
        entries=[
            {"kind": "screenshot", "file": "screen.png"},
            {"kind": "log", "file": "run.log"},
        ],
        missing=["video", "trace"],
        status="incomplete",
    )
    assert bundle.count("<!DOCTYPE html>") == 1
    bundle_csp = _meta_csp(bundle)
    assert bundle_csp.startswith("default-src 'none'") and bundle_csp == CSP
    assert "script-src" not in bundle_csp
    assert "http://" not in bundle and "https://" not in bundle
    assert "data:image/png;base64," in bundle
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", bundle, re.IGNORECASE)
    _assert_svg_whitelist(bundle)


# -- AC-7: XML escape + whitelist, 0 script/on*/href/foreignObject ----------


def test_f092_ac7_hostile_labels_are_escaped_text_and_svg_stays_in_whitelist(
    tmp_path: Path,
) -> None:
    hostile = (
        '<script>alert(1)</script>&"\' onclick=href=x '
        'href="https://evil.example/p"><foreignObject>'
    )
    short_hostile = '<script>x</script>&"\''
    page = render_duration_diagram([{"case_id": short_hostile, "duration_ms": 50}])
    assert "<script" not in page.lower()
    assert "<foreignObject" not in page
    assert "onclick=\"" not in page
    assert "href=\"" not in page
    assert "&lt;script&gt;x&lt;/script&gt;" in page
    assert "&amp;" in page and "&quot;" in page and "&#x27;" in page
    _assert_svg_whitelist(page)

    bundle_diagram = render_bundle_diagram(
        entries=[], missing=['<script>x</script>', "<foreignObject>"], status="incomplete"
    )
    assert "<script" not in bundle_diagram.lower()
    assert "<foreignObject" not in bundle_diagram
    assert "&lt;script&gt;" in bundle_diagram
    _assert_svg_whitelist(bundle_diagram)

    summary = {
        "cases": [
            {
                "case_id": hostile,
                "status": "pass",
                "run_id": hostile,
                "duration_ms": 10,
            }
        ],
        "counts": {"total": 1, "passed": 1},
    }
    markup = campaign_report.render(
        tmp_path / "ev", project_id="PRJ-1", campaign_id="CMP-X", summary=summary
    )
    assert "<script>alert(1)" not in markup
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in markup
    assert "<foreignObject" not in markup
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", markup, re.IGNORECASE)
    _assert_svg_whitelist(markup)
    tag_text = " ".join(re.findall(r"<[^>]*>", markup))
    assert "evil.example" not in tag_text, "the URL never reaches an attribute"
    assert "evil.example" in markup, "the URL survives only as escaped text"
    assert "https://evil.example" in render_duration_diagram(
        [{"case_id": "https://evil.example/p", "duration_ms": 5}]
    )


# -- AC-8: deterministic golden snapshots -----------------------------------


def test_f092_ac8_golden_diagrams_and_full_page_determinism(tmp_path: Path) -> None:
    assert (
        render_status_diagram({"passed": 1, "failed": 2, "unknown": 0, "skipped": 1})
        == GOLDEN_STATUS
    )
    assert (
        render_duration_diagram(
            [{"case_id": "TC-1", "duration_ms": 100}, {"case_id": "TC-2", "duration_ms": 300}]
        )
        == GOLDEN_DURATION
    )
    assert (
        render_bundle_diagram(
            entries=[{"kind": "log"}],
            missing=["screenshot", "trace"],
            status="incomplete",
        )
        == GOLDEN_BUNDLE
    )

    root = tmp_path / "ev"
    summary = _summary(4)
    first = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-1", summary=summary
    )
    second = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-1", summary=summary
    )
    assert first == second, "AC-8: two renders are byte-identical"
    reordered: dict[str, Any] = {
        key: summary[key] for key in reversed(list(summary))
    }
    reordered["cases"] = [
        {key: case[key] for key in reversed(list(case))} for case in summary["cases"]
    ]
    third = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-1", summary=reordered
    )
    assert third == first, "AC-8: dict key order must not change a byte"

    small = {
        "cases": [
            {"case_id": "TC-1", "status": "pass", "run_id": "R1", "duration_ms": 100},
            {"case_id": "TC-2", "status": "fail", "run_id": "R2", "duration_ms": 300},
        ]
    }
    small_page = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-SMALL", summary=small
    )
    assert GOLDEN_DURATION in small_page

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "run.log").write_text("ok", encoding="utf-8")
    entries = [{"kind": "log", "file": "run.log"}]
    bundle_first = render_bundle_report(
        case_id="TC-1",
        case_dir=case_dir,
        entries=entries,
        missing=["screenshot"],
        status="incomplete",
    )
    bundle_second = render_bundle_report(
        case_id="TC-1",
        case_dir=case_dir,
        entries=entries,
        missing=["screenshot"],
        status="incomplete",
    )
    assert bundle_first == bundle_second
    assert "<svg" in bundle_first


# -- AC-9: 50-case campaign <=200 ms and file <=200 KB ----------------------


def test_f092_ac9_fifty_case_campaign_is_fast_and_small(tmp_path: Path) -> None:
    root = tmp_path / "ev"
    summary = _summary(50)
    # Warm once so interpreter/first-call costs do not judge the renderer.
    campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-50", summary=summary
    )
    started = time.perf_counter()
    markup = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-50", summary=summary
    )
    elapsed = time.perf_counter() - started
    assert elapsed <= 0.2, f"AC-9: 50-case render took {elapsed:.3f}s (>0.2s)"
    assert len(_svg_blocks(markup)) == 2
    _assert_svg_whitelist(markup)

    path = campaign_report.write(
        root, project_id="PRJ-1", campaign_id="CMP-50", summary=summary
    )
    size = path.stat().st_size
    assert size <= 200 * 1024, f"AC-9: campaign report is {size} bytes (>200KB)"
    assert size == len(markup.encode("utf-8"))


# -- AC-10: empty input ------------------------------------------------------


def test_f092_ac10_empty_input_renders_valid_page_without_svg(
    tmp_path: Path,
) -> None:
    root = tmp_path / "ev"
    markup = campaign_report.render(
        root, project_id="PRJ-1", campaign_id="CMP-EMPTY", summary={}
    )
    assert markup.count("<!DOCTYPE html>") == 1
    assert markup.startswith("<!DOCTYPE html>") and markup.rstrip().endswith("</html>")
    assert "Không có case" in markup
    assert "<svg" not in markup, "no empty or broken svg for an empty campaign"
    assert _meta_csp(markup).startswith("default-src 'none'")

    path = campaign_report.write(
        root, project_id="PRJ-1", campaign_id="CMP-EMPTY", summary={}
    )
    leftovers = list(path.parent.glob(".tmp-report-*")) + list(path.parent.glob("*.part"))
    assert leftovers == [], "AC-10: atomic write leaves no temp file behind"
    saved = json.loads(
        (path.parent / "campaign-summary.json").read_text(encoding="utf-8")
    )
    assert saved["counts"]["total"] == 0
    assert saved["cases"] == [] and saved["failures"] == []

    bundle = render_bundle_report(
        case_id="TC-EMPTY",
        case_dir=tmp_path,
        entries=[],
        missing=[],
        status="complete",
    )
    assert bundle.count("<!DOCTYPE html>") == 1
    assert bundle.rstrip().endswith("</html>")
    assert "<svg" not in bundle
    assert _meta_csp(bundle).startswith("default-src 'none'")
