"""Learning settings surface (M-035): one opt-in bool key.

``learning.enabled`` ships in ``SHIPPED_SETTING_KEYS`` with ``default=False``,
non-secret and not restart-bound: every learning entry point reads it through
the M-015 ladder (project › workspace › global) on each call and fails closed
to ``False`` when the key is absent or unreadable (AC-4, AC-18).
"""
from __future__ import annotations

from typing import Any

from app.settings.registry import SettingKey
from app.settings.resolve import normalize_workspace_id

LEARNING_ENABLED_KEY = "learning.enabled"

LEARNING_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=LEARNING_ENABLED_KEY,
        type="bool",
        default=False,
        secret=False,
        restart=False,
        description=(
            "Bật harness tự học (M-035): tổng hợp case thiếu, nhận diện hiểu sai, "
            "tối ưu lỗi lặp. Mặc định tắt — tắt/thiếu dữ liệu trả status disabled."
        ),
    ),
)


def is_learning_enabled(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> bool:
    """Resolve the opt-in flag at the deepest readable layer; absent = ``False``."""
    if settings is None:
        return False
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        normalized = normalize_workspace_id(workspace_id)
        if normalized:
            layers.append(("workspace", normalized))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(
                key=LEARNING_ENABLED_KEY, scope=scope, scope_id=scope_id
            )
        except Exception:
            continue
        source = getattr(resolved, "source", None)
        if not isinstance(source, dict) or source.get("scope") != scope:
            continue
        return bool(getattr(resolved, "value", False))
    return False


__all__ = [
    "LEARNING_ENABLED_KEY",
    "LEARNING_SETTING_KEYS",
    "is_learning_enabled",
]
