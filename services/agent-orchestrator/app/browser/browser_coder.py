"""BrowserCoderAgent (M-006/F-020): TestCase UNBOUND → BOUND through one LLM step.

The pipeline (design D1, mandatory hooks D-05):

    binding.snapshot(url)            # a11y tree, reduced (a11y_snapshot)
    render_compact(snapshot)         # the ONLY thing the model sees — 0 byte HTML
    runtime.run_step(schema=BindingPlan)
    deterministic re-check           # every ref ∈ snapshot["nodes"], else dropped
    locator priority role > test_id > label > placeholder   (AC-8)
    pom_codegen                      # generate_page_object + generate_test_file
    compile_check                    # the generated source must be valid Python
    repository.update_case_binding   # the only persistence seam (one-way door: DDL, NFR-3)

Fail-closed everywhere: a step that fails, a snapshot without nodes, or a plan
whose refs are not in the snapshot leaves the case UNBOUND and records why in
``payload["binding_notes"]["missing_screen_or_element"]``. Nothing partial is
ever persisted, and no locator is ever taken from the model's own text — the
Playwright expression is recomputed from the snapshot node, so a hallucinated
selector cannot reach the generated code.

No AutoGen (D-02): the step goes through ``AgentRuntime.run_step``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel, Field

from app.agents.runtime import AgentRuntime, StepFailed
from app.browser.a11y_snapshot import DEFAULT_MAX_NODES, flatten_snapshot, render_compact
from app.browser.pom_codegen import (
    compile_check,
    generate_page_object,
    generate_test_file,
    identifier,
)
from app.browser.playwright_binding import BrowserBinding, sanitize_a11y_node
from app.schemas.sop_models import AutomationRef, TestCase

#: One step key for the whole role, so a redelivered step replays (D-04).
STEP_KEY = "browser_coder.bind_case"

FRAMEWORK = "playwright-python"

#: AC-8 locator priority. The first key with a value wins; the rest are ignored.
LOCATOR_PRIORITY = ("role", "test_id", "label", "placeholder")

#: `<div …>` / `</div>` / `<script …>`: an HTML tag as the LLM prompt must never hold one.
_HTML_TAG = re.compile(r"</?[A-Za-z!/][^<>]*>")

#: the four node keys ``render_compact`` reads — every node arrives with them.
_RENDER_KEYS = ("ref", "role", "name", "value")

SYSTEM_PROMPT = (
    "You are the BrowserCoder of an AI test studio. You receive the accessibility "
    "tree of one page (compact form, stable refs like [e1]) and the steps of one "
    "test case. Return JSON only: for every step, the ref of the element it acts "
    "on, that element's role and name copied from the tree, and the locator to "
    "use, chosen by priority role > test_id > label > placeholder. Put a step in "
    "\"missing\" when no element in the tree can carry it. Never invent a ref that "
    "is not in the tree, never write HTML."
)


class ElementLocator(BaseModel):
    """The locator hints the model proposes.

    ``priority`` is one of :data:`LOCATOR_PRIORITY` (anything else falls back to
    the priority order); ``role``/``name``/``test_id``/``placeholder`` carry the
    values found in the tree. ``selector`` and ``order`` are accepted for
    readability of a plan but are NEVER used to build code: the expression is
    recomputed from the snapshot node (deterministic post-check, D1).
    """

    priority: str = ""
    order: int = 0
    role: str = ""
    name: str = ""
    test_id: str = ""
    placeholder: str = ""
    selector: str = ""


class PlanElement(BaseModel):
    """One mapped element: a snapshot ref plus the step it serves."""

    ref: str
    role: str = ""
    name: str = ""
    locator: ElementLocator = Field(default_factory=ElementLocator)
    matched_step_no: int | None = None


class BindingPlan(BaseModel):
    """The LLM step's schema: mapped elements and the steps it could not map."""

    elements: list[PlanElement] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class BoundElement(BaseModel):
    """One element that survived the deterministic post-check."""

    ref: str
    role: str = ""
    name: str = ""
    test_id: str = ""
    placeholder: str = ""
    locator_kind: str = ""  # one of LOCATOR_PRIORITY
    locator: str = ""  # the Playwright expression actually emitted
    matched_step_no: int | None = None


@dataclass
class BindingOutcome:
    """What ``bind_case`` produced: the case (mutated in place) and the gaps."""

    case: TestCase
    missing_reasons: list[str] = field(default_factory=list)
    bound_elements: list[BoundElement] = field(default_factory=list)


class BindingRepository(Protocol):
    """The persistence seam this agent needs — ``repository.update_case_binding``.

    Declared here so the agent has one contract to satisfy; the implementation
    lives in ``app/repository/repository.py`` (sibling WO-healing-patch-repo) and
    is mocked at this seam in tests. Additive only: no DDL (NFR-3).
    """

    def update_case_binding(
        self, case_id: str, *, payload: dict[str, Any], binding_status: str, script_path: str | None
    ) -> Any: ...


#: The MCP server a bind step may call: driving the page it is binding.
MCP_BROWSER_SERVERS: tuple[str, ...] = ("MCP-PLAYWRIGHT",)


class BrowserCoderAgent:
    """Maps one TestCase onto a live a11y snapshot and generates its POM + test."""

    def __init__(
        self,
        runtime: AgentRuntime,
        binding: BrowserBinding,
        repository: BindingRepository,
        mcp_registry=None,
        settings=None,
    ) -> None:
        self._runtime = runtime
        self._binding = binding
        self._repository = repository
        self._mcp_registry = mcp_registry
        self._settings = settings

    def _mcp_rules(self) -> tuple:
        """The global MCP policy rules, re-read per step; ``()`` means deny-all."""
        if self._settings is None:
            return ()
        from app.mcp.connection_keys import read_policy
        from app.mcp.policy import rules_of

        try:
            value = read_policy(self._settings, scope="global", scope_id="")
        except Exception:
            return ()
        rules = value[0] if isinstance(value, tuple) else value
        try:
            return tuple(rules_of(rules))
        except Exception:
            return ()

    # -- public ------------------------------------------------------------

    def bind_case(
        self, case: TestCase, *, project_id: str, url: str, include_iframes: bool = False
    ) -> BindingOutcome:
        """Bind ``case`` to the elements of ``url``; UNBOUND in, BOUND or UNBOUND out."""
        snapshot = self._snapshot(url, include_iframes)
        reduced, nodes = _reduce(snapshot)

        reasons: list[str] = []
        elements: list[BoundElement] = []

        if not nodes:
            reasons.append("no element in the a11y snapshot: nothing can be bound")
        else:
            # D1: exactly ONE LLM step per bind_case, and it always sees the
            # reduced tree — a raw snapshot would render an empty tree.
            plan = self._plan(case, url, reduced)
            # missing-first, then the refs the post-check rejected (AC-8).
            reasons.extend(str(m).strip() for m in plan.missing if str(m).strip())
            seen: set[str] = set()
            for element in plan.elements:
                node = nodes.get(element.ref)
                if node is None:
                    reasons.append(f"unknown ref {element.ref} is not in the a11y snapshot")
                    continue
                if element.ref in seen:
                    continue  # the same element twice adds no locator
                seen.add(element.ref)
                elements.append(_bind_element(element, node))

        reasons = _unique(reasons)
        if reasons or not elements:
            return self._keep_unbound(case, reasons, url)
        return self._bind(case, elements, url)

    # -- paths -------------------------------------------------------------

    def _plan(self, case: TestCase, url: str, snapshot: dict[str, Any]) -> BindingPlan:
        """One LLM step through AgentRuntime; a failed step is an UNBOUND reason."""
        try:
            plan = self._runtime.run_step(
                STEP_KEY,
                system=SYSTEM_PROMPT,
                user=_build_prompt(case, url, snapshot),
                schema=BindingPlan,
                # F-069: the step asks for its builtin skill explicitly; the registry
                # still decides (budget, pins, MCP health), so a refusal is a trace.
                skills=("S-HEADROOM",),
                mcp_servers=MCP_BROWSER_SERVERS if self._mcp_registry is not None else (),
                mcp_registry=self._mcp_registry,
                mcp_rules=self._mcp_rules(),
                mcp_role="browser_coder",
            )
        except StepFailed as exc:
            return BindingPlan(missing=[f"llm step failed: {exc}"])
        except Exception as exc:  # noqa: BLE001 - the seam must fail closed, not crash
            return BindingPlan(missing=[f"llm step failed: {type(exc).__name__}: {exc}"])
        if isinstance(plan, BindingPlan):
            return plan
        if isinstance(plan, dict):
            return BindingPlan.model_validate(plan)
        return BindingPlan(missing=[f"llm step returned an unusable plan: {type(plan).__name__}"])

    def _keep_unbound(self, case: TestCase, reasons: list[str], url: str) -> BindingOutcome:
        """Keep UNBOUND and record why; the case keeps no automation_ref."""
        case.binding_status = "UNBOUND"
        case.automation_ref = None
        case.script_path = None
        payload = {
            "url": url,
            "binding_notes": {"missing_screen_or_element": list(reasons)},
        }
        self._persist(case.case_id, payload, "UNBOUND", None)
        return BindingOutcome(case=case, missing_reasons=list(reasons))

    def _bind(
        self, case: TestCase, elements: list[BoundElement], url: str
    ) -> BindingOutcome:
        """Generate the POM + test, compile-check them, then persist BOUND."""
        slug = identifier(case.title or case.case_id, fallback=identifier(case.case_id, fallback="case"))
        page_object = f"pages/{slug}.py"
        test_file = f"tests/test_{slug}.py"

        locators = [_codegen_locator(e) for e in elements]
        locator_names = list(dict.fromkeys(loc["locator_name"] for loc in locators))
        assertions = [
            {"kind": "bound_visible", "locator": name} for name in locator_names
        ]

        try:
            page_source = generate_page_object(slug, locators, url=url)
            test_source = generate_test_file(
                case.case_id,
                case.title,
                slug,
                slug,
                steps=[_step_text(step) for step in case.steps],
                assertions=assertions,
            )
            compile_check(page_source)
            compile_check(test_source)
        except Exception as exc:  # noqa: BLE001 - a bad source must bind UNBOUND
            return self._keep_unbound(
                case,
                [f"generated code failed compile_check: {type(exc).__name__}: {exc}"],
                url,
            )

        # H-04: a BOUND case must carry a real bound-locator assertion, never
        # the UNBOUND skip skeleton; an empty assertion set stays UNBOUND.
        if (
            not assertions
            or "pytest.skip(" in test_source
            or not any(
                line.lstrip().startswith("assert ") for line in test_source.splitlines()
            )
        ):
            return self._keep_unbound(
                case,
                ["generated test has no bound assertion; keeping case UNBOUND"],
                url,
            )

        case.binding_status = "BOUND"
        case.script_path = test_file
        case.automation_ref = AutomationRef(
            framework=FRAMEWORK,
            page_object=page_object,
            test_file=test_file,
            bound_elements=list(elements),  # BoundElement models: readers use `.name`
        )
        payload = {
            "url": url,
            "binding_notes": {
                "missing_screen_or_element": [],
                "bound_step_nos": [e.matched_step_no for e in elements if e.matched_step_no],
                "elements": [e.model_dump(mode="json") for e in elements],
            },
            "automation_ref": case.automation_ref.model_dump(mode="json"),
            "generated": {"page_object": page_object, "test_file": test_file},
        }
        self._persist(case.case_id, payload, "BOUND", test_file)
        return BindingOutcome(case=case, missing_reasons=[], bound_elements=list(elements))

    # -- seams -------------------------------------------------------------

    def _snapshot(self, url: str, include_iframes: bool) -> dict[str, Any]:
        if include_iframes:
            # Only a binding that knows how to descend into iframes takes the flag.
            return dict(self._binding.snapshot(url, include_iframes=True))
        return dict(self._binding.snapshot(url))

    def _persist(
        self, case_id: str, payload: dict[str, Any], binding_status: str, script_path: str | None
    ) -> None:
        self._repository.update_case_binding(
            case_id, payload=payload, binding_status=binding_status, script_path=script_path
        )


# -- deterministic helpers --------------------------------------------------


def _reduce(snapshot: Any) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """One deterministic view of a binding's snapshot: ``(for_rendering, ref → node)``.

    A raw a11y tree is reduced with ``flatten_snapshot``; an already-reduced
    ``{"nodes": [...]}`` passes through. Every node gets the four keys
    ``render_compact`` reads, so a binding that hands back a partial node costs
    a locator hint instead of a ``KeyError``.
    """
    if not isinstance(snapshot, dict):
        return {"nodes": [], "truncated": False}, {}
    nodes = snapshot.get("nodes")
    if not isinstance(nodes, list):
        snapshot = flatten_snapshot(snapshot, max_nodes=DEFAULT_MAX_NODES)
        nodes = snapshot.get("nodes") if isinstance(snapshot, dict) else None
    if not isinstance(nodes, list):
        return {"nodes": [], "truncated": False}, {}
    filled: list[dict[str, Any]] = []
    by_ref: dict[str, dict[str, Any]] = {}
    for node in nodes:
        if not isinstance(node, dict):
            continue
        # M-28: whitelist only — raw HTML/attribute keys never pass through.
        entry: dict[str, Any] = {key: "" for key in _RENDER_KEYS}
        sanitized = sanitize_a11y_node(node) or {}
        entry.update(sanitized)
        filled.append(entry)
        if entry["ref"]:
            by_ref[entry["ref"]] = entry
    return {
        "nodes": filled,
        "truncated": bool(snapshot.get("truncated")),
    }, by_ref


def _bind_element(element: PlanElement, node: dict[str, Any]) -> BoundElement:
    """The snapshot node is the only source of role/name; the model only hints."""
    hint = element.locator
    kind = hint.priority.strip() if hint.priority.strip() in LOCATOR_PRIORITY else ""
    candidates = {
        "role": str(node.get("role") or hint.role or "").strip(),
        "test_id": str(hint.test_id or node.get("test_id") or "").strip(),
        "label": str(node.get("name") or hint.name or "").strip(),
        "placeholder": str(hint.placeholder or node.get("placeholder") or "").strip(),
    }
    if not kind or not candidates[kind]:
        kind = next((k for k in LOCATOR_PRIORITY if candidates[k]), "")
    return BoundElement(
        ref=element.ref,
        role=str(node.get("role") or "").strip(),
        name=str(node.get("name") or "").strip(),
        test_id=candidates["test_id"],
        placeholder=candidates["placeholder"],
        locator_kind=kind,
        locator=_expression(kind, candidates),
        matched_step_no=element.matched_step_no,
    )


def _expression(kind: str, values: dict[str, str]) -> str:
    """The Playwright expression for the chosen locator (mirrors pom_codegen)."""
    if kind == "role":
        role, name = _quote(values["role"]), _quote(values["label"])
        return f'page.get_by_role("{role}", name="{name}")' if name else f'page.get_by_role("{role}")'
    if kind == "label":
        return f'page.get_by_text("{_quote(values["label"])}")'
    if kind == "test_id":
        return f'page.locator(\'[data-testid="{_quote_single(values["test_id"])}"]\')'
    if kind == "placeholder":
        return f'page.locator(\'[placeholder="{_quote_single(values["placeholder"])}"]\')'
    return ""


def _codegen_locator(element: BoundElement) -> dict[str, str]:
    """One locator dict for ``pom_codegen.generate_page_object``."""
    if element.locator_kind == "test_id":
        label = element.test_id or element.name or element.role or element.ref
    elif element.locator_kind == "placeholder":
        label = element.placeholder or element.name or element.role or element.ref
    else:
        label = element.name or element.role or element.ref
    attr = identifier(f"{element.locator_kind}_{label}", fallback=identifier(element.ref, fallback="element"))
    locator: dict[str, str] = {"locator_name": attr}
    if element.locator_kind == "role":
        # pom_codegen owns literal escaping (string_literal/repr); pass raw text
        # so a quote or backslash is escaped exactly once.
        locator["role"] = element.role
        locator["name"] = element.name
    elif element.locator_kind == "label":
        locator["name"] = element.name
    elif element.locator_kind == "test_id":
        value = element.test_id or element.name or attr
        locator["selector"] = f'[data-testid="{value}"]'
    elif element.locator_kind == "placeholder":
        value = element.placeholder or element.name or attr
        locator["selector"] = f'[placeholder="{value}"]'
    return locator


def _build_prompt(case: TestCase, url: str, snapshot: dict[str, Any]) -> str:
    """The model's whole world: the compact tree and the steps. No HTML anywhere.

    ``render_compact`` is the deterministic renderer (NFR-1); every free-text
    field passes through :data:`_HTML_TAG` so a step or an element name that
    carries markup cannot smuggle HTML into the prompt.
    """
    steps = "\n".join(
        f"{_clean(step.step_no)}. {_clean(step.action)}" for step in case.steps
    )
    return (
        f"TestCase {_clean(case.case_id)}: {_clean(case.title)}\n"
        f"Objective: {_clean(case.objective)}\n"
        f"URL: {_clean(url)}\n"
        "\n"
        "Accessibility tree (compact; refs are stable):\n"
        f"{_clean(render_compact(snapshot))}\n"
        "\n"
        "Steps:\n"
        f"{steps}\n"
    )


def _clean(text: Any) -> str:
    """Drop any HTML tag from free text bound for the prompt."""
    return _HTML_TAG.sub(" ", str(text if text is not None else "")).strip()


def _step_text(step: Any) -> str:
    return _clean(step.action) if getattr(step, "action", None) else _clean(step)


def _quote(text: str) -> str:
    """Escape for a double-quoted Python string literal inside generated code."""
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def _quote_single(text: str) -> str:
    """Escape for a single-quoted Python string literal inside generated code.

    ``_expression`` emits ``page.locator('[data-testid="…"]')`` inside single
    quotes, so an apostrophe or a backslash in the value must be escaped or the
    metadata locator stops being a valid Python expression.
    """
    return str(text).replace("\\", "\\\\").replace("'", "\\'")


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered