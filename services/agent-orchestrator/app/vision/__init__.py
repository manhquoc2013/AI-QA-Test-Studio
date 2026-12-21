"""M-025 vision locator fallback package (F-086, F-087, F-088).

One public surface: the closed outcomes, the six vision settings keys, the
policy/budget/circuit gate, the redacted capture pipeline, the grounding guard
and the ``run_vision_fallback`` orchestrator.
"""
from __future__ import annotations

from app.vision.capture import (
    CaptureError,
    CapturedImage,
    CaptureSeam,
    HitTestSeam,
    RawCapture,
    ScreenMeta,
    VisionCapturePipeline,
    capture_redacted,
)
from app.vision.fallback import (
    LocatorResolution,
    VisionFallback,
    VisionFallbackResult,
    VisionRequest,
    resolve_locator,
    run_vision_fallback,
)
from app.vision.grounding import (
    BboxNorm,
    ElementInfo,
    GroundingCandidate,
    GroundingGuard,
    GuardVerdict,
    ground_bbox,
    parse_bbox_norm,
)
from app.vision.outcomes import (
    CALL_OUTCOMES,
    FAILURE_OUTCOMES,
    OUTCOMES,
    REFUSAL_OUTCOMES,
    RESET_OUTCOMES,
    VISION_DISABLED,
    VisionOutcome,
    VisionTraceRow,
)
from app.vision.png_codec import (
    ImagePixels,
    PngError,
    decode_png,
    downscale_nearest,
    encode_png,
)
from app.vision.policy import (
    ModelBinding,
    PolicyDecision,
    VisionPolicy,
    VisionPolicyGate,
    VisionTraceStore,
    default_binding_resolver,
)
from app.vision.redact import (
    PII_CARD_PLACEHOLDER,
    PII_EMAIL_PLACEHOLDER,
    PII_PHONE_PLACEHOLDER,
    RedactionError,
    RedactionPlan,
    SensitiveRegion,
    apply_redaction,
    mask_vision_text,
    plan_redaction,
    verify_redaction,
)
from app.vision.settings import (
    VISION_SETTING_KEYS,
    VisionSettings,
    read_vision_settings,
)

__all__ = [
    "CALL_OUTCOMES",
    "FAILURE_OUTCOMES",
    "OUTCOMES",
    "REFUSAL_OUTCOMES",
    "RESET_OUTCOMES",
    "VISION_DISABLED",
    "VISION_SETTING_KEYS",
    "BboxNorm",
    "CaptureError",
    "CapturedImage",
    "CaptureSeam",
    "ElementInfo",
    "GroundingCandidate",
    "GroundingGuard",
    "GuardVerdict",
    "HitTestSeam",
    "ImagePixels",
    "LocatorResolution",
    "ModelBinding",
    "PII_CARD_PLACEHOLDER",
    "PII_EMAIL_PLACEHOLDER",
    "PII_PHONE_PLACEHOLDER",
    "PngError",
    "PolicyDecision",
    "RawCapture",
    "RedactionError",
    "RedactionPlan",
    "ScreenMeta",
    "SensitiveRegion",
    "VisionCapturePipeline",
    "VisionFallback",
    "VisionFallbackResult",
    "VisionOutcome",
    "VisionPolicy",
    "VisionPolicyGate",
    "VisionRequest",
    "VisionSettings",
    "VisionTraceRow",
    "VisionTraceStore",
    "apply_redaction",
    "capture_redacted",
    "decode_png",
    "default_binding_resolver",
    "downscale_nearest",
    "encode_png",
    "ground_bbox",
    "mask_vision_text",
    "parse_bbox_norm",
    "plan_redaction",
    "read_vision_settings",
    "resolve_locator",
    "run_vision_fallback",
    "verify_redaction",
]
