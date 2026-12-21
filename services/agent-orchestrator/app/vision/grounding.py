"""Vision grounding guard (M-025 / F-088 / D5).

The model may only answer with a normalized bounding box (``bbox_norm``); the
guard converts its centre to pixels, hit-tests the page, and accepts the one
hit-test element only when its own selector passes ``selector_matches``. A
model-supplied selector is never trusted and raw DOM is never a selector.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable

from app.browser import self_healing as _self_healing

_RAW_HTML_RE = re.compile(r"<[!/]?[a-zA-Z][^>]*>|<!doctype", re.IGNORECASE)


@dataclass(frozen=True)
class BboxNorm:
    """A normalized bounding box in ``[0, 1]``."""

    x: float
    y: float
    w: float
    h: float


@dataclass(frozen=True)
class ElementInfo:
    """One page element reported by the hit-test seam."""

    selector: str
    role: str = ""
    name: str = ""
    bbox_px: tuple[int, int, int, int] | None = None


@dataclass(frozen=True)
class GroundingCandidate:
    """A hit-test element that survived every guard check."""

    selector: str
    role: str
    name: str
    bbox_px: tuple[int, int, int, int] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "selector": self.selector,
            "role": self.role,
            "name": self.name,
            "bbox_px": list(self.bbox_px) if self.bbox_px is not None else None,
        }


@dataclass(frozen=True)
class GuardVerdict:
    """Outcome of one guard evaluation."""

    outcome: str
    reason: str
    candidate: dict[str, Any] | None = None


def parse_bbox_norm(text: Any) -> BboxNorm | None:
    """Parse ``{"bbox_norm": [x, y, w, h]}``; reject anything else."""
    if not isinstance(text, str):
        return None
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    raw = payload.get("bbox_norm")
    if not isinstance(raw, (list, tuple)) or len(raw) != 4:
        return None
    values: list[float] = []
    for item in raw:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        values.append(float(item))
    x, y, w, h = values
    eps = 1e-9
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        return None
    if x > 1 or y > 1 or x + w > 1 + eps or y + h > 1 + eps:
        return None
    return BboxNorm(x=x, y=y, w=w, h=h)


def _normalize_hits(raw: Any) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if isinstance(raw, dict):
        return [raw]
    if isinstance(raw, (list, tuple)):
        return [item for item in raw if isinstance(item, dict)]
    return []


def _looks_like_raw_html(selector: str) -> bool:
    return bool(_RAW_HTML_RE.search(selector))


class GroundingGuard:
    """Bbox -> centre hit-test -> element -> ``selector_matches`` chain."""

    def __init__(
        self,
        hit_test: Callable[[int, int], Any],
        viewport: tuple[int, int] = (300, 200),
    ) -> None:
        self._hit_test = hit_test
        self._viewport = viewport

    def evaluate(
        self,
        response: str,
        *,
        expected_role: str | None = None,
        expected_name: str | None = None,
    ) -> GuardVerdict:
        try:
            bbox = parse_bbox_norm(response)
            if bbox is None:
                return GuardVerdict("REJECTED", "invalid_bbox")
            width, height = self._viewport
            cx = int(round((bbox.x + bbox.w / 2.0) * width))
            cy = int(round((bbox.y + bbox.h / 2.0) * height))
            hits = _normalize_hits(self._hit_test(cx, cy))
            if len(hits) == 0:
                return GuardVerdict("REJECTED", "hit_test_empty")
            if len(hits) > 1:
                return GuardVerdict("REJECTED", "hit_test_ambiguous")
            item = hits[0]
            selector = str(item.get("selector") or "").strip()
            role = str(item.get("role") or "").strip()
            name = str(item.get("name") or "").strip()
            if not selector or _looks_like_raw_html(selector):
                return GuardVerdict("REJECTED", "raw_html_selector")
            bbox_px_raw = item.get("bbox") or item.get("bbox_px")
            bbox_px: tuple[int, int, int, int] | None = None
            if (
                isinstance(bbox_px_raw, (list, tuple))
                and len(bbox_px_raw) == 4
                and all(
                    isinstance(v, int) and not isinstance(v, bool)
                    for v in bbox_px_raw
                )
            ):
                bbox_px = tuple(bbox_px_raw)  # type: ignore[assignment]
            candidate = GroundingCandidate(
                selector=selector, role=role, name=name, bbox_px=bbox_px
            )
            candidate_dict = candidate.as_dict()
            matched = _self_healing.selector_matches(
                candidate_dict, expected_role, expected_name
            )
            if not matched:
                if expected_role is not None and role.strip().lower() != expected_role.strip().lower():
                    reason = "role_mismatch"
                elif expected_name is not None and name.strip().lower() != expected_name.strip().lower():
                    reason = "name_mismatch"
                else:
                    reason = "selector_matches_failed"
                return GuardVerdict("REJECTED", reason)
            return GuardVerdict("RESOLVED", "bbox_hit_selector_matches", candidate_dict)
        except Exception:
            return GuardVerdict("GUARD_ERROR", "guard_exception")


def ground_bbox(
    *,
    reply_text: str,
    viewport: tuple[int, int],
    expected_role: str | None = None,
    expected_name: str | None = None,
    hit_test: Callable[[int, int], Any],
) -> GuardVerdict:
    """Functional seam over :class:`GroundingGuard`."""
    guard = GroundingGuard(hit_test=hit_test, viewport=viewport)
    return guard.evaluate(
        reply_text, expected_role=expected_role, expected_name=expected_name
    )
