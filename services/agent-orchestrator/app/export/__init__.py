"""Test-document export package (M-033 / F-110).

One shared :class:`app.export.document.Document` feeds four renderers:
Markdown, DOCX/XLSX (minimal OOXML) and PDF. Stdlib only, zero new deps.
"""
from __future__ import annotations

from app.export.document import Document, build_document

FORMATS: tuple[str, ...] = ("md", "docx", "pdf", "xlsx")
CONTENT_TYPES: dict[str, str] = {
    "md": "text/markdown",
    "docx": (
        "application/vnd.openxmlformats-officedocument"
        ".wordprocessingml.document"
    ),
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}
EXTENSIONS: dict[str, str] = {
    "md": ".md",
    "docx": ".docx",
    "xlsx": ".xlsx",
    "pdf": ".pdf",
}


def render_document(document: Document, fmt: str) -> bytes:
    """Render one format from the shared document; unknown format raises ``ValueError``."""
    if fmt == "md":
        from app.export import markdown

        return markdown.render(document)
    if fmt == "docx":
        from app.export import ooxml

        return ooxml.render_docx(document)
    if fmt == "xlsx":
        from app.export import ooxml

        return ooxml.render_xlsx(document)
    if fmt == "pdf":
        from app.export import pdf

        return pdf.render_pdf(document)
    raise ValueError(f"unsupported export format: {fmt!r}")


__all__ = [
    "CONTENT_TYPES",
    "EXTENSIONS",
    "FORMATS",
    "build_document",
    "render_document",
]
