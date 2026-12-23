"""Minimal PDF 1.4 renderer with Type0/Identity-H text and /ToUnicode (M-033 / F-110).

Text is shown as ``<CID>`` hex strings under an Identity-H Type0 font; the
``/ToUnicode`` CMap maps every CID to its UTF-16BE code units (4-byte
surrogates for non-BMP characters) so Vietnamese and emoji extract exactly.
No font is embedded and no compression is used, so the object order and every
byte except the Info timestamp are deterministic.
"""
from __future__ import annotations

from typing import Sequence

from app.export.document import Document

A4_WIDTH = 595
A4_HEIGHT = 842
LINES_PER_PAGE = 70


def _split_lines(value: str) -> list[str]:
    return [line for line in str(value or "").splitlines() if line.strip()]


def _pdf_lines(document: Document) -> list[str]:
    lines: list[str] = [
        f"Test Document — {document.project_id}",
        f"Standard: {document.standard}",
        f"Project: {document.project_id}",
        f"Project name: {document.project_name}",
        "Summary",
    ]
    for label, count in document.status_counts():
        lines.append(f"{label}: {count}")
    lines.append(f"Total: {document.total}")
    lines.append("Test Case Specification")
    if not document.stories:
        lines.append("No test cases in this project.")
    for story in document.stories:
        lines.append(f"Story {story.code} — {story.title}")
        lines.extend(_split_lines(story.description))
        for scenario in story.scenarios:
            lines.append(f"Scenario {scenario.code} — {scenario.title}")
            lines.extend(_split_lines(scenario.description))
            for case in scenario.cases:
                lines.append(f"Test Case {case.code} — {case.title}")
                lines.append(f"Case ID: {case.case_id}")
                lines.append(f"Objective: {case.objective}")
                lines.append(f"Test type: {case.test_type}")
                lines.append(f"Priority: {case.priority}")
                lines.append(f"Status: {case.status}")
                lines.append("Preconditions")
                if case.preconditions:
                    for item in case.preconditions:
                        for part in _split_lines(item):
                            lines.append(f"- {part}")
                else:
                    lines.append("- none")
                lines.append("Steps")
                if case.steps:
                    for step in case.steps:
                        for part in _split_lines(step.action) or [""]:
                            lines.append(f"{step.step_no}. {part}")
                        for part in _split_lines(step.expected) or [""]:
                            lines.append(f"   expected: {part}")
                else:
                    lines.append("- none")
                lines.append("Postconditions")
                if case.postconditions:
                    for item in case.postconditions:
                        for part in _split_lines(item):
                            lines.append(f"- {part}")
                else:
                    lines.append("- none")
    lines.append("Test Execution Results")
    if document.cases:
        for case in document.cases:
            lines.append(
                f"{case.code} | {case.status} | {case.run_id_label} | "
                f"{case.run_at_label} | {case.evidence_label}"
            )
    else:
        lines.append("—")
    return lines


def _assign_cids(lines: Sequence[str]) -> dict[str, int]:
    cids: dict[str, int] = {}
    for line in lines:
        for char in line:
            if char not in cids:
                cids[char] = len(cids) + 1
    return cids


def _tounicode_cmap(cids: dict[str, int]) -> bytes:
    entries = sorted(cids.items(), key=lambda item: item[1])
    lines = [
        "/CIDInit /ProcSet findresource begin",
        "12 dict begin",
        "begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Adobe-Identity-UCS def",
        "/CMapType 2 def",
        "1 begincodespacerange",
        "<0000> <FFFF>",
        "endcodespacerange",
    ]
    for start in range(0, len(entries), 100):
        chunk = entries[start:start + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        for char, cid in chunk:
            destination = char.encode("utf-16-be").hex().upper()
            lines.append(f"<{cid:04X}> <{destination}>")
        lines.append("endbfchar")
    lines.extend([
        "endcmap",
        "CMapName currentdict /CMap defineresource pop",
        "end",
        "end",
    ])
    return ("\n".join(lines) + "\n").encode("ascii")


def _encode_line(line: str, cids: dict[str, int]) -> str:
    return "".join(f"{cids[char]:04X}" for char in line)


def _content_stream(lines: Sequence[str], cids: dict[str, int]) -> bytes:
    parts = ["BT", "/F1 9 Tf", "50 800 Td", "12 TL"]
    for line in lines:
        parts.append(f"<{_encode_line(line, cids)}> Tj")
        parts.append("T*")
    parts.append("ET")
    return ("\n".join(parts) + "\n").encode("ascii")


def render_pdf(document: Document) -> bytes:
    lines = _pdf_lines(document)
    cids = _assign_cids(lines)
    cmap = _tounicode_cmap(cids)
    pages = [
        lines[index:index + LINES_PER_PAGE]
        for index in range(0, len(lines), LINES_PER_PAGE)
    ] or [[]]
    page_count = len(pages)
    first_page = 6
    kids = " ".join(f"{first_page + 2 * index} 0 R" for index in range(page_count))
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>".encode("ascii"),
        (
            b"<< /Type /Font /Subtype /Type0 /BaseFont /Helvetica /Encoding /Identity-H "
            b"/DescendantFonts [4 0 R] /ToUnicode 5 0 R >>"
        ),
        (
            b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Helvetica "
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
            b"/CIDToGIDMap /Identity /DW 1000 >>"
        ),
        f"<< /Length {len(cmap)} >>\nstream\n".encode("ascii") + cmap + b"endstream",
    ]
    for index, page_lines in enumerate(pages):
        page_object = first_page + 2 * index
        content_object = page_object + 1
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4_WIDTH} {A4_HEIGHT}] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_object} 0 R >>"
            ).encode("ascii")
        )
        content = _content_stream(page_lines, cids)
        objects.append(
            f"<< /Length {len(content)} >>\nstream\n".encode("ascii")
            + content
            + b"endstream"
        )
    info_object = first_page + 2 * page_count
    stamp = document.generated_at
    objects.append(
        (
            f"<< /Producer (QA Test Studio) /GeneratedAt ({stamp}) "
            f"/CreationDate ({stamp}) >>"
        ).encode("ascii")
    )
    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode("ascii")
        out += body + b"\nendobj\n"
    xref_offset = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info {info_object} 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode("ascii")
    return bytes(out)
