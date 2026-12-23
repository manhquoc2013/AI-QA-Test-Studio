"""M-033/F-110 AC-1, AC-4, AC-6 — formats, cross-format determinism, hostile text.

Wave-1 oracle. Route-driven so pre-dev failures are clean assertions (404) and
not collection errors.
"""
from __future__ import annotations

import io
import re
import zipfile
import xml.etree.ElementTree as ET

from m033_oracle_support import (
    AUTH,
    FORMATS,
    assert_valid_document,
    client_for,
    fresh_db,
    seed_case,
    seed_tree,
)


def _get(client, project_id: str, fmt: str):
    return client.get(f"/projects/{project_id}/exports/{fmt}", headers=AUTH)


def test_f110_ac1_four_formats_valid_documents_mime_and_filename(tmp_path):
    conn, app = fresh_db(tmp_path)
    try:
        seed_tree(conn, "P1")
        with client_for(app) as client:
            for fmt, (ext, mime) in FORMATS.items():
                response = _get(client, "P1", fmt)
                assert response.status_code == 200, (fmt, response.status_code, response.text[:200])
                assert response.content, f"{fmt}: empty body"
                assert response.headers["content-type"].startswith(mime), (
                    fmt,
                    response.headers.get("content-type"),
                )
                # design HTTP contract: attachment; filename="<project-slug>-test-document.<ext>";
                # filename*=UTF-8''<pct-encoded> (do not pin the slug spelling)
                disposition = response.headers.get("content-disposition", "")
                assert disposition.startswith("attachment;"), (fmt, disposition)
                filename_match = re.search(r'filename="([^"]+)"', disposition)
                assert filename_match, (fmt, disposition)
                filename = filename_match.group(1)
                assert filename.endswith(ext), (fmt, filename, ext)
                assert "/" not in filename and "\\" not in filename and ".." not in filename
                assert "filename*=UTF-8''" in disposition, (fmt, disposition)
                text = assert_valid_document(fmt, response.content, "P1")
                assert "P1" in text, f"{fmt}: project id missing from document"
                assert "TC-01" in text, f"{fmt}: case code missing from document"
            # extra structural checks pinned by AC-1
            docx = _get(client, "P1", "docx").content
            with zipfile.ZipFile(io.BytesIO(docx)) as archive:
                assert archive.testzip() is None
                assert "word/document.xml" in archive.namelist()
                ET.fromstring(archive.read("[Content_Types].xml"))
                ET.fromstring(archive.read("word/document.xml"))
            xlsx = _get(client, "P1", "xlsx").content
            with zipfile.ZipFile(io.BytesIO(xlsx)) as archive:
                assert archive.testzip() is None
                assert "xl/workbook.xml" in archive.namelist()
                assert any(
                    n.startswith("xl/worksheets/sheet") and n.endswith(".xml")
                    for n in archive.namelist()
                )
            pdf = _get(client, "P1", "pdf").content
            assert pdf.startswith(b"%PDF-")
    finally:
        conn.close()


def test_f110_ac4_cross_format_consistency_and_repeatability(tmp_path):
    conn, app = fresh_db(tmp_path)
    try:
        seed_tree(conn, "P1")
        before = list(conn.iterdump())
        with client_for(app) as client:
            first = {fmt: _get(client, "P1", fmt) for fmt in FORMATS}
            second = {fmt: _get(client, "P1", fmt) for fmt in FORMATS}
            texts = {
                fmt: assert_valid_document(fmt, first[fmt].content, "P1") for fmt in FORMATS
            }
            # identical case sequence across all four formats
            for fmt, text in texts.items():
                positions = [text.find("TC-01"), text.find("TC-02"), text.find("TC-03")]
                assert all(p >= 0 for p in positions), (fmt, positions)
                assert positions == sorted(positions), f"{fmt}: case order {positions}"
            # repeatability: byte-identical except the generated_at timestamp
            ts = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?")
            for fmt in FORMATS:
                a, b = first[fmt].content, second[fmt].content
                assert ts.sub("<TS>", a.decode("latin-1")) == ts.sub(
                    "<TS>", b.decode("latin-1")
                ), f"{fmt}: exports differ beyond generated_at"
            for fmt in ("docx", "xlsx"):
                with zipfile.ZipFile(io.BytesIO(first[fmt].content)) as archive:
                    assert [i.date_time for i in archive.infolist()] == [
                        (1980, 1, 1, 0, 0, 0)
                    ] * len(archive.infolist()), f"{fmt}: non-fixed ZIP timestamps"
        assert list(conn.iterdump()) == before, "export must be read-only"
    finally:
        conn.close()


def test_f110_ac6_hostile_text_escaped_xml_wellformed_no_secret_leak(tmp_path, monkeypatch):
    sentinel = "SECRET-ENV-MARKER"
    monkeypatch.setenv("QA_TEST_SECRET_SENTINEL", sentinel)
    hostile = (
        'A & B < C > D </w:t><script>alert(1)</script> ]]> "q" \'s\' | pipe\nline2 😀\x01'
    )
    payload = {
        "preconditions": [hostile],
        "steps": [
            {"step_no": 1, "action": hostile, "input_data": {}, "expected_result": hostile}
        ],
        "postconditions": [hostile],
    }
    conn, app = fresh_db(tmp_path)
    try:
        seed_tree(conn, "P1")
        seed_case(
            conn,
            "P1",
            "CASE-HOSTILE",
            scenario_id="SC-01",
            code="TC-HOSTILE",
            title=hostile,
            objective="OBJ-HOSTILE",
            payload=payload,
        )
        with client_for(app) as client:
            for fmt in FORMATS:
                response = _get(client, "P1", fmt)
                assert response.status_code == 200, (fmt, response.status_code)
                body = response.content
                text = assert_valid_document(fmt, body, "P1")
                # user text round-trips (XML-illegal \x01 is dropped)
                assert "A & B < C > D" in text, f"{fmt}: original text lost"
                assert "OBJ-HOSTILE" in text
                assert "line2" in text and "😀" in text
                # no raw script survives as markup
                assert "<script" not in text.lower() or fmt == "md"
                raw_lower = body.decode("latin-1").lower()
                assert "<script>alert(1)</script>" not in text
                if fmt == "md":
                    assert "<script" not in text
                    for line in text.splitlines():
                        if "|" in line and line.strip().startswith("|"):
                            cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
                            assert len(cells) >= 1
                if fmt == "pdf":
                    assert "<script" not in raw_lower
                    for token in (b"/JavaScript", b"/JS", b"/OpenAction", b"/EmbeddedFile"):
                        assert token not in body
                if fmt in ("docx", "xlsx"):
                    with zipfile.ZipFile(io.BytesIO(body)) as archive:
                        xml_bytes = archive.read(
                            "word/document.xml" if fmt == "docx" else "xl/workbook.xml"
                        )
                        root = ET.fromstring(xml_bytes)
                        tags = {node.tag.rsplit("}", 1)[-1] for node in root.iter()}
                        assert "script" not in tags
                        if fmt == "docx":
                            doc_xml = archive.read("word/document.xml")
                            assert b"&lt;/w:t&gt;" in doc_xml or b"&lt;script&gt;" in doc_xml
                # no secret, log body, or absolute tmp path leaks
                decoded = body.decode("utf-8", "ignore")
                assert sentinel not in decoded, f"{fmt}: env secret leaked"
                assert str(tmp_path) not in decoded, f"{fmt}: absolute path leaked"
    finally:
        conn.close()
