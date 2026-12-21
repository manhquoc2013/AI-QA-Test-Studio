"""Redacted capture pipeline (M-025 / F-087 / D3).

``VisionCapturePipeline`` turns a screenshot seam into a verified, byte-capped,
redacted PNG. Any decode/redaction/verify failure raises ``CaptureError`` with a
closed outcome so the caller records exactly one refusal/failure row.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Protocol, Sequence

from app.vision.png_codec import (
    DEFAULT_DOWNSCALE_FACTOR,
    PngError,
    decode_png,
    downscale_nearest,
    encode_png,
)
from app.vision.redact import (
    RedactionError,
    apply_redaction,
    finalize_plan,
    plan_redaction,
    verify_redaction,
)


@dataclass(frozen=True)
class ScreenMeta:
    """Metadata the capture seam attaches to a screenshot."""

    viewport: tuple[int, int]
    elements: tuple[Any, ...] = ()
    sensitive_regions: tuple[Any, ...] = ()


@dataclass(frozen=True)
class RawCapture:
    """Raw PNG bytes plus the element metadata needed to redact them."""

    png: bytes
    meta: ScreenMeta | None


class CaptureSeam(Protocol):
    def capture(self, viewport: tuple[int, int]) -> RawCapture: ...


class HitTestSeam(Protocol):
    def hit_test(self, x: int, y: int) -> Sequence[Any]: ...


@dataclass(frozen=True)
class CapturedImage:
    """A verified, redacted, byte-capped PNG ready for the outbound payload."""

    data: bytes
    mime: str
    width: int
    height: int
    sha256: str
    redacted: bool = True

    @property
    def png(self) -> bytes:
        return self.data


class CaptureError(Exception):
    """Closed capture failure: ``outcome`` is CAPTURE_FAILED/REDACTION_FAILED/IMAGE_TOO_LARGE."""

    def __init__(self, outcome: str, reason: str) -> None:
        self.outcome = outcome
        self.reason = reason
        super().__init__(reason)


class VisionCapturePipeline:
    """Capture -> decode -> redact -> verify -> cap, all in memory."""

    def __init__(
        self,
        seam: Any,
        *,
        viewport: tuple[int, int] = (0, 0),
        elements: Sequence[Any] = (),
        text: str = "",
    ) -> None:
        self._seam = seam
        self._viewport = (int(viewport[0]), int(viewport[1])) if viewport else (0, 0)
        self._elements = tuple(elements)
        self._text = text

    def _invoke(self) -> tuple[bytes, ScreenMeta | None]:
        seam = self._seam
        if isinstance(seam, (bytes, bytearray, memoryview, RawCapture)):
            raw = seam
        elif callable(seam):
            raw = seam()
        elif hasattr(seam, "capture"):
            raw = seam.capture(self._viewport)
        else:
            raise CaptureError("CAPTURE_FAILED", "capture_failed")
        if isinstance(raw, RawCapture):
            return raw.png, raw.meta
        if isinstance(raw, (bytes, bytearray, memoryview)):
            meta = ScreenMeta(viewport=self._viewport, elements=self._elements)
            return bytes(raw), meta
        raise CaptureError("CAPTURE_FAILED", "capture_failed")

    def capture_redacted(self, max_image_bytes: int = 262144) -> CapturedImage:
        try:
            png, meta = self._invoke()
        except CaptureError:
            raise
        except Exception:
            raise CaptureError("CAPTURE_FAILED", "capture_failed") from None
        if not isinstance(png, (bytes, bytearray, memoryview)):
            raise CaptureError("CAPTURE_FAILED", "capture_failed")
        png_bytes = bytes(png)
        if meta is None:
            raise CaptureError("REDACTION_FAILED", "missing_metadata")
        try:
            image = decode_png(png_bytes)
        except PngError as exc:
            raise CaptureError(exc.outcome, exc.reason) from None
        try:
            plan = plan_redaction(meta)
            data = apply_redaction(png_bytes, plan) if plan.regions else png_bytes
            if not verify_redaction(data, plan):
                raise RedactionError("redaction_unverified")
            plan = finalize_plan(plan)
        except RedactionError as exc:
            raise CaptureError("REDACTION_FAILED", exc.reason) from None
        except PngError as exc:
            raise CaptureError("CAPTURE_FAILED", exc.reason) from None
        if data is not png_bytes:
            try:
                image = decode_png(data)
            except PngError as exc:
                raise CaptureError("REDACTION_FAILED", exc.reason) from None
        cap = int(max_image_bytes) if isinstance(max_image_bytes, int) else 262144
        while len(data) > cap:
            smaller = downscale_nearest(image, DEFAULT_DOWNSCALE_FACTOR)
            if smaller.width == image.width and smaller.height == image.height:
                raise CaptureError("IMAGE_TOO_LARGE", "image_too_large")
            data = encode_png(smaller)
            image = smaller
        return CapturedImage(
            data=data,
            mime="image/png",
            width=image.width,
            height=image.height,
            sha256=hashlib.sha256(data).hexdigest(),
            redacted=True,
        )


def capture_redacted(
    capture: Any,
    *,
    elements: Sequence[Any] = (),
    text: str = "",
    max_image_bytes: int = 262144,
    viewport: tuple[int, int] = (300, 200),
) -> CapturedImage:
    """Module-level seam used by callers and the acceptance oracles."""
    pipeline = VisionCapturePipeline(
        capture, viewport=viewport, elements=elements, text=text
    )
    return pipeline.capture_redacted(max_image_bytes=max_image_bytes)
