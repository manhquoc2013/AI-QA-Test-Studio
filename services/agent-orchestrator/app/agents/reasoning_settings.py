"""The reasoning-effort policy surface: one settings key, one closed reason set (M-017).

F-062 ships exactly one user-visible knob — ``reasoning.override`` — and no
"mode" key: the app decides by default, and an override is an operator escape
hatch pinned at a scope (DR-01 OD-3). The reason a decision happened is a
closed enum, so the UI and the trail can never invent a seventh cause
(F-063-AC-6).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from app.settings.registry import (
    CALIBRATED_SETTING_KEY,
    RegistryError,
    SettingKey,
    SettingValueError,
    UnknownSettingKey,
)
from app.settings.resolve import ScopeError, normalize_workspace_id
from app.settings.store import SettingsStore
from app.agents.complexity import LEVELS, normalize_efforts

#: The only reasoning key, and the whole ladder applies to it (BR-062-2).
OVERRIDE_KEY = "reasoning.override"
#: M-030 / F-101: opt-in calibration flag (default false, non-secret).
CALIBRATED_KEY = "reasoning.calibrated"

REASONING_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=OVERRIDE_KEY,
        type="enum",
        enum=tuple(LEVELS),
        default=None,
        description=(
            "Pinned reasoning level (minimal/low/medium/high). Absent means the app "
            "decides from task complexity; a delete restores the automatic path."
        ),
    ),
    CALIBRATED_SETTING_KEY,
)


class ReasoningReason(str, Enum):
    """Closed set of causes (F-063-AC-6). Order is the documented order."""

    AUTO_COMPLEXITY = "auto_complexity"
    RETRY_ESCALATION = "retry_escalation"
    OVERRIDE_GLOBAL = "override_global"
    OVERRIDE_WORKSPACE = "override_workspace"
    OVERRIDE_PROJECT = "override_project"
    KILL_SWITCH = "kill_switch"
    PROFILE_CLAMP = "profile_clamp"


class UnknownReasonError(ValueError):
    """A caller named a cause outside :class:`ReasoningReason` (F-063-AC-6)."""

    code = "unknown_reason"

    def __init__(self, value: Any) -> None:
        self.value = value
        super().__init__(f"unknown reasoning reason {value!r}")


def parse_reason(value: Any) -> ReasoningReason:
    """Coerce a wire value to the closed set; anything else is refused here."""
    if isinstance(value, ReasoningReason):
        return value
    try:
        return ReasoningReason(value)
    except ValueError:
        raise UnknownReasonError(value) from None


REASONS: frozenset[str] = frozenset(reason.value for reason in ReasoningReason)


class InvalidEffortValue(SettingValueError):
    """An out-of-set override, refused before any transaction opens (F-062-AC-1)."""

    def __init__(self, value: Any, key: str = OVERRIDE_KEY) -> None:
        super().__init__(
            "invalid_effort_value",
            key=key,
            field="value",
            expected="one of " + "/".join(LEVELS),
            allowed=list(LEVELS),
        )
        self.value = value


@dataclass(frozen=True)
class OverrideRead:
    """The winning override and the layer it came from."""

    level: str
    scope: str
    scope_id: str

    @property
    def reason(self) -> ReasoningReason:
        return _SCOPE_REASONS[self.scope]


_SCOPE_REASONS: dict[str, ReasoningReason] = {
    "global": ReasoningReason.OVERRIDE_GLOBAL,
    "workspace": ReasoningReason.OVERRIDE_WORKSPACE,
    "project": ReasoningReason.OVERRIDE_PROJECT,
}


def read_override(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> OverrideRead | None:
    """Resolve the override ladder project › workspace › global, or ``None``.

    A registry that does not declare the key (``create_app()`` ships an empty
    catalog) answers ``None`` instead of raising: the preview stays usable and
    the runtime simply decides by complexity (F-062-AC-6).
    """
    if settings is None:
        return None
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        normalized = normalize_workspace_id(workspace_id)
        if normalized:
            layers.append(("workspace", normalized))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(key=OVERRIDE_KEY, scope=scope, scope_id=scope_id)
        except (ScopeError, UnknownSettingKey, RegistryError, SettingValueError):
            # Expected lookup refusals: that layer is simply absent. Storage or
            # programming faults must propagate, not be swallowed as "no override".
            continue
        if not resolved.is_set:
            continue
        # A row inherited from a shallower layer reports that layer's scope; the
        # reason must name the layer that actually supplied the value, so the
        # deeper layer is skipped once its own row is gone (F-062-AC-3).
        source = resolved.source if isinstance(resolved.source, dict) else {}
        if source.get("scope") != scope:
            continue
        level = resolved.value
        if not isinstance(level, str):
            continue
        declared = normalize_efforts(level)
        if not declared:
            continue
        return OverrideRead(level=level, scope=scope, scope_id=scope_id)
    return None


def read_calibrated(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> bool:
    """Resolve ``reasoning.calibrated`` through the ladder; fail-open ``False``."""
    if settings is None:
        return False
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        normalized = normalize_workspace_id(workspace_id)
        if normalized:
            layers.append(("workspace", normalized))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(key=CALIBRATED_KEY, scope=scope, scope_id=scope_id)
        except (ScopeError, UnknownSettingKey, RegistryError, SettingValueError):
            continue
        except Exception:
            return False
        if not getattr(resolved, "is_set", False):
            continue
        source = resolved.source if isinstance(resolved.source, dict) else {}
        if source.get("scope") != scope:
            continue
        return bool(resolved.value)
    return False


def active_scope_ids(connection: Any) -> tuple[str | None, str | None]:
    """The project and workspace the desktop session is looking at.

    The single-project desktop shell has one row; the newest one wins, and the
    workspace layer is that project's ``workspace_path`` (the same normalisation
    the settings store applies).
    """
    if connection is None:
        return None, None
    try:
        row = connection.execute(
            "SELECT id, workspace_path FROM projects ORDER BY updated_at DESC, id LIMIT 1"
        ).fetchone()
    except Exception:  # a connection without the projects table: no project layer
        return None, None
    if row is None:
        return None, None
    project_id = row[0] if row[0] else None
    workspace_id = row[1] if len(row) > 1 and row[1] else None
    return project_id, workspace_id


class ReasoningSettingsStore(SettingsStore):
    """The audited store with the effort enum refused under its own wire code.

    It delegates the write to :meth:`SettingsStore.put` unchanged, so the row,
    the audit record and the CAS stay in one transaction (TM-2): the only thing
    this class adds is a pre-transaction refusal with a stable code.
    """

    def put(self, *, key: str, value: Any, **kwargs: Any) -> Any:
        if key == OVERRIDE_KEY and value is not None:
            if not isinstance(value, str) or value not in LEVELS:
                raise InvalidEffortValue(value)
        return super().put(key=key, value=value, **kwargs)


__all__ = [
    "CALIBRATED_KEY",
    "InvalidEffortValue",
    "OVERRIDE_KEY",
    "OverrideRead",
    "REASONING_SETTING_KEYS",
    "REASONS",
    "ReasoningReason",
    "ReasoningSettingsStore",
    "UnknownReasonError",
    "active_scope_ids",
    "parse_reason",
    "read_calibrated",
    "read_override",
]
