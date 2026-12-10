"""Stable import path for the M-016 key tuple.

The keys are declared once, in :mod:`app.models.model_keys` (design DR-1); this
module only re-exports them, so the acceptance oracles that import
``app.models.registry.MODEL_SETTING_KEYS`` and the server that passes them into
``create_app`` address the same two ``SettingKey`` objects.
"""
from __future__ import annotations

from app.models.model_keys import BINDINGS_KEY, MODEL_SETTING_KEYS, PROVIDERS_KEY

__all__ = ["BINDINGS_KEY", "MODEL_SETTING_KEYS", "PROVIDERS_KEY"]
