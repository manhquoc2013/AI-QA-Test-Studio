"""Compatibility alias for ``app.explorer.store`` (M-010 / F-035).

The design plan names the module ``app.explorer.store``; the QA wave-1 oracle
pins ``app.explorer.site_model_store``. One implementation, two import paths.
"""

from app.explorer.store import (  # noqa: F401
    SITE_MODEL_SCHEMA_VERSION,
    SchemaVersionError,
    SiteModelStore,
)

__all__ = ["SITE_MODEL_SCHEMA_VERSION", "SchemaVersionError", "SiteModelStore"]
