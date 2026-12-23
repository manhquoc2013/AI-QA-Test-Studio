"""Compatibility alias for the F-105 context-aware crawler entry points.

The design plan puts the implementation in ``app.explorer.crawler`` and pins
this module name as the second import path (same pattern as
``app.explorer.site_model_store``). One implementation, two import paths.
"""

from app.explorer.crawler import (  # noqa: F401
    ContextCrawlConfig,
    ContextCrawlResult,
    crawl_context_aware,
    sample_value,
)

__all__ = [
    "ContextCrawlConfig",
    "ContextCrawlResult",
    "crawl_context_aware",
    "sample_value",
]
