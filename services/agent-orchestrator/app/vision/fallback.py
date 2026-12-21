"""Vision fallback orchestrator (M-025 / D6): the single F-086+F-087+F-088 seam.

``run_vision_fallback`` never raises into the caller, writes at most one
``vision_traces`` row per entered attempt, and returns a RESOLVED candidate
only after its trace row commits. A RESOLVED locator lives only in memory and
is never persisted: no ``healing_patches``, no diff, no source change.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable

from app.vision.capture import CaptureError, VisionCapturePipeline
from app.vision.grounding import GroundingGuard
from app.vision.outcomes import VISION_DISABLED
from app.vision.policy import (
    ModelBinding,
    VisionPolicy,
    VisionTraceStore,
    default_binding_resolver,
)
from app.vision.redact import mask_vision_text

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class VisionRequest:
    """Everything one vision fallback attempt needs, supplied by the caller."""

    project_id: str
    run_id: str
    case_id: str
    step_no: int
    capture: Any = None
    elements: tuple[Any, ...] = ()
    text: str = ""
    system: str = ""
    viewport: tuple[int, int] = (300, 200)
    expected_role: str | None = None
    expected_name: str | None = None
    hit_test: Any = None
    client: Any = None
    provider: str = "stub"
    model: str = "vision-model"
    compressor: Any = None
    budget_gate: Any = None


@dataclass(frozen=True)
class VisionFallbackResult:
    """The observable result of one attempt (never raises, never a patch)."""

    outcome: str
    reason: str = ""
    candidate: dict[str, Any] | None = None
    selector: str | None = None
    payload: Any = None
    image_hash: str | None = None
    redacted: bool = False
    trace_id: str | None = None
    provider: str | None = None
    model: str | None = None
    unified_diff: None = None
    confidence: None = None
    a11y_path: str = "unchanged"


@dataclass(frozen=True)
class LocatorResolution:
    """Which arm produced the locator the run should use."""

    source: str
    selector: str | None
    candidate: dict[str, Any] | None = None


def resolve_locator(
    a11y_matches: Any, vision: Callable[[], Any] | None = None
) -> LocatorResolution:
    """Unique a11y match wins; 0 or >1 matches fall through to vision once."""
    matches = list(a11y_matches or ())
    if len(matches) == 1:
        match = matches[0]
        if isinstance(match, dict):
            return LocatorResolution(
                source="a11y",
                selector=match.get("selector"),
                candidate=dict(match),
            )
        return LocatorResolution(
            source="a11y",
            selector=getattr(match, "selector", None),
            candidate=None,
        )
    if vision is not None:
        try:
            result = vision()
        except Exception:
            result = None
        outcome = str(getattr(result, "outcome", "") or "")
        candidate = getattr(result, "candidate", None)
        if outcome == "RESOLVED" and isinstance(candidate, dict) and candidate.get("selector"):
            return LocatorResolution(
                source="vision",
                selector=str(candidate.get("selector")),
                candidate=candidate,
            )
    return LocatorResolution(source="none", selector=None, candidate=None)


def _safe_insert(
    trace: VisionTraceStore,
    *,
    project_id: str | None,
    run_id: str | None,
    case_id: str | None,
    step_no: int | None,
    provider: str | None,
    model: str | None,
    image_hash: str | None,
    redacted: int,
    outcome: str,
    reason: str | None,
) -> str | None:
    row = VisionTraceStore._row(
        project_id=project_id,
        run_id=run_id,
        case_id=case_id,
        step_no=step_no,
        provider=provider,
        model=model,
        image_hash=image_hash,
        redacted=redacted,
        outcome=outcome,
        reason=reason,
    )
    try:
        trace.insert(row)
    except Exception:
        return None
    return row.id


def run_vision_fallback(
    connection: Any,
    settings: Any,
    *,
    project_id: str = "",
    run_id: str = "",
    case_id: str = "",
    step_no: int = 1,
    capture: Any = None,
    elements: Any = (),
    text: str = "",
    system: str = "",
    client: Any = None,
    provider: str = "stub",
    model: str = "vision-model",
    hit_test: Any = None,
    viewport: tuple[int, int] = (300, 200),
    expected_role: str | None = None,
    expected_name: str | None = None,
    compressor: Any = None,
    budget_gate: Any = None,
    binding_resolver: Callable[[str], ModelBinding | None] | None = None,
) -> VisionFallbackResult:
    """Run one vision attempt; every failure becomes a typed outcome and one row."""
    trace = VisionTraceStore(connection)
    try:
        policy = VisionPolicy(connection, settings, binding_resolver=binding_resolver)
        decision = policy.evaluate(
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            step_no=step_no,
        )
        if not decision.allowed:
            return VisionFallbackResult(
                outcome=decision.code,
                reason=decision.reason,
                redacted=False,
                provider=decision.provider,
                model=decision.model,
            )
        used_provider = decision.provider or provider
        used_model = decision.model or model
        resolved_settings = decision.settings
        if resolved_settings is None:
            return VisionFallbackResult(
                outcome="GUARD_ERROR",
                reason="settings_missing",
                redacted=False,
                provider=used_provider,
                model=used_model,
            )

        # 1. Capture → redact → verify → byte cap (in memory only).
        try:
            image = VisionCapturePipeline(
                capture,
                viewport=viewport,
                elements=elements,
                text=text,
            ).capture_redacted(max_image_bytes=resolved_settings.max_image_bytes)
        except CaptureError as exc:
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=None,
                redacted=0,
                outcome=exc.outcome,
                reason=exc.reason,
            )
            return VisionFallbackResult(
                outcome=exc.outcome,
                reason=exc.reason,
                redacted=False,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )

        # 2. Mask text first, then optional lossless compression (ADR-020 order).
        masked_text = mask_vision_text(text)
        if compressor is not None:
            try:
                compressed = compressor(masked_text)
                if isinstance(compressed, str):
                    masked_text = compressed
            except Exception:
                # Compression is an optimization: failure keeps the masked text.
                pass

        # 3. Build the OpenAI-style multimodal payload.
        from app.llm.adapter import LLMTimeoutError, build_vision_messages

        try:
            payload = build_vision_messages(
                text=masked_text,
                image=image.data,
                system=system,
                mime=image.mime,
            )
        except Exception:
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="GUARD_ERROR",
                reason="payload_build_failed",
            )
            return VisionFallbackResult(
                outcome="GUARD_ERROR",
                reason="payload_build_failed",
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )

        # 4. Optional pre-call budget gate sees the exact payload.
        if budget_gate is not None:
            try:
                gate_open = bool(budget_gate(payload))
            except Exception:
                gate_open = False
            if not gate_open:
                trace_id = _safe_insert(
                    trace,
                    project_id=project_id,
                    run_id=run_id,
                    case_id=case_id,
                    step_no=step_no,
                    provider=used_provider,
                    model=used_model,
                    image_hash=None,
                    redacted=1,
                    outcome="BUDGET_EXHAUSTED",
                    reason="pre_call_budget_gate",
                )
                return VisionFallbackResult(
                    outcome="BUDGET_EXHAUSTED",
                    reason="pre_call_budget_gate",
                    redacted=True,
                    trace_id=trace_id,
                    provider=used_provider,
                    model=used_model,
                )

        # 5. Adapter call (no retry storm; one call per authorized attempt).
        if client is None:
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="ADAPTER_ERROR",
                reason="adapter_missing",
            )
            return VisionFallbackResult(
                outcome="ADAPTER_ERROR",
                reason="adapter_missing",
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )
        try:
            reply = client.chat(messages=payload, model=used_model, tools=[])
        except Exception as exc:
            reason = "timeout" if isinstance(exc, LLMTimeoutError) else "adapter_error"
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="ADAPTER_ERROR",
                reason=reason,
            )
            return VisionFallbackResult(
                outcome="ADAPTER_ERROR",
                reason=reason,
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )

        # 6. Guard: bbox -> hit-test -> element -> selector_matches.
        if hit_test is None:
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="GUARD_ERROR",
                reason="hit_test_missing",
            )
            return VisionFallbackResult(
                outcome="GUARD_ERROR",
                reason="hit_test_missing",
                payload=payload,
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )
        try:
            verdict = GroundingGuard(hit_test=hit_test, viewport=viewport).evaluate(
                getattr(reply, "content", "") or "",
                expected_role=expected_role,
                expected_name=expected_name,
            )
        except Exception:
            verdict = None

        if verdict is None or verdict.outcome == "GUARD_ERROR":
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="GUARD_ERROR",
                reason="guard_exception",
            )
            return VisionFallbackResult(
                outcome="GUARD_ERROR",
                reason="guard_exception",
                payload=payload,
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )

        if verdict.outcome == "RESOLVED":
            trace_id = _safe_insert(
                trace,
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=used_provider,
                model=used_model,
                image_hash=image.sha256,
                redacted=1,
                outcome="RESOLVED",
                reason=verdict.reason,
            )
            if trace_id is None:
                # Insert failure discards the candidate: a11y path unchanged.
                return VisionFallbackResult(
                    outcome="GUARD_ERROR",
                    reason="trace_insert_failed",
                    payload=payload,
                    image_hash=image.sha256,
                    redacted=True,
                    provider=used_provider,
                    model=used_model,
                )
            candidate = dict(verdict.candidate or {})
            return VisionFallbackResult(
                outcome="RESOLVED",
                reason=verdict.reason,
                candidate=candidate,
                selector=candidate.get("selector"),
                payload=payload,
                image_hash=image.sha256,
                redacted=True,
                trace_id=trace_id,
                provider=used_provider,
                model=used_model,
            )

        trace_id = _safe_insert(
            trace,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            step_no=step_no,
            provider=used_provider,
            model=used_model,
            image_hash=image.sha256,
            redacted=1,
            outcome="REJECTED",
            reason=verdict.reason,
        )
        return VisionFallbackResult(
            outcome="REJECTED",
            reason=verdict.reason,
            payload=payload,
            image_hash=image.sha256,
            redacted=True,
            trace_id=trace_id,
            provider=used_provider,
            model=used_model,
        )
    except Exception:
        logger.exception(
            "vision_fallback.unexpected",
            extra={
                "event": "vision_fallback.unexpected",
                "project_id": project_id,
                "run_id": run_id,
                "case_id": case_id,
                "step_no": step_no,
            },
        )
        trace_id = _safe_insert(
            trace,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            step_no=step_no,
            provider=provider,
            model=model,
            image_hash=None,
            redacted=0,
            outcome="GUARD_ERROR",
            reason="unexpected_error",
        )
        return VisionFallbackResult(
            outcome="GUARD_ERROR",
            reason="unexpected_error",
            trace_id=trace_id,
            provider=provider,
            model=model,
        )


class VisionFallback:
    """Stateful composition over D1-D5; locators live in memory only."""

    def __init__(
        self,
        client: Any = None,
        settings_store: Any = None,
        conn: Any = None,
        capture_seam: Any = None,
        hit_test: Any = None,
        binding_resolver: Callable[[str], ModelBinding | None] | None = None,
    ) -> None:
        self._client = client
        self._settings_store = settings_store
        self._conn = conn
        self._capture_seam = capture_seam
        self._hit_test = hit_test
        self._binding_resolver = binding_resolver or default_binding_resolver
        self._locators: dict[tuple[str, str, int], dict[str, Any]] = {}

    def on_a11y_failure(self, request: VisionRequest) -> VisionFallbackResult:
        result = run_vision_fallback(
            self._conn,
            self._settings_store,
            project_id=request.project_id,
            run_id=request.run_id,
            case_id=request.case_id,
            step_no=request.step_no,
            capture=request.capture if request.capture is not None else self._capture_seam,
            elements=request.elements,
            text=request.text,
            system=request.system,
            client=request.client if request.client is not None else self._client,
            provider=request.provider,
            model=request.model,
            hit_test=request.hit_test if request.hit_test is not None else self._hit_test,
            viewport=request.viewport,
            expected_role=request.expected_role,
            expected_name=request.expected_name,
            compressor=request.compressor,
            budget_gate=request.budget_gate,
            binding_resolver=self._binding_resolver,
        )
        if result.outcome == "RESOLVED" and isinstance(result.candidate, dict):
            self._locators[(request.run_id, request.case_id, request.step_no)] = dict(
                result.candidate
            )
        return result

    def locator_for(
        self, run_id: str, case_id: str, step_no: int
    ) -> dict[str, Any] | None:
        found = self._locators.get((run_id, case_id, step_no))
        return dict(found) if isinstance(found, dict) else None

    def end_run(self, run_id: str) -> None:
        for key in [k for k in self._locators if k[0] == run_id]:
            self._locators.pop(key, None)


__all__ = [
    "VISION_DISABLED",
    "LocatorResolution",
    "VisionFallback",
    "VisionFallbackResult",
    "VisionRequest",
    "resolve_locator",
    "run_vision_fallback",
]
