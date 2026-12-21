"""Typed refusals for project memory (M-023 / F-081) with a closed code map.

Every refusal carries one of the five wire codes below and a fixed message that
never echoes request values (T1 zero-leak, T6 input bounds), so a 422 can never
turn back into a secret or FTS-expression oracle.
"""
from __future__ import annotations

CODE_STATUS: dict[str, int] = {
    "INVALID_ARGS": 422,
    "NOT_FOUND": 404,
    "CONFLICT": 409,
    "MEMORY_DISABLED": 403,
    "PAYLOAD_TOO_LARGE": 413,
}

_MESSAGES: dict[str, str] = {
    "INVALID_ARGS": "invalid_args: request does not match the memory contract",
    "NOT_FOUND": "not_found: memory or project does not exist in this scope",
    "CONFLICT": "conflict: memory state does not allow this change",
    "MEMORY_DISABLED": "memory_disabled: memory.enabled is not true",
    "PAYLOAD_TOO_LARGE": "payload_too_large: request body exceeds the route cap",
}


class MemoryError(Exception):
    """One refusal with a closed wire code and a content-free message."""

    def __init__(self, code: str, message: str | None = None) -> None:
        if code not in CODE_STATUS:
            raise ValueError(f"unknown memory error code {code!r}")
        self.code = code
        self.http_status = CODE_STATUS[code]
        self.message = message or _MESSAGES[code]
        super().__init__(self.message)


__all__ = ["CODE_STATUS", "MemoryError"]
