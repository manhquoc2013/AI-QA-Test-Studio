"""Outbound tool calls (F-065-AC-7): one seam, masked, child text never forwarded."""
from __future__ import annotations

from typing import Any, Mapping

from app.extensions.mcp.client import McpClientError
from app.security.secret_masker import mask, mask_value

#: A call is bounded by the manifest's own health budget; this is the ceiling.
TOOL_CALL_TIMEOUT_S = 30.0


class UpstreamFailed(Exception):
    """One closed reason for every way a child can fail (security F-4)."""

    reason = "upstream_failed"

    def as_dict(self) -> dict[str, Any]:
        return {"code": "upstream_failed", "reason": self.reason}


def call(client: Any, tool: str, arguments: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """``tools/call`` on one live child; the result is ``mask_value``-cleaned."""
    try:
        result = client.request(
            "tools/call",
            {"name": tool, "arguments": dict(arguments or {})},
            timeout=TOOL_CALL_TIMEOUT_S,
        )
    except McpClientError:
        raise UpstreamFailed() from None
    except Exception:  # a broken pipe is still an upstream failure, never child text
        raise UpstreamFailed() from None
    return mask_value(result if isinstance(result, dict) else {})


def preview(payloads: Any) -> Any:
    """Masked payload preview for ``simulate`` — caller data only, no child frame."""
    return mask_value(payloads if payloads is not None else {})


def masked_text(value: Any) -> str:
    return mask(str(value))
