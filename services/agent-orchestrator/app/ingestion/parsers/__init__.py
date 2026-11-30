"""Minimal document parsers — §3 Bước 1, DOC_INGEST_AND_GENERATE.

SIMPLIFICATION: GĐ1 ships text/markdown passthrough only; .docx/.pdf/.xlsx/.csv/
OpenAPI/SQL parsers land in later waves and reuse this {kind, content} contract.
"""
from __future__ import annotations


def parse_text(text: str) -> dict:
    return {"kind": "text", "content": text}


def parse_markdown(text: str) -> dict:
    return {"kind": "markdown", "content": text}
