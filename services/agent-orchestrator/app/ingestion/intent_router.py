"""Intent Router — MASTER_SPECIFICATION.md Q-01.

All four intent modes are registered on the router. GĐ1 executes only
CHAT_QUICK_CASE and DOC_INGEST_AND_GENERATE; SYNC_AND_AUTOMATE opens at GĐ2 and
EXECUTE_AND_HEAL at GĐ3, so routing them now raises ModeNotEnabledError naming
the refused mode.
"""
from __future__ import annotations

from enum import Enum


class IntentMode(str, Enum):
    CHAT_QUICK_CASE = "chat_quick_case"
    DOC_INGEST_AND_GENERATE = "doc_ingest_and_generate"
    SYNC_AND_AUTOMATE = "sync_and_automate"
    EXECUTE_AND_HEAL = "execute_and_heal"


# Q-01: GĐ1 scope — never widen without a spec decision.
_ENABLED_IN_GD1 = frozenset(
    {IntentMode.CHAT_QUICK_CASE, IntentMode.DOC_INGEST_AND_GENERATE}
)
_OPEN_AT = {
    IntentMode.SYNC_AND_AUTOMATE: "GĐ2",
    IntentMode.EXECUTE_AND_HEAL: "GĐ3",
}


class ModeNotEnabledError(RuntimeError):
    """A mode registered on the router but not executable in GĐ1 (Q-01)."""

    def __init__(self, mode: IntentMode):
        self.mode = mode
        phase = _OPEN_AT.get(mode, "a later phase")
        super().__init__(
            f"NOT_ENABLED: mode {mode.value!r} opens at {phase} (Q-01); "
            f"GĐ1 executes only: {', '.join(sorted(m.value for m in _ENABLED_IN_GD1))}"
        )


def route(mode: IntentMode | str) -> IntentMode:
    """Resolve a mode; raise ModeNotEnabledError for modes outside the GĐ1 scope."""
    resolved = IntentMode(mode)
    if resolved not in _ENABLED_IN_GD1:
        raise ModeNotEnabledError(resolved)
    return resolved
