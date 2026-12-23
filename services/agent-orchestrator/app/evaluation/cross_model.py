"""Cross-model judge seam (M-030 / F-127, AC-14..AC-20).

``evaluate_cases`` is the Python seam F-115 calls and the body behind
``POST /eval/cross-model``. The gates run in one fixed order and every refusal
leaves ``review_flag`` and every persisted row unchanged:

1. opt-in flag ``evaluation.cross_model.enabled`` (disabled -> typed shape,
   zero LLM calls, zero writes);
2. model selection: neither the evaluator's primary model nor its paired
   fallback model may equal ``generator_model`` (typed 409 errors, before any
   case read or model call);
3. every requested case id belongs to the project (404 ``case_not_found``);
4. grounding through the existing FTS5 search, project-scoped and capped at
   ``top_k`` chunks (no requirement chunk -> ``no_requirement_context``, zero
   LLM calls for that case);
5. judge through ``AgentRuntime.run_step`` (the runtime masks both prompt
   sides, binds ``step_key``/``role`` for the llm_usage ledger and validates
   the schema); any failure -> 502 ``judge_failed`` with nothing written;
6. low verdicts (``not (aligned and confidence >= 0.7)``) are flagged in one
   repository transaction after every judge call succeeded; a high verdict
   never touches or clears the row.
"""
from __future__ import annotations

import json
import re
from typing import Any, Literal, Sequence

from pydantic import BaseModel, Field

from app.agents import catalog
from app.evaluation.settings import read_cross_model_enabled
from app.security.secret_masker import mask

#: The catalog role used when the caller names no generator role (AC-14).
DEFAULT_GENERATION_ROLE = "test_architect"
#: Marker passed to ``run_step``; unknown to the catalog, so the judge keeps
#: its own system prompt while the runtime's role still stamps the ledger.
JUDGE_ROLE_MARKER = "cross_model_judge"
#: A verdict is low unless it is aligned AND reaches this confidence (AC-17).
JUDGE_CONFIDENCE_THRESHOLD = 0.7
DEFAULT_TOP_K = 5
MIN_TOP_K = 1
MAX_TOP_K = 20
QUERY_MAX_CHARS = 500
REVIEW_FLAG_NEEDS_REVIEW = "ASSUMPTION_NEEDS_REVIEW"
DEFAULT_REGENERATION_HINT = (
    "Bước này chưa khớp requirement: viết lại theo đúng requirement đã trích dẫn."
)

JUDGE_SYSTEM_PROMPT = (
    "You are a strict cross-model reviewer of QA test cases. Compare the case "
    "(title, objective, steps) with the requirement chunks supplied and decide "
    "whether the case faithfully tests the requirement. Reply with JSON only: "
    "{\"verdict\": \"aligned\"|\"misunderstood\"|\"uncertain\", "
    "\"confidence\": 0.0-1.0, \"reason\": \"...\", "
    "\"regeneration_hint\": \"...\"}. Use \"aligned\" only when every step "
    "traces to the requirement; use \"misunderstood\" when the case asserts the "
    "wrong behaviour; use \"uncertain\" when the requirement chunk is insufficient. "
    "\"regeneration_hint\" must be non-empty whenever the verdict is not aligned."
)


class JudgeVerdict(BaseModel):
    """The closed shape one judge reply must have (validated by the runtime)."""

    verdict: Literal["aligned", "misunderstood", "uncertain"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1)
    regeneration_hint: str = ""


class CrossModelError(Exception):
    """Typed refusal carried to the route: ``status`` + stable ``code``."""

    def __init__(self, code: str, message: str, *, status: int) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


#: Alias the route reads; the flag read is also the first gate of evaluate_cases.
cross_model_enabled = read_cross_model_enabled

__all__ = [
    "CrossModelError",
    "DEFAULT_GENERATION_ROLE",
    "JUDGE_CONFIDENCE_THRESHOLD",
    "JUDGE_ROLE_MARKER",
    "JUDGE_SYSTEM_PROMPT",
    "JudgeVerdict",
    "cross_model_enabled",
    "evaluate_cases",
]


# -- query / prompt builders ------------------------------------------------


def _collapse(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def build_query(row: dict[str, Any], payload: dict[str, Any]) -> str:
    """Deterministic FTS query: title, objective, then each step's texts."""
    parts: list[Any] = [
        row.get("title") or payload.get("title") or "",
        row.get("objective") or payload.get("objective") or "",
    ]
    steps = payload.get("steps")
    if isinstance(steps, list):
        for step in steps:
            if isinstance(step, dict):
                parts.append(step.get("action") or "")
                parts.append(step.get("expected") or "")
            elif isinstance(step, str):
                parts.append(step)
    cleaned = [collapsed for collapsed in (_collapse(part) for part in parts) if collapsed]
    return "\n".join(cleaned)[:QUERY_MAX_CHARS]


def build_judge_user(
    case_id: str,
    row: dict[str, Any],
    payload: dict[str, Any],
    chunks: Sequence[dict[str, Any]],
) -> str:
    """The judge prompt; the runtime masks it whole before the wire call."""
    title = row.get("title") or payload.get("title") or ""
    objective = row.get("objective") or payload.get("objective") or ""
    lines = [
        f"case_id: {case_id}",
        f"title: {title}",
        f"objective: {objective}",
        "steps:",
    ]
    steps = payload.get("steps")
    if isinstance(steps, list):
        for index, step in enumerate(steps, start=1):
            if isinstance(step, dict):
                action = step.get("action") or ""
                expected = step.get("expected") or ""
                lines.append(f"  {index}. action: {action} | expected: {expected}")
            else:
                lines.append(f"  {index}. {step}")
    lines.append("requirement_chunks:")
    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue
        lines.append(
            "  - [{chunk_id}] ({section}): {content}".format(
                chunk_id=chunk.get("chunk_id") or "",
                section=chunk.get("section_path") or "",
                content=chunk.get("content") or "",
            )
        )
    return "\n".join(lines)


def _field_queries(row: dict[str, Any], payload: dict[str, Any]) -> list[str]:
    """Relaxed, deterministic per-field queries (only tried if the full one misses)."""
    raw: list[Any] = [
        row.get("title") or payload.get("title") or "",
        row.get("objective") or payload.get("objective") or "",
    ]
    steps = payload.get("steps")
    if isinstance(steps, list):
        for step in steps:
            if isinstance(step, dict):
                raw.append(step.get("action") or "")
                raw.append(step.get("expected") or "")
            elif isinstance(step, str):
                raw.append(step)
    seen: set[str] = set()
    out: list[str] = []
    for part in raw:
        cleaned = _collapse(part)[:QUERY_MAX_CHARS]
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def _ground_case(
    repository: Any,
    project_id: str,
    query: str,
    row: dict[str, Any],
    payload: dict[str, Any],
    top_k: int,
) -> list[dict[str, Any]]:
    """Project-scoped chunks for one case; the full case query always runs first.

    ``Repository.search_chunks`` ANDs every quoted token, so a case whose
    title/objective wording names more than the requirement chunk does can
    miss on the full query; the per-field queries then relax to the case's own
    fields before the case is reported as ``no_requirement_context``.
    """

    def _run(text: str) -> list[dict[str, Any]]:
        if not text:
            return []
        return [
            chunk
            for chunk in (repository.search_chunks(project_id, text, limit=top_k) or [])
            if isinstance(chunk, dict)
        ]

    chunks = _run(query)
    if chunks:
        return chunks
    for candidate in _field_queries(row, payload):
        if candidate == query:
            continue
        chunks = _run(candidate)
        if chunks:
            return chunks
    return []


# -- validation helpers ------------------------------------------------------


def _decode_payload(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", "replace")
    if not isinstance(raw, str) or not raw.strip():
        return {}
    try:
        decoded = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return decoded if isinstance(decoded, dict) else {}


def _dedupe_case_ids(case_ids: Any) -> list[str]:
    if isinstance(case_ids, (str, bytes)) or case_ids is None:
        raise CrossModelError(
            "invalid_request", "case_ids must be a list of case ids", status=422
        )
    out: list[str] = []
    seen: set[str] = set()
    for item in case_ids:
        if not isinstance(item, str) or not item.strip():
            raise CrossModelError(
                "invalid_request",
                "case_ids entries must be non-empty strings",
                status=422,
            )
        case_id = item.strip()
        if case_id not in seen:
            seen.add(case_id)
            out.append(case_id)
    return out


# -- model selection ---------------------------------------------------------


def _binding_models(factory: Any, role: str) -> tuple[str, tuple[str, ...]] | None:
    """``(primary_model, every_model_the_runtime_may_call)`` for one role.

    ``ResolvedBinding`` carries an optional ``fallback`` that
    ``LLMFactory.runtime_for`` pairs into the runtime, so the fallback model
    can be called on primary failure or an open breaker; both models count
    for the cross-model rule (F127-R1). ``None`` when the role has no usable
    binding or primary model.
    """
    try:
        binding = factory.resolve_binding(role)
    except Exception:
        return None
    primary = str(getattr(binding, "model", "") or "").strip()
    if not primary:
        return None
    models: list[str] = [primary]
    seen: set[int] = {id(binding)}
    fallback = getattr(binding, "fallback", None)
    while fallback is not None and id(fallback) not in seen:
        seen.add(id(fallback))
        model = str(getattr(fallback, "model", "") or "").strip()
        if model and model not in models:
            models.append(model)
        fallback = getattr(fallback, "fallback", None)
    return primary, tuple(models)


def _select_generator(
    factory: Any, *, generator_role: Any, generator_model: Any
) -> tuple[str, str]:
    canonical = catalog.normalize_role(generator_role)
    if canonical is None:
        raise CrossModelError(
            "invalid_request",
            f"unknown generator_role {generator_role!r}",
            status=422,
        )
    explicit = str(generator_model or "").strip()
    if explicit:
        return canonical, explicit
    resolved = _binding_models(factory, canonical)
    if resolved is None:
        raise CrossModelError(
            "cross_model_unavailable",
            f"generator role {canonical!r} has no resolvable model binding",
            status=409,
        )
    return canonical, resolved[0]


def _select_evaluator(
    factory: Any, *, evaluator_role: Any, generator_model: str
) -> tuple[str, str]:
    if evaluator_role is not None and str(evaluator_role).strip():
        canonical = catalog.normalize_role(str(evaluator_role).strip())
        if canonical is None or canonical not in catalog.LLM_ROLES:
            raise CrossModelError(
                "invalid_request",
                f"evaluator_role must be a catalog LLM role, got {evaluator_role!r}",
                status=422,
            )
        resolved = _binding_models(factory, canonical)
        if resolved is None:
            raise CrossModelError(
                "cross_model_unavailable",
                f"evaluator role {canonical!r} has no resolvable model binding",
                status=409,
            )
        model, models = resolved
        if generator_model in models:
            raise CrossModelError(
                "same_model",
                f"evaluator role {canonical!r} resolves to the generator model "
                f"{generator_model!r} on its primary or fallback binding; "
                "a different model is required",
                status=409,
            )
        return canonical, model
    for canonical in catalog.LLM_ROLES:
        resolved = _binding_models(factory, canonical)
        if resolved is None:
            continue
        model, models = resolved
        if generator_model in models:
            continue
        return canonical, model
    raise CrossModelError(
        "cross_model_unavailable",
        "no catalog LLM role is bound to a model different from the generator",
        status=409,
    )


# -- response shapes ---------------------------------------------------------


def _disabled_response(case_ids: Sequence[str], generator_role: Any) -> dict[str, Any]:
    return {
        "status": "disabled",
        "generator_role": str(generator_role or DEFAULT_GENERATION_ROLE),
        "generator_model": None,
        "evaluator_role": None,
        "evaluator_model": None,
        "results": [
            {
                "case_id": case_id,
                "status": "disabled",
                "verdict": None,
                "confidence": None,
                "reason": None,
                "requirement_chunk_ids": [],
                "regeneration_hint": "",
                "review_flag": None,
                "generator_model": None,
                "evaluator_model": None,
            }
            for case_id in case_ids
        ],
    }


# -- the seam ----------------------------------------------------------------


def evaluate_cases(
    *,
    project_id: str,
    case_ids: Sequence[str],
    settings: Any,
    repository: Any,
    llm_factory: Any | None = None,
    generator_role: str = DEFAULT_GENERATION_ROLE,
    generator_model: str | None = None,
    evaluator_role: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Judge one case batch under a model different from the generator."""
    project = str(project_id or "").strip()
    if not project:
        raise CrossModelError("invalid_request", "project_id is required", status=422)
    ids = _dedupe_case_ids(case_ids)
    if not ids:
        raise CrossModelError(
            "invalid_request", "case_ids must contain at least one id", status=422
        )
    if (
        isinstance(top_k, bool)
        or not isinstance(top_k, int)
        or not (MIN_TOP_K <= top_k <= MAX_TOP_K)
    ):
        raise CrossModelError(
            "invalid_request",
            f"top_k must be an integer in [{MIN_TOP_K}, {MAX_TOP_K}]",
            status=422,
        )

    # 1. Opt-in gate — fail closed, before any case read or model call.
    if not cross_model_enabled(settings, project_id=project):
        return _disabled_response(ids, generator_role)

    # 2. Model selection — typed 409/422 before any case read.
    factory = llm_factory
    if factory is None:
        from app.llm.factory import LLMFactory

        factory = LLMFactory(settings, scope="project", scope_id=project)
    generator_canonical, generator_model_value = _select_generator(
        factory, generator_role=generator_role, generator_model=generator_model
    )
    evaluator_canonical, evaluator_model_value = _select_evaluator(
        factory, evaluator_role=evaluator_role, generator_model=generator_model_value
    )

    # 3. Every case id must belong to this project.
    rows = {
        str(row.get("id")): row
        for row in (repository.list_project_test_cases(project) or [])
        if isinstance(row, dict)
    }
    missing = [case_id for case_id in ids if case_id not in rows]
    if missing:
        raise CrossModelError(
            "case_not_found",
            f"unknown case id(s) for project {project}: {', '.join(missing[:5])}",
            status=404,
        )

    # 4/5. Ground each case, judge each grounded case; collect before writing.
    results: list[dict[str, Any]] = []
    to_flag: list[str] = []
    runtime: Any = None
    for case_id in ids:
        row = rows[case_id]
        payload = _decode_payload(row.get("payload_json"))
        query = build_query(row, payload)
        chunks = _ground_case(repository, project, query, row, payload, top_k)
        if not chunks:
            results.append(
                {
                    "case_id": case_id,
                    "status": "no_requirement_context",
                    "verdict": None,
                    "confidence": None,
                    "reason": None,
                    "requirement_chunk_ids": [],
                    "regeneration_hint": "",
                    "review_flag": row.get("review_flag"),
                    "generator_model": generator_model_value,
                    "evaluator_model": evaluator_model_value,
                }
            )
            continue
        if runtime is None:
            try:
                runtime = factory.runtime_for(
                    evaluator_canonical, project_id=project, run_id=run_id
                )
            except Exception as exc:
                raise CrossModelError(
                    "judge_failed",
                    f"could not build evaluator runtime: {mask(str(exc))}",
                    status=502,
                ) from exc
        try:
            verdict = runtime.run_step(
                step_key=f"cross-model:{project}:{case_id}",
                system=JUDGE_SYSTEM_PROMPT,
                user=build_judge_user(case_id, row, payload, chunks),
                schema=JudgeVerdict,
                role=JUDGE_ROLE_MARKER,
            )
        except CrossModelError:
            raise
        except Exception as exc:
            raise CrossModelError(
                "judge_failed",
                f"judge failed for case {case_id}: {mask(str(exc))[:200]}",
                status=502,
            ) from exc
        verdict_value = str(verdict.verdict)
        confidence = float(verdict.confidence)
        reason_text = mask(str(verdict.reason))
        hint_text = mask(str(verdict.regeneration_hint or "")).strip()
        chunk_ids = [str(chunk.get("chunk_id")) for chunk in chunks]
        is_aligned = (
            verdict_value == "aligned" and confidence >= JUDGE_CONFIDENCE_THRESHOLD
        )
        if is_aligned:
            results.append(
                {
                    "case_id": case_id,
                    "status": "ok",
                    "verdict": verdict_value,
                    "confidence": confidence,
                    "reason": reason_text,
                    "requirement_chunk_ids": chunk_ids,
                    "regeneration_hint": "",
                    "review_flag": None,
                    "generator_model": generator_model_value,
                    "evaluator_model": evaluator_model_value,
                }
            )
            continue
        to_flag.append(case_id)
        results.append(
            {
                "case_id": case_id,
                "status": "flagged",
                "verdict": verdict_value,
                "confidence": confidence,
                "reason": reason_text,
                "requirement_chunk_ids": chunk_ids,
                "regeneration_hint": hint_text or DEFAULT_REGENERATION_HINT,
                "review_flag": REVIEW_FLAG_NEEDS_REVIEW,
                "generator_model": generator_model_value,
                "evaluator_model": evaluator_model_value,
            }
        )

    # 6. One repository transaction for every low verdict (only after all
    #    judge calls succeeded, so a 502 never leaves a partial flag).
    if to_flag:
        try:
            repository.flag_cases_for_review(project, to_flag)
        except KeyError as exc:
            raise CrossModelError(
                "case_not_found", str(exc).strip("'") or "unknown case id", status=404
            ) from exc

    return {
        "status": "ok",
        "generator_role": generator_canonical,
        "generator_model": generator_model_value,
        "evaluator_role": evaluator_canonical,
        "evaluator_model": evaluator_model_value,
        "results": results,
    }
