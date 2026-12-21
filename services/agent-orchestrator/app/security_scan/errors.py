"""Typed scan errors and the single HTTP status mapping (M-024 / F-082, D-1)."""
from __future__ import annotations

from typing import Any

#: Closed code set → HTTP status. Nothing outside this map is emitted.
HTTP_STATUS: dict[str, int] = {
    "INVALID_ARGS": 422,
    "NOT_FOUND": 404,
    "SCAN_DISABLED": 403,
    "ACTIVE_SCAN_DISABLED": 403,
    "SCOPE_NOT_OPTED_IN": 403,
    "ACTIVE_NOT_APPROVED": 403,
    "ENGINE_UNAVAILABLE": 503,
    "SCAN_FAILED": 500,
}

#: The closed code set callers may rely on.
ERROR_CODES: tuple[str, ...] = tuple(HTTP_STATUS)


class ScanError(Exception):
    """A scan refusal with a stable code; never carries raw config or secrets."""

    def __init__(
        self,
        code: str,
        message: str = "",
        details: dict[str, Any] | None = None,
    ) -> None:
        if code not in HTTP_STATUS:
            raise ValueError(f"unknown scan error code: {code!r}")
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
