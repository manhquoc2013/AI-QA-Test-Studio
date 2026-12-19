"""Stateless document parse route (M-026 / F-090, design D-6).

``POST /ingestion/parse`` exposes :func:`parse_source` over the local loopback API,
mounted in ``app.api.server`` behind the same bearer-token dependency as every
other router. It is stateless: no database access, no file read, no write, no
network. The body carries exactly one of ``content`` (text) or ``content_base64``
(binary containers) alongside ``source_type``; every refusal is a 422 whose
``detail`` is a dict carrying a stable ``code``.
"""
from __future__ import annotations

import base64
import binascii
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.ingestion.parsers import (
    MalformedSourceError,
    SourceParseError,
    SourceTooLargeError,
    UnsupportedSourceError,
    parse_source,
)

router = APIRouter(tags=["ingestion"])


def _refuse(code: str, **extra: Any) -> HTTPException:
    return HTTPException(status_code=422, detail={"code": code, **extra})


async def parse_document(request: Request) -> dict[str, Any]:
    """``POST /ingestion/parse`` — parse one document to masked ``{kind, content}``."""
    try:
        body = await request.json()
    except Exception:
        raise _refuse("invalid_body", expected="json object") from None
    if not isinstance(body, dict):
        raise _refuse("invalid_body", expected="json object")
    source_type = body.get("source_type")
    if not isinstance(source_type, str):
        raise _refuse("invalid_body", field="source_type", expected="string")
    has_content = body.get("content") is not None
    has_base64 = body.get("content_base64") is not None
    if has_content == has_base64:
        raise _refuse(
            "invalid_body",
            field="content",
            expected="exactly one of content or content_base64",
        )
    if has_content:
        content = body.get("content")
        if not isinstance(content, str):
            raise _refuse("invalid_body", field="content", expected="string")
        payload: str | bytes = content
    else:
        encoded = body.get("content_base64")
        if not isinstance(encoded, str):
            raise _refuse("invalid_body", field="content_base64", expected="base64 string")
        try:
            payload = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise _refuse("invalid_base64") from None

    try:
        parsed = parse_source(source_type, payload)
    except UnsupportedSourceError as exc:
        raise _refuse("unsupported_source_type", source_type=exc.source_type) from None
    except SourceTooLargeError as exc:
        raise _refuse(
            "source_too_large",
            source_type=exc.source_type,
            size_bytes=exc.size_bytes,
            limit_bytes=exc.limit_bytes,
        ) from None
    except MalformedSourceError as exc:
        raise _refuse(
            "invalid_source", source_type=exc.source_type, reason=exc.reason
        ) from None
    except SourceParseError as exc:
        raise _refuse(
            "invalid_source", source_type=source_type, reason=str(exc)
        ) from None
    return {"kind": parsed["kind"], "content": parsed["content"]}


router.add_api_route("/ingestion/parse", parse_document, methods=["POST"])
