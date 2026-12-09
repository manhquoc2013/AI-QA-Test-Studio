"""Extension platform package (M-014): manifest, loader, permissions, audit.

Import surface only — the modules stay importable on their own
(``from app.extensions.loader import load_extensions``) so a wave that only needs
the edge validator does not pull the rest in. Wave-2 seams (rules, skills, mcp,
hooks) are imported lazily: they are absent in wave 1 and a missing one must not
break ``import app.extensions``.
"""
from __future__ import annotations

from importlib import import_module
from typing import Any

from .audit import (
    AuditWriteFailed,
    AuditWriterReentered,
    PluginAuditWriter,
)
from .loader import (
    LoadOutcome,
    LoadReport,
    LoadedPlugin,
    Override,
    RejectedPlugin,
    load_extensions,
)
from .manifest import (
    MAX_MANIFEST_BYTES,
    REASON_CODES,
    ManifestInvalid,
    McpManifest,
    PluginEnvelope,
    PluginPermissions,
    RuleManifest,
    SkillManifest,
    manifest_sha256,
    parse_manifest,
)
from .permissions import (
    OpenedFile,
    PermissionDenied,
    PermissionGuard,
    ScopeSpec,
)

__all__ = [
    "AuditWriteFailed",
    "AuditWriterReentered",
    "LoadOutcome",
    "LoadReport",
    "LoadedPlugin",
    "MAX_MANIFEST_BYTES",
    "ManifestInvalid",
    "McpManifest",
    "OpenedFile",
    "Override",
    "PermissionDenied",
    "PermissionGuard",
    "PluginAuditWriter",
    "PluginEnvelope",
    "PluginPermissions",
    "REASON_CODES",
    "RejectedPlugin",
    "RuleManifest",
    "SkillManifest",
    "ScopeSpec",
    "load_extensions",
    "manifest_sha256",
    "parse_manifest",
]

#: Wave-2 modules, resolved on first use (absent modules are not an import error).
_WAVE2 = ("rules", "skills", "mcp", "hooks")


def __getattr__(name: str) -> Any:
    if name in _WAVE2:
        return import_module(f"{__name__}.{name}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
