"""AgentRuntime — the internal step engine behind every agent role (Q-02).

No AutoGen: roles (Orchestrator/TestArchitect/BrowserCoder/RunnerHealer) are
plain step graphs executed through `run_step`. The two mandatory hooks (D-05):

- pre-call : SecretMasker.mask on both prompt sides + a token/budget gate that
  refuses the step before any LLM call when the estimate would exceed the budget.
- post-call: JSON -> Pydantic validation; on schema or transport error the step
  is retried at most `max_retries` times with the error text appended to the
  prompt ("retry kèm lỗi"); retries exhausted => StepFailed (step FAILED).
  Error text is masked when it is collected, so StepFailed never carries a secret
  it echoed back, and the retry tail is bounded as a whole (BR-4).

D-04 idempotency: `run_step(step_key=...)` replays the stored result of a
successful step with the same key instead of calling the LLM again — callers
must embed every input in the key (TestArchitect hashes the prompt content).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from math import ceil
from typing import Any, TypeVar, cast

from pydantic import BaseModel, ValidationError

from app.agents.complexity import decide_effort
from app.llm.adapter import LLMClient, LLMError
from app.security.secret_masker import mask

SchemaT = TypeVar("SchemaT", bound=BaseModel)

# SIMPLIFICATION: a flat ≈4 chars/token estimate instead of a tokenizer; the
# ceiling is ~25% error on latin text. Upgrade path: swap estimate_tokens for a
# real tokenizer count behind the same call, no caller changes.
TOKENS_PER_CHAR = 4

MAX_RETRIES_DEFAULT = 2
_MAX_ERROR_LEN = 500  # bound one error's text inside the StepFailed message
_RETRY_TAIL_CHARS = 500  # BR-4: bound the whole retry tail, not each error
_KEY_HANDLE_LEN = 12  # DD-4: enough key chars to correlate a row, never a digest


class StepFailed(RuntimeError):
    """A step failed at the pre-call gate or after its retries (D-05: FAILED)."""

    def __init__(
        self,
        step_key: str,
        reason: str,
        attempts: int,
        errors: tuple[str, ...] = (),
    ) -> None:
        self.step_key = step_key
        self.reason = reason
        self.attempts = attempts
        self.errors = errors
        # DD-4: a 64-hex step key inside the message becomes a greppable durable
        # identifier in logs and bug reports; 12 chars still correlate the row.
        handle = step_key[:_KEY_HANDLE_LEN]
        if handle != step_key:
            handle += "..."
        message = f"step {handle!r} FAILED ({reason}) after {attempts} attempt(s)"
        if errors:
            message += f" — last error: {errors[-1][:_MAX_ERROR_LEN]}"
        super().__init__(message)


@dataclass(frozen=True)
class StepRecord:
    """Structured per-step trail: state change, attempts, tokens (observability)."""

    step_key: str
    status: str  # "SUCCEEDED" | "FAILED"
    attempts: int
    tokens_charged: int  # cumulative runtime total at this step's end


def estimate_tokens(*texts: str) -> int:
    joined = "".join(texts)
    return ceil(len(joined) / TOKENS_PER_CHAR) if joined else 0


def _retry_suffix(errors: list[str]) -> str:
    # BR-4: the tail is bounded as a whole, so two long errors cannot stack to
    # ~1000 chars; the budget is split evenly between the last two attempts.
    recent = errors[-2:]
    share = _RETRY_TAIL_CHARS // len(recent) if recent else 0
    tail = "\n".join(f"- {err[:share]}" for err in recent)
    return (
        "\n\n[RETRY] Your previous response(s) failed schema validation. Fix ALL "
        f"of these errors and return JSON matching the required schema exactly:\n{tail}"
    )


class AgentRuntime:
    """Internal multi-agent step executor with mandatory D-05 hooks."""

    def __init__(
        self,
        llm: LLMClient,
        *,
        token_budget: int | None = None,
        max_retries: int = MAX_RETRIES_DEFAULT,
    ) -> None:
        if max_retries < 0:
            raise ValueError(f"max_retries must be >= 0, got {max_retries}")
        self._llm = llm
        self._budget = token_budget
        self._max_retries = max_retries
        self._tokens_used = 0
        self._replay: dict[str, BaseModel] = {}
        self.records: list[StepRecord] = []
        # (step_key, level, score) per attempt — M-017 explainability, no user input.
        self.reasoning_decisions: list[tuple[str, str, int]] = []

    @property
    def tokens_used(self) -> int:
        return self._tokens_used

    @property
    def llm(self) -> LLMClient:
        """The client this runtime drives (M-016/F-060: inspectable binding seam)."""
        return self._llm

    @property
    def client(self) -> LLMClient:
        """Alias kept for callers that name the model backend ``client``."""
        return self._llm

    @property
    def remaining_budget(self) -> int | None:
        """Budget left for the next attempt; ``None`` when the runtime is unbounded."""
        if self._budget is None:
            return None
        return max(self._budget - self._tokens_used, 0)

    def attempt_charge(
        self, system: str, user: str, max_tokens: int | None = None
    ) -> int:
        """Exact pre-call cost of one attempt (ADR-013: the hook reuses this
        formula, so the gate and the runtime cannot disagree about a charge)."""
        return estimate_tokens(system, user) + (max_tokens or 0)

    def run_step(
        self,
        step_key: str,
        *,
        system: str,
        user: str,
        schema: type[SchemaT],
        max_tokens: int | None = None,
    ) -> SchemaT:
        """Execute one agent step through the pre-call gate and the post-call hook."""
        replayed = self._replay.get(step_key)
        if replayed is not None:
            # D-04: redelivered step replays its stored result
            return cast("SchemaT", replayed)
        # pre-call hook (D-05): mask both sides, then gate on the token budget
        masked_system = mask(system)
        masked_user = mask(user)
        errors: list[str] = []
        attempts = 0
        for attempt_no in range(1, self._max_retries + 2):  # initial + retries
            attempts = attempt_no
            prompt_user = masked_user
            if attempt_no > 1:
                # the retry suffix carries error text, so it is masked too:
                # everything sent to the LLM passes the masker, no exception
                prompt_user = mask(masked_user + _retry_suffix(errors))
            charge = self.attempt_charge(masked_system, prompt_user, max_tokens)
            # M-014 / ADR-013 (C9/D7): the extension gate sees THIS attempt's
            # charge and the remaining budget — ``requires.mcp`` first, then the
            # budget. No extension set => no-op, so M-004 behaviour is unchanged.
            from app.extensions.hooks import before_step as _ext_before_step

            try:
                _ext_before_step(
                    None,
                    self,
                    step_key=step_key,
                    system=masked_system,
                    user=prompt_user,
                    max_tokens=max_tokens,
                )
            except StepFailed:
                # the refusal is a recorded step failure, like the budget check
                self.records.append(
                    StepRecord(step_key, "FAILED", attempts, self._tokens_used)
                )
                raise
            if self._budget is not None and self._tokens_used + charge > self._budget:
                self.records.append(
                    StepRecord(step_key, "FAILED", attempts, self._tokens_used)
                )
                raise StepFailed(step_key, "budget_exceeded", attempts, tuple(errors))
            self._tokens_used += charge
            decision = decide_effort(
                system=masked_system,
                user=prompt_user,
                task_class=step_key.split(".", 1)[0],
                retry_count=attempt_no - 1,
            )
            self.reasoning_decisions.append(
                (step_key, decision.level, decision.score)
            )
            call_kwargs: dict[str, Any] = {
                "system": masked_system,
                "user": prompt_user,
                "max_tokens": max_tokens,
            }
            if getattr(self._llm, "supports_reasoning_effort", False):
                call_kwargs["reasoning_effort"] = decision.effort
            try:
                raw = self._llm.complete(**call_kwargs)
            except LLMError as exc:
                # DD-3: mask at collection, not only on the way out to the LLM
                errors.append(mask(f"llm transport error: {exc}"))
                continue
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(mask(f"response is not valid JSON: {exc}"))
                continue
            # post-call hook (D-05): Pydantic validation with error-carrying retry
            try:
                model = schema.model_validate(payload)
            except ValidationError as exc:
                # the ValidationError echoes the offending input, which may hold
                # a secret the model copied out of the prompt (DD-3)
                errors.append(mask(str(exc)))
                continue
            self._replay[step_key] = model
            self.records.append(
                StepRecord(step_key, "SUCCEEDED", attempts, self._tokens_used)
            )
            return model
        self.records.append(StepRecord(step_key, "FAILED", attempts, self._tokens_used))
        raise StepFailed(step_key, "retries_exhausted", attempts, tuple(errors))
