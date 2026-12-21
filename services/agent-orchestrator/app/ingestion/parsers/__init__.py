"""Document parsers — §3 Bước 1, DOC_INGEST_AND_GENERATE (M-003 base + M-026 F-090).

``parse_source(source_type, content)`` dispatches the closed §4.1 vocabulary to
one stdlib-only parser and returns exactly ``{"kind", "content"}``. ``chat`` and
``markdown`` keep their original passthrough bytes; the six M-026 formats
(``docx``, ``pdf``, ``xlsx``, ``csv``, ``html``, ``openapi``) return text that has
passed once through :func:`app.security.secret_masker.mask` (AC-12).

Fail-closed order (design D-5): closed-set check → size cap (10 MiB, before any
decompression/parse) → per-format parse. Malformed, empty or over-cap input raises
a typed ``SourceParseError`` and never returns partial content. Parsers read only
the bytes passed in, open no socket or subprocess and keep external references
(HTML URLs, OpenAPI ``$ref``) as local strings — nothing is fetched.
"""
from __future__ import annotations

import csv
import io
import json
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from html.parser import HTMLParser
from typing import Any

from app.security.secret_masker import mask

#: Hard size ceiling for one source, in bytes (design OD-1: 10 MiB).
MAX_SOURCE_BYTES = 10_485_760

#: The closed §4.1 source vocabulary (8 types) enforced at dispatch.
_SOURCE_TYPES = frozenset(
    {"chat", "markdown", "docx", "pdf", "xlsx", "csv", "html", "openapi"}
)


class UnsupportedSourceError(Exception):
    """A source_type outside the closed parser set was refused at dispatch (AC-22).

    Carries ``.source_type`` (the refused value) so a caller can branch on it the way
    ``ModeNotEnabledError.mode`` lets a caller name the closed mode.
    """

    def __init__(self, source_type: str) -> None:
        self.source_type = source_type
        super().__init__(
            f"Unsupported source_type {source_type!r}: parses only "
            f"{', '.join(sorted(_SOURCE_TYPES))} (§4.1)"
        )


class SourceParseError(Exception):
    """Base class for a typed, fail-closed refusal of a supported source."""


class MalformedSourceError(SourceParseError):
    """The input is corrupt, empty or outside the accepted subset."""

    def __init__(self, source_type: str, reason: str) -> None:
        self.source_type = source_type
        self.reason = reason
        super().__init__(f"Malformed {source_type} source: {reason}")


class SourceTooLargeError(SourceParseError):
    """The source (or a decompressed container entry) exceeds ``MAX_SOURCE_BYTES``."""

    def __init__(
        self,
        source_type: str,
        size_bytes: int,
        limit_bytes: int = MAX_SOURCE_BYTES,
    ) -> None:
        self.source_type = source_type
        self.size_bytes = size_bytes
        self.limit_bytes = limit_bytes
        super().__init__(
            f"{source_type} source size {size_bytes} bytes exceeds the "
            f"{limit_bytes}-byte size cap"
        )


def parse_text(text: str) -> dict:
    return {"kind": "text", "content": text}


def parse_markdown(text: str) -> dict:
    return {"kind": "markdown", "content": text}


def parse_source(source_type: str, content: Any) -> dict:
    """Dispatch a source to its parser by ``source_type`` (closed set, fail-closed).

    ``chat``/``markdown`` keep their byte-for-byte passthrough contract; the six
    M-026 formats return masked, non-empty extracted text as ``{kind, content}``.
    Anything outside the closed set raises ``UnsupportedSourceError`` before any
    content exists, instead of degrading to ``{"kind": "text"}``.
    """
    if not isinstance(source_type, str) or source_type not in _SOURCE_TYPES:
        raise UnsupportedSourceError(source_type)
    if isinstance(content, str):
        data = content.encode("utf-8")
        text: str | None = content
    elif isinstance(content, (bytes, bytearray, memoryview)):
        data = bytes(content)
        text = None
    else:
        raise MalformedSourceError(source_type, "content must be str or bytes")
    if len(data) > MAX_SOURCE_BYTES:
        raise SourceTooLargeError(source_type, len(data), MAX_SOURCE_BYTES)
    if source_type == "chat":
        return parse_text(_as_text(source_type, text, data))
    if source_type == "markdown":
        return parse_markdown(_as_text(source_type, text, data))
    if source_type == "docx":
        raw = _parse_docx(source_type, data)
    elif source_type == "xlsx":
        raw = _parse_xlsx(source_type, data)
    elif source_type == "pdf":
        raw = _parse_pdf(source_type, data)
    elif source_type == "csv":
        raw = _parse_csv(source_type, _as_text(source_type, text, data))
    elif source_type == "html":
        raw = _parse_html(source_type, _as_text(source_type, text, data))
    else:  # openapi
        raw = _parse_openapi(source_type, _as_text(source_type, text, data))
    return _finalize(source_type, raw)


def _as_text(source_type: str, text: str | None, data: bytes) -> str:
    if text is not None:
        return text
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MalformedSourceError(source_type, f"content is not valid UTF-8: {exc}") from exc


def _finalize(source_type: str, raw: str) -> dict:
    """Mask once through SecretMasker and refuse an empty extraction (AC-12, AC-9)."""
    content = mask(raw).strip()
    if not content:
        raise MalformedSourceError(source_type, "no extractable text")
    return {"kind": source_type, "content": content}


# -- csv ---------------------------------------------------------------------

def _parse_csv(source_type: str, text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    # Input is already capped at MAX_SOURCE_BYTES, so one field can reach the cap.
    previous_limit = csv.field_size_limit(MAX_SOURCE_BYTES)
    rows: list[str] = []
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        for row in reader:
            if not row or all(not cell.strip() for cell in row):
                continue
            rows.append(" | ".join(row))
    except csv.Error as exc:
        raise MalformedSourceError(source_type, f"invalid csv: {exc}") from exc
    finally:
        csv.field_size_limit(previous_limit)
    return "\n".join(rows)


# -- html --------------------------------------------------------------------

_HTML_SKIP_TAGS = frozenset({"script", "style", "noscript", "template"})
_HTML_HEADING_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
_HTML_BLOCK_TAGS = frozenset(
    {
        "address", "article", "aside", "blockquote", "body", "br", "dd", "div",
        "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "header",
        "hr", "html", "li", "main", "nav", "ol", "p", "pre", "section", "table",
        "td", "th", "title", "tr", "ul",
    }
)


class _HtmlText(HTMLParser):
    """Reduce HTML to readable text: headings become ``#`` markers, attributes ignored."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skip = 0

    def _break(self) -> None:
        if self._parts and self._parts[-1] != "\n":
            self._parts.append("\n")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _HTML_SKIP_TAGS:
            self._skip += 1
            return
        if self._skip:
            return
        heading = _HTML_HEADING_TAGS.get(tag)
        if heading:
            self._break()
            self._parts.append("#" * heading + " ")
        elif tag in _HTML_BLOCK_TAGS:
            self._break()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _HTML_SKIP_TAGS or self._skip:
            return
        if tag in _HTML_BLOCK_TAGS:
            self._break()

    def handle_endtag(self, tag: str) -> None:
        if tag in _HTML_SKIP_TAGS:
            if self._skip:
                self._skip -= 1
            return
        if self._skip:
            return
        if tag in _HTML_HEADING_TAGS or tag in _HTML_BLOCK_TAGS:
            self._break()

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        self._parts.append(data)

    def text(self) -> str:
        raw = "".join(self._parts)
        lines = [line.strip() for line in raw.splitlines()]
        return "\n".join(line for line in lines if line)


def _parse_html(source_type: str, text: str) -> str:
    parser = _HtmlText()
    try:
        parser.feed(text)
        parser.close()
    except Exception as exc:  # noqa: BLE001 - fail closed on any parser fault
        raise MalformedSourceError(source_type, f"invalid html: {exc}") from exc
    return parser.text()


# -- openapi (JSON or a fail-closed YAML subset) -----------------------------

def _find_mapping_colon(line: str) -> int | None:
    quote = ""
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if quote == "'":
            if ch == "'":
                if i + 1 < n and line[i + 1] == "'":
                    i += 2
                    continue
                quote = ""
        elif quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == ":" and (i + 1 == n or line[i + 1] in " \t"):
            return i
        i += 1
    return None


def _strip_yaml_comment(line: str) -> str:
    quote = ""
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if quote == "'":
            if ch == "'":
                if i + 1 < n and line[i + 1] == "'":
                    i += 2
                    continue
                quote = ""
        elif quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
        i += 1
    return line.rstrip()


def _yaml_scalar(source_type: str, raw: str) -> Any:
    value = raw.strip()
    if not value:
        return None
    first = value[0]
    if first in "[{":
        raise MalformedSourceError(source_type, "flow collections are not supported")
    if first in "&*":
        raise MalformedSourceError(source_type, "anchors and aliases are not supported")
    if first == "!":
        raise MalformedSourceError(source_type, "tags are not supported")
    if first in "|>":
        raise MalformedSourceError(source_type, "block scalars are not supported")
    if first == "'":
        if len(value) < 2 or value[-1] != "'":
            raise MalformedSourceError(source_type, "unterminated single-quoted scalar")
        return value[1:-1].replace("''", "'")
    if first == '"':
        if len(value) < 2 or value[-1] != '"':
            raise MalformedSourceError(source_type, "unterminated double-quoted scalar")
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError) as exc:
            raise MalformedSourceError(
                source_type, f"invalid double-quoted scalar: {exc}"
            ) from exc
    if value in ("~", "null", "Null", "NULL"):
        return None
    if value in ("true", "True", "TRUE"):
        return True
    if value in ("false", "False", "FALSE"):
        return False
    return value


def _split_mapping(source_type: str, line: str) -> tuple[str, str]:
    colon = _find_mapping_colon(line)
    if colon is None:
        raise MalformedSourceError(source_type, f"expected 'key: value', got {line!r}")
    key_raw = line[:colon].strip()
    value_raw = line[colon + 1:].strip()
    if not key_raw:
        raise MalformedSourceError(source_type, "empty mapping key")
    if key_raw[0] in "'\"":
        key = _yaml_scalar(source_type, key_raw)
        if not isinstance(key, str):
            raise MalformedSourceError(source_type, "mapping key must be a string")
        return key, value_raw
    if key_raw[0] in "[{&*!|>":
        raise MalformedSourceError(source_type, "unsupported mapping key")
    return key_raw, value_raw


def _yaml_lines(source_type: str, text: str) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    for raw in normalized.split("\n"):
        match = re.match(r"^[ \t]*", raw)
        whitespace = match.group(0) if match else ""
        if "\t" in whitespace:
            raise MalformedSourceError(source_type, "tab indentation is not supported")
        indent = len(whitespace)
        body = _strip_yaml_comment(raw[indent:]).strip()
        if not body:
            continue
        if body in ("---", "...") or body.startswith(("--- ", "... ")):
            raise MalformedSourceError(source_type, "multi-document YAML is not supported")
        lines.append((indent, body))
    return lines


def _yaml_parse_block(
    source_type: str, lines: list[tuple[int, str]], index: int, indent: int
) -> tuple[Any, int]:
    if index >= len(lines):
        return None, index
    line_indent, content = lines[index]
    if line_indent != indent:
        raise MalformedSourceError(source_type, "inconsistent indentation")
    if content[0] in "{[":
        raise MalformedSourceError(source_type, "flow collections are not supported")
    if content == "-" or content.startswith("- "):
        return _yaml_parse_sequence(source_type, lines, index, indent)
    return _yaml_parse_mapping(source_type, lines, index, indent)


def _yaml_parse_mapping(
    source_type: str, lines: list[tuple[int, str]], index: int, indent: int
) -> tuple[dict[str, Any], int]:
    mapping: dict[str, Any] = {}
    while index < len(lines):
        line_indent, content = lines[index]
        if line_indent < indent:
            break
        if line_indent > indent:
            raise MalformedSourceError(source_type, "unexpected indentation")
        if content == "-" or content.startswith("- "):
            raise MalformedSourceError(source_type, "mixed sequence in mapping")
        key, value_raw = _split_mapping(source_type, content)
        index += 1
        if value_raw == "":
            if index < len(lines) and lines[index][0] > indent:
                value, index = _yaml_parse_block(
                    source_type, lines, index, lines[index][0]
                )
            else:
                value = None
        else:
            value = _yaml_scalar(source_type, value_raw)
        mapping[key] = value
    return mapping, index


def _yaml_parse_sequence(
    source_type: str, lines: list[tuple[int, str]], index: int, indent: int
) -> tuple[list[Any], int]:
    items: list[Any] = []
    while index < len(lines):
        line_indent, content = lines[index]
        if line_indent < indent:
            break
        if line_indent > indent:
            raise MalformedSourceError(source_type, "unexpected indentation")
        if not (content == "-" or content.startswith("- ")):
            break
        remainder = content[1:].strip() if content.startswith("-") else ""
        index += 1
        if not remainder:
            if index < len(lines) and lines[index][0] > indent:
                value, index = _yaml_parse_block(
                    source_type, lines, index, lines[index][0]
                )
            else:
                value = None
            items.append(value)
            continue
        if _find_mapping_colon(remainder) is not None:
            pair_indent = indent + 2
            sub = [(pair_indent, remainder)]
            while index < len(lines) and lines[index][0] > indent:
                sub.append(lines[index])
                index += 1
            value, _ = _yaml_parse_mapping(source_type, sub, 0, pair_indent)
            items.append(value)
            continue
        items.append(_yaml_scalar(source_type, remainder))
    return items, index


def _parse_yaml_subset(source_type: str, text: str) -> Any:
    lines = _yaml_lines(source_type, text)
    if not lines:
        raise MalformedSourceError(source_type, "empty document")
    base_indent = lines[0][0]
    value, index = _yaml_parse_block(source_type, lines, 0, base_indent)
    if index != len(lines):
        raise MalformedSourceError(source_type, "unexpected trailing content")
    return value


def _parse_openapi(source_type: str, text: str) -> str:
    stripped = text.strip()
    if not stripped:
        raise MalformedSourceError(source_type, "empty document")
    document: Any
    try:
        document = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        document = _parse_yaml_subset(source_type, text)
    if not isinstance(document, dict):
        raise MalformedSourceError(source_type, "openapi document must be a mapping")
    if not any(key in document for key in ("openapi", "swagger", "paths")):
        raise MalformedSourceError(source_type, "missing openapi/swagger/paths")
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False)


# -- zip containers (docx / xlsx) --------------------------------------------

def _zip_data(source_type: str, data: bytes) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError, EOFError) as exc:
        raise MalformedSourceError(source_type, f"not a valid zip container: {exc}") from exc
    try:
        total = 0
        for info in archive.infolist():
            if info.file_size > MAX_SOURCE_BYTES:
                raise SourceTooLargeError(source_type, info.file_size, MAX_SOURCE_BYTES)
            total += info.file_size
            if total > MAX_SOURCE_BYTES:
                raise SourceTooLargeError(source_type, total, MAX_SOURCE_BYTES)
    except BaseException:
        archive.close()
        raise
    return archive


def _read_member(
    source_type: str, archive: zipfile.ZipFile, name: str, *, required: bool = True
) -> bytes | None:
    try:
        info = archive.getinfo(name)
    except KeyError as exc:
        if not required:
            return None
        raise MalformedSourceError(source_type, f"missing {name}") from exc
    if info.file_size > MAX_SOURCE_BYTES:
        raise SourceTooLargeError(source_type, info.file_size, MAX_SOURCE_BYTES)
    try:
        with archive.open(info) as stream:
            member = stream.read(MAX_SOURCE_BYTES + 1)
    except SourceParseError:
        raise
    except (
        zipfile.BadZipFile,
        zlib.error,
        OSError,
        EOFError,
        ValueError,
        RuntimeError,
        NotImplementedError,
    ) as exc:
        raise MalformedSourceError(source_type, f"cannot read {name}: {exc}") from exc
    if len(member) > MAX_SOURCE_BYTES:
        raise SourceTooLargeError(source_type, len(member), MAX_SOURCE_BYTES)
    return member


def _parse_xml(source_type: str, raw: bytes, name: str) -> ET.Element:
    lowered = raw.lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered:
        raise MalformedSourceError(source_type, f"{name} declares a DTD/entity: rejected")
    try:
        return ET.fromstring(raw)
    except (ET.ParseError, ValueError) as exc:
        raise MalformedSourceError(source_type, f"invalid XML in {name}: {exc}") from exc


def _local_name(tag: Any) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


# -- docx --------------------------------------------------------------------

def _docx_paragraph_text(paragraph: ET.Element) -> tuple[int, str]:
    level = 0
    for node in paragraph.iter():
        if _local_name(node.tag) != "pStyle":
            continue
        style_value = ""
        for key, value in node.attrib.items():
            if _local_name(key) == "val":
                style_value = value
        match = re.match(r"^Heading\s*([1-6])$", style_value.strip(), re.IGNORECASE)
        if match:
            level = int(match.group(1))
        break
    parts: list[str] = []
    for node in paragraph.iter():
        name = _local_name(node.tag)
        if name == "t":
            if node.text:
                parts.append(node.text)
        elif name == "tab":
            parts.append("\t")
        elif name == "br":
            parts.append("\n")
    return level, "".join(parts)


def _walk_docx_block(container: ET.Element, lines: list[str]) -> None:
    for child in container:
        name = _local_name(child.tag)
        if name == "p":
            level, text = _docx_paragraph_text(child)
            stripped = text.strip()
            if not stripped:
                continue
            if level:
                lines.append("#" * level + " " + stripped)
            else:
                lines.append(stripped)
        elif name == "tbl":
            for row in child:
                if _local_name(row.tag) != "tr":
                    continue
                cells: list[str] = []
                for cell in row:
                    if _local_name(cell.tag) != "tc":
                        continue
                    cell_lines: list[str] = []
                    _walk_docx_block(cell, cell_lines)
                    cells.append(" ".join(part for part in cell_lines if part))
                if any(cell.strip() for cell in cells):
                    lines.append(" | ".join(cells))
        elif name in ("sdt", "sdtContent", "body", "tc", "txbxContent", "hdr", "ftr"):
            _walk_docx_block(child, lines)


def _parse_docx(source_type: str, data: bytes) -> str:
    with _zip_data(source_type, data) as archive:
        raw = _read_member(source_type, archive, "word/document.xml")
    assert raw is not None
    root = _parse_xml(source_type, raw, "word/document.xml")
    body = root
    for child in root:
        if _local_name(child.tag) == "body":
            body = child
            break
    lines: list[str] = []
    _walk_docx_block(body, lines)
    return "\n".join(line for line in lines if line.strip())


# -- xlsx --------------------------------------------------------------------

def _resolve_xlsx_target(target: str) -> str:
    if target.startswith("/"):
        return posixpath.normpath(target.lstrip("/"))
    return posixpath.normpath(posixpath.join("xl", target))


def _xlsx_cell(source_type: str, cell: ET.Element, shared: list[str]) -> str:
    cell_type = cell.attrib.get("t", "")
    value = ""
    inline = ""
    for child in cell:
        name = _local_name(child.tag)
        if name == "v":
            value = child.text or ""
        elif name == "is":
            inline = "".join(
                node.text or "" for node in child.iter() if _local_name(node.tag) == "t"
            )
    if cell_type == "s":
        try:
            index = int(value)
        except ValueError as exc:
            raise MalformedSourceError(
                source_type, f"invalid shared string index {value!r}"
            ) from exc
        if index < 0 or index >= len(shared):
            raise MalformedSourceError(
                source_type, f"shared string index {index} out of range"
            )
        return shared[index]
    if cell_type == "inlineStr":
        return inline
    if cell_type == "b":
        return "true" if value.strip() == "1" else "false"
    return value


def _xlsx_rows(source_type: str, root: ET.Element, shared: list[str]) -> list[str]:
    rows: list[str] = []
    for sheet_data in root.iter():
        if _local_name(sheet_data.tag) != "sheetData":
            continue
        for row in sheet_data:
            if _local_name(row.tag) != "row":
                continue
            cells: list[str] = []
            for cell in row:
                if _local_name(cell.tag) != "c":
                    continue
                cells.append(_xlsx_cell(source_type, cell, shared))
            if any(cell.strip() for cell in cells):
                rows.append(" | ".join(cells))
        break
    return rows


def _parse_xlsx(source_type: str, data: bytes) -> str:
    with _zip_data(source_type, data) as archive:
        workbook_raw = _read_member(source_type, archive, "xl/workbook.xml")
        rels_raw = _read_member(source_type, archive, "xl/_rels/workbook.xml.rels")
        shared_raw = _read_member(
            source_type, archive, "xl/sharedStrings.xml", required=False
        )
        assert workbook_raw is not None and rels_raw is not None
        workbook = _parse_xml(source_type, workbook_raw, "xl/workbook.xml")
        rels = _parse_xml(source_type, rels_raw, "xl/_rels/workbook.xml.rels")
        targets: dict[str, str] = {}
        for rel in rels:
            if _local_name(rel.tag) != "Relationship":
                continue
            rel_id = rel.attrib.get("Id")
            target = rel.attrib.get("Target")
            if rel_id and target:
                targets[rel_id] = target
        sheets: list[tuple[str, str]] = []
        for sheet in workbook.iter():
            if _local_name(sheet.tag) != "sheet":
                continue
            name = sheet.attrib.get("name") or "Sheet"
            rel_id = ""
            for key, value in sheet.attrib.items():
                if _local_name(key) == "id":
                    rel_id = value
            if rel_id not in targets:
                raise MalformedSourceError(
                    source_type, f"sheet {name!r} has no workbook relationship"
                )
            sheets.append((name, targets[rel_id]))
        if not sheets:
            raise MalformedSourceError(source_type, "workbook declares no sheets")
        shared: list[str] = []
        if shared_raw is not None:
            shared_root = _parse_xml(source_type, shared_raw, "xl/sharedStrings.xml")
            for item in shared_root.iter():
                if _local_name(item.tag) == "si":
                    shared.append(
                        "".join(
                            node.text or ""
                            for node in item.iter()
                            if _local_name(node.tag) == "t"
                        )
                    )
        blocks: list[str] = []
        for name, target in sheets:
            member = _resolve_xlsx_target(target)
            sheet_raw = _read_member(source_type, archive, member)
            assert sheet_raw is not None
            sheet_root = _parse_xml(source_type, sheet_raw, member)
            rows = _xlsx_rows(source_type, sheet_root, shared)
            if rows:
                blocks.append("## " + name + "\n" + "\n".join(rows))
        return "\n\n".join(blocks)


# -- pdf ---------------------------------------------------------------------

def _pdf_streams(data: bytes):
    """Yield ``(start, body_start, stop)`` for each ``stream...endstream`` in linear time.

    A single forward scan replaces the former non-greedy regex, which was quadratic
    on a crafted PDF carrying ``stream`` markers without a matching ``endstream``.
    """
    pos = 0
    while True:
        start = data.find(b"stream", pos)
        if start == -1:
            return
        body_start = start + len(b"stream")
        if data[body_start:body_start + 2] == b"\r\n":
            body_start += 2
        elif data[body_start:body_start + 1] == b"\n":
            body_start += 1
        else:
            pos = start + len(b"stream")
            continue
        stop = data.find(b"endstream", body_start)
        if stop == -1:
            return
        yield start, body_start, stop
        pos = stop + len(b"endstream")


_PDF_ESCAPES = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "b": "\b",
    "f": "\f",
    "(": "(",
    ")": ")",
    "\\": "\\",
}


def _bounded_inflate(source_type: str, blob: bytes) -> bytes:
    decompressor = zlib.decompressobj()
    try:
        out = decompressor.decompress(blob, MAX_SOURCE_BYTES + 1)
        if decompressor.unconsumed_tail:
            raise SourceTooLargeError(source_type, MAX_SOURCE_BYTES + 1, MAX_SOURCE_BYTES)
        tail = decompressor.flush()
    except SourceTooLargeError:
        raise
    except zlib.error as exc:
        raise MalformedSourceError(source_type, f"invalid compressed stream: {exc}") from exc
    total = len(out) + len(tail)
    if total > MAX_SOURCE_BYTES:
        raise SourceTooLargeError(source_type, total, MAX_SOURCE_BYTES)
    return out + tail


def _pdf_stream_text(stream: str) -> list[str]:
    out: list[str] = []
    pending: list[str] = []
    i = 0
    n = len(stream)

    def flush_text() -> None:
        if pending:
            joined = "".join(pending)
            pending.clear()
            if joined.strip():
                out.append(joined)

    def line_break() -> None:
        if out and out[-1] != "\n":
            out.append("\n")

    def parse_literal(pos: int) -> tuple[str, int]:
        depth = 1
        idx = pos + 1
        chars: list[str] = []
        while idx < n and depth > 0:
            ch = stream[idx]
            if ch == "\\":
                idx += 1
                if idx >= n:
                    break
                esc = stream[idx]
                if esc in _PDF_ESCAPES:
                    chars.append(_PDF_ESCAPES[esc])
                    idx += 1
                elif esc in "01234567":
                    digits = esc
                    idx += 1
                    while len(digits) < 3 and idx < n and stream[idx] in "01234567":
                        digits += stream[idx]
                        idx += 1
                    chars.append(chr(int(digits, 8)))
                elif esc in "\r\n":
                    if esc == "\r" and idx + 1 < n and stream[idx + 1] == "\n":
                        idx += 2
                    else:
                        idx += 1
                else:
                    chars.append(esc)
                    idx += 1
            elif ch == "(":
                depth += 1
                chars.append(ch)
                idx += 1
            elif ch == ")":
                depth -= 1
                if depth > 0:
                    chars.append(ch)
                idx += 1
            else:
                chars.append(ch)
                idx += 1
        return "".join(chars), idx

    while i < n:
        ch = stream[i]
        if ch == "(":
            text, i = parse_literal(i)
            pending.append(text)
            continue
        if ch == "<" and not stream.startswith("<<", i):
            end = stream.find(">", i + 1)
            if end == -1:
                i += 1
                continue
            hex_text = re.sub(r"\s+", "", stream[i + 1:end])
            if len(hex_text) % 2:
                hex_text += "0"
            try:
                pending.append(bytes.fromhex(hex_text).decode("latin-1"))
            except ValueError:
                pass
            i = end + 1
            continue
        if ch.isalpha() or ch in "'\"":
            if ch in "'\"":
                token = ch
                i += 1
            else:
                j = i
                while j < n and (stream[j].isalpha() or stream[j].isdigit() or stream[j] in "*"):
                    j += 1
                token = stream[i:j]
                i = j
            if token in ("Tj", "TJ"):
                flush_text()
            elif token in ("'", '"'):
                flush_text()
                line_break()
            elif token in ("Td", "TD", "T*"):
                line_break()
            continue
        if ch in "[]{}" or ch.isspace():
            i += 1
            continue
        j = i
        while j < n and not stream[j].isspace() and stream[j] not in "()<>[]{}'\"":
            j += 1
        if j == i:
            j += 1
        i = j
    flush_text()
    return out


def _parse_pdf(source_type: str, data: bytes) -> str:
    if not data.startswith(b"%PDF-"):
        raise MalformedSourceError(source_type, "missing %PDF- header")
    pieces: list[str] = []
    for start, body_start, stop in _pdf_streams(data):
        raw = data[body_start:stop]
        header_window = data[max(0, start - 400):start]
        if b"FlateDecode" in header_window:
            stream = _bounded_inflate(source_type, raw)
        elif raw[:1] == b"\x78":
            stream = _bounded_inflate(source_type, raw)
        else:
            stream = raw
        pieces.extend(_pdf_stream_text(stream.decode("latin-1")))
    text = "".join(pieces)
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
