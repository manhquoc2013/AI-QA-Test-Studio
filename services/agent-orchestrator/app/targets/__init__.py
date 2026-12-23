"""Target adapter core (M-021 / F-074): snapshot envelope, refs, typed errors."""
from __future__ import annotations

from app.targets.envelope import (
    DEFAULT_MAX_NODES,
    SNAPSHOT_SCHEMA,
    build_envelope,
    make_ref,
    new_snapshot_id,
    parse_ref,
)
from app.targets.errors import ERROR_CODES, HTTP_STATUS, TargetError, status_for
from app.targets.core import TargetCore, is_targets_enabled
from app.targets.mobile_suite import generate_mobile_suite
from app.targets.scan import MobileScanService
from app.targets.web import WebTargetAdapter

__all__ = [
    "DEFAULT_MAX_NODES",
    "ERROR_CODES",
    "HTTP_STATUS",
    "MobileScanService",
    "SNAPSHOT_SCHEMA",
    "TargetCore",
    "TargetError",
    "WebTargetAdapter",
    "build_envelope",
    "generate_mobile_suite",
    "is_targets_enabled",
    "make_ref",
    "new_snapshot_id",
    "parse_ref",
    "status_for",
]
