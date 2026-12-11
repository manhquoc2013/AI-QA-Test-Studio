"""M-016 model-connection settings keys (F-057-AC-1, design DR-1).

Two keys, both plain: a credential is a *ref* inside the record and is validated
per element by :mod:`app.models.providers`, so the catalog never hands a secret
value to ``mask_ref`` and the store never holds a literal.

``DEFAULT_SETTING_KEYS`` stays empty (a bare ``create_app()`` is unchanged); the
process entry point passes this tuple into ``create_app(settings_keys=...)``.
"""
from __future__ import annotations

from app.settings.registry import SettingKey

PROVIDERS_KEY = "models.providers"
BINDINGS_KEY = "models.bindings"

#: F-057 (provider records) and F-059 (role -> model bindings, one whole map).
MODEL_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=PROVIDERS_KEY,
        type="list",
        default=[],
        description="Configured model providers; one masked provider record per item.",
    ),
    SettingKey(
        key=BINDINGS_KEY,
        type="object",
        default={},
        description="Role -> binding map for the five agent roles (F-059).",
    ),
)
