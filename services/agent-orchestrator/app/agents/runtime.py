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
import os
from dataclasses import dataclass
from math import ceil
from typing import Any, NamedTuple, TypeVar, cast

from pydantic import BaseModel, ValidationError

from app.agents import catalog, context_compression
from app.agents.profiles import read_profile
from app.agents.prompts import (
    DEFAULT_PROMPT_VERSION,
    PromptTemplate,
    ResolvedPrompt,
    get_template,
    render,
    resolve_prompt,
)
from app.agents.complexity import (
    LEVEL_ORDER,
    LEVELS,
    MAX_TOKENS_MULTIPLIER,
    POLICY_VERSION,
    TaskSignals,
    ceiling_for,
    clamp_level,
    count_ambiguity_markers,
    decide_effort,
    declared_efforts,
    factor_breakdown,
    remap_effort,
)
from app.agents.reasoning_calibration import calibration_for
from app.agents.reasoning_settings import (
    OverrideRead,
    ReasoningReason,
    active_scope_ids,
    parse_reason,
    read_override,
)
from app.llm.adapter import LLMClient, LLMError, ProviderUnavailable
from app.llm.usage import (
    CallContext,
    LedgeredClient,
    UsageLedger,
    connection_for,
    estimate_cost,
    read_usage_settings,
    spent_totals,
)
from app.mcp.policy import Ledger as McpLedger
from app.security.secret_masker import mask, mask_value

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


class BudgetExceeded(StepFailed):
    """M-029 / F-097: the run-level usage budget refused the step before any call.

    ``reason`` stays ``"budget_exceeded"`` (OD-1) and the numbers are carried as
    attributes so an operator sees what limit was hit and by how much.
    """

    def __init__(
        self,
        step_key: str,
        limit_kind: str,
        limit: Any,
        spent: Any,
        estimated: Any,
        attempts: int = 0,
        errors: tuple[str, ...] = (),
    ) -> None:
        self.limit_kind = limit_kind
        self.limit = limit
        self.spent = spent
        self.estimated = estimated
        detail = (
            f"{limit_kind} budget exceeded: spent {spent} + estimated {estimated} > limit {limit}"
        )
        super().__init__(step_key, "budget_exceeded", attempts, (*errors, detail))


@dataclass(frozen=True)
class StepRecord:
    """Structured per-step trail: state change, attempts, tokens (observability)."""

    step_key: str
    status: str  # "SUCCEEDED" | "FAILED"
    attempts: int
    tokens_charged: int  # cumulative runtime total at this step's end
    #: M-028 / F-095: the prompt ref the step ran with (``None`` when roleless).
    prompt_id: str | None = None
    prompt_version: str | None = None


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


#: Env switch that stops sending an effort without changing the computed level
#: (F-063-AC-7 / BR-063-6). Read per step, so clearing it is a live rollback.
KILL_SWITCH_ENV = "QA_REASONING_DISABLED"


def kill_switch_enabled() -> bool:
    """True when the operator asked the runtime to stop sending an effort."""
    raw = os.environ.get(KILL_SWITCH_ENV, "")
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class ReasoningTrace(NamedTuple):
    """One attempt's reasoning decision, kept for the trail (F-063-AC-4).

    Fixed shape so a reader can index it (``0`` key, ``1`` level, ``2`` score)
    or name a field; every field is a plain value.
    """

    step_key: str
    level: str
    score: int
    attempt: int
    reason: str
    effort: str
    effort_sent: str | None
    token_ceiling: int | None
    policy_version: str = POLICY_VERSION
    override_scope: str | None = None
    #: M-030 / F-101: the seven local signals the attempt was scored from.
    signals: TaskSignals | None = None


def _scope_connection(settings: Any) -> Any:
    """The store's connection, when the caller did not name the scope ids."""
    repository = getattr(settings, "_repository", None)
    for name in ("connection", "conn", "_connection", "_conn"):
        candidate = getattr(repository, name, None)
        if candidate is not None:
            return candidate
    return None


class AgentRuntime:
    """Internal multi-agent step executor with mandatory D-05 hooks."""

    def __init__(
        self,
        llm: LLMClient,
        *,
        token_budget: int | None = None,
        max_retries: int = MAX_RETRIES_DEFAULT,
        settings: Any = None,
        project_id: str | None = None,
        workspace_id: str | None = None,
        base_max_tokens: int | None = None,
        selection_trail: Any = None,
        selection_app: Any = None,
        skill_pins: Any = None,
        role: str | None = None,
        run_id: str | None = None,
        tier_label: str | None = None,
    ) -> None:
        if max_retries < 0:
            raise ValueError(f"max_retries must be >= 0, got {max_retries}")
        self._llm = llm
        self._budget = token_budget
        self._max_retries = max_retries
        self._tokens_used = 0
        self._replay: dict[str, BaseModel] = {}
        # M-029 / F-096: the run this runtime speaks for, so every ledger row and
        # the budget guard can sum by run. ``None`` = outside any run.
        self._run_id = run_id
        # M-029 / F-096: a runtime with a settings store ledgeres every call. A
        # client that already carries a ledger (built by LLMFactory) is used as-is,
        # so a row is never written twice for one provider call.
        self._ledgered = self._ledger_wrap(llm, settings)
        # M-028 / F-093: the canonical catalog role this runtime speaks for; the
        # alias ``browser_coder`` resolves to ``optimizer``. ``None`` = baseline.
        self._role: str | None = catalog.normalize_role(role) if role is not None else None
        # M-034 / F-112: the routed effective tier label ("1".."4") the factory
        # passes per call; ``None`` keeps the baseline (ledger normalises to
        # "unassigned").
        self._tier_label: str | None = tier_label if isinstance(tier_label, str) else None
        self._last_prompt_ref: dict[str, Any] | None = None
        # M-017: the override ladder and the two scope ids it resolves against.
        self._settings = settings
        self._project_id = project_id
        self._workspace_id = workspace_id
        #: M-019 D-4: ``None`` resolves ``skills.pins`` per step; ``{}`` pins nothing.
        self._skill_pins = skill_pins
        #: M-016 OD-4: the binding's `max_tokens` is the base the level scales.
        self._base_max_tokens = base_max_tokens
        self.records: list[StepRecord] = []
        # One record per attempt — M-017 explainability, still no user input.
        self.reasoning_decisions: list[ReasoningTrace] = []
        # M-023/F-080: one compression trace per attempt — numbers/enums only.
        self.compression_traces: list[context_compression.CompressionTrace] = []
        # M-019 / D-6: one row per step that asked for skills (never a silent
        # drop). The trail is the app's when one is handed in, so two apps (or two
        # tests) never share rows; it is bounded at 500 and keeps the newest.
        from app.skills.selection import current_trail

        self.selection_trail = selection_trail if selection_trail is not None else current_trail()
        # The store is this runtime's app's own list, never ``_current``: that pointer
        # moves whenever another app boots, and a runtime built per request would
        # otherwise land its rows in the other app's trail.
        for_app = getattr(self.selection_trail, "for_app", None)
        store: Any
        if selection_app is not None and callable(for_app):
            store = for_app(selection_app)
        else:
            store = self.selection_trail.traces
        self._trail_store = store
        self.selection_traces: list[Any] = store
        #: Every model-requested MCP call, with its policy decision and outcome.
        self.tool_calls: list[dict[str, Any]] = []
        #: MCP call budget (``max_calls``); each run_step invocation gets its own
        #: ledger key so a redelivered step never inherits a spent budget.
        self.mcp_ledger = McpLedger()
        self._invocation_seq = 0

    # -- M-017: the decision, its ceiling and its trail ---------------------

    def reasoning_override(self) -> OverrideRead | None:
        """The winning override for this runtime's project/workspace, if any."""
        if self._settings is None:
            return None
        project_id, workspace_id = self._project_id, self._workspace_id
        if project_id is None and workspace_id is None:
            project_id, workspace_id = active_scope_ids(_scope_connection(self._settings))
        return read_override(
            self._settings, project_id=project_id, workspace_id=workspace_id
        )

    @property
    def compression_metrics(self) -> list[context_compression.CompressionTrace]:
        """Alias for :attr:`compression_traces` (F-080-AC-2)."""
        return self.compression_traces

    @property
    def compression_decisions(self) -> list[context_compression.CompressionTrace]:
        """Alias for :attr:`compression_traces` (F-080-AC-2)."""
        return self.compression_traces

    def _compression_mode(self) -> str:
        """The compression mode for the next attempt; any read fault means off."""
        if self._settings is None:
            return context_compression.DEFAULT_MODE
        try:
            project_id, workspace_id = self._project_id, self._workspace_id
            if project_id is None and workspace_id is None:
                project_id, workspace_id = active_scope_ids(_scope_connection(self._settings))
            return context_compression.read_mode(
                self._settings, project_id=project_id, workspace_id=workspace_id
            )
        except Exception:
            return context_compression.DEFAULT_MODE

    #: Setting whose ``auto`` flag lets an unnamed step be handed a declared skill.
    AUTO_SKILLS_KEY = "skills.selection"

    def _auto_skills_enabled(self) -> bool:
        """Whether a step that named no skill still gets the declared match.

        ``skills.selection.auto`` (default true) is read from the global layer; a
        store that does not declare the key, or a fault, keeps the default, so an
        empty settings catalog cannot silently turn the feature off.
        """
        settings = self._settings
        if settings is None:
            return True
        try:
            resolved = settings.resolve(key=self.AUTO_SKILLS_KEY, scope="global", scope_id="")
        except Exception:
            return True
        if not getattr(resolved, "is_set", False):
            return True
        value = resolved.value
        if isinstance(value, dict):
            return bool(value.get("auto", True))
        return True

    def governing_pins(self) -> dict[str, Any]:
        """The merged ``skills.pins`` a load at this runtime's scope obeys (R-A).

        Read per step like the override, so a pin written between steps changes the
        next load without a restart. The merge is ``manage.governing_pins`` — global,
        then this runtime's workspace, then its project, the narrower layer winning
        per skill id — i.e. exactly the map the inventory and the upgrade gate read,
        so a workspace pin stays visible at load while a project pin exists and a
        skill cannot be pinned in one ladder and unpinned in the other. ``{}`` when
        nothing is pinned; a storage fault still raises.
        """
        if self._settings is None:
            return {}
        from app.skills.manage import governing_pins

        project_id, workspace_id = self._project_id, self._workspace_id
        if project_id is None and workspace_id is None:
            project_id, workspace_id = active_scope_ids(_scope_connection(self._settings))
        return governing_pins(self._settings, project_id=project_id, workspace_id=workspace_id)

    # -- M-028: role, profile and prompt refs -------------------------------

    @property
    def role(self) -> str | None:
        """The canonical catalog role this runtime speaks for (``None`` = baseline)."""
        return self._role

    @property
    def last_prompt_ref(self) -> dict[str, Any] | None:
        """The prompt ref of the last step: ``{step_key, prompt_id, prompt_version}``."""
        return dict(self._last_prompt_ref) if self._last_prompt_ref is not None else None

    def _scope_ids(self) -> tuple[str | None, str | None]:
        project_id, workspace_id = self._project_id, self._workspace_id
        if project_id is None and workspace_id is None:
            try:
                project_id, workspace_id = active_scope_ids(_scope_connection(self._settings))
            except Exception:
                project_id, workspace_id = None, None
        if project_id is not None and workspace_id is None:
            # A project-only runtime still obeys its workspace layer: derive the
            # workspace the project lives in (M-028 ladder global>workspace>project).
            try:
                from app.settings.resolve import check_scope

                workspace_id = check_scope(
                    _scope_connection(self._settings), "project", project_id
                ).workspace_id
            except Exception:
                pass
        return project_id, workspace_id

    def _profile_for_step(self, role: str | None = None) -> dict[str, Any] | None:
        """The effective profile of a role; deterministic roles read none."""
        effective = self._role if role is None else role
        if effective is None or effective not in catalog.LLM_ROLES or self._settings is None:
            return None
        project_id, workspace_id = self._scope_ids()
        try:
            profile = read_profile(
                self._settings, effective, project_id=project_id, workspace_id=workspace_id
            )
        except Exception:
            return None
        return profile if isinstance(profile, dict) and profile else None

    def _resolve_step_prompt(
        self,
        profile: dict[str, Any] | None,
        *,
        role: str | None = None,
        prompt_values: dict[str, Any] | None = None,
    ) -> tuple[str, tuple[str, str]]:
        """The system text for a role-bound LLM step plus its ``(id, version)`` ref."""
        effective = self._role if role is None else role
        assert effective is not None
        prompt_id = str((profile or {}).get("prompt_id") or effective)
        prompt_version = str(
            (profile or {}).get("prompt_version") or DEFAULT_PROMPT_VERSION
        )
        project_id, workspace_id = self._scope_ids()
        try:
            resolved = resolve_prompt(
                self._settings,
                prompt_id,
                prompt_version,
                project_id=project_id,
                workspace_id=workspace_id,
            )
        except Exception:
            resolved = ResolvedPrompt(
                text=get_template(effective, DEFAULT_PROMPT_VERSION).text,
                prompt_id=effective,
                prompt_version=DEFAULT_PROMPT_VERSION,
                source="default",
            )
        text = resolved.text
        if prompt_values:
            # M-028 / F-095: thread caller values into the single-pass render; only
            # the template's allowlisted ``{ident}`` placeholders are substituted.
            try:
                template = get_template(resolved.prompt_id, resolved.prompt_version)
                text = render(
                    PromptTemplate(
                        template.prompt_id,
                        template.version,
                        resolved.text,
                        template.placeholders,
                        template.max_chars,
                    ),
                    prompt_values,
                )
            except Exception:
                text = resolved.text
        return text, (resolved.prompt_id, resolved.prompt_version)

    def preview(
        self,
        *,
        text: str = "",
        task_type: str = "",
        context_items: int = 0,
        required_tools: int = 0,
        ambiguity_markers: int = 0,
        retry_count: int = 0,
        artifact_kind: str = "",
    ) -> dict[str, Any]:
        """What the next step would decide for this prompt — no provider call.

        The shape is the read model F-062-AC-5/BR-7 names: eight keys, no
        ``override_scope`` and no user-facing mode.
        """
        signals = TaskSignals(
            prompt_chars=len(text or ""),
            context_items=int(context_items or 0),
            required_tools=int(required_tools or 0),
            ambiguity_markers=int(ambiguity_markers or 0),
            retry_count=int(retry_count or 0),
            task_class=task_type or "",
            artifact_kind=artifact_kind or "",
        )
        auto = decide_effort(task_signals=signals)
        override = self.reasoning_override()
        level = override.level if override is not None else auto.level
        reason = (
            override.reason.value
            if override is not None
            else ReasoningReason.AUTO_COMPLEXITY.value
        )
        declared = declared_efforts(self._llm)
        effort = remap_effort(level, declared)
        return {
            "level": level,
            "score": auto.score,
            "reason": reason,
            "effort": effort,
            "effort_sent": effort if declared else None,
            "max_tokens_multiplier": MAX_TOKENS_MULTIPLIER[level],
            "factors": [
                {"factor": name, "points": points}
                for name, points in factor_breakdown(signals)
            ],
            "policy_version": POLICY_VERSION,
        }

    def attempt_ceiling(self, max_tokens: int | None, level: str) -> int:
        """The answer budget one attempt is allowed to spend (OD-4)."""
        return ceiling_for(max_tokens, level)

    @property
    def tokens_used(self) -> int:
        return self._tokens_used

    @staticmethod
    def _ledger_wrap(llm: Any, settings: Any) -> Any:
        """Wrap a non-ledgered client when a settings store is present (AC-2/AC-3)."""
        if settings is None or callable(getattr(llm, "bind_context", None)):
            return llm
        return LedgeredClient(
            llm,
            provider_id=str(getattr(llm, "provider_id", "") or "unassigned"),
            model=str(getattr(llm, "model", "") or "unassigned"),
            ledger=UsageLedger(connection_for(settings)),
        )

    # -- M-029 / F-097: run-level usage budget ------------------------------

    def _usage_spent(self, *, exclude_memory: int = 0) -> tuple[int, Any]:
        """``(tokens, cost)`` already spent in this run (ledger when known).

        ``exclude_memory`` drops the charge of the adapter call that is about to
        run when falling back to the in-memory total, so a re-check before a
        tool round does not count the same charge twice.
        """
        connection = connection_for(self._settings)
        if self._run_id is not None and connection is not None:
            try:
                return spent_totals(connection, run_id=self._run_id)
            except Exception:  # noqa: BLE001 - an unreadable ledger falls back
                pass
        from decimal import Decimal

        tokens = max(0, self._tokens_used - exclude_memory)
        cost = estimate_cost(tokens, self._bound_model()) if tokens else Decimal(0)
        return tokens, cost if cost is not None else None

    def _bound_model(self) -> str | None:
        client = getattr(self._llm, "inner", self._llm)
        model = getattr(client, "model", None)
        return model if isinstance(model, str) and model else None

    def _check_usage_budget(
        self,
        step_key: str,
        charge: int,
        attempts: int,
        errors: tuple[str, ...],
        *,
        exclude_memory: int = 0,
    ) -> None:
        """Refuse a call that would exceed the run's token or cost limit (OD-1).

        Limits resolve down the M-015 ladder for this runtime's project/workspace
        (review B1), so a cap written at project scope is the one enforced.
        """
        if self._settings is None:
            return
        project_id, workspace_id = self._scope_ids()
        max_tokens, max_cost, _ = read_usage_settings(
            self._settings, project_id=project_id, workspace_id=workspace_id
        )
        if max_tokens is None and max_cost is None:
            return
        spent_tokens, spent_cost = self._usage_spent(exclude_memory=exclude_memory)
        if max_tokens is not None and spent_tokens + charge > max_tokens:
            self._raise_budget(step_key, "tokens", max_tokens, spent_tokens, charge, attempts, errors)
        if max_cost is not None:
            from decimal import Decimal

            estimate = estimate_cost(charge, self._bound_model())
            if estimate is not None:
                spent_value = Decimal(str(spent_cost)) if spent_cost is not None else Decimal(0)
                if spent_value + estimate > max_cost:
                    self._raise_budget(
                        step_key, "cost", max_cost, spent_cost, estimate, attempts, errors
                    )

    def _raise_budget(
        self,
        step_key: str,
        kind: str,
        limit: Any,
        spent: Any,
        estimated: Any,
        attempts: int,
        errors: tuple[str, ...],
    ) -> None:
        self.records.append(
            StepRecord(step_key, "FAILED", attempts, self._tokens_used, None, None)
        )
        raise BudgetExceeded(step_key, kind, limit, spent, estimated, attempts, errors)

    @property
    def llm(self) -> LLMClient:
        """The client this runtime drives (M-016/F-060: inspectable binding seam)."""
        return getattr(self._llm, "inner", self._llm)

    @property
    def client(self) -> LLMClient:
        """Alias kept for callers that name the model backend ``client``."""
        return getattr(self._llm, "inner", self._llm)

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> str:
        """Plain completion through the driven client, binding fallback included."""
        return self._ledgered.complete(
            system=system,
            user=user,
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            temperature=temperature,
        )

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

    @staticmethod
    def _augment(system: str, prompt: str) -> str:
        """The system text the model receives: the selection prompt appended (R-B).

        One rule for the selection gate and for the per-attempt charge, so the two
        cannot count a different prompt length for the same call.
        """
        return system if not prompt else system + "\n\n" + mask(prompt)

    def _selection_source(self, pins: Any = None) -> Any:
        """The resolved extensions the step selects from (active, else last load).

        ``pins`` (M-019 D-4) returns the pinned *view* of that source: the process
        cache is never rewritten, so an unpinned step in this process still sees
        the tree winner while a pinned step loads the pinned copy.
        """
        try:
            from app.extensions import hooks

            active = hooks.active()
        except Exception:  # pragma: no cover - extensions seam unavailable
            active = None
        source = active
        if source is None:
            from app.extensions.loader import last_load

            source = last_load()
        if not pins or source is None:
            return source
        from app.extensions.loader import apply_pins

        return apply_pins(source, pins)

    def _select_skills(
        self,
        step_key: str,
        skills: Any,
        context: Any,
        mcp_states: Any,
        system: str,
        user: str,
        max_tokens: int | None,
        pins: Any = None,
    ) -> Any:
        """Run F-069 selection once per step and record its trace.

        ``None`` means the step never asked for skills, so no row is written and
        behaviour is exactly the pre-M-019 step.
        """
        skill_ids = tuple(str(item) for item in (skills or ()))
        from app.extensions.skills.registry import SkillRegistry
        from app.skills.selection import RunContext, trace_for

        source = self._selection_source(pins)
        registry = SkillRegistry(source if source is not None else ())
        if not skill_ids and self._auto_skills_enabled():
            # The request named no skill: the declared set proposes the ones its own
            # descriptions talk about, and the gate below still decides each — an
            # automatic pick that fails ``when``/requires/budget is refused with a
            # reason, never force-appended.
            skill_ids = registry.auto_select(user)
        if not skill_ids and context is None:
            return None
        select_kwargs = {
            "context": context if context is not None else RunContext(),
            "mcp_states": mcp_states or {},
            "remaining_budget": self.remaining_budget,
        }
        charge = self.attempt_charge(system, user, max_tokens)
        outcome = registry.select(skill_ids, charge=charge, **select_kwargs)
        if outcome.prompt:
            # R-B: the appended prompt is part of what the model receives, so the gate
            # re-decides on the augmented cost: a skill whose prompt pushes the attempt
            # over its own budget or over the remaining one is refused here, with a
            # reason, instead of being admitted and then charged more than the gate saw.
            charge = self.attempt_charge(self._augment(system, outcome.prompt), user, max_tokens)
            outcome = registry.select(skill_ids, charge=charge, **select_kwargs)
            if outcome.prompt:
                # A narrower selection appends a shorter prompt; charge that one, so
                # the trace and ``run_step`` (same ``_augment``, same augmented text)
                # account for the same attempt.
                charge = self.attempt_charge(
                    self._augment(system, outcome.prompt), user, max_tokens
                )
        trace = trace_for(outcome, step_key=step_key, charge=charge)
        # One append to this runtime's bounded store — ``selection_traces`` is it.
        self.selection_trail.append(trace, store=self._trail_store)
        return outcome

    def _required_servers(self, selected: Any, pins: Any) -> tuple[str, ...]:
        """The MCP servers the selected skills declare they need, de-duplicated."""
        if not selected:
            return ()
        source = self._selection_source(pins)
        if source is None:
            return ()
        from app.extensions.skills.registry import SkillRegistry

        registry = SkillRegistry(source)
        wanted: list[str] = []
        for entry in selected:
            manifest = registry.get(str(getattr(entry, "skill_id", "")))
            if manifest is None:
                continue
            requires = getattr(manifest, "requires", None)
            values = (
                requires.get("mcp")
                if isinstance(requires, dict)
                else getattr(requires, "mcp", None)
            )
            for item in values or ():
                if str(item) not in wanted:
                    wanted.append(str(item))
        return tuple(wanted)

    def _complete_with_tools(
        self,
        call_kwargs: dict[str, Any],
        tool_defs: Any,
        step_key: str,
        registry: Any,
        rules: Any,
        role: str | None,
        max_rounds: int,
        attempts: int = 1,
        *,
        invocation_key: str | None = None,
    ) -> str:
        """One assistant turn plus the tool rounds it asks for (bounded, policy-gated).

        Only the definitions handed in are offered. Each requested call runs
        through ``app.mcp.tool_calling.execute`` (policy, then gateway) and its
        JSON result is fed back as a ``tool`` message, so the model sees what
        actually happened — including a refusal. The last round offers no tools,
        which forces an answer instead of another request.
        """
        from app.llm.adapter import LLMReply
        from app.mcp.tool_calling import execute as run_tool

        chat = getattr(self._ledgered, "chat", None)
        if not callable(chat):
            raise LLMError("the configured client cannot call tools")
        reply_with = cast("Any", chat)
        ledger_key = invocation_key or step_key
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": call_kwargs["system"]},
            {"role": "user", "content": call_kwargs["user"]},
        ]
        extra = {
            key: value
            for key, value in call_kwargs.items()
            if key not in {"system", "user"}
        }
        #: The prompt text each round *adds*; round 1 adds nothing because the first
        #: attempt was already charged by run_step before the call.
        pending: list[str] = []
        rounds = max(int(max_rounds), 0)
        # The tool definitions are part of every tool-offering prompt on the wire.
        tool_defs_text = json.dumps(mask_value(tool_defs), ensure_ascii=False)
        # M-029 SEC-M029-C1: the run budget gates EVERY adapter call, not only
        # attempt 1 — round 1 with the attempt charge run_step checked, each later
        # round with the prompt it adds, the final chat with its prompt + ceiling.
        attempt_charge = self.attempt_charge(
            call_kwargs["system"], call_kwargs["user"], call_kwargs.get("max_tokens")
        )
        first_round_in_flight = attempt_charge
        if rounds:
            first_round_in_flight += self._charge_tool_round(
                [tool_defs_text], step_key=step_key, attempts=attempts
            )
        for round_no in range(1, rounds + 1):
            if round_no > 1:
                round_charge = self._charge_tool_round(
                    [*pending, tool_defs_text],
                    step_key=step_key,
                    attempts=attempts,
                )
                self._check_usage_budget(
                    step_key, round_charge, attempts, (), exclude_memory=round_charge
                )
            else:
                # Round 1 re-states the attempt gate against the ledger view (no
                # row for this step yet) before the first provider request leaves.
                self._check_usage_budget(
                    step_key,
                    attempt_charge,
                    attempts,
                    (),
                    exclude_memory=first_round_in_flight,
                )
            # Zero-leak outbound (ADR-006): every message and tool definition is
            # masked again at the provider boundary, including the assistant
            # turn's tool arguments and the tool result fed back to the model.
            reply: LLMReply = reply_with(
                messages=mask_value(messages),
                tools=mask_value(tool_defs),
                **extra,
            )
            if not reply.tool_calls:
                return reply.content
            assistant = self._assistant_turn(reply)
            messages.append(assistant)
            pending.append(json.dumps(assistant, ensure_ascii=False))
            for call in reply.tool_calls:
                outcome = run_tool(
                    registry,
                    call.name,
                    call.arguments,
                    rules=rules,
                    role=role,
                    run_id=ledger_key,
                    ledger=self.mcp_ledger,
                )
                self.tool_calls.append(
                    {
                        "step_key": step_key,
                        "round": round_no,
                        "tool": call.name,
                        "arguments": mask_value(call.arguments),
                        "ok": bool(outcome.get("ok")),
                        "reason": outcome.get("reason"),
                    }
                )
                tool_message = {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(mask_value(outcome), ensure_ascii=False),
                }
                messages.append(tool_message)
                pending.append(json.dumps(tool_message, ensure_ascii=False))
        # The forced final call (tools=None) is an extra completion: charge its
        # added prompt and, when a tool loop ran, its answer ceiling too.
        final_charge = self._charge_tool_round(
            pending,
            step_key=step_key,
            attempts=attempts,
            max_tokens=(extra.get("max_tokens") or 0) if rounds else 0,
        )
        self._check_usage_budget(
            step_key, final_charge, attempts, (), exclude_memory=final_charge
        )
        final: LLMReply = reply_with(
            messages=mask_value(messages), tools=None, **extra
        )
        return final.content

    def _charge_tool_round(
        self,
        pending: list[str],
        *,
        step_key: str,
        attempts: int,
        max_tokens: int = 0,
    ) -> int:
        """Charge the prompt a tool round adds, once, to this step's token total.

        Priced on prompt text only (not the answer ceiling): round 1 was charged
        before the call, so charging the delta keeps ``StepRecord.tokens`` honest
        without double-counting the attempt. The budget is enforced in every
        tool round too, not only at attempt 1: an extra round that would exceed
        the budget fails the step with ``budget_exceeded``. Returns the charge so
        the caller can hand it to the run-level usage gate (SEC-M029-C1).
        """
        if not pending and not max_tokens:
            return 0
        charge = self.attempt_charge("\n".join(pending), "", max_tokens)
        if self._budget is not None and self._tokens_used + charge > self._budget:
            raise StepFailed(step_key, "budget_exceeded", attempts)
        self._tokens_used += charge
        pending.clear()
        return charge

    @staticmethod
    def _assistant_turn(reply: Any) -> dict[str, Any]:
        """The assistant message that carries the calls back to the provider."""
        return {
            "role": "assistant",
            "content": reply.content or None,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": json.dumps(mask_value(call.arguments)),
                    },
                }
                for call in reply.tool_calls
            ],
        }

    def run_step(
        self,
        step_key: str,
        *,
        system: str,
        user: str,
        schema: type[SchemaT],
        max_tokens: int | None = None,
        skills: Any = (),
        context: Any = None,
        mcp_states: Any = None,
        skill_pins: Any = None,
        mcp_servers: Any = (),
        mcp_registry: Any = None,
        mcp_rules: Any = (),
        mcp_role: str | None = None,
        max_tool_rounds: int = 4,
        role: str | None = None,
        prompt_values: dict[str, Any] | None = None,
        context_items: int | None = None,
        required_tools: int | None = None,
        ambiguity_markers: int | None = None,
        artifact_kind: str | None = None,
    ) -> SchemaT:
        """Execute one agent step through the pre-call gate and the post-call hook.

        ``skills``/``context`` opt a step into F-069 selection: the registry
        decides which requested skills this step may use, one closed reason per
        refusal, and appends that decision to ``selection_traces``. A rejected
        skill never stops the step — it runs with what survived.

        ``skill_pins`` (M-019 D-4) makes the step load the pinned copy of a skill
        instead of the tree winner; omitted, the map resolved from ``skills.pins``
        at this runtime's layer applies, so AC-9 holds without every caller wiring
        it. ``{}`` is the explicit "pin nothing" that keeps pre-M-019 behaviour.

        ``mcp_servers`` opts the step into model-driven tool calling: only those
        servers' live tools are described to the model (omitted, the servers come
        from the selected skills' ``requires.mcp``). Every requested call is
        re-checked by ``mcp_rules`` and run through the MCP gateway, and the loop
        stops after ``max_tool_rounds`` rounds. No registry, or no allowed tool,
        means the step is a plain completion again.
        """
        replayed = self._replay.get(step_key)
        if replayed is not None:
            # D-04: redelivered step replays its stored result; keep the prompt
            # ref only when it belongs to this same step (never a stale sibling).
            if (
                self._last_prompt_ref is not None
                and self._last_prompt_ref.get("step_key") != step_key
            ):
                self._last_prompt_ref = None
            return cast("SchemaT", replayed)
        self._invocation_seq += 1
        invocation_key = f"{step_key}#{self._invocation_seq}"
        # M-028 / F-093 + F-095: a role-bound LLM step reads its role's profile
        # once per step and sends the selected prompt text (profile ref -> override
        # -> default). ``role`` overrides the constructor's role for this step; a
        # roleless step keeps the caller's system byte-for-byte.
        self._last_prompt_ref = None
        step_role = catalog.normalize_role(role) if role is not None else self._role
        profile = self._profile_for_step(step_role)
        prompt_ref: tuple[str, str] | None = None
        if step_role is not None and step_role in catalog.LLM_ROLES:
            system, prompt_ref = self._resolve_step_prompt(
                profile, role=step_role, prompt_values=prompt_values
            )
            self._last_prompt_ref = {
                "step_key": step_key,
                "prompt_id": prompt_ref[0],
                "prompt_version": prompt_ref[1],
            }
        effective_role = (
            str(profile["mcp_policy_role"])
            if profile is not None and profile.get("mcp_policy_role")
            else mcp_role
        )
        if effective_role is None and step_role is not None:
            effective_role = catalog.mcp_policy_role(step_role)
        step_budget = self._budget
        profile_budget = (profile or {}).get("budget_tokens")
        if isinstance(profile_budget, int) and not isinstance(profile_budget, bool):
            step_budget = (
                profile_budget if step_budget is None else min(step_budget, profile_budget)
            )
        pins = skill_pins if skill_pins is not None else self._skill_pins
        if pins is None:
            pins = self.governing_pins()
        # pre-call hook (D-05): mask both sides, then gate on the token budget
        masked_system = mask(system)
        masked_user = mask(user)
        allowlist = (profile or {}).get("skill_allowlist")
        declared_skills: Any = skills
        if isinstance(allowlist, list):
            allowed_ids = {str(item) for item in allowlist}
            declared_skills = tuple(
                str(item) for item in (skills or ()) if str(item) in allowed_ids
            )
        selection = self._select_skills(
            step_key, declared_skills, context, mcp_states, masked_system, masked_user, max_tokens, pins
        )
        if selection is not None and selection.prompt:
            masked_system = self._augment(masked_system, selection.prompt)
        servers = tuple(str(item) for item in (mcp_servers or ()))
        if not servers and selection is not None:
            servers = self._required_servers(selection.selected, pins)
        tool_defs: tuple[dict[str, Any], ...] = ()
        if servers and mcp_registry is not None:
            from app.mcp.tool_calling import tool_definitions

            tool_defs = tool_definitions(
                mcp_registry, servers, rules=tuple(mcp_rules or ()), role=effective_role
            )
        # M-017: the override is read once per step, so all attempts agree (F-062-AC-2).
        override = self.reasoning_override()
        kill = kill_switch_enabled()
        # M-030 / F-101 (AC-13): opt-in calibration. Default/absent flag or a
        # missing/unusable scorecard row leaves the frozen m017 bands untouched.
        calibration_thresholds: tuple[int, int, int] | None = None
        if self._settings is not None:
            cal_project, cal_workspace = self._project_id, self._workspace_id
            if cal_project is None or cal_workspace is None:
                active_project, active_workspace = active_scope_ids(
                    _scope_connection(self._settings)
                )
                cal_project = cal_project if cal_project is not None else active_project
                cal_workspace = (
                    cal_workspace if cal_workspace is not None else active_workspace
                )
            calibration = calibration_for(
                self._settings,
                _scope_connection(self._settings),
                project_id=cal_project,
                workspace_id=cal_workspace,
            )
            if calibration.score is not None:
                calibration_thresholds = calibration.thresholds
        errors: list[str] = []
        attempts = 0
        for attempt_no in range(1, self._max_retries + 2):  # initial + retries
            attempts = attempt_no
            prompt_user = masked_user
            if attempt_no > 1:
                # the retry suffix carries error text, so it is masked too:
                # everything sent to the LLM passes the masker, no exception
                prompt_user = mask(masked_user + _retry_suffix(errors))
            prompt_chars = len(masked_system) + len(prompt_user)
            task_class = step_key.split(".", 1)[0]
            derived_ambiguity = count_ambiguity_markers(
                masked_system + "\n" + prompt_user
            )
            if context_items is not None:
                effective_context = context_items
            elif selection is not None:
                effective_context = len(getattr(selection, "selected", ()) or ())
            else:
                effective_context = 0
            effective_tools = (
                required_tools if required_tools is not None else len(tool_defs or ())
            )
            effective_ambiguity = (
                ambiguity_markers if ambiguity_markers is not None else derived_ambiguity
            )
            effective_kind = artifact_kind if artifact_kind is not None else ""
            signals = TaskSignals(
                prompt_chars=prompt_chars,
                context_items=int(effective_context or 0),
                required_tools=int(effective_tools or 0),
                ambiguity_markers=int(effective_ambiguity or 0),
                retry_count=attempt_no - 1,
                task_class=task_class,
                artifact_kind=str(effective_kind or ""),
            )
            declared = declared_efforts(self._llm)
            auto = decide_effort(
                task_signals=signals,
                supported=declared,
                band_thresholds=calibration_thresholds,
            )
            base_level = decide_effort(
                task_signals=TaskSignals(prompt_chars=prompt_chars, task_class=task_class),
                band_thresholds=calibration_thresholds,
            ).level
            if override is not None:
                level, reason = override.level, override.reason.value
            elif attempt_no == 1:
                level = auto.level
                reason = ReasoningReason.AUTO_COMPLEXITY.value
            else:
                # F-062-AC-4: at most one band above the attempt-1 band, whatever
                # the retry term scores — the clamp wins over the raw band.
                cap = LEVELS[min(LEVEL_ORDER[base_level] + 1, len(LEVELS) - 1)]
                level = min(auto.level, cap, key=LEVEL_ORDER.__getitem__)
                reason = ReasoningReason.RETRY_ESCALATION.value
            # M-030 / F-101 (AC-11): a role profile's effort floor/ceiling clamps
            # the chosen band; a changed band names profile_clamp as its reason.
            level, clamped = clamp_level(
                level,
                (profile or {}).get("effort_min"),
                (profile or {}).get("effort_max"),
            )
            if clamped:
                reason = ReasoningReason.PROFILE_CLAMP.value
            effort = remap_effort(level, declared)
            if kill:
                reason = ReasoningReason.KILL_SWITCH.value
            effort_sent = None if kill or not declared else effort
            # F-063-AC-3 / BR-063-3: an explicit max_tokens is forwarded unchanged;
            # otherwise the M-016 binding base is scaled by the level multiplier and
            # becomes the ceiling on the wire, in the trail and in the charge.
            explicit = max_tokens is not None
            base = max_tokens if explicit else self._base_max_tokens
            wire_max_tokens = (
                max_tokens
                if explicit
                else (ceiling_for(base, level, explicit=False) if base else None)
            )
            # M-028 / F-093: ``max_tokens_cap`` caps the computed ceiling, never
            # raises it; with no wire ceiling at all the cap applies alone.
            profile_cap = (profile or {}).get("max_tokens_cap")
            if profile_cap is not None:
                wire_max_tokens = (
                    int(profile_cap)
                    if wire_max_tokens is None
                    else min(wire_max_tokens, int(profile_cap))
                )
            # M-023/F-080 (ADR-020): mask -> compress -> budget -> adapter. The
            # compressor only sees the masked pair; M-017 signals above read the
            # pre-compression length, so level/effort/charge stay identical to
            # mode=off. A compressor fault or failed safety check is fail-open:
            # the masked originals go out and the trace records compression.failed.
            mode = self._compression_mode()
            tokens_before = estimate_tokens(masked_system, prompt_user)
            send_system, send_user = masked_system, prompt_user
            event: str | None = None
            outcome = "off"
            if mode == "lossless":
                try:
                    candidate_system, candidate_user = context_compression.compress_pair(
                        masked_system, prompt_user
                    )
                    if not context_compression.verify(
                        masked_system, prompt_user, candidate_system, candidate_user
                    ):
                        raise ValueError("compressed output failed verification")
                except Exception:
                    event = context_compression.FAILED_EVENT
                    outcome = "fallback"
                else:
                    send_system, send_user = candidate_system, candidate_user
                    outcome = "compressed"
            tokens_after = estimate_tokens(send_system, send_user)
            self.compression_traces.append(
                context_compression.CompressionTrace(
                    step_key=step_key,
                    attempt=attempt_no,
                    mode=mode,
                    tokens_before=tokens_before,
                    tokens_after=tokens_after,
                    tokens_saved=tokens_before - tokens_after,
                    event=event,
                    outcome=outcome,
                )
            )
            # Bounded like selection_trail (500): keep the newest traces.
            if len(self.compression_traces) > 500:
                del self.compression_traces[:-500]
            charge = self.attempt_charge(send_system, send_user, wire_max_tokens)
            # M-014 / ADR-013 (C9/D7): the extension gate sees THIS attempt's
            # charge and the remaining budget — ``requires.mcp`` first, then the
            # budget. No extension set => no-op, so M-004 behaviour is unchanged.
            from app.extensions.hooks import before_step as _ext_before_step

            try:
                _ext_before_step(
                    None,
                    self,
                    step_key=step_key,
                    pins=pins,
                    system=send_system,
                    user=send_user,
                    max_tokens=wire_max_tokens,
                )
            except StepFailed:
                # the refusal is a recorded step failure, like the budget check
                self.records.append(
                    StepRecord(
                        step_key,
                        "FAILED",
                        attempts,
                        self._tokens_used,
                        prompt_ref[0] if prompt_ref else None,
                        prompt_ref[1] if prompt_ref else None,
                    )
                )
                raise
            if step_budget is not None and self._tokens_used + charge > step_budget:
                self.records.append(
                    StepRecord(
                        step_key,
                        "FAILED",
                        attempts,
                        self._tokens_used,
                        prompt_ref[0] if prompt_ref else None,
                        prompt_ref[1] if prompt_ref else None,
                    )
                )
                raise StepFailed(step_key, "budget_exceeded", attempts, tuple(errors))
            # M-029 / F-097: the run-level token/cost budget, before any call.
            self._check_usage_budget(step_key, charge, attempts, tuple(errors))
            self._tokens_used += charge
            self.reasoning_decisions.append(
                ReasoningTrace(
                    step_key=step_key,
                    level=level,
                    score=auto.score,
                    attempt=attempt_no,
                    reason=parse_reason(reason).value,
                    effort=effort,
                    effort_sent=effort_sent,
                    token_ceiling=wire_max_tokens,
                    override_scope=override.scope if override is not None else None,
                    signals=signals,
                )
            )
            call_kwargs: dict[str, Any] = {
                "system": send_system,
                "user": send_user,
                "max_tokens": wire_max_tokens,
            }
            if effort_sent is not None:
                call_kwargs["reasoning_effort"] = effort_sent
            # M-028 / F-093: the profile temperature reaches the adapter only when
            # non-zero, so a default/roleless step keeps its pre-M-028 payload.
            step_temperature = float((profile or {}).get("temperature") or 0.0)
            if step_temperature > 0.0:
                call_kwargs["temperature"] = step_temperature
            # M-029 / F-096: tell a ledgered client which step/run this call is, so
            # the row it writes carries the right run, role and prompt ref.
            binder = getattr(self._ledgered, "bind_context", None)
            if callable(binder):
                binder(
                    CallContext(
                        run_id=self._run_id,
                        step_key=step_key,
                        role=self._role,
                        tier=self._tier_label,
                        prompt_id=prompt_ref[0] if prompt_ref else None,
                        prompt_version=prompt_ref[1] if prompt_ref else None,
                    )
                )
            try:
                if tool_defs:
                    raw = self._complete_with_tools(
                        call_kwargs,
                        tool_defs,
                        step_key,
                        mcp_registry,
                        tuple(mcp_rules or ()),
                        effective_role,
                        max_tool_rounds,
                        attempts,
                        invocation_key=invocation_key,
                    )
                else:
                    raw = self._ledgered.complete(**call_kwargs)
            except StepFailed:
                # A budget refusal raised inside the tool loop already recorded
                # its FAILED step (``_raise_budget``); do not append a second one.
                last = self.records[-1] if self.records else None
                if not (last is not None and last.step_key == step_key and last.status == "FAILED"):
                    self.records.append(
                        StepRecord(
                            step_key,
                            "FAILED",
                            attempts,
                            self._tokens_used,
                            prompt_ref[0] if prompt_ref else None,
                            prompt_ref[1] if prompt_ref else None,
                        )
                    )
                raise
            except ProviderUnavailable as exc:
                # M-029 / F-098: a breaker refusal fails the step once — no retry
                # and no provider request (AC-14).
                self.records.append(
                    StepRecord(
                        step_key,
                        "FAILED",
                        attempts,
                        self._tokens_used,
                        prompt_ref[0] if prompt_ref else None,
                        prompt_ref[1] if prompt_ref else None,
                    )
                )
                raise StepFailed(
                    step_key, "provider_unavailable", attempts, (mask(str(exc)),)
                ) from exc
            except LLMError as exc:
                # DD-3: mask at collection, not only on the way out to the LLM
                errors.append(mask(f"llm transport error: {exc}"))
                continue
            if not isinstance(raw, str):
                # Some clients return an LLMReply for complete(); parse its text.
                raw = getattr(raw, "content", None) or ""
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
                StepRecord(
                    step_key,
                    "SUCCEEDED",
                    attempts,
                    self._tokens_used,
                    prompt_ref[0] if prompt_ref else None,
                    prompt_ref[1] if prompt_ref else None,
                )
            )
            return model
        self.records.append(
            StepRecord(
                step_key,
                "FAILED",
                attempts,
                self._tokens_used,
                prompt_ref[0] if prompt_ref else None,
                prompt_ref[1] if prompt_ref else None,
            )
        )
        raise StepFailed(step_key, "retries_exhausted", attempts, tuple(errors))
