"""HTTP/WS bridge (F-026, module M-008): localhost-only API for the desktop UI."""
from app.api.events import WS_EVENT_NAMES, EventBus, UnknownEventError

__all__ = ["WS_EVENT_NAMES", "EventBus", "UnknownEventError"]
