"""Typed target errors and the single HTTP status mapping (M-021 / F-074, D-1)."""
from __future__ import annotations

from typing import Any

#: Closed code set → HTTP status (D-1). Nothing outside this map is emitted.
HTTP_STATUS: dict[str, int] = {
    "INVALID_ARGS": 422,
    "STALE_REF": 409,
    "AMBIGUOUS_TARGET": 409,
    "TARGET_DISABLED": 403,
    "TOOL_UNAVAILABLE": 503,
    "UNSUPPORTED_PLATFORM": 501,
    "NOT_FOUND": 404,
    "CONFLICT": 409,
    "TARGET_ERROR": 500,
}

#: The closed code set callers may rely on.
ERROR_CODES: tuple[str, ...] = tuple(HTTP_STATUS)


class TargetError(Exception):
    """A target refusal with a stable code; never carries raw device output."""

    def __init__(
        self,
        code: str,
        message: str = "",
        details: dict[str, Any] | None = None,
    ) -> None:
        if code not in HTTP_STATUS:
            raise ValueError(f"unknown target error code: {code!r}")
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.details = dict(details or {})

    @property
    def http_status(self) -> int:
        return HTTP_STATUS[self.code]

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": self.details}


def status_for(code: str) -> int:
    return HTTP_STATUS[code]
