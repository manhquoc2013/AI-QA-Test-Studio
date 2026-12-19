"""F-090 acceptance oracles — multi-format ingestion (AC-7..AC-12).

Wave 1: authored from ``ba/00-lean-spec.md`` + the F-090 feature brief before
implementation; expected red until the new parser formats, the fail-closed
guards, the nested-section breadcrumb and the HTTP 422 surface ship.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md`` and design D-5/D-6/D-7):

    parse_source(source_type, payload) -> exactly {"kind": str, "content": str}
      * supported source_type: chat, markdown (existing, unchanged) + docx, pdf,
        xlsx, csv, html, openapi (M-026); ``kind`` matches the source type for
        the new formats (chat keeps ``kind == "text"``)
      * closed vocabulary: any other value (including ``image``, ``yaml``,
        ``code``) raises ``UnsupportedSourceError`` carrying ``.source_type``
      * binary formats accept ``bytes`` (docx/xlsx/pdf); text formats accept
        ``str`` (csv/html/openapi/markdown/chat)
      * malformed / empty / over-cap input raises a TYPED error declared under
        ``app.*`` (never a partial dict, never a fallback to text, never a raw
        ``BadZipFile``/``JSONDecodeError``)
      * size cap: 10 MiB = 10_485_760 bytes; > cap is refused before parsing;
        a compressed zip entry whose uncompressed size exceeds the cap is
        refused as well (zip bomb)
      * no temporary files on disk, no network/socket calls, no subprocess,
        secrets masked with ``app.security.secret_masker`` placeholders in the
        returned content
      * chunker breadcrumb (AC-8): sections joined by ``"/"`` including their
        heading markers, e.g. ``"# A/## B/### C"``; preamble ``""``;
        headings inside fenced code blocks do not open a section
      * determinism (AC-10): ``batch_key``/``step_key`` and ``chunk_markdown``
        output are byte-stable for the same input
      * HTTP ingestion API (design D-6): ``POST /ingestion/parse`` accepts
        ``{"source_type": "markdown", "content": ...}`` (2xx) and refuses an
        unsupported source_type with 422

Fixtures are built with the standard library only (ZIP for docx/xlsx, a
minimal valid PDF, static CSV/HTML/OpenAPI text) — no network, no third-party
fixtures. Secret literals are assembled from fragments so the repository secret
scanner never sees a raw credential; expected redaction tags come from
``app.security.secret_masker`` constants.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import socket
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from app.ingestion.chunker import (
    batch_key,
    chunk_markdown,
    estimate_tokens,
    step_key,
)
from app.ingestion.parsers import UnsupportedSourceError, parse_source
from app.security import secret_masker

CAP = 10_485_760  # 10 MiB

# Secrets assembled from fragments (see test_secret_masker.py).
JWT_SAMPLE = ".".join(
    ["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", "c2lnbmF0dXJlMTIz"]
)
API_KEY_SAMPLE = "sk-" + "proj-AbCdEf1234567890xyzABC"
BEARER_SAMPLE = "abcdef" + "123456"
CONN_SAMPLE = (
    "Data Source=.;Server=db01;" + "Password=" + "Hunter2" + ";Trusted_Connection=no;"
)
RAW_SECRETS = [JWT_SAMPLE, API_KEY_SAMPLE, BEARER_SAMPLE, "Hunter2"]


# --------------------------------------------------------------------------
# fixture builders (stdlib only)
# --------------------------------------------------------------------------

def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _docx_from_document_xml(document_xml: str) -> bytes:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document_xml)
    return buf.getvalue()


def _docx_bytes(paragraphs: list[str]) -> bytes:
    body = "".join(
        f"<w:p><w:r><w:t>{_xml_escape(p)}</w:t></w:r></w:p>" for p in paragraphs
    )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    return _docx_from_document_xml(document)


def _xlsx_bytes(rows: list[list[str]]) -> bytes:
    strings = [cell for row in rows for cell in row]
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(strings)}" uniqueCount="{len(strings)}">'
        + "".join(f"<si><t>{_xml_escape(s)}</t></si>" for s in strings)
        + "</sst>"
    )
    sheet_rows = []
    index = 0
    for row_number, row in enumerate(rows, start=1):
        cells = []
        for column in range(len(row)):
            column_letter = chr(ord("A") + column)
            cells.append(f'<c r="{column_letter}{row_number}" t="s"><v>{index}</v></c>')
            index += 1
        sheet_rows.append(f'<row r="{row_number}">{"".join(cells)}</row>')
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows)}</sheetData></worksheet>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" '
        'Target="sharedStrings.xml"/>'
        "</Relationships>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/sharedStrings.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        "</Types>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook_xml)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/sharedStrings.xml", shared_xml)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def _pdf_bytes(lines: list[str]) -> bytes:
    def escape(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    operations = ["BT", "/F1 12 Tf", "72 720 Td"]
    for index, line in enumerate(lines):
        if index:
            operations.append("0 -16 Td")
        operations.append(f"({escape(line)}) Tj")
    operations.append("ET")
    stream = "\n".join(operations).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n"
        + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode("ascii") + obj + b"\nendobj\n"
    xref_position = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_position}\n%%EOF\n"
    ).encode("ascii")
    return bytes(out)


CSV_FIXTURE = (
    "Mã đơn,Tên hàng,Số lượng\n"
    "SP-1,Bánh trung thu,10\n"
    "SP-2,Trà xanh,4\n"
)
HTML_FIXTURE = (
    "<!doctype html><html><head><title>Chính sách hoàn tiền</title>"
    "<style>body{color:red}</style></head><body>"
    "<h1>Hoàn tiền</h1><p>Hoàn tiền trong 7 ngày.</p>"
    "<script>alert('x')</script></body></html>"
)
OPENAPI_JSON = json.dumps(
    {
        "openapi": "3.0.0",
        "info": {"title": "Orders API", "version": "1.0.0"},
        "paths": {"/orders": {"get": {"summary": "List orders"}}},
    }
)
OPENAPI_YAML = (
    "openapi: 3.0.0\n"
    "info:\n"
    "  title: Orders API\n"
    "  version: 1.0.0\n"
    "paths:\n"
    "  /orders:\n"
    "    get:\n"
    "      summary: List orders\n"
)


def _assert_parse_result(parsed: object, source_type: str) -> str:
    assert isinstance(parsed, dict), (source_type, parsed)
    assert set(parsed) == {"kind", "content"}, (
        f"{source_type}: parse_source must return exactly {{kind, content}},"
        f" got keys {sorted(parsed)}"
    )
    assert isinstance(parsed["content"], str) and parsed["content"].strip(), (
        f"{source_type}: content must be a non-empty string"
    )
    return parsed["content"]


def _assert_typed_parse_error(exc: BaseException) -> None:
    assert not isinstance(exc, UnsupportedSourceError), (
        f"a supported source_type must not be refused as unsupported: {exc!r}"
    )
    module = type(exc).__module__
    name = type(exc).__name__
    assert module.startswith("app.") and "Error" in name, (
        "malformed/over-cap input must raise a typed parser error declared by "
        f"the product, got {type(exc)!r}: {exc!r}"
    )


def _looks_like_size_error(exc: BaseException) -> bool:
    text = str(exc).lower()
    markers = ("size", "cap", "limit", "byte", "large", "exceed", "10485760")
    return any(marker in text for marker in markers)


def _install_offline_guards(monkeypatch) -> list[object]:
    attempts: list[object] = []

    def forbidden(*args, **kwargs):
        attempts.append(args)
        raise AssertionError("parser attempted network/subprocess activity")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "gethostbyname", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(os, "system", forbidden)
    try:
        import urllib.request

        monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    except ImportError:  # pragma: no cover - stdlib always present
        pass
    return attempts


def _zip_bytes(entries: dict[str, str | bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buf.getvalue()


# --------------------------------------------------------------------------
# AC-7 — each supported source type dispatches to its parser; HTTP 422 surface
# --------------------------------------------------------------------------

def test_ac7_parse_source_dispatches_every_supported_kind_and_refuses_unknown(tmp_path):
    docx_content = _assert_parse_result(
        parse_source("docx", _docx_bytes(["Quy trình hoàn tiền", "Bước 1: gửi yêu cầu"])),
        "docx",
    )
    assert "Quy trình hoàn tiền" in docx_content
    assert "Bước 1: gửi yêu cầu" in docx_content

    xlsx_content = _assert_parse_result(
        parse_source("xlsx", _xlsx_bytes([["Mã đơn", "Trạng thái"], ["DH-001", "Đã giao"]])),
        "xlsx",
    )
    for token in ("Mã đơn", "Trạng thái", "DH-001", "Đã giao"):
        assert token in xlsx_content

    pdf_content = _assert_parse_result(
        parse_source("pdf", _pdf_bytes(["Refund Policy", "Refund within 7 days"])),
        "pdf",
    )
    assert "Refund Policy" in pdf_content
    assert "Refund within 7 days" in pdf_content

    csv_content = _assert_parse_result(parse_source("csv", CSV_FIXTURE), "csv")
    for token in ("Mã đơn", "SP-1", "Bánh trung thu", "Trà xanh"):
        assert token in csv_content

    html_content = _assert_parse_result(parse_source("html", HTML_FIXTURE), "html")
    assert "Hoàn tiền" in html_content
    assert "7 ngày" in html_content

    openapi_json_content = _assert_parse_result(
        parse_source("openapi", OPENAPI_JSON), "openapi"
    )
    assert "/orders" in openapi_json_content
    assert "List orders" in openapi_json_content

    openapi_yaml_content = _assert_parse_result(
        parse_source("openapi", OPENAPI_YAML), "openapi"
    )
    assert "/orders" in openapi_yaml_content
    assert "List orders" in openapi_yaml_content

    # AC-7: kind matches the source type for the six new formats.
    assert parse_source("docx", _docx_bytes(["a"]))["kind"] == "docx"
    assert parse_source("pdf", _pdf_bytes(["a"]))["kind"] == "pdf"
    assert parse_source("xlsx", _xlsx_bytes([["a"]]))["kind"] == "xlsx"
    assert parse_source("csv", "a,b\n1,2\n")["kind"] == "csv"
    assert parse_source("html", "<p>a</p>")["kind"] == "html"
    assert parse_source("openapi", OPENAPI_JSON)["kind"] == "openapi"

    # Existing kinds keep their contract byte-for-byte.
    assert parse_source("chat", "xin chào") == {"kind": "text", "content": "xin chào"}
    assert parse_source("markdown", "# Tiêu đề\nbody") == {
        "kind": "markdown",
        "content": "# Tiêu đề\nbody",
    }

    # Closed source_type vocabulary: unknown values are refused before content.
    for bad in ("exe", "yaml", "unknown-format", ""):
        with pytest.raises(UnsupportedSourceError) as excinfo:
            parse_source(bad, "raw bytes")
        assert excinfo.value.source_type == bad

    # Parser acceptance does not depend on the source_documents CHECK having
    # been migrated for csv/html (OD-2: schema migration is out of scope).
    from app.storage import initialize_schema, open_connection

    conn = open_connection(tmp_path / "api.db")
    initialize_schema(conn)
    try:
        for source_type, payload in (
            ("docx", _docx_bytes(["Quy trình hoàn tiền"])),
            ("pdf", _pdf_bytes(["Refund Policy"])),
            ("xlsx", _xlsx_bytes([["Mã đơn"], ["DH-001"]])),
            ("csv", CSV_FIXTURE),
        ):
            parsed = parse_source(source_type, payload)
            _assert_parse_result(parsed, source_type)
            assert parsed["kind"] == source_type

        # The HTTP ingestion surface refuses the same unsupported type with 422.
        from fastapi.testclient import TestClient

        from app.api.server import create_app

        app = create_app(connection=conn, token="s3cret")
        app.state.repository.create_project(name="Ingest", project_id="P-1")
        openapi = app.openapi()
        operations: list[tuple[str, dict]] = []
        for path, methods in openapi.get("paths", {}).items():
            if "post" not in methods:
                continue
            lowered = path.lower()
            if any(token in lowered for token in ("document", "ingest", "source")):
                operations.append((path, methods["post"]))
        assert operations, (
            "no POST ingestion route found on the API surface; M-026 must expose "
            "POST /ingestion/parse mapping unsupported source_type to 422"
        )
        variants = [
            {"source_type": "markdown", "content": "# Hello"},
            {"project_id": "P-1", "title": "Doc", "source_type": "markdown", "content": "# Hello"},
            {"title": "Doc", "source_type": "markdown", "content": "# Hello"},
            {"title": "Doc", "source_type": "markdown", "text": "# Hello"},
            {"name": "doc.md", "source_type": "markdown", "content": "# Hello"},
        ]
        headers = {"Authorization": "Bearer s3cret"}
        accepted = False
        with TestClient(app) as client:
            for path, _operation in operations:
                url = re.sub(r"\{[^}]+\}", "P-1", path)
                for variant in variants:
                    valid = client.post(url, json=variant, headers=headers)
                    if valid.status_code not in (200, 201):
                        continue
                    accepted = True
                    refused_variant = {
                        key: ("exe" if value == "markdown" else value)
                        for key, value in variant.items()
                    }
                    refused = client.post(url, json=refused_variant, headers=headers)
                    assert refused.status_code == 422, (
                        f"POST {url} must refuse unsupported source_type with 422, "
                        f"got {refused.status_code}: {refused.text!r}"
                    )
                    assert '"kind":"text"' not in refused.text.replace(" ", ""), (
                        f"unsupported source_type must not fall back to text: {refused.text!r}"
                    )
                    stored = conn.execute(
                        "SELECT COUNT(*) FROM source_documents WHERE source_type = 'exe'"
                    ).fetchone()[0]
                    assert stored == 0
                    break
                if accepted:
                    break
        assert accepted, (
            "the ingestion POST route rejected every valid markdown payload;"
            " cannot prove the 422 is for an unsupported source_type"
        )
    finally:
        conn.close()


# --------------------------------------------------------------------------
# AC-8 — nested heading breadcrumb joined by "/", fences ignored, deterministic
# --------------------------------------------------------------------------

def test_ac8_chunk_markdown_nested_breadcrumb_is_deterministic_and_fence_aware():
    doc = (
        "preamble text\n"
        "# Tiêu đề\nintro\n"
        "## Mục 1\nbody one\n"
        "```bash\n"
        "# not a heading\n"
        "echo hi\n"
        "```\n"
        "### Mục 1.1\nbody two\n"
        "## Mục 2\nbody three\n"
    )
    chunks = chunk_markdown(doc)
    paths = [chunk.section_path for chunk in chunks]
    assert paths == [
        "",
        "# Tiêu đề",
        "# Tiêu đề/## Mục 1",
        "# Tiêu đề/## Mục 1/### Mục 1.1",
        "# Tiêu đề/## Mục 2",
    ], paths
    assert chunks[0].content == "preamble text"
    assert "body one" in chunks[2].content
    assert "# not a heading" in chunks[2].content, (
        "a heading-looking line inside a code fence must stay in its section"
    )
    assert "body two" in chunks[3].content
    assert "body three" in chunks[4].content
    assert all(c.token_estimate == estimate_tokens(c.content) for c in chunks)

    # AC-8: same input always gives the same chunks / section_paths / token_estimates.
    again = chunk_markdown(doc)
    assert [
        (c.section_path, c.content, c.token_estimate) for c in again
    ] == [(c.section_path, c.content, c.token_estimate) for c in chunks]

    # Parsing markdown first must not disturb what the chunker sees.
    parsed = parse_source("markdown", doc)
    assert parsed == {"kind": "markdown", "content": doc}
    assert [c.section_path for c in chunk_markdown(parsed["content"])] == paths

    # No headings → single chunk with an empty breadcrumb.
    plain = chunk_markdown("plain text only")
    assert len(plain) == 1 and plain[0].section_path == ""


# --------------------------------------------------------------------------
# AC-9 — fail-closed on corrupt/empty/over-cap inputs, no temp files
# --------------------------------------------------------------------------

def test_ac9_parser_fails_closed_on_corrupt_empty_oversize_and_zip_bomb(
    tmp_path, monkeypatch
):
    no_temp = tmp_path / "no-temp"
    no_temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(no_temp))
    before = set(no_temp.iterdir())

    # --- corrupt / empty inputs: typed error, never a partial dict ---
    malformed: list[tuple[str, object]] = [
        ("docx", b""),
        ("docx", b"not a zip at all"),
        ("docx", _docx_bytes(["x"])[:-20]),  # truncated archive
        ("docx", _zip_bytes({"foo.txt": "hello"})),  # missing word/document.xml
        ("docx", _docx_from_document_xml("<w:document><broken")),  # bad XML
        ("xlsx", b"not a zip at all"),
        ("xlsx", _zip_bytes({"xl/other.xml": "<x/>"})),  # missing workbook
        ("xlsx", _xlsx_bytes([])),  # empty sheetData
        ("pdf", b""),
        ("pdf", b"%PDF-1.4 garbage without objects"),
        ("pdf", _pdf_bytes([])),  # valid shell, no extractable text
        ("csv", ""),
        ("csv", "   \n  "),
        ("html", ""),
        ("html", "   "),
        ("html", "<html><body>   </body></html>"),
        ("openapi", ""),
        ("openapi", '{"openapi": '),
        ("openapi", "openapi: [unclosed"),
    ]
    for source_type, payload in malformed:
        with pytest.raises(Exception) as excinfo:
            parse_source(source_type, payload)
        _assert_typed_parse_error(excinfo.value)

    # --- size cap = 10_485_760 bytes: over the cap is refused before parse ---
    at_cap_csv = "col\n" + "x" * (CAP - 4)
    assert len(at_cap_csv.encode("utf-8")) == CAP
    parsed_at_cap = parse_source("csv", at_cap_csv)
    _assert_parse_result(parsed_at_cap, "csv")

    over_cap_csv = at_cap_csv + "y"
    with pytest.raises(Exception) as excinfo:
        parse_source("csv", over_cap_csv)
    _assert_typed_parse_error(excinfo.value)
    assert _looks_like_size_error(excinfo.value), str(excinfo.value)

    # A docx whose total size is one byte over the cap is refused before zip
    # parsing — even though the bytes are not a valid zip either.
    over_cap_docx = b"PK\x03\x04" + b"\0" * (CAP + 1 - 4)
    assert len(over_cap_docx) == CAP + 1
    with pytest.raises(Exception) as excinfo:
        parse_source("docx", over_cap_docx)
    _assert_typed_parse_error(excinfo.value)
    assert _looks_like_size_error(excinfo.value), str(excinfo.value)

    # --- zip bomb: compressed entry whose uncompressed size exceeds the cap ---
    bomb_xml = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body><w:p><w:r><w:t>"
        + "A" * (11 * 1024 * 1024)
        + "</w:t></w:r></w:p></w:body></w:document>"
    )
    bomb_bytes = _docx_from_document_xml(bomb_xml)
    assert len(bomb_bytes) < CAP, "the bomb fixture must be small on disk"
    with pytest.raises(Exception) as excinfo:
        parse_source("docx", bomb_bytes)
    _assert_typed_parse_error(excinfo.value)
    assert _looks_like_size_error(excinfo.value), str(excinfo.value)

    # No temporary file was written to disk during any of the above.
    assert set(no_temp.iterdir()) == before, (
        f"parser left temporary files behind: {list(no_temp.iterdir())}"
    )


# --------------------------------------------------------------------------
# AC-10 — batch_key/step_key and chunker output are byte-stable
# --------------------------------------------------------------------------

def test_ac10_batch_and_step_keys_and_chunker_are_byte_stable_and_existing_tests_kept():
    bk = batch_key("doc-1", 0, "nội dung A")
    assert bk == batch_key("doc-1", 0, "nội dung A")
    assert bk == hashlib.sha256("doc-1|batch|0|nội dung A".encode("utf-8")).hexdigest()
    sk = step_key(bk, 0, "generate_cases")
    assert sk == step_key(bk, 0, "generate_cases")
    assert sk == hashlib.sha256(f"{bk}|step|0|generate_cases".encode("utf-8")).hexdigest()

    doc = "# A\nalpha\n## B\nbeta\n### C\ngamma\n"
    before = [
        (c.section_path, c.content, c.token_estimate) for c in chunk_markdown(doc)
    ]

    # Parsing every new format (adding parser types) must not perturb the chunker
    # or the D-04 keys: same input, same bytes.
    for source_type, payload in (
        ("docx", _docx_bytes(["x"])),
        ("xlsx", _xlsx_bytes([["x"]])),
        ("pdf", _pdf_bytes(["x"])),
        ("csv", "a,b\n1,2\n"),
        ("html", "<p>x</p>"),
        ("openapi", OPENAPI_JSON),
    ):
        parse_source(source_type, payload)
    after = [
        (c.section_path, c.content, c.token_estimate) for c in chunk_markdown(doc)
    ]
    assert after == before
    assert batch_key("doc-1", 0, "nội dung A") == bk
    assert step_key(bk, 0, "generate_cases") == sk
    # The deterministic markdown parse is unchanged too.
    assert parse_source("markdown", doc) == {"kind": "markdown", "content": doc}

    # AC-10: the existing chunker tests are UPDATED to the AC-8 breadcrumb, not
    # deleted or skipped. (Dev owns the test_ingestion.py edit; this wave may not
    # touch it.) The old flat expectation and the old unsupported-format tuple
    # must be gone, and the test functions must still exist.
    existing = Path(__file__).with_name("test_ingestion.py").read_text(encoding="utf-8")
    assert "def test_chunk_markdown_splits_on_headings_with_section_paths" in existing
    assert "def test_parse_then_chunk_yields_same_section_paths" in existing
    assert "def test_ac24_persisted_source_type_enforces_closed_set" in existing
    assert '"", "# Tiêu đề", "## Mục 1", "### Mục 1.1", "## Mục 2"' not in existing, (
        "existing chunker expectation must be updated to the AC-8 breadcrumb,"
        " not left on the old flat section_path values"
    )
    assert (
        'for source_type in ("docx", "pdf", "xlsx", "csv", "openapi", "code", "image")'
        not in existing
    ), (
        "existing unsupported-format test must be updated: docx/pdf/xlsx/csv/openapi"
        " are now supported by M-026"
    )


# --------------------------------------------------------------------------
# AC-11 — parsers never open a socket, spawn a subprocess or fetch external refs
# --------------------------------------------------------------------------

def test_ac11_parsers_handle_external_refs_locally_without_network_or_subprocess(
    monkeypatch,
):
    attempts = _install_offline_guards(monkeypatch)

    html_with_refs = (
        "<!doctype html><html><head><title>Remote</title>"
        '<link rel="stylesheet" href="https://example.com/x.css"></head>'
        '<body><img src="http://example.com/a.png">'
        "<p>See https://example.com/body for details.</p></body></html>"
    )
    openapi_with_refs = json.dumps(
        {
            "openapi": "3.0.0",
            "info": {"title": "Remote API", "version": "1.0.0"},
            "servers": [{"url": "https://api.example.com/v1"}],
            "paths": {
                "/orders": {
                    "get": {
                        "summary": "List orders",
                        "description": "Docs: https://example.com/orders",
                        "responses": {
                            "200": {
                                "description": "ok",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "$ref": "https://example.com/schemas/order.json"
                                        }
                                    }
                                },
                            }
                        },
                    }
                }
            },
        }
    )
    fixtures: list[tuple[str, object]] = [
        ("docx", _docx_bytes(["See https://example.com/docx"])),
        ("xlsx", _xlsx_bytes([["https://example.com/xlsx", "ok"]])),
        ("pdf", _pdf_bytes(["See https://example.com/pdf"])),
        ("csv", "name,url\nA,https://example.com/csv\n"),
        ("html", html_with_refs),
        ("openapi", openapi_with_refs),
    ]
    for source_type, payload in fixtures:
        parsed = parse_source(source_type, payload)
        content = _assert_parse_result(parsed, source_type)
        assert parsed["kind"] == source_type, (source_type, parsed)
        assert content.strip()

    chunk_markdown("# Heading\nSee https://example.com/md\n")
    assert attempts == [], (
        f"parsers attempted network/subprocess activity: {attempts!r}"
    )


# --------------------------------------------------------------------------
# AC-12 — secrets in every format go through SecretMasker before output
# --------------------------------------------------------------------------

def test_ac12_secrets_in_every_format_are_masked_and_never_sent_out(monkeypatch):
    attempts = _install_offline_guards(monkeypatch)

    def build(source_type: str, snippet: str) -> object:
        if source_type == "docx":
            return _docx_bytes([snippet])
        if source_type == "xlsx":
            return _xlsx_bytes([["field", snippet]])
        if source_type == "pdf":
            return _pdf_bytes([snippet])
        if source_type == "csv":
            return f"field,value\nx,{snippet}\n"
        if source_type == "html":
            return f"<html><body><p>{snippet}</p></body></html>"
        return json.dumps(
            {
                "openapi": "3.0.0",
                "info": {"title": "Secret API", "version": "1.0.0", "description": snippet},
                "paths": {"/orders": {"get": {"summary": "List orders"}}},
            }
        )

    fixtures: list[tuple[str, str, str]] = [
        ("docx", f"token={JWT_SAMPLE}", secret_masker.JWT),
        ("xlsx", API_KEY_SAMPLE, secret_masker.API_KEY),
        ("pdf", f"token={JWT_SAMPLE}", secret_masker.JWT),
        ("csv", f"token={JWT_SAMPLE}", secret_masker.JWT),
        (
            "html",
            f"Authorization: Bearer {BEARER_SAMPLE}",
            secret_masker.API_KEY,
        ),
        ("openapi", f"conn {CONN_SAMPLE}", secret_masker.CONN_STR),
    ]
    for source_type, snippet, expected_tag in fixtures:
        parsed = parse_source(source_type, build(source_type, snippet))
        content = _assert_parse_result(parsed, source_type)
        for secret in RAW_SECRETS:
            assert secret not in content, (
                f"{source_type} output leaked raw secret {secret!r}: {content!r}"
            )
        assert expected_tag in content, (
            f"{source_type} output must replace the secret with {expected_tag}: {content!r}"
        )
        # Metamorphic oracle: masking the fixture before parsing yields the same
        # parser output — the parser masks through SecretMasker, idempotently.
        premasked = parse_source(
            source_type, build(source_type, secret_masker.mask(snippet))
        )
        _assert_parse_result(premasked, source_type)
        assert content == premasked["content"], (
            f"{source_type}: masking before vs after parse must agree;\n"
            f"raw-parsed={content!r}\npre-masked={premasked['content']!r}"
        )
        # Chunking the masked content must not reintroduce raw secrets.
        if source_type == "docx":
            assert all(
                secret not in chunk.content
                for chunk in chunk_markdown(content)
                for secret in RAW_SECRETS
            )

    assert attempts == [], (
        f"parsers attempted network/subprocess activity: {attempts!r}"
    )
