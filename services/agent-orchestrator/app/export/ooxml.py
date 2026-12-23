"""Minimal OOXML renderers for DOCX and XLSX (M-033 / F-110, stdlib only).

Parts follow ECMA-376 WordprocessingML / SpreadsheetML with inline strings;
the ZIP is deterministic (fixed 1980 timestamps, fixed member order). The
``generated_at`` timestamp rides the ZIP archive comment (outside CRC
coverage), so repeating an export differs only by that timestamp value.
"""
from __future__ import annotations

import io
import zipfile
from typing import Any, Sequence
from xml.sax.saxutils import escape

from app.export.document import Document, clean_text, steps_summary

ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
_XML_ATTR = {'"': "&quot;", "'": "&apos;"}


def _xml(value: Any) -> str:
    return escape(clean_text(value), _XML_ATTR)


def _one_line(value: Any) -> str:
    return " ".join(clean_text(value).split())


def _write_zip(parts: Sequence[tuple[str, bytes]], document: Document) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in parts:
            info = zipfile.ZipInfo(name, date_time=ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 0
            info.external_attr = 0
            archive.writestr(info, data)
        archive.comment = f"generated_at={document.generated_at}".encode("ascii")
    return buffer.getvalue()


# --------------------------------------------------------------------- DOCX
def _docx_paragraph(text: str, *, bold: bool = False) -> str:
    props = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return (
        "<w:p><w:r>" + props
        + f'<w:t xml:space="preserve">{_xml(text)}</w:t>'
        + "</w:r></w:p>"
    )


def _docx_heading(prefix: str, value: str) -> list[str]:
    lines = str(value or "").splitlines() or [""]
    out: list[str] = []
    for index, line in enumerate(lines):
        text = f"{prefix}{line}" if index == 0 else line
        out.append(_docx_paragraph(text, bold=True))
    return out


def _docx_table(rows: Sequence[Sequence[str]]) -> str:
    parts = ["<w:tbl>"]
    for row_index, row in enumerate(rows):
        parts.append("<w:tr>")
        for cell in row:
            parts.append(
                "<w:tc>"
                + _docx_paragraph(_one_line(cell), bold=(row_index == 0))
                + "</w:tc>"
            )
        parts.append("</w:tr>")
    parts.append("</w:tbl>")
    return "".join(parts)


def _docx_items(items: Sequence[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        for line in str(item).splitlines():
            out.append(_docx_paragraph(f"- {line}"))
    return out or [_docx_paragraph("- none")]


def render_docx(document: Document) -> bytes:
    body: list[str] = []
    add = body.append
    add(_docx_paragraph(f"Test Document — {document.project_id}", bold=True))
    add(_docx_paragraph(f"Standard: {document.standard}"))
    add(_docx_paragraph(f"Project: {document.project_id}"))
    add(_docx_paragraph(f"Project name: {document.project_name}"))
    add(_docx_paragraph(f"Generated at: {document.generated_at}"))
    add(_docx_paragraph("Summary", bold=True))
    rows = [["Status", "Count"]]
    rows += [[label, str(count)] for label, count in document.status_counts()]
    rows.append(["Total", str(document.total)])
    add(_docx_table(rows))
    add(_docx_paragraph("Test Case Specification", bold=True))
    if not document.stories:
        add(_docx_paragraph("No test cases in this project."))
    for story in document.stories:
        body.extend(_docx_heading(f"Story {story.code} — ", story.title))
        for line in story.description.splitlines():
            if line.strip():
                add(_docx_paragraph(line))
        for scenario in story.scenarios:
            body.extend(_docx_heading(f"Scenario {scenario.code} — ", scenario.title))
            for line in scenario.description.splitlines():
                if line.strip():
                    add(_docx_paragraph(line))
            for case in scenario.cases:
                body.extend(_docx_heading(f"Test Case {case.code} — ", case.title))
                add(_docx_paragraph(f"Case ID: {case.case_id}"))
                add(_docx_paragraph(f"Objective: {case.objective}"))
                add(_docx_paragraph(f"Test type: {case.test_type}"))
                add(_docx_paragraph(f"Priority: {case.priority}"))
                add(_docx_paragraph(f"Status: {case.status}"))
                add(_docx_paragraph("Preconditions", bold=True))
                body.extend(_docx_items(case.preconditions))
                add(_docx_paragraph("Steps", bold=True))
                step_rows = [["Step", "Action", "Expected result"]]
                if case.steps:
                    step_rows += [
                        [str(step.step_no), step.action, step.expected]
                        for step in case.steps
                    ]
                else:
                    step_rows.append(["—", "—", "—"])
                add(_docx_table(step_rows))
                add(_docx_paragraph("Postconditions", bold=True))
                body.extend(_docx_items(case.postconditions))
    add(_docx_paragraph("Test Execution Results", bold=True))
    exec_rows = [["Case", "Status", "Latest run", "Run at", "Evidence"]]
    if document.cases:
        exec_rows += [
            [
                case.code,
                case.status,
                case.run_id_label,
                case.run_at_label,
                case.evidence_label,
            ]
            for case in document.cases
        ]
    else:
        exec_rows.append(["—", "—", "—", "—", "—"])
    add(_docx_table(exec_rows))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>" + "".join(body)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
        + "</w:body></w:document>"
    ).encode("utf-8")
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels"'
        ' ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml"'
        ' ContentType="application/vnd.openxmlformats-officedocument'
        '.wordprocessingml.document.main+xml"/>'
        "</Types>"
    ).encode("utf-8")
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1"'
        ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
        ' Target="word/document.xml"/>'
        "</Relationships>"
    ).encode("utf-8")
    return _write_zip(
        [
            ("[Content_Types].xml", content_types),
            ("_rels/.rels", rels),
            ("word/document.xml", document_xml),
        ],
        document,
    )


# --------------------------------------------------------------------- XLSX
def _col_letter(index: int) -> str:
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def _xlsx_sheet(rows: Sequence[Sequence[Any]]) -> bytes:
    parts = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData>"
    ]
    for row_index, row in enumerate(rows, start=1):
        parts.append(f'<row r="{row_index}">')
        for col_index, value in enumerate(row, start=1):
            ref = f"{_col_letter(col_index)}{row_index}"
            text = _one_line(value)
            parts.append(
                f'<c r="{ref}" t="inlineStr"><is>'
                f'<t xml:space="preserve">{escape(text, _XML_ATTR)}</t>'
                f"</is></c>"
            )
        parts.append("</row>")
    parts.append("</sheetData></worksheet>")
    return "".join(parts).encode("utf-8")


def render_xlsx(document: Document) -> bytes:
    summary_rows: list[list[Any]] = [
        ["Field", "Value"],
        ["Standard", document.standard],
        ["Project", document.project_id],
        ["Project name", document.project_name],
        ["Generated at", document.generated_at],
    ]
    for label, count in document.status_counts():
        summary_rows.append([label, str(count)])
    summary_rows.append(["Total", str(document.total)])

    case_rows: list[list[Any]] = [[
        "Story", "Story title", "Scenario", "Scenario title", "Case ID", "Case code",
        "Title", "Objective", "Test type", "Priority", "Preconditions", "Steps",
        "Postconditions", "Status", "Latest run", "Run at", "Evidence",
    ]]
    step_rows: list[list[Any]] = [[
        "Step", "Case code", "Story", "Scenario", "Action", "Expected result",
    ]]
    for story in document.stories:
        for scenario in story.scenarios:
            for case in scenario.cases:
                case_rows.append([
                    story.code,
                    story.title,
                    scenario.code,
                    scenario.title,
                    case.case_id,
                    case.code,
                    case.title,
                    case.objective,
                    case.test_type,
                    case.priority,
                    "\n".join(case.preconditions),
                    steps_summary(case.steps),
                    "\n".join(case.postconditions),
                    case.status,
                    case.run_id_label,
                    case.run_at_label,
                    case.evidence_label,
                ])
                for step in case.steps:
                    step_rows.append([
                        str(step.step_no),
                        case.code,
                        story.code,
                        scenario.code,
                        step.action,
                        step.expected,
                    ])

    exec_rows: list[list[Any]] = [[
        "Case", "Status", "Latest run", "Run at", "Evidence",
    ]]
    if document.cases:
        for case in document.cases:
            exec_rows.append([
                case.code,
                case.status,
                case.run_id_label,
                case.run_at_label,
                case.evidence_label,
            ])
    else:
        exec_rows.append(["—", "—", "—", "—", "—"])

    sheets = [
        ("Summary", summary_rows),
        ("TestCases", case_rows),
        ("Steps", step_rows),
        ("ExecutionResults", exec_rows),
    ]
    sheet_parts: list[tuple[str, bytes]] = []
    overrides: list[str] = []
    rels: list[str] = []
    workbook_sheets: list[str] = []
    for index, (name, rows) in enumerate(sheets, start=1):
        sheet_parts.append((f"xl/worksheets/sheet{index}.xml", _xlsx_sheet(rows)))
        overrides.append(
            f'<Override PartName="/xl/worksheets/sheet{index}.xml"'
            ' ContentType="application/vnd.openxmlformats-officedocument'
            '.spreadsheetml.worksheet+xml"/>'
        )
        rels.append(
            f'<Relationship Id="rId{index}"'
            ' Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/worksheet"'
            f' Target="worksheets/sheet{index}.xml"/>'
        )
        workbook_sheets.append(
            f'<sheet name="{name}" sheetId="{index}" r:id="rId{index}"/>'
        )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>" + "".join(workbook_sheets) + "</sheets></workbook>"
    ).encode("utf-8")
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels) + "</Relationships>"
    ).encode("utf-8")
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels"'
        ' ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml"'
        ' ContentType="application/vnd.openxmlformats-officedocument'
        '.spreadsheetml.sheet.main+xml"/>'
        + "".join(overrides) + "</Types>"
    ).encode("utf-8")
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1"'
        ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
        ' Target="xl/workbook.xml"/>'
        "</Relationships>"
    ).encode("utf-8")
    parts = [
        ("[Content_Types].xml", content_types),
        ("_rels/.rels", root_rels),
        ("xl/workbook.xml", workbook),
        ("xl/_rels/workbook.xml.rels", workbook_rels),
    ] + sheet_parts
    return _write_zip(parts, document)
