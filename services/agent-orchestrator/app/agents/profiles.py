"""Agent profile registry (M-028 / F-093): ``agents.profiles`` over the M-015 ladder.

A profile is a closed 10-field record per LLM role (F-125 adds the optional
``tier`` pin, 1..4 or null), stored as one whole map
``{role: {field: value}}`` at any scope (deepest layer wins; absent roles take
the catalog defaults). Every write goes through :func:`validate_profile_map`
(also from the generic ``/settings/{key}`` path), so an unknown role/field, a
wrong type, an out-of-range value, an unknown prompt ref or a credential literal
is refused 422 with zero rows written. Reading never raises: a malformed row
falls back to the defaults.

No secrets, no code execution — values are data only. Stdlib + ``app`` only.
"""
from __future__ import annotations

from typing import Any

from app.agents.catalog import LLM_ROLES, ROLES, normalize_role
from app.agents.complexity import LEVEL_ORDER, LEVELS
from app.agents.prompts import (
    DEFAULT_PROMPT_VERSION,
    PROMPTS_SETTING_KEY,
    _versions_for,
    contains_secret_literal,
)
from app.settings.registry import SettingKey, SettingValueError

PROFILES_KEY = "agents.profiles"

PROFILES_SETTING_KEY = SettingKey(
    key=PROFILES_KEY,
    type="object",
    default={},
    secret=False,
    description="Per-LLM-role agent profiles {role: {field: value}} (closed 10-field schema; tier additive).",
)

#: Both M-028 keys in one tuple ``app.api.server`` merges into SHIPPED_SETTING_KEYS.
AGENT_SETTING_KEYS: tuple[SettingKey, ...] = (PROFILES_SETTING_KEY, PROMPTS_SETTING_KEY)

PROFILE_FIELDS: tuple[str, ...] = (
    "prompt_id",
    "prompt_version",
    "temperature",
    "max_tokens_cap",
    "effort_min",
    "effort_max",
    "skill_allowlist",
    "mcp_policy_role",
    "budget_tokens",
    "tier",
)
_FIELD_SET = frozenset(PROFILE_FIELDS)

MAX_TOKENS_CAP_MAX = 32768
TEMPERATURE_MIN = 0.0
TEMPERATURE_MAX = 2.0
TIER_MIN = 1
TIER_MAX = 4


def _refuse(
    code: str, message: str, *, field: str | None = None, expected: Any = None
) -> SettingValueError:
    return SettingValueError(
        code, message, key=PROFILES_KEY, field=field, expected=expected
    )


def default_profile(role: str) -> dict[str, Any]:
    """The documented effective defaults for one role (catalog-driven)."""
    return {
        "prompt_id": role if role in LLM_ROLES else None,
        "prompt_version": DEFAULT_PROMPT_VERSION if role in LLM_ROLES else None,
        "temperature": 0.0,
        "max_tokens_cap": None,
        "effort_min": None,
        "effort_max": None,
        "skill_allowlist": None,
        "mcp_policy_role": role,
        "budget_tokens": None,
        "tier": None,
    }


def _label(role: Any, field: Any = None) -> str:
    base = f"value.{role}" if isinstance(role, str) and role else "value"
    if field is None:
        return base
    return f"{base}.{field}" if isinstance(field, str) and field else base


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _validate_prompt(role: str, field: str, value: Any) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise _refuse("invalid_type", "prompt_id must be a non-empty string", field=field, expected="string")


def _validate_field(role: str, name: str, value: Any) -> Any:
    field = _label(role, name)
    if name == "prompt_id":
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            raise _refuse("invalid_type", "prompt_id must be a non-empty string", field=field, expected="string")
        if not _versions_for(value):
            raise _refuse(
                "unknown_prompt",
                f"unknown prompt_id {value!r}",
                field=field,
                expected="a registered prompt id",
            )
        return value
    if name == "prompt_version":
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            raise _refuse("invalid_type", "prompt_version must be a non-empty string", field=field, expected="string")
        return value
    if name == "temperature":
        if not _is_number(value):
            raise _refuse("invalid_type", "temperature must be a number", field=field, expected="number")
        if float(value) < TEMPERATURE_MIN or float(value) > TEMPERATURE_MAX:
            raise _refuse(
                "out_of_range",
                f"temperature must be within {TEMPERATURE_MIN}..{TEMPERATURE_MAX}",
                field=field,
                expected=f"{TEMPERATURE_MIN}..{TEMPERATURE_MAX}",
            )
        return float(value)
    if name == "max_tokens_cap":
        if value is None:
            return None
        if not _is_int(value):
            raise _refuse("invalid_type", "max_tokens_cap must be an integer", field=field, expected="integer")
        if value < 1 or value > MAX_TOKENS_CAP_MAX:
            raise _refuse(
                "out_of_range",
                f"max_tokens_cap must be within 1..{MAX_TOKENS_CAP_MAX}",
                field=field,
                expected=f"1..{MAX_TOKENS_CAP_MAX}",
            )
        return value
    if name in ("effort_min", "effort_max"):
        if value is None:
            return None
        if not isinstance(value, str) or value not in LEVELS:
            raise _refuse(
                "out_of_range",
                f"{name} must be one of {list(LEVELS)}",
                field=field,
                expected="one of " + "/".join(LEVELS),
            )
        return value
    if name == "skill_allowlist":
        if value is None:
            return None
        if not isinstance(value, list) or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            raise _refuse(
                "invalid_type",
                "skill_allowlist must be a list of non-empty skill ids",
                field=field,
                expected="list of strings or null",
            )
        if len(set(value)) != len(value):
            raise _refuse(
                "invalid_type",
                "skill_allowlist entries must be unique",
                field=field,
                expected="unique strings",
            )
        return list(value)
    if name == "mcp_policy_role":
        if value is None:
            return None
        if not isinstance(value, str):
            raise _refuse("invalid_type", "mcp_policy_role must be a role name", field=field, expected="string")
        canonical = normalize_role(value)
        if canonical is None:
            raise _refuse(
                "unknown_role",
                f"unknown mcp_policy_role {value!r}",
                field=field,
                expected="one of " + ", ".join(ROLES),
            )
        return canonical
    if name == "budget_tokens":
        if value is None:
            return None
        if not _is_int(value):
            raise _refuse("invalid_type", "budget_tokens must be an integer", field=field, expected="integer")
        if value < 1:
            raise _refuse("out_of_range", "budget_tokens must be >= 1", field=field, expected=">= 1")
        return value
    if name == "tier":
        if value is None:
            return None
        if not _is_int(value):
            raise _refuse("invalid_type", "tier must be an integer", field=field, expected="integer")
        if value < TIER_MIN or value > TIER_MAX:
            raise _refuse(
                "out_of_range",
                f"tier must be within {TIER_MIN}..{TIER_MAX}",
                field=field,
                expected=f"{TIER_MIN}..{TIER_MAX}",
            )
        return value
    raise _refuse("unknown_field", f"unknown profile field {name!r}", field=field)


def validate_role_profile(role: Any, raw: Any) -> dict[str, Any]:
    """Validate one role's partial profile; returns the stored (canonical) record."""
    # SEC-first: scan for credential literals before any caller-supplied key or
    # value can be echoed in a typed refusal (review S2).
    if contains_secret_literal(raw):
        raise _refuse(
            "secret_literal",
            "a credential literal is refused: keep secrets out of agent profiles",
            field="value",
            expected="data without credential literals",
        )
    if not isinstance(role, str) or role not in LLM_ROLES:
        raise _refuse(
            "unknown_role",
            f"unknown profile role {role!r}: profiles accept only LLM roles",
            field="value",
            expected="one of " + ", ".join(LLM_ROLES),
        )
    if not isinstance(raw, dict):
        raise _refuse(
            "invalid_type",
            f"profile for {role} must be an object",
            field=_label(role),
            expected="object",
        )
    unknown = [key for key in raw if key not in _FIELD_SET]
    if unknown:
        raise _refuse(
            "unknown_field",
            f"unknown profile field {unknown[0]!r}",
            field=_label(role, unknown[0]),
        )
    cleaned: dict[str, Any] = {}
    for name, value in raw.items():
        cleaned[name] = _validate_field(role, name, value)
    # Prompt refs: an explicit version must exist for the effective prompt id.
    prompt_id = cleaned.get("prompt_id") or role
    version = cleaned.get("prompt_version")
    if version is not None and (prompt_id, version) not in _known_pairs(prompt_id):
        raise _refuse(
            "unknown_prompt_version",
            f"unknown version {version!r} for prompt {prompt_id!r}",
            field=_label(role, "prompt_version"),
            expected="one of " + ", ".join(_versions_for(prompt_id) or ("(unknown prompt)",)),
        )
    # Effort band: min must not sit above max when both are present.
    lo = cleaned.get("effort_min")
    hi = cleaned.get("effort_max")
    if lo is not None and hi is not None and LEVEL_ORDER[lo] > LEVEL_ORDER[hi]:
        raise _refuse(
            "out_of_range",
            "effort_min must not be above effort_max",
            field=_label(role, "effort_min"),
            expected="effort_min <= effort_max",
        )
    return cleaned


def _known_pairs(prompt_id: str) -> set[tuple[str, str]]:
    return {(prompt_id, version) for version in _versions_for(prompt_id)}


def validate_profile_map(value: Any) -> dict[str, dict[str, Any]]:
    """Validate the whole ``agents.profiles`` value; returns its canonical stored shape."""
    if not isinstance(value, dict):
        raise _refuse(
            "invalid_type",
            "agents.profiles must be a map {role: {field: value}}",
            field="value",
            expected="object",
        )
    # SEC-first across the whole map: a secret-shaped key or value is refused
    # before any role/field name could be echoed back in the 422 (review S2).
    if contains_secret_literal(value):
        raise _refuse(
            "secret_literal",
            "a credential literal is refused: keep secrets out of agent profiles",
            field="value",
            expected="data without credential literals",
        )
    out: dict[str, dict[str, Any]] = {}
    for role, raw in value.items():
        out[role] = validate_role_profile(role, raw)
    return out


def _validated_row(value: Any) -> dict[str, Any]:
    """A stored row re-checked leniently: only well-formed role profiles survive."""
    if not isinstance(value, dict):
        return {}
    cleaned: dict[str, Any] = {}
    for role, raw in value.items():
        if role not in LLM_ROLES or not isinstance(raw, dict):
            continue
        try:
            cleaned[role] = validate_role_profile(role, raw)
        except SettingValueError:
            continue
    return cleaned


def _layer_value(settings: Any, scope: str, scope_id: str) -> tuple[Any, bool]:
    if settings is None:
        return None, False
    try:
        resolved = settings.resolve(key=PROFILES_KEY, scope=scope, scope_id=scope_id)
    except Exception:
        return None, False
    if not getattr(resolved, "is_set", False):
        return None, False
    source = resolved.source if isinstance(resolved.source, dict) else {}
    if source.get("scope") != scope:
        return None, False
    return resolved.value, True


def _winning_layer(
    settings: Any,
    *,
    project_id: str | None,
    workspace_id: str | None,
) -> tuple[dict[str, Any], int]:
    """The deepest stored layer (project > workspace > global) and its revision."""
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        layers.append(("workspace", str(workspace_id)))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        stored, is_set = _layer_value(settings, scope, scope_id)
        if not is_set:
            continue
        revision = 0
        try:
            resolved = settings.resolve(key=PROFILES_KEY, scope=scope, scope_id=scope_id)
            revision = int(getattr(resolved, "revision", 0) or 0)
        except Exception:
            revision = 0
        return _validated_row(stored), revision
    return {}, 0


def _merge_defaults(stored: dict[str, Any]) -> dict[str, dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for role in LLM_ROLES:
        profile = default_profile(role)
        override = stored.get(role) if isinstance(stored, dict) else None
        if isinstance(override, dict):
            profile.update({k: v for k, v in override.items() if k in _FIELD_SET})
        merged[role] = profile
    return merged


def effective_profiles(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> tuple[dict[str, dict[str, Any]], int, str]:
    """The effective map for every LLM role at one scope, plus revision and ETag."""
    stored, revision = _winning_layer(
        settings, project_id=project_id, workspace_id=workspace_id
    )
    merged = _merge_defaults(stored)
    return merged, revision, f'"{revision}"'


def read_profile(
    settings: Any,
    role: str,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> dict[str, Any]:
    """One role's effective profile; a missing/malformed row yields the defaults."""
    canonical = normalize_role(role)
    if canonical is None:
        return {}
    profile = default_profile(canonical)
    try:
        stored, _revision = _winning_layer(
            settings, project_id=project_id, workspace_id=workspace_id
        )
        override = stored.get(canonical)
        if isinstance(override, dict):
            profile.update({k: v for k, v in override.items() if k in _FIELD_SET})
    except Exception:
        return profile
    return profile
