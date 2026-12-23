"""M-033/F-111 AC-7..AC-11 — video evidence in report.html and campaign-report.html.

Wave-1 oracle over the existing public seams (`EvidenceStore.render_report`,
`app.evidence.report`, `app.evidence.campaign_report`). Expected RED on the
current revision; assertion failures, never collection errors.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from app.evidence import campaign_report
from app.evidence.store import EvidenceStore, verify_bundle_dir

from m033_oracle_support import (
    append_manifest,
    collect_attrs,
    csp_directives,
    manifest_entry,
    record_bundle,
)

BASE = [
    ("screenshot", "screen.png", b"\x89PNG-screen-bytes"),
    ("trace", "trace.zip", b"PK-trace-bytes"),
    ("log", "stdout.log", b"log-bytes"),
]
PROJECT, RUN, CASE = "P1", "R1", "C1"


def _bundle(root: Path, video: tuple[str, bytes] | None) -> Path:
    files = list(BASE)
    if video is not None:
        files.append(("video", video[0], video[1]))
    return record_bundle(root, PROJECT, RUN, CASE, files)


def _render(root: Path) -> tuple[Path, str]:
    path = EvidenceStore(root).render_report(PROJECT, RUN, CASE)
    return path, path.read_text(encoding="utf-8")


def test_f111_ac7_video_controls_source_mime_and_csp_media_scope(tmp_path):
    for ext, data, expected_type in (
        ("webm", b"webm-bytes", "video/webm"),
        ("mp4", b"mp4-bytes", "video/mp4"),
        ("mkv", b"mkv-bytes", None),
    ):
        root = tmp_path / ext
        _bundle(root, (f"clip.{ext}", data))
        _, html = _render(root)
        assert re.search(r'<h2[^>]*id="video"[^>]*>Video</h2>', html), (
            f"{ext}: Video heading must carry id=video"
        )
        assert "<video controls" in html, f"{ext}: <video controls> missing"
        assert 'preload="none"' in html, f"{ext}: preload=none missing"
        assert f'<source src="clip.{ext}"' in html, f"{ext}: relative source missing"
        source = re.search(r'<source src="clip\.' + ext + r'"([^>]*)>', html)
        assert source, f"{ext}: source tag not found"
        extra = source.group(1)
        if expected_type is None:
            assert "type=" not in extra, f"{ext}: unknown extension must omit type"
        else:
            assert f'type="{expected_type}"' in extra, (ext, extra)
        directives = csp_directives(html)
        assert directives.get("default-src") == "'none'", directives
        assert "data:" in directives.get("img-src", ""), directives
        media = directives.get("media-src", "")
        tokens = set(media.split())
        assert "'self'" in tokens and "file:" in tokens, f"{ext}: media-src={media!r}"
        assert tokens <= {"'self'", "file:"}, f"{ext}: media-src too broad: {media!r}"
        assert directives.get("script-src", "'none'") == "'none'"
        assert "http://" not in html and "https://" not in html


def test_f111_ac8_offline_video_scaffold_download_link_no_script_remote(tmp_path):
    for ext, data in (("mp4", b"mp4-bytes"), ("webm", b"webm-bytes")):
        root = tmp_path / ext
        case_dir = _bundle(root, (f"clip.{ext}", data))
        report, html = _render(root)
        assert "<video controls" in html and 'preload="none"' in html
        assert (report.parent / f"clip.{ext}").is_file()
        anchor = re.search(r'<a[^>]*href="clip\.' + ext + r'"[^>]*>', html)
        assert anchor and "download" in anchor.group(0), (
            f"{ext}: download fallback link missing"
        )
        assert "download video" in html.lower()
        lower = html.lower()
        assert "<script" not in lower
        assert not re.search(r"\son[a-z]+\s*=", lower), "inline event handler present"
        assert "<iframe" not in lower
        assert "http://" not in html and "https://" not in html
        assert not re.search(r'(?:src|href)="//', html), "protocol-relative asset"
        for name, value in collect_attrs(html):
            if value.startswith("data:") or value.startswith("#"):
                continue
            target = (report.parent / value.split("#")[0]).resolve()
            assert target.is_file(), f"{name}={value}: missing bundle asset"
            assert target.is_relative_to(case_dir.resolve()), f"{name}={value}: escapes bundle"


def test_f111_ac9_no_valid_video_keeps_report_intact_and_never_raises(tmp_path):
    # (a) no video entry at all (covers flag-off / non-browser / never-recorded:
    # embedding is driven only by a verified manifest video entry, BR-7)
    root_a = tmp_path / "a"
    _bundle(root_a, None)
    report_a, html_a = _render(root_a)
    assert report_a.is_file()
    _assert_no_video(html_a)
    assert "status: incomplete" in html_a.lower() and "missing: video" in html_a.lower()

    # (b) manifest video entry whose file was deleted
    root_b = tmp_path / "b"
    case_b = _bundle(root_b, ("missing.webm", b"webm-bytes"))
    (case_b / "missing.webm").unlink()
    _, html_b = _render(root_b)
    _assert_no_video(html_b)
    assert "incomplete" in html_b.lower()

    # (c) tampered video bytes after manifest write
    root_c = tmp_path / "c"
    case_c = _bundle(root_c, ("tampered.webm", b"webm-bytes"))
    (case_c / "tampered.webm").write_bytes(b"TAMPERED")
    _, html_c = _render(root_c)
    _assert_no_video(html_c)
    assert "incomplete" in html_c.lower()

    # (d) zero-byte video: verify_bundle_dir accepts size 0 (F-118), report must not
    root_d = tmp_path / "d"
    case_d = _bundle(root_d, None)
    (case_d / "empty.webm").write_bytes(b"")
    append_manifest(case_d, manifest_entry("video", "empty.webm", b""))
    _, html_d = _render(root_d)
    _assert_no_video(html_d)
    assert "status: complete" in html_d.lower(), (
        "zero-byte video entry still counts as present; status must stay unchanged"
    )

    # (e) corrupt manifest.json with a .webm present
    root_e = tmp_path / "e"
    case_e = _bundle(root_e, None)
    (case_e / "clip.webm").write_bytes(b"webm-bytes")
    (case_e / "manifest.json").write_text("{not json", encoding="utf-8")
    _, html_e = _render(root_e)
    _assert_no_video(html_e)
    assert "incomplete" in html_e.lower()


def _assert_no_video(html: str) -> None:
    assert not re.search(r'<h2[^>]*id="video"', html)
    assert "<video" not in html.lower()
    assert "download video" not in html.lower()
    for name in ("missing.webm", "tampered.webm", "empty.webm", "clip.webm"):
        assert name not in html, f"stale video reference {name} in report"
    # static evidence sections remain intact (screenshot is inlined as data:)
    assert "Screenshot" in html
    assert "Trace" in html
    assert "Log" in html
    assert "data:image/" in html


def test_f111_ac10_campaign_report_video_links_only_for_valid_videos(tmp_path):
    root = tmp_path / "evidence"
    store = EvidenceStore(root)
    dirs = {}
    for case_id, mode in (
        ("C1", "valid"),
        ("C2", "none"),
        ("C3", "tampered"),
        ("C4", "corrupt"),
    ):
        files = list(BASE)
        if mode in ("valid", "tampered"):
            files.append(("video", "clip.webm", b"webm-bytes"))
        case_dir = record_bundle(root, PROJECT, RUN, case_id, files)
        if mode == "tampered":
            (case_dir / "clip.webm").write_bytes(b"TAMPERED")
        if mode == "corrupt":
            (case_dir / "manifest.json").write_text("{not json", encoding="utf-8")
        store.render_report(PROJECT, RUN, case_id)
        dirs[case_id] = case_dir

    summary = {
        "campaign_id": "CAMP1",
        "project_id": PROJECT,
        "cases": [
            {
                "case_id": cid,
                "run_id": RUN,
                "status": "FAIL" if cid == "C3" else "PASS",
                "duration_ms": 100,
                "evidence_dir": str(dirs[cid]),
            }
            for cid in ("C1", "C2", "C3", "C4")
        ],
        "counts": {"total": 4, "passed": 3, "failed": 1, "unknown": 0, "skipped": 0},
    }
    page = campaign_report.write(
        root, project_id=PROJECT, campaign_id="CAMP1", summary=summary
    )
    html = page.read_text(encoding="utf-8")
    campaign_dir = page.parent
    hrefs = [value for name, value in collect_attrs(html) if name == "href"]
    report_links = [h for h in hrefs if h.endswith("report.html#video")]
    video_links = [h for h in hrefs if h.endswith("/clip.webm") or h.endswith("clip.webm")]
    assert len(report_links) == 1 and "/C1/" in report_links[0].replace("\\", "/"), hrefs
    assert len(video_links) == 1 and "/C1/" in video_links[0].replace("\\", "/"), hrefs
    for href in (report_links[0], video_links[0]):
        assert not href.startswith(("http:", "https:", "//", "/"))
        target = (campaign_dir / href.split("#")[0]).resolve()
        assert target.is_file(), f"{href}: link target missing"
        assert target.is_relative_to(dirs["C1"].resolve()), f"{href}: wrong case"
    # no case other than C1 receives a video link
    for cid in ("C2", "C3", "C4"):
        assert not any(cid in h and ("#video" in h or "clip" in h) for h in hrefs), cid
    assert "C4" in html, "corrupt-manifest case row must still render"
    assert "<script" not in html
    assert "http://" not in html and "https://" not in html
    directives = csp_directives(html)
    media = set(directives.get("media-src", "").split())
    assert "'self'" in media and "file:" in media


def test_f111_ac11_hostile_manifest_names_never_reach_src_href(tmp_path):
    root = tmp_path / "evidence"
    case_dir = record_bundle(
        root,
        PROJECT,
        RUN,
        CASE,
        BASE + [("video", "good.mp4", b"good-mp4-bytes")],
    )
    outside = tmp_path / "outside-secret.mp4"
    outside.write_bytes(b"OUTSIDE-SECRET")
    hostile_names = [
        "../escape.mp4",
        "..\\escape.mp4",
        "C:\\abs\\evil.mp4",
        "/etc/passwd",
        "nested/clip.mp4",
        'bad"name<.mp4',
    ]
    for name in hostile_names:
        append_manifest(case_dir, manifest_entry("video", name, outside.read_bytes()))
    symlink_made = False
    try:
        os.symlink(outside, case_dir / "link.mp4")
        symlink_made = True
        append_manifest(
            case_dir,
            manifest_entry("video", "link.mp4", outside.read_bytes()),
        )
    except OSError:
        pass

    store = EvidenceStore(root)
    report = store.render_report(PROJECT, RUN, CASE)
    report_html = report.read_text(encoding="utf-8")
    summary = {
        "campaign_id": "CAMP1",
        "project_id": PROJECT,
        "cases": [
            {
                "case_id": CASE,
                "run_id": RUN,
                "status": "PASS",
                "duration_ms": 10,
                "evidence_dir": str(case_dir),
            }
        ],
        "counts": {"total": 1, "passed": 1, "failed": 0, "unknown": 0, "skipped": 0},
    }
    page = campaign_report.write(
        root, project_id=PROJECT, campaign_id="CAMP1", summary=summary
    )
    campaign_html = page.read_text(encoding="utf-8")

    for label, html, base in (
        ("report", report_html, report.parent),
        ("campaign", campaign_html, page.parent),
    ):
        for attr, value in collect_attrs(html):
            for token in (
                "escape",
                "abs",
                "evil",
                "passwd",
                "nested",
                "bad",
                "link",
                "outside",
            ):
                assert token not in value.lower(), f"{label} {attr}={value}: {token}"
            assert not value.startswith(("http:", "https:", "//", "/"))
            assert not re.match(r"^[A-Za-z]:", value)
            if value.startswith("data:") or value.startswith("#"):
                continue
            target = (base / value.split("#")[0]).resolve()
            assert target.exists(), f"{label} {attr}={value}: missing target"
            assert target.is_relative_to(case_dir.resolve()), (
                f"{label} {attr}={value}: escapes case bundle"
            )
        assert "OUTSIDE-SECRET" not in html
        assert "../escape.mp4" not in html
        assert 'bad"name<.mp4' not in html

    assert re.search(r'<source src="good\.mp4" type="video/mp4">', report_html)
    assert re.search(r'<h2[^>]*id="video"', report_html)
    assert any(h.endswith("good.mp4") and "/C1/" in h.replace("\\", "/")
               for _, h in collect_attrs(campaign_html))
    video_names = {
        e["file"]
        for e in verify_bundle_dir(case_dir).get("entries", [])
        if e.get("kind") == "video"
    }
    assert video_names == {"good.mp4"}, (video_names, symlink_made)
