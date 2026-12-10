"""F-047 acceptance oracles — evidence bundle v2 + self-contained report (AC-51, AC-52, AC-54).

Wave 1: authored before implementation; expected red until ``app.evidence.store``
grows the v2 completeness check and the report renderer.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    store.verify_bundle(project_id, run_id, case_id) -> {
        "status": "complete" | "incomplete",
        "missing": ["trace", ...],          # kinds absent or unreadable
        "entries": [{"kind", "file", "sha256", "size"}, ...],
    }
    store.render_report(project_id, run_id, case_id) -> Path   # <case_dir>/report.html

v2 mandatory kinds: screenshot, trace, video, log. Every manifest entry carries
sha256 + size and resolves to a file of exactly that size and hash.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

from app.evidence.store import EvidenceStore

PROJECT_ID = "proj-evidence"
RUN_ID = "run-evidence"
V2_KINDS = {"screenshot", "trace", "video", "log"}


@pytest.fixture()
def store(tmp_path):
    return EvidenceStore(tmp_path / "evidence")


def _record_full_bundle(store: EvidenceStore, case_id: str = "TC-EV") -> Path:
    for kind, filename, payload in (
        ("screenshot", "screen.png", b"\x89PNG\r\n\x1a\ncase-image"),
        ("trace", "trace.zip", b"PK\x03\x04trace-bytes"),
        ("video", "video.webm", b"\x1aE\xdf\xa3video-bytes"),
        ("log", "stdout.log", b"2 passed\n"),
    ):
        store.record(
            kind=kind, filename=filename, data=payload,
            project_id=PROJECT_ID, run_id=RUN_ID, case_id=case_id,
        )
    return store.case_dir(PROJECT_ID, RUN_ID, case_id)


# --------------------------------------------------------------------------
# AC-51 — the v2 bundle records every mandatory artefact with sha256 + size
# --------------------------------------------------------------------------

def test_ac51_full_bundle_has_trace_video_screenshot_log_with_hash_and_size(store):
    directory = _record_full_bundle(store)

    verdict = store.verify_bundle(PROJECT_ID, RUN_ID, "TC-EV")
    assert verdict["status"] == "complete", verdict.get("missing")
    assert verdict["missing"] == []

    kinds = {entry["kind"] for entry in verdict["entries"]}
    assert V2_KINDS <= kinds, f"missing kinds: {V2_KINDS - kinds}"

    for entry in verdict["entries"]:
        target = directory / entry["file"]
        assert target.is_file()
        data = target.read_bytes()
        assert entry["size"] == len(data)
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()


def test_ac51_manifest_on_disk_matches_the_verified_bundle(store):
    directory = _record_full_bundle(store)
    on_disk = store.list_evidence(project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-EV")
    assert {entry["kind"] for entry in on_disk} == V2_KINDS
    for entry in on_disk:
        assert (directory / entry["file"]).is_file()


# --------------------------------------------------------------------------
# AC-52 — report.html opens offline: no remote reference at all
# --------------------------------------------------------------------------

def test_ac52_report_html_is_self_contained_and_opens_offline(store):
    directory = _record_full_bundle(store, "TC-REPORT")

    report = Path(store.render_report(PROJECT_ID, RUN_ID, "TC-REPORT"))
    assert report.name == "report.html" and report.is_file(), "render_report must write report.html"
    html = report.read_text(encoding="utf-8")

    assert "http://" not in html and "https://" not in html, "a self-contained report has no remote URL"
    assert "<script src=" not in html or "src=\"data:" in html

    for attribute, value in re.findall(r'(src|href)="([^"]+)"', html):
        if value.startswith("data:"):
            continue
        assert not value.startswith("//"), f"{attribute}={value}: protocol-relative URL is remote"
        assert (report.parent / value.split("#")[0]).exists(), (
            f"{attribute}={value}: relative asset missing from the bundle"
        )


def test_ac52_report_renders_without_a_screenshot_and_still_opens(store):
    """A bundle missing an artefact must render (as incomplete), never crash."""
    store.record(kind="log", filename="stdout.log", data=b"1 failed\n",
                 project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-PARTIAL")
    html = Path(store.render_report(PROJECT_ID, RUN_ID, "TC-PARTIAL")).read_text(encoding="utf-8")
    assert "incomplete" in html.lower()


# --------------------------------------------------------------------------
# AC-54 — an incomplete or tampered bundle is not PASS evidence
# --------------------------------------------------------------------------

def test_ac54_bundle_without_trace_is_incomplete(store):
    store.record(kind="screenshot", filename="screen.png", data=b"png",
                 project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-NO-TRACE")
    store.record(kind="video", filename="video.webm", data=b"webm",
                 project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-NO-TRACE")
    store.record(kind="log", filename="stdout.log", data=b"ok",
                 project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-NO-TRACE")

    verdict = store.verify_bundle(PROJECT_ID, RUN_ID, "TC-NO-TRACE")
    assert verdict["status"] == "incomplete"
    assert "trace" in verdict["missing"]


def test_ac54_tampered_artefact_is_incomplete_not_complete(store):
    directory = _record_full_bundle(store, "TC-TAMPER")
    (directory / "trace.zip").write_bytes(b"different bytes")

    verdict = store.verify_bundle(PROJECT_ID, RUN_ID, "TC-TAMPER")
    assert verdict["status"] == "incomplete", "BR-16: a sha256 mismatch breaks the bundle"
    assert "trace" in verdict["missing"]


def test_ac54_empty_case_directory_is_incomplete(store):
    verdict = store.verify_bundle(PROJECT_ID, RUN_ID, "TC-NOTHING")
    assert verdict["status"] == "incomplete"
    assert set(verdict["missing"]) == V2_KINDS


# --------------------------------------------------------------------------
# F-2 (security closure, WO-7) — injected markup renders escaped, CSP holds
# --------------------------------------------------------------------------

def test_f2_injected_markup_in_the_log_is_escaped_and_csp_is_present(store):
    payload = 'step=1 <img src=x onerror=alert(1)><script>alert(2)</script>'
    store.record(
        kind="log", filename="stdout.log", data=payload.encode("utf-8"),
        project_id=PROJECT_ID, run_id=RUN_ID, case_id="TC-XSS",
    )

    html = Path(store.render_report(PROJECT_ID, RUN_ID, "TC-XSS")).read_text(encoding="utf-8")

    assert "&lt;img src=x" in html, "the payload must appear escaped"
    assert "<img" not in html, "no raw <img> tag may survive the injection"
    assert "<script" not in html, "no raw <script> tag may survive the injection"
    assert 'onerror="' not in html, "no event attribute may survive"
    assert 'http-equiv="Content-Security-Policy"' in html, "the CSP meta is F-2's control"
    assert "default-src 'none'" in html
    assert "<pre>" in html and "</pre>" in html, "log tails stay inside a <pre> block"
