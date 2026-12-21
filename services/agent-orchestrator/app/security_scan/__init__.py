"""Security scanning package (M-024 / F-082..F-085).

Public seam: typed errors, settings keys, origin/scope filtering, the v7 store,
the scan service and the HTTP router. The pure engine, passive runner, report,
gate and active adapter are imported lazily by their callers.
"""
from __future__ import annotations

from .errors import ERROR_CODES, HTTP_STATUS, ScanError, status_for
from .scope import ScopeFilter, candidate_in_scope, normalize_origin
from .service import SecurityScanService
from .settings import (
    ACTIVE_ENABLED_KEY,
    ENABLED_KEY,
    EXCLUDE_KEY,
    FAIL_ON_KEY,
    FAIL_ON_VALUES,
    INCLUDE_KEY,
    SECURITY_SETTING_KEYS,
    is_active_scan_enabled,
    is_scan_enabled,
    read_fail_on,
    read_patterns,
)

__all__ = [
    "ACTIVE_ENABLED_KEY",
    "ENABLED_KEY",
    "ERROR_CODES",
    "EXCLUDE_KEY",
    "FAIL_ON_KEY",
    "FAIL_ON_VALUES",
    "HTTP_STATUS",
    "INCLUDE_KEY",
    "SECURITY_SETTING_KEYS",
    "ScanError",
    "ScopeFilter",
    "SecurityScanService",
    "candidate_in_scope",
    "is_active_scan_enabled",
    "is_scan_enabled",
    "normalize_origin",
    "read_fail_on",
    "read_patterns",
    "status_for",
]
