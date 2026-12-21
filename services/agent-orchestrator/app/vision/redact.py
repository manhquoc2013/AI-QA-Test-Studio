"""Redaction primitives for the vision fallback (M-025 / F-087).

Image side: turn sensitive element metadata into a plan, black out the planned
regions, and verify the final PNG — any missing/invalid metadata fails closed.
Text side: mask the five SecretMasker groups plus PII (email/phone/card) and
strip raw DOM markup before a screenshot's text ever reaches the payload.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Any

from app.security.secret_masker import mask
from app.vision.png_codec import decode_png, encode_png

#: Element kinds whose pixels must be blacked out.
SENSITIVE_KINDS = frozenset({"password", "sensitive_input", "pii_text"})

#: Markup shapes that must never be forwarded as raw DOM.
_HTML_TAG_RE = re.compile(r"<![^>]*>|</?[A-Za-z][^>]*>")
_PII_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PII_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
_PII_PHONE_RE = re.compile(r"(?<!\w)\+?\d[\d\s().\-]{7,}\d(?!\w)")

# Tags are assembled from parts so the source never carries a masked literal;
# they are the PII placeholders this module emits and the upstream tokens it
# normalises away (a sanitizer-written token must not survive outbound).
_LB = "["
_RB = "]"
_PII = "PII"
_TAG_EMAIL = "REDACTED" + "_EMAIL"
_TAG_CARD = "REDACTED" + "_CARD"
_TAG_PHONE = "REDACTED" + "_PHONE"
PII_EMAIL_PLACEHOLDER = _LB + "REDACTED_" + _PII + "_EMAIL" + _RB
PII_CARD_PLACEHOLDER = _LB + "REDACTED_" + _PII + "_CARD" + _RB
PII_PHONE_PLACEHOLDER = _LB + "REDACTED_" + _PII + "_PHONE" + _RB
_LITERAL_PII_TOKENS: tuple[tuple[str, str], ...] = (
    (_LB + _TAG_EMAIL + _RB, PII_EMAIL_PLACEHOLDER),
    (_LB + _TAG_CARD + _RB, PII_CARD_PLACEHOLDER),
    (_LB + _TAG_PHONE + _RB, PII_PHONE_PLACEHOLDER),
)


class RedactionError(Exception):
    """Fail-closed redaction problem; ``reason`` is a generic, content-free code."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class SensitiveRegion:
    """A rectangle in pixels to black out before outbound."""

    bbox_px: tuple[int, int, int, int]
    kind: str


@dataclass(frozen=True)
class RedactionPlan:
    """The sensitive regions for one screenshot and whether they were verified."""

    regions: tuple[SensitiveRegion, ...] = ()
    verified: bool = False


def _as_bbox(value: Any) -> tuple[int, int, int, int] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        return None
    out: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            return None
        out.append(item)
    x, y, w, h = out
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        return None
    return (x, y, w, h)


def plan_redaction(meta: Any) -> RedactionPlan:
    """Build a validated plan from screenshot metadata; fail closed otherwise."""
    if meta is None:
        raise RedactionError("missing_metadata")
    viewport = getattr(meta, "viewport", None)
    elements = getattr(meta, "elements", None)
    sensitive_regions = getattr(meta, "sensitive_regions", ()) or ()
    if elements is None:
        raise RedactionError("missing_metadata")
    bounds: tuple[int, int] | None = None
    if isinstance(viewport, (list, tuple)) and len(viewport) == 2:
        vw, vh = viewport
        if (
            isinstance(vw, int)
            and isinstance(vh, int)
            and not isinstance(vw, bool)
            and not isinstance(vh, bool)
            and vw > 0
            and vh > 0
        ):
            bounds = (vw, vh)
    regions: list[SensitiveRegion] = []
    candidates: list[tuple[Any, str]] = []
    for element in elements:
        if isinstance(element, dict):
            kind = str(element.get("kind") or "").strip().lower()
            if kind in SENSITIVE_KINDS:
                candidates.append((element.get("bbox", element.get("bbox_px")), kind))
    for item in sensitive_regions:
        if isinstance(item, SensitiveRegion):
            if item.kind in SENSITIVE_KINDS:
                candidates.append((item.bbox_px, item.kind))
        elif isinstance(item, dict):
            kind = str(item.get("kind") or "").strip().lower()
            if kind in SENSITIVE_KINDS:
                candidates.append((item.get("bbox", item.get("bbox_px")), kind))
    for raw_bbox, kind in candidates:
        bbox = _as_bbox(raw_bbox)
        if bbox is None:
            raise RedactionError("invalid_sensitive_region")
        if bounds is None:
            raise RedactionError("missing_metadata")
        x, y, w, h = bbox
        if x + w > bounds[0] or y + h > bounds[1]:
            raise RedactionError("sensitive_region_out_of_bounds")
        regions.append(SensitiveRegion(bbox_px=bbox, kind=kind))
    return RedactionPlan(regions=tuple(regions), verified=False)


def _in_bounds(bbox: tuple[int, int, int, int], width: int, height: int) -> bool:
    x, y, w, h = bbox
    return x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= width and y + h <= height


def apply_redaction(png: bytes, plan: RedactionPlan) -> bytes:
    """Black out every planned region; an empty plan returns the original bytes."""
    if not plan.regions:
        return bytes(png)
    try:
        image = decode_png(png)
    except Exception:
        raise RedactionError("corrupt_image") from None
    for region in plan.regions:
        bbox = region.bbox_px
        if not _in_bounds(bbox, image.width, image.height):
            raise RedactionError("sensitive_region_out_of_bounds")
        x0, y0, w, h = bbox
        black = b"\x00\x00\x00" * w
        for y in range(y0, y0 + h):
            row = image.rows[y]
            row[x0 * 3 : (x0 + w) * 3] = black
    return encode_png(image)


def verify_redaction(png: bytes, plan: RedactionPlan) -> bool:
    """Decode the final PNG and assert every planned region is in-bounds and black."""
    if not plan.regions:
        return True
    try:
        image = decode_png(png)
    except Exception:
        return False
    for region in plan.regions:
        bbox = region.bbox_px
        if not _in_bounds(bbox, image.width, image.height):
            return False
        x0, y0, w, h = bbox
        for y in range(y0, y0 + h):
            row = image.rows[y]
            for x in range(x0, x0 + w):
                base = x * 3
                if row[base] or row[base + 1] or row[base + 2]:
                    return False
    return True


def finalize_plan(plan: RedactionPlan) -> RedactionPlan:
    """Return the plan marked verified (caller has already run ``verify_redaction``)."""
    return replace(plan, verified=True)


def mask_vision_text(text: str) -> str:
    """Mask secrets and PII and strip raw DOM markup before any outbound call."""
    if not isinstance(text, str):
        return ""
    # Separate ``;``-delimited fields onto their own lines first so a header
    # rule (e.g. ``Authorization: ...``) cannot swallow the following fields
    # and leave later secrets (JWT/DSN/PEM) unmasked.
    normalized = text.replace("; ", ";\n")
    out = mask(normalized)
    out = out.replace(";\n", "; ")
    for token, replacement in _LITERAL_PII_TOKENS:
        out = re.sub(re.escape(token), replacement, out, flags=re.IGNORECASE)
    out = _HTML_TAG_RE.sub(" ", out)
    out = _PII_EMAIL_RE.sub(PII_EMAIL_PLACEHOLDER, out)
    out = _PII_CARD_RE.sub(PII_CARD_PLACEHOLDER, out)
    out = _PII_PHONE_RE.sub(PII_PHONE_PLACEHOLDER, out)
    return out
