"""Prompt template registry (M-028 / F-095): versioned defaults, inert overrides.

The two shipped system prompts live here byte-identically to the constants the
agents used before M-028 (SHA-256 golden). ``agents.prompts`` may override a
``(prompt_id, version)`` text at any scope as ``{prompt_id: {version: text}}``;
an override is data only — validated on write and again at render, rendered by
a single-pass identifier substitution (never ``eval``/``str.format``/
``compile``), and a broken override falls back to the default text with exactly
one ``app_settings_audit`` row (no prompt body, no settings row change).

Stdlib + ``app`` only.
"""
import re
from dataclasses import dataclass
from typing import Any

from app.security.secret_masker import mask
from app.settings.registry import SettingKey, SettingValueError

PROMPTS_KEY = "agents.prompts"
DEFAULT_PROMPT_VERSION = "1"
MAX_PROMPT_CHARS = 8000

PROMPTS_SETTING_KEY = SettingKey(
    key=PROMPTS_KEY,
    type="object",
    default={},
    secret=False,
    description="Prompt text override map {prompt_id: {version: text}} — data only, validated.",
)

#: Byte-identical default system prompts (golden bytes pinned by the oracles).
_TEST_ARCHITECT_PROMPT_V1 = (
    "You are TestArchitectAgent: an ISO/IEEE 29119 test designer. Respond with "
    "ONLY one JSON object matching the SOP artifact schema: "
    '{"sop_version": str, "project_id": str, "stories": [{"story_id": str, '
    '"title": str, "description": str|null, "scenarios": [{"scenario_id": str, '
    '"title": str, "description": str|null, "test_cases": [{"case_id": str, '
    '"title": str, "objective": str, "test_type": "functional"|"negative"|'
    '"boundary"|"security"|"integration"|"regression", "priority": '
    '"Critical"|"High"|"Medium"|"Low", "preconditions": [str], "test_data": {}, '
    '"steps": [{"step_no": int, "action": str, "input_data": any, '
    '"expected_result": str}], "postconditions": [str]}]}]}]}. Every case_id '
    "must be unique. No prose outside the JSON."
)

_OPTIMIZER_PROMPT_V1 = (
    "You are the BrowserCoder of an AI test studio. You receive the accessibility "
    "tree of one page (compact form, stable refs like [e1]) and the steps of one "
    "test case. Return JSON only: for every step, the ref of the element it acts "
    "on, that element's role and name copied from the tree, and the locator to "
    "use, chosen by priority role > test_id > label > placeholder. Put a step in "
    "\"missing\" when no element in the tree can carry it. Never invent a ref that "
    "is not in the tree, never write HTML."
)


@dataclass(frozen=True)
class PromptTemplate:
    """One versioned prompt: inert text plus its identifier allowlist."""

    prompt_id: str
    version: str
    text: str
    placeholders: tuple[str, ...] = ()
    max_chars: int = MAX_PROMPT_CHARS

    def __post_init__(self) -> None:
        object.__setattr__(self, "placeholders", tuple(self.placeholders or ()))


DEFAULT_PROMPTS: dict[tuple[str, str], PromptTemplate] = {
    ("test_architect", "1"): PromptTemplate("test_architect", "1", _TEST_ARCHITECT_PROMPT_V1),
    ("optimizer", "1"): PromptTemplate("optimizer", "1", _OPTIMIZER_PROMPT_V1),
}

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TOKEN_RE = re.compile(r"\{([^{}]*)\}")
_RENDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

#: Credential-shaped markers refused as ``secret_literal`` even when the masker
#: would only redact a complete block (e.g. a PEM BEGIN without its END).
_SECRET_SHAPE_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
    r"|\bBearer\s+\S"
    r"|\bsk-[A-Za-z0-9_-]{8,}"
    r"|\bghp_[A-Za-z0-9]{16,}"
    r"|\bAIza[0-9A-Za-z_-]{20,}"
    r"|\beyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"
    r"|Password\s*=",
    re.IGNORECASE,
)


def contains_secret_literal(value: Any) -> bool:
    """True when any string inside ``value`` would be redacted or looks credential-shaped."""
    if isinstance(value, str):
        return value != mask(value) or _SECRET_SHAPE_RE.search(value) is not None
    if isinstance(value, dict):
        return any(
            contains_secret_literal(key) or contains_secret_literal(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(contains_secret_literal(item) for item in value)
    return False


def _refuse(code: str, message: str, *, field: str, expected: Any = None) -> SettingValueError:
    return SettingValueError(
        code, message, key=PROMPTS_KEY, field=field, expected=expected
    )


def _versions_for(prompt_id: str) -> tuple[str, ...]:
    return tuple(
        sorted(version for (pid, version) in DEFAULT_PROMPTS if pid == prompt_id)
    )


def versions(prompt_id: str) -> tuple[str, ...]:
    """Every registered version of one prompt id (empty when the id is unknown)."""
    return _versions_for(prompt_id)


def default_version(prompt_id: str) -> str:
    """The default version of a prompt id; ``unknown_prompt`` when it is absent."""
    known = _versions_for(prompt_id)
    if not known:
        raise _refuse(
            "unknown_prompt",
            f"unknown prompt_id {prompt_id!r}",
            field="prompt_id",
            expected="one of " + ", ".join(sorted({pid for pid, _ in DEFAULT_PROMPTS})),
        )
    return DEFAULT_PROMPT_VERSION if DEFAULT_PROMPT_VERSION in known else known[0]


def get_template(prompt_id: str, version: str = DEFAULT_PROMPT_VERSION) -> PromptTemplate:
    """The registered template for ``(prompt_id, version)`` or a typed refusal."""
    known = _versions_for(prompt_id)
    if not known:
        raise _refuse(
            "unknown_prompt",
            f"unknown prompt_id {prompt_id!r}",
            field="prompt_id",
            expected="one of " + ", ".join(sorted({pid for pid, _ in DEFAULT_PROMPTS})),
        )
    template = DEFAULT_PROMPTS.get((prompt_id, version))
    if template is None:
        raise _refuse(
            "unknown_prompt_version",
            f"unknown version {version!r} for prompt {prompt_id!r}",
            field="prompt_version",
            expected="one of " + ", ".join(known),
        )
    return template


def render(template: PromptTemplate | str, values: dict[str, Any] | None = None) -> str:
    """Single-pass rendering: only allowlisted ``{ident}`` tokens are substituted.

    A value that itself contains braces is inserted verbatim and never
    re-scanned; literal braces (e.g. the JSON schema inside a default prompt)
    and tokens outside the template's allowlist survive untouched.
    """
    if isinstance(template, PromptTemplate):
        text = template.text
        allowed = set(template.placeholders)
    else:
        text = str(template)
        allowed = set()
    supplied = values if isinstance(values, dict) else {}

    def _sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in allowed and name in supplied:
            return str(supplied[name])
        return match.group(0)

    return _RENDER_RE.sub(_sub, text)


def validate_override_text(template: PromptTemplate, text: Any, *, field: str = "value") -> str:
    """Refuse an override that is not safe data: type, size, secret, placeholder."""
    if not isinstance(text, str):
        raise _refuse(
            "invalid_type",
            "a prompt override must be a string",
            field=field,
            expected="string",
        )
    if len(text) > template.max_chars:
        raise _refuse(
            "value_too_large",
            f"expected <= {template.max_chars} characters, got {len(text)}",
            field=field,
            expected=f"<= {template.max_chars} characters",
        )
    if contains_secret_literal(text):
        raise _refuse(
            "secret_literal",
            "a credential literal is refused: keep secrets out of prompt overrides",
            field=field,
            expected="data without credential literals",
        )
    allowed = set(template.placeholders)
    for match in _TOKEN_RE.finditer(text):
        name = match.group(1)
        if not _IDENT_RE.match(name) or name not in allowed:
            raise _refuse(
                "placeholder_not_allowed",
                f"placeholder {{{name}}} is not allowlisted for {template.prompt_id}",
                field=field,
                expected="placeholders " + (", ".join(template.placeholders) or "(none)"),
            )
    remainder = _TOKEN_RE.sub("", text)
    if "{" in remainder or "}" in remainder:
        raise _refuse(
            "placeholder_not_allowed",
            "unbalanced brace in a prompt override",
            field=field,
            expected="placeholders " + (", ".join(template.placeholders) or "(none)"),
        )
    return text


def validate_prompts_map(value: Any) -> dict[str, dict[str, str]]:
    """Validate the whole ``agents.prompts`` value: ``{prompt_id: {version: text}}``."""
    if not isinstance(value, dict):
        raise _refuse(
            "invalid_type",
            "agents.prompts must be a map {prompt_id: {version: text}}",
            field="value",
            expected="object",
        )
    # SEC-first across the whole map: never echo a secret-shaped key (review S2).
    if contains_secret_literal(value):
        raise _refuse(
            "secret_literal",
            "a credential literal is refused: keep secrets out of prompt overrides",
            field="value",
            expected="data without credential literals",
        )
    out: dict[str, dict[str, str]] = {}
    for prompt_id, versions_map in value.items():
        prompt_field = f"value.{prompt_id}" if isinstance(prompt_id, str) else "value"
        if not isinstance(prompt_id, str) or not _versions_for(prompt_id):
            raise _refuse(
                "unknown_prompt",
                f"unknown prompt_id {prompt_id!r}",
                field=prompt_field,
                expected="one of " + ", ".join(sorted({pid for pid, _ in DEFAULT_PROMPTS})),
            )
        if not isinstance(versions_map, dict):
            raise _refuse(
                "invalid_type",
                "a prompt entry must be a map {version: text}",
                field=prompt_field,
                expected="object",
            )
        cleaned: dict[str, str] = {}
        for version, text in versions_map.items():
            field = f"{prompt_field}.{version}" if isinstance(version, str) else prompt_field
            if not isinstance(version, str) or (prompt_id, version) not in DEFAULT_PROMPTS:
                raise _refuse(
                    "unknown_prompt_version",
                    f"unknown version {version!r} for prompt {prompt_id!r}",
                    field=field,
                    expected="one of " + ", ".join(_versions_for(prompt_id)),
                )
            template = DEFAULT_PROMPTS[(prompt_id, version)]
            cleaned[version] = validate_override_text(template, text, field=field)
        out[prompt_id] = cleaned
    return out


# -- ladder reads ------------------------------------------------------------


def _layer_value(
    settings: Any, key: str, scope: str, scope_id: str
) -> tuple[Any, bool]:
    if settings is None:
        return None, False
    try:
        resolved = settings.resolve(key=key, scope=scope, scope_id=scope_id)
    except Exception:
        return None, False
    if not getattr(resolved, "is_set", False):
        return None, False
    source = resolved.source if isinstance(resolved.source, dict) else {}
    if source.get("scope") != scope:
        return None, False
    return resolved.value, True


def read_prompts_layer(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> tuple[dict[str, Any], str, str]:
    """The winning whole-map ``agents.prompts`` layer (project > workspace > global).

    Whole-map semantics: the deepest layer with a stored row wins entirely, so an
    override map written at project scope replaces the global one. Returns
    ``(map, scope, scope_id)``; any read fault means the empty map.
    """
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        layers.append(("workspace", str(workspace_id)))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        stored, is_set = _layer_value(settings, PROMPTS_KEY, scope, scope_id)
        if is_set:
            value = stored if isinstance(stored, dict) else {}
            return value, scope, scope_id
    return {}, "global", ""


def read_prompts_map(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> dict[str, Any]:
    """The effective override map at one scope (empty when nothing is stored)."""
    value, _scope, _scope_id = read_prompts_layer(
        settings, project_id=project_id, workspace_id=workspace_id
    )
    return value


@dataclass(frozen=True)
class ResolvedPrompt:
    """The text a step sends plus its provenance (for StepRecord and traces)."""

    text: str
    prompt_id: str
    prompt_version: str
    source: str  # "default" | "override" | "fallback"
    reason: str | None = None


def _record_fallback(
    settings: Any, *, scope: str, scope_id: str, prompt_id: str, version: str, reason: str
) -> None:
    record = getattr(settings, "record_audit", None)
    if not callable(record):
        return
    try:
        record(
            key=PROMPTS_KEY,
            scope=scope,
            scope_id=scope_id,
            revision=0,
            new_value={
                "event": "prompt_fallback",
                "prompt_id": prompt_id,
                "prompt_version": version,
                "reason": reason,
            },
            actor="system:prompt-registry",
        )
    except Exception:
        # The audit sink never fails the step; the default text still goes out.
        pass


def resolve_prompt(
    settings: Any,
    prompt_id: str,
    version: str = DEFAULT_PROMPT_VERSION,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> ResolvedPrompt:
    """The text for one ``(prompt_id, version)``: override when valid, else default.

    A stored override is re-validated at render; anything invalid (tampered row)
    falls back to the default text and writes exactly one ``app_settings_audit``
    row naming the prompt, its version and the reason — never the body.
    """
    template = get_template(prompt_id, version)
    overrides, scope, scope_id = read_prompts_layer(
        settings, project_id=project_id, workspace_id=workspace_id
    )
    entry = overrides.get(prompt_id) if isinstance(overrides, dict) else None
    raw = entry.get(version) if isinstance(entry, dict) else None
    if raw is None:
        return ResolvedPrompt(
            text=render(template, None),
            prompt_id=prompt_id,
            prompt_version=version,
            source="default",
        )
    try:
        validated = validate_override_text(template, raw)
    except SettingValueError as exc:
        _record_fallback(
            settings,
            scope=scope,
            scope_id=scope_id,
            prompt_id=prompt_id,
            version=version,
            reason=exc.code,
        )
        return ResolvedPrompt(
            text=render(template, None),
            prompt_id=prompt_id,
            prompt_version=version,
            source="fallback",
            reason=exc.code,
        )
    return ResolvedPrompt(
        text=validated,
        prompt_id=prompt_id,
        prompt_version=version,
        source="override",
    )
