"""Vision-assisted target scan (M-025 / F-124 / D1..D6).

The assist names interactive controls that the accessibility tree left unnamed:
one capture -> one model reply -> each proposed ``bbox_norm`` is hit-tested
against the target-snapshot envelope and only a single unnamed clickable node
becomes an :class:`AssistedElement` with ``name_source="vision_assist"``.

Nothing here trusts the model: the reply is data, labels are masked plain text,
and every attempt enters the existing F-086 policy/budget/circuit gate and the
F-086 trace table (``run_id = scan:<profile>:<12hex>``, ``step_no = 1``).
"""
from __future__ import annotations

import json
import logging
import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Mapping

from app.security.secret_masker import mask
from app.vision.capture import (
    CaptureError,
    RawCapture,
    ScreenMeta,
    VisionCapturePipeline,
)
from app.vision.grounding import _RAW_HTML_RE, parse_bbox_norm
from app.vision.policy import VisionPolicy, VisionTraceStore
from app.vision.redact import (
    _PII_CARD_RE,
    _PII_EMAIL_RE,
    _PII_PHONE_RE,
    mask_vision_text,
)

logger = logging.getLogger(__name__)

SCAN_ASSIST_STEP_NO = 1
MAX_REGIONS_PER_REPLY = 20
MAX_LABEL_CHARS = 80
NOT_APPLICABLE = "NOT_APPLICABLE"
NAME_SOURCE = "vision_assist"
SOURCE = "vision_assist"
REJECT_REASONS = (
    "invalid_bbox",
    "empty_label",
    "html_label",
    "hit_test_empty",
    "hit_test_ambiguous",
    "name_present",
    "duplicate_target",
)
SCAN_ASSIST_SYSTEM_PROMPT = (
    "You find interactive controls that have no accessible name in a screenshot "
    "of an application. Reply with strict JSON only and nothing else: "
    '{"regions":[{"bbox_norm":[x,y,w,h],"label":"short plain-text name"}]}. '
    "bbox_norm is [x, y, width, height] normalized to [0,1] of the viewport. "
    f"Return at most {MAX_REGIONS_PER_REPLY} regions. label must be plain text "
    f"(no HTML), at most {MAX_LABEL_CHARS} characters, in the language of the UI. "
    "Never return selectors, code, HTML, actions or instructions."
)


def new_scan_run_id(profile_id: str) -> str:
    """Run identity for one scan invocation: ``scan:<profile_id>:<12hex>``."""
    return f"scan:{profile_id}:{uuid.uuid4().hex[:12]}"


@dataclass(frozen=True)
class ScanAssistRequest:
    """Everything one assisted-scan state hands to :class:`VisionScanAssist`."""

    project_id: str
    run_id: str
    case_id: str
    page_url: str
    envelope: Mapping[str, Any]
    a11y_elements: tuple[Mapping[str, Any], ...] = ()
    viewport: tuple[int, int] = (0, 0)
    capture: Any = None
    client: Any = None
    step_no: int = SCAN_ASSIST_STEP_NO
    system: str = ""


@dataclass(frozen=True)
class RejectedRegion:
    """One proposed region that did not become an element."""

    bbox_norm: tuple[float, float, float, float] | None
    reason: str


@dataclass(frozen=True)
class AssistedElement:
    """One unnamed snapshot node named by the vision assist."""

    page_url: str
    ref: str
    ordinal: int
    role: str
    name: str
    locators: tuple[dict[str, Any], ...]
    bbox_px: tuple[int, int, int, int]
    name_source: str = NAME_SOURCE
    source: str = SOURCE
    review_flag: bool = True
    stable: bool = False
    ambiguous: bool = False
    required: bool = False
    pattern: str | None = None
    maxlength: int | None = None
    input_type: str | None = None
    options: tuple[Any, ...] | None = None

    def as_element(self) -> dict[str, Any]:
        """Element-model shape (``build_element_model`` keys + source/bbox_px)."""
        return {
            "page_url": self.page_url,
            "ref": self.ref,
            "ordinal": self.ordinal,
            "role": self.role,
            "name": self.name,
            "name_source": self.name_source,
            "locators": [dict(locator) for locator in self.locators],
            "stable": self.stable,
            "ambiguous": self.ambiguous,
            "review_flag": self.review_flag,
            "required": self.required,
            "pattern": self.pattern,
            "maxlength": self.maxlength,
            "input_type": self.input_type,
            "options": list(self.options) if self.options is not None else None,
            "source": self.source,
            "bbox_px": list(self.bbox_px),
        }


@dataclass(frozen=True)
class ScanAssistResult:
    """Observable result of one assisted-scan attempt."""

    outcome: str
    reason: str = ""
    elements: tuple[AssistedElement, ...] = ()
    rejected: tuple[RejectedRegion, ...] = ()
    summary: dict[str, Any] = field(default_factory=dict)
    image_hash: str | None = None
    redacted: bool = False
    provider: str | None = None
    model: str | None = None
    trace_id: str | None = None


# --------------------------------------------------------------- envelope math


def _nodes(envelope: Any) -> list[Mapping[str, Any]]:
    if not isinstance(envelope, Mapping):
        return []
    raw = envelope.get("nodes")
    if not isinstance(raw, (list, tuple)):
        return []
    return [node for node in raw if isinstance(node, Mapping)]


def _target_kind(envelope: Any) -> str:
    if not isinstance(envelope, Mapping):
        return ""
    return str(envelope.get("target_kind") or "").strip().lower()


def _bounds_px(node: Mapping[str, Any]) -> tuple[int, int, int, int] | None:
    raw = node.get("bounds_px")
    if not isinstance(raw, (list, tuple)) or len(raw) != 4:
        return None
    out: list[int] = []
    for item in raw:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        value = float(item)
        if not math.isfinite(value):
            return None
        out.append(int(round(value)))
    return (out[0], out[1], out[2], out[3])


def _node_rect(
    node: Mapping[str, Any], target_kind: str
) -> tuple[int, int, int, int] | None:
    """Inclusive pixel corners ``(x0, y0, x1, y1)``; None for a non-positive area.

    Envelope conventions: ``android`` carries ``[l, t, r, b]`` corners, desktop
    (and ios/unknown) carry ``[x, y, w, h]`` origin+size.
    """
    bounds = _bounds_px(node)
    if bounds is None:
        return None
    if target_kind == "android":
        left, top, right, bottom = bounds
        if right <= left or bottom <= top:
            return None
        return (left, top, right, bottom)
    x, y, width, height = bounds
    if width <= 0 or height <= 0:
        return None
    return (x, y, x + width, y + height)


def has_unnamed_interactive_node(envelope: Mapping[str, Any]) -> bool:
    """True when the snapshot has a node worth one vision attempt (D1).

    A node triggers when it is enabled, clickable, has a blank accessible name
    and a positive-area pixel bound. A state without such a node costs 0 calls.
    """
    kind = _target_kind(envelope)
    for node in _nodes(envelope):
        if node.get("enabled") is False:
            continue
        if node.get("clickable") is not True:
            continue
        if str(node.get("name") or "").strip():
            continue
        if _node_rect(node, kind) is None:
            continue
        return True
    return False


def _looks_sensitive(text: str) -> bool:
    if mask(text) != text:
        return True
    return bool(
        _PII_EMAIL_RE.search(text)
        or _PII_CARD_RE.search(text)
        or _PII_PHONE_RE.search(text)
    )


def _redaction_elements(envelope: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    """Password and PII-bearing text nodes as image redaction regions (D4)."""
    kind = _target_kind(envelope)
    out: list[dict[str, Any]] = []
    for node in _nodes(envelope):
        role = str(node.get("role") or "").strip().lower()
        name = str(node.get("name") or "").strip().lower()
        text = " ".join(
            str(part or "") for part in (node.get("name"), node.get("value"))
        ).strip()
        if "password" in role or "password" in name:
            sensitive_kind = "password"
        elif text and _looks_sensitive(text):
            sensitive_kind = "pii_text"
        else:
            continue
        rect = _node_rect(node, kind)
        if rect is None:
            out.append({"kind": sensitive_kind, "bbox": None})
            continue
        x0, y0, x1, y1 = rect
        out.append({"kind": sensitive_kind, "bbox": [x0, y0, x1 - x0, y1 - y0]})
    return tuple(out)


def _summary_text(envelope: Mapping[str, Any], viewport: tuple[int, int]) -> str:
    """Masked a11y summary handed to the model: no coordinates, no raw HTML."""
    lines = [
        f"Viewport: {viewport[0]}x{viewport[1]} px; bbox_norm is relative to it.",
        "Accessibility nodes (bounds intentionally omitted):",
    ]
    for index, node in enumerate(_nodes(envelope), start=1):
        role = str(node.get("role") or "").strip() or "unknown"
        name = str(node.get("name") or "").strip() or "(no accessible name)"
        value = str(node.get("value") or "").strip()
        value_part = f" value={value!r}" if value else ""
        lines.append(
            f"{index}. role={role} name={name!r}{value_part}"
            f" clickable={bool(node.get('clickable'))}"
            f" enabled={node.get('enabled', True) is not False}"
            f" depth={node.get('depth', 0)}"
        )
    lines.append(
        "Name the unnamed clickable controls as regions; label is plain text only."
    )
    return mask_vision_text("\n".join(lines))


def _hit_test(
    envelope: Mapping[str, Any], target_kind: str, cx: int, cy: int
) -> list[Mapping[str, Any]]:
    hits: list[Mapping[str, Any]] = []
    for node in _nodes(envelope):
        if node.get("enabled") is False:
            continue
        if node.get("clickable") is not True:
            continue
        if not str(node.get("ref") or "").strip():
            continue
        rect = _node_rect(node, target_kind)
        if rect is None:
            continue
        x0, y0, x1, y1 = rect
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            hits.append(node)
    return hits


def _clean_label(raw: Any) -> tuple[str | None, str | None]:
    """Return ``(label, reject_reason)`` for one proposed region label."""
    if not isinstance(raw, str) or not raw.strip():
        return None, "empty_label"
    if _RAW_HTML_RE.search(raw):
        return None, "html_label"
    collapsed = " ".join(mask_vision_text(raw).split())
    if not collapsed:
        return None, "empty_label"
    label = collapsed[:MAX_LABEL_CHARS].rstrip()
    if not label:
        return None, "empty_label"
    return label, None


def _parse_region_bbox(raw: Any) -> tuple[float, float, float, float] | None:
    if not isinstance(raw, (list, tuple)) or len(raw) != 4:
        return None
    values: list[float] = []
    for item in raw:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        value = float(item)
        if not math.isfinite(value):
            return None
        values.append(value)
    try:
        parsed = parse_bbox_norm(json.dumps({"bbox_norm": values}))
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    return (parsed.x, parsed.y, parsed.w, parsed.h)


def _parse_reply(text: Any) -> list[Any] | None:
    """Strict JSON reply -> the first ``MAX_REGIONS_PER_REPLY`` regions."""
    if not isinstance(text, str):
        return None
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    regions = payload.get("regions")
    if not isinstance(regions, list):
        return None
    return regions[:MAX_REGIONS_PER_REPLY]


def _locators(
    role: str,
    name: str,
    ordinal: int,
    a11y_elements: tuple[Mapping[str, Any], ...],
) -> tuple[dict[str, Any], ...]:
    """The five-rung locator ladder (``role > label > testid > id > css``)."""
    same_role_name = sum(
        1
        for element in a11y_elements
        if str(element.get("role") or "").strip().lower() == role.lower()
        and str(element.get("name") or "").strip() == name
    )
    return (
        {
            "strategy": "role",
            "value": f"{role}[name='{name}']",
            "unique": same_role_name == 0,
            "stable": False,
            "priority": 1,
        },
        {
            "strategy": "label",
            "value": name,
            "unique": False,
            "stable": False,
            "priority": 2,
        },
        {"strategy": "testid", "value": "", "unique": False, "stable": False, "priority": 3},
        {"strategy": "id", "value": "", "unique": False, "stable": False, "priority": 4},
        {
            "strategy": "css",
            "value": f"{role}:nth-of-type({ordinal + 1})",
            "unique": False,
            "stable": False,
            "priority": 5,
        },
    )


def _valid_viewport(viewport: Any) -> bool:
    return (
        isinstance(viewport, (list, tuple))
        and len(viewport) == 2
        and all(
            isinstance(part, int) and not isinstance(part, bool) and part > 0
            for part in viewport
        )
    )


def _merge_raw_capture(
    raw: Any, extra_elements: tuple[Any, ...]
) -> Any:
    """Union envelope redaction elements into a ``RawCapture`` meta (D4)."""
    if not isinstance(raw, RawCapture):
        return raw
    meta = raw.meta
    if meta is None or not extra_elements:
        return raw
    merged_meta = ScreenMeta(
        viewport=meta.viewport,
        elements=tuple(meta.elements) + extra_elements,
        sensitive_regions=tuple(meta.sensitive_regions),
    )
    return RawCapture(png=raw.png, meta=merged_meta)


class _EnvelopeRedactionSeam:
    """Wrap a capture seam so envelope redaction elements reach every path.

    ``VisionCapturePipeline`` ignores its constructor ``elements`` whenever the
    seam returns a ``RawCapture`` and plans redaction from ``raw.meta`` only; this
    adapter preserves the seam's return shape and failure semantics (``meta=None``
    still fails closed) while merging the envelope regions into that meta.
    """

    def __init__(self, seam: Any, elements: tuple[Any, ...]) -> None:
        self._seam = seam
        self._elements = tuple(elements)

    def capture(self, viewport: tuple[int, int]) -> Any:
        seam = self._seam
        if hasattr(seam, "capture"):
            raw = seam.capture(viewport)
        elif callable(seam):
            raw = seam()
        else:
            raw = seam
        return _merge_raw_capture(raw, self._elements)


def _wrap_capture_seam(
    capture: Any, elements: tuple[Any, ...]
) -> Any:
    if (
        hasattr(capture, "capture")
        or callable(capture)
        or isinstance(capture, RawCapture)
    ):
        return _EnvelopeRedactionSeam(capture, elements)
    return capture


# `_RAW_HTML_RE` is reused from the grounding guard so both paths reject the
# same markup; `mask_vision_text` masks the five SecretMasker groups + PII.

# ------------------------------------------------------------------- the seam


class VisionScanAssist:
    """One assist seam shared by the desktop hook (and mobile scan)."""

    def __init__(
        self,
        *,
        connection: Any = None,
        settings_store: Any = None,
        capture: Any = None,
        client: Any = None,
        viewport: tuple[int, int] = (0, 0),
        system: str = SCAN_ASSIST_SYSTEM_PROMPT,
        binding_resolver: Any = None,
    ) -> None:
        self._conn = connection
        self._settings = settings_store
        self._capture = capture
        self._client = client
        self._viewport = (
            (int(viewport[0]), int(viewport[1]))
            if _valid_viewport(viewport)
            else (0, 0)
        )
        self._system = system or SCAN_ASSIST_SYSTEM_PROMPT
        self._binding_resolver = binding_resolver

    def _insert(
        self,
        trace: VisionTraceStore,
        request: ScanAssistRequest,
        *,
        provider: str | None,
        model: str | None,
        image_hash: str | None,
        redacted: int,
        outcome: str,
        reason: str,
    ) -> str | None:
        try:
            row = VisionTraceStore._row(
                project_id=request.project_id,
                run_id=request.run_id,
                case_id=request.case_id,
                step_no=request.step_no,
                provider=provider or "",
                model=model or "",
                image_hash=image_hash,
                redacted=redacted,
                outcome=outcome,
                reason=reason,
            )
            trace.insert(row)
            return str(row.id)
        except Exception:
            return None

    @staticmethod
    def _log(outcome: str, summary: Mapping[str, Any], reason: str) -> None:
        # Metadata only: never payload text, labels, base64 or raw secrets.
        logger.info(
            "vision_scan_assist outcome=%s reason=%s proposed=%s accepted=%s"
            " rejected=%s calls=%s image_hash=%s run_id=%s case_id=%s",
            outcome,
            reason,
            summary.get("proposed"),
            summary.get("accepted"),
            summary.get("rejected"),
            summary.get("calls"),
            summary.get("image_hash") or "",
            summary.get("run_id"),
            summary.get("case_id"),
        )

    def _result(
        self,
        request: ScanAssistRequest,
        outcome: str,
        *,
        reason: str = "",
        elements: tuple[AssistedElement, ...] = (),
        rejected: tuple[RejectedRegion, ...] = (),
        calls: int = 0,
        proposed: int = 0,
        image_hash: str | None = None,
        redacted: bool = False,
        provider: str | None = None,
        model: str | None = None,
        trace_id: str | None = None,
    ) -> ScanAssistResult:
        summary = {
            "proposed": proposed,
            "accepted": len(elements),
            "rejected": len(rejected),
            "calls": calls,
            "outcome": outcome,
            "image_hash": image_hash,
            "run_id": request.run_id,
            "case_id": request.case_id,
        }
        self._log(outcome, summary, reason)
        return ScanAssistResult(
            outcome=outcome,
            reason=reason,
            elements=elements,
            rejected=rejected,
            summary=summary,
            image_hash=image_hash,
            redacted=redacted,
            provider=provider,
            model=model,
            trace_id=trace_id,
        )

    def assist(self, request: ScanAssistRequest) -> ScanAssistResult:
        """Name the unnamed interactive nodes of one scan state (at most 1 call)."""
        provider: str | None = None
        model: str | None = None
        try:
            trace = VisionTraceStore(self._conn)

            # D1: trigger before any policy/settings read.
            if not has_unnamed_interactive_node(request.envelope):
                return self._result(
                    request, NOT_APPLICABLE, reason="no_unnamed_interactive_node"
                )

            # D3: existing F-086 gate owns kill switch, binding, circuit and budget.
            policy = VisionPolicy(
                self._conn, self._settings, binding_resolver=self._binding_resolver
            )
            decision = policy.evaluate(
                project_id=request.project_id,
                run_id=request.run_id,
                case_id=request.case_id,
                step_no=request.step_no,
            )
            provider = decision.provider or ""
            model = decision.model or ""
            if not decision.allowed:
                return self._result(
                    request,
                    decision.code,
                    reason=decision.reason or "",
                    provider=decision.provider,
                    model=decision.model,
                )
            resolved = decision.settings
            if resolved is None:
                return self._result(
                    request,
                    "GUARD_ERROR",
                    reason="settings_missing",
                    provider=decision.provider,
                    model=decision.model,
                )

            viewport = (
                (int(request.viewport[0]), int(request.viewport[1]))
                if _valid_viewport(request.viewport)
                else self._viewport
            )
            if not _valid_viewport(viewport):
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=None,
                    redacted=0,
                    outcome="CAPTURE_FAILED",
                    reason="missing_viewport",
                )
                return self._result(
                    request,
                    "CAPTURE_FAILED",
                    reason="missing_viewport",
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            capture = request.capture if request.capture is not None else self._capture
            if capture is None:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=None,
                    redacted=0,
                    outcome="CAPTURE_FAILED",
                    reason="capture_missing",
                )
                return self._result(
                    request,
                    "CAPTURE_FAILED",
                    reason="capture_missing",
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            # D4: capture -> redact -> verify -> byte cap in memory only.
            summary_text = _summary_text(request.envelope, viewport)
            redaction_elements = _redaction_elements(request.envelope)
            seam = _wrap_capture_seam(capture, redaction_elements)
            try:
                image = VisionCapturePipeline(
                    seam,
                    viewport=viewport,
                    elements=redaction_elements,
                    text=summary_text,
                ).capture_redacted(max_image_bytes=resolved.max_image_bytes)
            except CaptureError as exc:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=None,
                    redacted=0,
                    outcome=exc.outcome,
                    reason=exc.reason,
                )
                return self._result(
                    request,
                    exc.outcome,
                    reason=exc.reason,
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )
            except Exception:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=None,
                    redacted=0,
                    outcome="CAPTURE_FAILED",
                    reason="capture_failed",
                )
                return self._result(
                    request,
                    "CAPTURE_FAILED",
                    reason="capture_failed",
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            # Masked a11y summary + redacted PNG; model-message builder re-masks.
            from app.llm.adapter import LLMTimeoutError, build_vision_messages

            system = request.system or self._system
            try:
                payload = build_vision_messages(
                    text=summary_text,
                    image=image.data,
                    system=system,
                    mime=image.mime,
                )
            except Exception:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=image.sha256,
                    redacted=1,
                    outcome="GUARD_ERROR",
                    reason="payload_build_failed",
                )
                return self._result(
                    request,
                    "GUARD_ERROR",
                    reason="payload_build_failed",
                    image_hash=image.sha256,
                    redacted=True,
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            client = request.client if request.client is not None else self._client
            if client is None:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=image.sha256,
                    redacted=1,
                    outcome="ADAPTER_ERROR",
                    reason="adapter_missing",
                )
                return self._result(
                    request,
                    "ADAPTER_ERROR",
                    reason="adapter_missing",
                    calls=1,
                    image_hash=image.sha256,
                    redacted=True,
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )
            try:
                reply = client.chat(messages=payload, model=model, tools=[])
            except Exception as exc:
                reason = "timeout" if isinstance(exc, LLMTimeoutError) else "adapter_error"
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=image.sha256,
                    redacted=1,
                    outcome="ADAPTER_ERROR",
                    reason=reason,
                )
                return self._result(
                    request,
                    "ADAPTER_ERROR",
                    reason=reason,
                    calls=1,
                    image_hash=image.sha256,
                    redacted=True,
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            # D2: the reply is data — strict JSON, no prose, no extra trust.
            parsed = _parse_reply(getattr(reply, "content", ""))
            if parsed is None:
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=image.sha256,
                    redacted=1,
                    outcome="REJECTED",
                    reason="invalid_reply",
                )
                if trace_id is None:
                    return self._result(
                        request,
                        "GUARD_ERROR",
                        reason="trace_insert_failed",
                        calls=1,
                        image_hash=image.sha256,
                        redacted=True,
                        provider=decision.provider,
                        model=decision.model,
                    )
                return self._result(
                    request,
                    "REJECTED",
                    reason="invalid_reply",
                    calls=1,
                    image_hash=image.sha256,
                    redacted=True,
                    provider=decision.provider,
                    model=decision.model,
                    trace_id=trace_id,
                )

            # D5: bbox -> label -> centre hit-test -> assisted element.
            kind = _target_kind(request.envelope)
            a11y_elements = tuple(
                element
                for element in (request.a11y_elements or ())
                if isinstance(element, Mapping)
            )
            accepted: list[AssistedElement] = []
            rejected: list[RejectedRegion] = []
            used_refs: set[str] = set()
            for item in parsed:
                if not isinstance(item, Mapping):
                    rejected.append(RejectedRegion(None, "invalid_bbox"))
                    continue
                bbox = _parse_region_bbox(item.get("bbox_norm"))
                if bbox is None:
                    rejected.append(RejectedRegion(None, "invalid_bbox"))
                    continue
                bx, by, bw, bh = bbox
                bbox_norm = (bx, by, bw, bh)
                label, label_reason = _clean_label(item.get("label"))
                if label_reason is not None or label is None:
                    rejected.append(
                        RejectedRegion(bbox_norm, label_reason or "empty_label")
                    )
                    continue
                cx = int(round((bx + bw / 2.0) * viewport[0]))
                cy = int(round((by + bh / 2.0) * viewport[1]))
                hits = _hit_test(request.envelope, kind, cx, cy)
                if not hits:
                    rejected.append(RejectedRegion(bbox_norm, "hit_test_empty"))
                    continue
                if len(hits) > 1:
                    rejected.append(RejectedRegion(bbox_norm, "hit_test_ambiguous"))
                    continue
                node = hits[0]
                if str(node.get("name") or "").strip():
                    rejected.append(RejectedRegion(bbox_norm, "name_present"))
                    continue
                ref = str(node.get("ref") or "").strip()
                if ref in used_refs:
                    rejected.append(RejectedRegion(bbox_norm, "duplicate_target"))
                    continue
                used_refs.add(ref)
                ordinal = len(a11y_elements) + len(accepted)
                role = str(node.get("role") or "").strip() or "button"
                bounds = _bounds_px(node)
                if bounds is None:
                    rejected.append(RejectedRegion(bbox_norm, "hit_test_empty"))
                    continue
                accepted.append(
                    AssistedElement(
                        page_url=request.page_url,
                        ref=ref,
                        ordinal=ordinal,
                        role=role,
                        name=label,
                        locators=_locators(role, label, ordinal, a11y_elements),
                        bbox_px=bounds,
                    )
                )

            outcome = "RESOLVED" if accepted else "REJECTED"
            if accepted:
                reason = "assist_accepted"
            else:
                reason = rejected[0].reason if rejected else "rejected"
            calls = 1
            proposed = len(accepted) + len(rejected)
            trace_id = self._insert(
                trace,
                request,
                provider=provider,
                model=model,
                image_hash=image.sha256,
                redacted=1,
                outcome=outcome,
                reason=reason,
            )
            if trace_id is None:
                # Failed insert discards candidates: the a11y scan is unchanged.
                return self._result(
                    request,
                    "GUARD_ERROR",
                    reason="trace_insert_failed",
                    calls=calls,
                    proposed=proposed,
                    image_hash=image.sha256,
                    redacted=True,
                    provider=decision.provider,
                    model=decision.model,
                )
            return self._result(
                request,
                outcome,
                reason=reason,
                elements=tuple(accepted),
                rejected=tuple(rejected),
                calls=calls,
                proposed=proposed,
                image_hash=image.sha256,
                redacted=True,
                provider=decision.provider,
                model=decision.model,
                trace_id=trace_id,
            )
        except Exception:
            # D3: no exception escapes; GUARD_ERROR carries no image material.
            trace_id = None
            try:
                trace = VisionTraceStore(self._conn)
                trace_id = self._insert(
                    trace,
                    request,
                    provider=provider,
                    model=model,
                    image_hash=None,
                    redacted=0,
                    outcome="GUARD_ERROR",
                    reason="unexpected_error",
                )
            except Exception:
                trace_id = None
            return self._result(
                request,
                "GUARD_ERROR",
                reason="unexpected_error",
                trace_id=trace_id,
            )


def assist_scan_state(assist: Any, request: ScanAssistRequest) -> ScanAssistResult:
    """Call the scan-assist seam: an object with ``.assist(request)`` or a callable."""
    method = getattr(assist, "assist", None)
    if callable(method):
        result: Any = method(request)
    elif callable(assist):
        result = assist(request)
    else:
        raise TypeError("vision assist must expose .assist(request) or be callable")
    return result
