"""Evaluation settings surface (M-030 / F-127): one opt-in bool key.

``evaluation.cross_model.enabled`` ships in ``SHIPPED_SETTING_KEYS`` with
``default=False``, non-secret and not restart-bound: the cross-model route
reads it through the M-015 ladder (project › workspace › global) on every
call and fails closed to ``disabled`` when the key is absent or unreadable
(AC-18). It stays out of ``DEFAULT_SETTING_KEYS`` so every other module's
suite still boots with an empty catalog.
"""
from __future__ import annotations

from typing import Any

from app.settings.registry import CROSS_MODEL_EVALUATION_SETTING_KEY, SettingKey
from app.settings.resolve import normalize_workspace_id

CROSS_MODEL_ENABLED_KEY = "evaluation.cross_model.enabled"

EVALUATION_SETTING_KEYS: tuple[SettingKey, ...] = (CROSS_MODEL_EVALUATION_SETTING_KEY,)

__all__ = [
    "CROSS_MODEL_ENABLED_KEY",
    "EVALUATION_SETTING_KEYS",
    "read_cross_model_enabled",
]


def read_cross_model_enabled(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> bool:
    """Resolve the opt-in flag at the deepest readable layer; absent = ``False``.

    Each ladder layer is probed with ``settings.resolve`` and only the layer
    that actually holds a stored value (``source["scope"] == scope``) decides;
    the catalog default and any read fault fall through, so a bare app or a
    missing row reads as disabled without raising.
    """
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
                key=CROSS_MODEL_ENABLED_KEY, scope=scope, scope_id=scope_id
            )
        except Exception:
            continue
        source = getattr(resolved, "source", None)
        if not isinstance(source, dict) or source.get("scope") != scope:
            continue
        return bool(getattr(resolved, "value", False))
    return False
