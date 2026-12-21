"""Scan settings keys and readers (M-024 / F-082, D-1..D-3).

Every key is default-off and non-secret. The module tuple is merged into
``SHIPPED_SETTING_KEYS`` in ``app/api/server.py`` beside ``TARGET_SETTING_KEYS``;
``DEFAULT_SETTING_KEYS`` stays ``()`` so every other module's suite boots
without scan keys and scan stays disabled.
"""
from __future__ import annotations

from typing import Any

from app.settings.registry import SettingKey

from .errors import ScanError

ENABLED_KEY = "security.scan.enabled"
ACTIVE_ENABLED_KEY = "security.scan.active_enabled"
FAIL_ON_KEY = "security.scan.fail_on"
INCLUDE_KEY = "security.scan.include"
EXCLUDE_KEY = "security.scan.exclude"

#: Closed gate threshold vocabulary (low < medium < high < critical).
FAIL_ON_VALUES: tuple[str, ...] = ("off", "low", "medium", "high", "critical")

#: F-082 AC-1: registry tuple of the five module keys, all non-secret, default off.
SECURITY_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=ENABLED_KEY,
        type="bool",
        default=False,
        secret=False,
        description="Cho phép quét bảo mật DAST cho project — mặc định tắt.",
    ),
    SettingKey(
        key=ACTIVE_ENABLED_KEY,
        type="bool",
        default=False,
        secret=False,
        description="Cho phép quét chủ động (active) khi đã có phê duyệt P7.4 — mặc định tắt.",
    ),
    SettingKey(
        key=FAIL_ON_KEY,
        type="enum",
        default="off",
        enum=FAIL_ON_VALUES,
        secret=False,
        description="Ngưỡng severity để cổng finding chặn PASS — mặc định off.",
    ),
    SettingKey(
        key=INCLUDE_KEY,
        type="list",
        default=[],
        secret=False,
        description="Danh sách path glob được phép quét; rỗng nghĩa là mọi path.",
    ),
    SettingKey(
        key=EXCLUDE_KEY,
        type="list",
        default=[],
        secret=False,
        description="Danh sách path glob bị loại trừ; exclude thắng include.",
    ),
)


def _registered(settings: Any, key: str) -> bool:
    if settings is None:
        return False
    catalog = getattr(settings, "_catalog", None)
    if catalog is None:
        return True
    has = getattr(catalog, "has", None)
    if callable(has):
        return bool(has(key))
    return True


def _resolve(settings: Any, project_id: str, key: str) -> tuple[bool, Any]:
    if not _registered(settings, key):
        return False, None
    try:
        resolved = settings.resolve(key=key, scope="project", scope_id=project_id)
    except Exception:
        return False, None
    return True, getattr(resolved, "value", None)


def is_scan_enabled(settings: Any, project_id: str) -> bool:
    """Resolve ``security.scan.enabled`` on the project ladder; unregistered ⇒ False."""
    ok, value = _resolve(settings, project_id, ENABLED_KEY)
    return bool(ok and value is True)


def is_active_scan_enabled(settings: Any, project_id: str) -> bool:
    """Resolve ``security.scan.active_enabled``; unregistered ⇒ False."""
    ok, value = _resolve(settings, project_id, ACTIVE_ENABLED_KEY)
    return bool(ok and value is True)


def read_fail_on(settings: Any, project_id: str) -> str:
    """Resolve the gate threshold; absent or out-of-set ⇒ ``"off"``."""
    ok, value = _resolve(settings, project_id, FAIL_ON_KEY)
    if ok and isinstance(value, str) and value in FAIL_ON_VALUES:
        return value
    return "off"


def _pattern_tuple(value: Any, key: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise ScanError("INVALID_ARGS", f"{key} must be a list of path patterns")
    patterns: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.startswith("/"):
            raise ScanError(
                "INVALID_ARGS",
                f"{key} entries must be strings starting with '/'",
            )
        patterns.append(item)
    return tuple(patterns)


def read_patterns(settings: Any, project_id: str, key: str) -> tuple[str, ...]:
    """Read include/exclude globs; non-string or non-rooted element ⇒ INVALID_ARGS."""
    if key not in (INCLUDE_KEY, EXCLUDE_KEY):
        raise ScanError("INVALID_ARGS", f"unknown pattern key {key!r}")
    ok, value = _resolve(settings, project_id, key)
    if not ok:
        return ()
    return _pattern_tuple(value, key)
