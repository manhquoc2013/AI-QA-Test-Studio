"""Minimal document parsers — §3 Bước 1, DOC_INGEST_AND_GENERATE.

SIMPLIFICATION: GĐ1 ships text/markdown passthrough only; .docx/.pdf/.xlsx/.csv/
OpenAPI/SQL parsers land in later waves and reuse this {kind, content} contract.
"""
from __future__ import annotations


_GD1_SOURCES = frozenset({"chat", "markdown"})


class UnsupportedSourceError(Exception):
    """A source_type outside the GĐ1 parser set was refused at dispatch (AC-22).

    Carries `.source_type` (the refused value) so a caller can branch on it the way
    `ModeNotEnabledError.mode` lets a caller name the closed mode.
    """

    def __init__(self, source_type: str):
        self.source_type = source_type
        super().__init__(
            f"Unsupported source_type {source_type!r}: GĐ1 parses only "
            f"{', '.join(sorted(_GD1_SOURCES))} (§4.1); the remaining formats "
            f"(docx, pdf, xlsx, csv, openapi, code, image) open in a later phase"
        )


def parse_text(text: str) -> dict:
    return {"kind": "text", "content": text}


def parse_markdown(text: str) -> dict:
    return {"kind": "markdown", "content": text}


def parse_source(source_type: str, text: str) -> dict:
    """Dispatch a source to its parser by `source_type`; refuse anything outside GĐ1.

    The only place the closed §4.1 vocabulary is enforced on the parser side: an
    unsupported format raises `UnsupportedSourceError` before any content exists,
    instead of degrading to `{"kind": "text"}` and feeding binary noise to the
    chunker and FTS5 (AC-22). A later phase adds one row here, not a new call path.
    """
    if source_type == "chat":
        return parse_text(text)
    if source_type == "markdown":
        return parse_markdown(text)
    raise UnsupportedSourceError(source_type)
