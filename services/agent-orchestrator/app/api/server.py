"""FastAPI service for the desktop UI (F-026, module M-008).

Two endpoints, both bound to loopback only:

- ``GET /healthz`` — liveness probe, 200 + JSON.
- ``WS /ws`` — one socket per UI window; every :class:`EventBus` publish is
  forwarded as ``{"event": name, "payload": {...}}`` with the 7 names of
  ``WS_EVENT_NAMES`` (``apps/desktop-ui/src/types/sop.ts``).

Auth (F-026): when ``QA_ORCH_TOKEN`` is set, a client must present it either as
``/ws?token=...`` or as the first JSON frame ``{"token": "..."}``; anything
else is closed with code 1008 (policy violation) before it can subscribe.

The app binds nothing by itself — :func:`create_app` returns the ASGI object
and :func:`run` is the only place a host/port is chosen (``127.0.0.1``).
"""
from __future__ import annotations

import asyncio
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.api.events import WS_EVENT_NAMES, EventBus
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import SCHEMA_VERSION, migrate

#: Loopback only — the UI and the orchestrator share one machine (no LAN bind).
BIND_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
TOKEN_ENV = "QA_ORCH_TOKEN"
DB_PATH_ENV = "QA_DB_PATH"
PORT_ENV = "QA_ORCH_PORT"
#: How long a tokened client may take to send its first frame.
DEFAULT_AUTH_TIMEOUT = 5.0
POLICY_VIOLATION = 1008

SERVICE_NAME = "agent-orchestrator"


def default_db_path() -> Path:
    """``QA_DB_PATH`` or the Q-07 app-data default (never ``:memory:``)."""
    configured = os.environ.get(DB_PATH_ENV)
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "studio.db"


def create_app(
    *,
    db_path: str | Path | None = None,
    connection: Any | None = None,
    events: EventBus | None = None,
    token: Optional[str] = None,
    auth_timeout: float = DEFAULT_AUTH_TIMEOUT,
) -> FastAPI:
    """Build the ASGI app around a persistent SQLite database.

    ``connection``/``events`` are the test seams: a caller that injects a
    connection keeps ownership of it (this app will not close it), so the
    same file database can be reopened between two apps.
    """
    owns_connection = connection is None
    if connection is None:
        path = Path(db_path).expanduser() if db_path is not None else default_db_path()
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        connection = open_connection(path)

    initialize_schema(connection)
    migrate(connection)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
            # Closing the writer queue first, then a connection this app opened.
            _app.state.repository.close()
            if _app.state.owns_connection:
                _app.state.connection.close()

    app = FastAPI(title=SERVICE_NAME, version="0.1.0", lifespan=lifespan)
    app.state.events = events if events is not None else EventBus()
    app.state.repository = Repository(connection)
    app.state.connection = connection
    app.state.owns_connection = owns_connection
    app.state.auth_token = token if token is not None else os.environ.get(TOKEN_ENV) or None
    app.state.auth_timeout = auth_timeout
    app.state.schema_version = SCHEMA_VERSION

    @app.get("/healthz")
    async def healthz() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "schema_version": app.state.schema_version,
            "event_names": list(WS_EVENT_NAMES),
            "clients": app.state.events.subscriber_count,
        }

    @app.websocket("/ws")
    async def ws_bridge(websocket: WebSocket) -> None:
        await websocket.accept()
        if not await _authorized(websocket):
            await websocket.close(code=POLICY_VIOLATION)
            return
        bus: EventBus = websocket.app.state.events
        subscription = bus.subscribe(asyncio.get_running_loop())
        pump = asyncio.create_task(_pump_events(websocket, subscription))
        watcher = asyncio.create_task(_watch_disconnect(websocket))
        try:
            _, pending = await asyncio.wait(
                {pump, watcher}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
        finally:
            bus.unsubscribe(subscription)

    return app


async def _authorized(websocket: WebSocket) -> bool:
    """Token check: query param, else first frame; constant-time compare."""
    expected: Optional[str] = websocket.app.state.auth_token
    if not expected:
        return True
    supplied: Any = websocket.query_params.get("token")
    if supplied is None:
        try:
            first = await asyncio.wait_for(
                websocket.receive_json(), timeout=websocket.app.state.auth_timeout
            )
        except (asyncio.TimeoutError, WebSocketDisconnect, RuntimeError, ValueError):
            return False
        supplied = first.get("token") if isinstance(first, dict) else None
    if not isinstance(supplied, str):
        return False
    return secrets.compare_digest(supplied, expected)


async def _pump_events(websocket: WebSocket, subscription: Any) -> None:
    """Forward every published envelope to this client until the socket dies."""
    try:
        while True:
            envelope = await subscription.queue.get()
            await websocket.send_json(envelope)
    except (WebSocketDisconnect, RuntimeError):
        return


async def _watch_disconnect(websocket: WebSocket) -> None:
    """Drain client frames so a disconnect is noticed while no event flows."""
    try:
        while True:
            await websocket.receive()
    except (WebSocketDisconnect, RuntimeError):
        return


def run() -> None:  # pragma: no cover - process entry point, never in tests
    """Start uvicorn on loopback (``QA_ORCH_PORT``, default 8765)."""
    import uvicorn

    uvicorn.run(
        create_app(),
        host=BIND_HOST,
        port=int(os.environ.get(PORT_ENV, str(DEFAULT_PORT))),
        log_level="info",
    )
