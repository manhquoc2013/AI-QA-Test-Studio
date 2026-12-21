"""Vision settings keys (M-025 / F-086) resolved through the M-015 store.

The six keys are declared once here and merged into the shipped catalog; the
kill switch and every cap read through ``read_vision_settings``, which fails
closed (``None`` => disabled) on any missing key, bad type or store error.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.settings.registry import SettingKey

VISION_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="vision.enabled",
        type="bool",
        default=False,
        description="Bật/tắt locator fallback bằng ảnh (kill switch, mặc định tắt).",
    ),
    SettingKey(
        key="vision.max_calls_per_step",
        type="int",
        default=1,
        minimum=1,
        description="Số lời gọi vision tối đa cho một bước.",
    ),
    SettingKey(
        key="vision.max_calls_per_run",
        type="int",
        default=5,
        minimum=1,
        description="Số lời gọi vision tối đa cho một lần chạy.",
    ),
    SettingKey(
        key="vision.max_image_bytes",
        type="int",
        default=262144,
        minimum=1,
        description="Trần kích thước ảnh gửi đi (byte); vượt trần thì hạ kích thước.",
    ),
    SettingKey(
        key="vision.close_after_fail",
        type="int",
        default=2,
        minimum=1,
        description="Số lần thất bại liên tiếp để mở cầu dao vision trong run.",
    ),
    SettingKey(
        key="vision.model_binding",
        type="string",
        default="",
        description='Ràng buộc model vision dạng "<provider>:<model>"; rỗng = tắt.',
    ),
)


@dataclass(frozen=True)
class VisionSettings:
    """The six resolved vision settings for one project scope."""

    enabled: bool
    max_calls_per_step: int
    max_calls_per_run: int
    max_image_bytes: int
    close_after_fail: int
    model_binding: str


def _resolve(store: Any, key: str, scope: str, scope_id: str | None) -> Any:
    return store.resolve(key=key, scope=scope, scope_id=scope_id).value


def _read_int(store: Any, key: str, scope: str, scope_id: str | None) -> int | None:
    try:
        value = _resolve(store, key, scope, scope_id)
    except Exception:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 1:
        return None
    return value


def read_vision_settings(
    store: Any, *, scope: str = "project", scope_id: str | None = None
) -> VisionSettings | None:
    """Resolve the six vision keys; ``None`` on any error means disabled."""
    if store is None:
        return None
    try:
        enabled = _resolve(store, "vision.enabled", scope, scope_id)
    except Exception:
        return None
    if not isinstance(enabled, bool):
        return None
    if not enabled:
        # Kill switch off: short-circuit, other keys are irrelevant.
        return VisionSettings(
            enabled=False,
            max_calls_per_step=1,
            max_calls_per_run=5,
            max_image_bytes=262144,
            close_after_fail=2,
            model_binding="",
        )
    max_calls_per_step = _read_int(store, "vision.max_calls_per_step", scope, scope_id)
    max_calls_per_run = _read_int(store, "vision.max_calls_per_run", scope, scope_id)
    max_image_bytes = _read_int(store, "vision.max_image_bytes", scope, scope_id)
    close_after_fail = _read_int(store, "vision.close_after_fail", scope, scope_id)
    try:
        model_binding = _resolve(store, "vision.model_binding", scope, scope_id)
    except Exception:
        return None
    if not isinstance(model_binding, str):
        return None
    if (
        max_calls_per_step is None
        or max_calls_per_run is None
        or max_image_bytes is None
        or close_after_fail is None
    ):
        return None
    return VisionSettings(
        enabled=True,
        max_calls_per_step=max_calls_per_step,
        max_calls_per_run=max_calls_per_run,
        max_image_bytes=max_image_bytes,
        close_after_fail=close_after_fail,
        model_binding=model_binding,
    )
