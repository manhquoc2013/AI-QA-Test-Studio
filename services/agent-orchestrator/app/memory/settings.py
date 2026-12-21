"""Settings keys and the fail-closed reader ladder for project memory.

Three non-secret keys (M-023 / F-081 AC-6): ``memory.enabled`` (bool, default
false — opt-in), ``memory.recall_top_k`` (int, default 5, minimum 1) and
``memory.recall_max_tokens`` (int, default 800, minimum 1). They are shipped in
``SHIPPED_SETTING_KEYS`` only; the reader below mirrors ``read_mode`` from
context compression: project › workspace › global, only a stored row counts,
and any absent/unknown/erroring value falls back to the safe default.
"""
from __future__ import annotations

from typing import Any

from app.settings.registry import SettingKey

ENABLED_KEY = "memory.enabled"
TOP_K_KEY = "memory.recall_top_k"
MAX_TOKENS_KEY = "memory.recall_max_tokens"

DEFAULT_ENABLED = False
DEFAULT_TOP_K = 5
DEFAULT_MAX_TOKENS = 800
MIN_TOP_K = 1
MIN_MAX_TOKENS = 1

MEMORY_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=ENABLED_KEY,
        type="bool",
        default=DEFAULT_ENABLED,
        secret=False,
        restart=False,
        description=(
            "Bật project memory (M-023/F-081). Mặc định tắt — opt-in; "
            "tắt thì mọi route memory trả 403 MEMORY_DISABLED và recall trả []."
        ),
    ),
    SettingKey(
        key=TOP_K_KEY,
        type="int",
        default=DEFAULT_TOP_K,
        minimum=MIN_TOP_K,
        secret=False,
        restart=False,
        description="Số memory tối đa recall trả về (mặc định 5, tối thiểu 1).",
    ),
    SettingKey(
        key=MAX_TOKENS_KEY,
        type="int",
        default=DEFAULT_MAX_TOKENS,
        minimum=MIN_MAX_TOKENS,
        secret=False,
        restart=False,
        description=(
            "Trần token ước lượng cho một lần recall (mặc định 800, tối thiểu 1)."
        ),
    ),
)


def _stored_value(settings: Any, key: str, project_id: str | None) -> Any:
    """The deepest stored layer (project › global) for ``key``, or ``None``."""
    if settings is None:
        return None
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(key=key, scope=scope, scope_id=scope_id)
        except Exception:
            continue
        if not getattr(resolved, "is_set", False):
            continue
        source = resolved.source if isinstance(resolved.source, dict) else {}
        if source.get("scope") != scope:
            continue
        return getattr(resolved, "value", None)
    return None


def read_enabled(settings: Any, *, project_id: str | None = None) -> bool:
    """True only when a stored layer sets ``memory.enabled`` to a real ``True``."""
    value = _stored_value(settings, ENABLED_KEY, project_id)
    return value if isinstance(value, bool) else DEFAULT_ENABLED


def read_recall_top_k(settings: Any, *, project_id: str | None = None) -> int:
    """Recall row cap; any wrong type or out-of-range value means the default."""
    value = _stored_value(settings, TOP_K_KEY, project_id)
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_TOP_K
    return value if value >= MIN_TOP_K else DEFAULT_TOP_K


def read_recall_max_tokens(settings: Any, *, project_id: str | None = None) -> int:
    """Recall token ceiling; any wrong type or out-of-range value means the default."""
    value = _stored_value(settings, MAX_TOKENS_KEY, project_id)
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_MAX_TOKENS
    return value if value >= MIN_MAX_TOKENS else DEFAULT_MAX_TOKENS


# Short aliases kept beside the long names (SR-5 names both spellings).
read_top_k = read_recall_top_k
read_max_tokens = read_recall_max_tokens

__all__ = [
    "DEFAULT_ENABLED",
    "DEFAULT_MAX_TOKENS",
    "DEFAULT_TOP_K",
    "ENABLED_KEY",
    "MAX_TOKENS_KEY",
    "MEMORY_SETTING_KEYS",
    "MIN_MAX_TOKENS",
    "MIN_TOP_K",
    "TOP_K_KEY",
    "read_enabled",
    "read_max_tokens",
    "read_recall_max_tokens",
    "read_recall_top_k",
    "read_top_k",
]
