"""Target adapter core (M-021 / F-074): snapshot envelope, refs, typed errors."""
from __future__ import annotations

import re

# F-122 reviewer N-2: one app-ref (bundle id) pattern for the F-122 services.
# It sits above the submodule imports on purpose: ``scan`` and ``mobile_suite``
# read it back from this package, so it must be bound before they load. The
# F-074/F-075/F-076/F-078 adapters (android, ios, desktop) still carry their own
# copy — outside the F-122 write scope, owned by their maintainers.
APP_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")

from app.targets.envelope import (  # noqa: E402
    DEFAULT_MAX_NODES,
    SNAPSHOT_SCHEMA,
    build_envelope,
    make_ref,
    new_snapshot_id,
    parse_ref,
)
from app.targets.errors import ERROR_CODES, HTTP_STATUS, TargetError, status_for  # noqa: E402
from app.targets.core import TargetCore, is_targets_enabled  # noqa: E402
from app.targets.mobile_suite import generate_mobile_suite  # noqa: E402
from app.targets.scan import MobileScanService  # noqa: E402
from app.targets.web import WebTargetAdapter  # noqa: E402

__all__ = [
    "APP_REF_RE",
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
