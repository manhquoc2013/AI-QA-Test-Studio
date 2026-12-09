"""F-026 hardening oracle — WS handshake and fan-out under adversarial input.

The five promises WO-1 owed the threat model (TM-1..TM-4), each pinned at the
public ASGI seam rather than at a helper:

1. a foreign ``Origin`` is refused before the upgrade — no socket, no subscription;
2. a boot with no ``QA_ORCH_TOKEN`` refuses the handshake, and ``run()`` exits 2;
3. a ``?token=`` secret never reaches the access log;
4. a non-ASCII token closes with 1008 instead of raising out of the handshake;
5. a stalled subscriber is dropped on the 257th undelivered frame, closed 1013.

No uvicorn here: ``TestClient`` drives the real app, and case 5 drives the ASGI
callable with a reader that never consumes (TestClient always drains, so it
cannot model a stall).
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.events import MAX_QUEUE_SIZE, OVERFLOW_CLOSE_CODE, EventBus
from app.api.server import TOKEN_ENV, create_app, run
from app.storage import initialize_schema, open_connection


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv(TOKEN_ENV, raising=False)
    monkeypatch.delenv("QA_ORCH_ORIGINS", raising=False)


def _conn():
    conn = open_connection(":memory:")
    initialize_schema(conn)
    return conn


def test_a_foreign_origin_is_refused_before_subscribe():
    conn = _conn()
    app = create_app(connection=conn)
    try:
        with TestClient(app) as client:
            with pytest.raises(WebSocketDisconnect) as refused:
                with client.websocket_connect(
                    "/ws", headers={"origin": "https://evil.example"}
                ):
                    pass
            assert refused.value.code == 1008
            assert app.state.events.subscriber_count == 0
            # The shell's own origin still gets through.
            with client.websocket_connect("/ws", headers={"origin": "tauri://localhost"}):
                assert app.state.events.subscriber_count == 1
    finally:
        conn.close()


def test_no_token_configured_refuses_the_handshake(tmp_path, monkeypatch):
    # No injected connection and no secret: nobody can authenticate, so the
    # upgrade is refused outright rather than accepting an unauthorisable socket.
    app = create_app(db_path=tmp_path / "refuse.db")
    with TestClient(app) as client:
        with pytest.raises(WebSocketDisconnect) as refused:
            with client.websocket_connect("/ws"):
                pass
        assert refused.value.code == 1008
    monkeypatch.delenv(TOKEN_ENV, raising=False)
    with pytest.raises(SystemExit) as exited:
        run()
    assert exited.value.code == 2


def test_no_secret_reaches_the_access_log(caplog):
    conn = _conn()
    # Generated per run: the oracle is "whatever the query carried is redacted",
    # so no credential literal is needed (and the secret scan stays clean).
    token = f"probe-{uuid.uuid4().hex}"
    create_app(connection=conn, token=token)
    try:
        with caplog.at_level(logging.INFO, logger="uvicorn.access"):
            logging.getLogger("uvicorn.access").info(
                '%s - "%s %s HTTP/%s" %d',
                "127.0.0.1:1",
                "GET",
                f"/ws?token={token}",
                "1.1",
                101,
            )
        assert token not in caplog.text
        assert "REDACTED" in caplog.text
    finally:
        conn.close()


def test_a_non_ascii_token_closes_with_1008():
    conn = _conn()
    app = create_app(connection=conn, token="s3cret")
    try:
        with TestClient(app) as client:
            with pytest.raises(WebSocketDisconnect) as refused:
                with client.websocket_connect("/ws") as ws:
                    ws.send_json({"token": "t0k\u00e9n"})
                    ws.receive_json()
            assert refused.value.code == 1008
            assert app.state.events.subscriber_count == 0
    finally:
        conn.close()


def test_a_stalled_subscriber_is_dropped():
    """The 257th undelivered frame drops the subscriber and closes it 1013.

    Driven twice: at the bus (a subscription nobody drains) and through the real
    ASGI app with a ``send`` that never returns, which is the socket-level
    equivalent of a UI window frozen past its 256-frame budget.
    """

    async def bus_scenario():
        bus = EventBus()
        subscription = bus.subscribe(asyncio.get_running_loop())
        announced = []
        subscription.on_overflow = lambda: announced.append(OVERFLOW_CLOSE_CODE)
        for index in range(MAX_QUEUE_SIZE + 1):
            bus.publish("test.progress", {"i": index})
        for _ in range(5):
            await asyncio.sleep(0)
        return bus, subscription, announced

    bus, subscription, announced = asyncio.run(bus_scenario())
    assert subscription.overflowed is True
    assert bus.subscriber_count == 0
    assert announced == [OVERFLOW_CLOSE_CODE]

    conn = _conn()
    app = create_app(connection=conn)
    scope: dict[str, Any] = {
        "type": "websocket",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "scheme": "ws",
        "server": ("127.0.0.1", 8765),
        "client": ("127.0.0.1", 50000),
        "root_path": "",
        "path": "/ws",
        "raw_path": b"/ws",
        "query_string": b"",
        "headers": [],
        "subprotocols": [],
    }

    async def socket_scenario():
        events = app.state.events
        messages: list[dict[str, Any]] = []
        inbox: list[dict[str, Any]] = [{"type": "websocket.connect"}]

        async def receive() -> Any:
            if inbox:
                return inbox.pop(0)
            await asyncio.sleep(3600)
            return {"type": "websocket.disconnect"}

        async def send(message: Any) -> None:
            messages.append(message)
            if message["type"] == "websocket.send":
                await asyncio.sleep(3600)  # the stalled reader: the pump blocks

        task = asyncio.create_task(app(scope, receive, send))
        await asyncio.sleep(0)
        for index in range(MAX_QUEUE_SIZE + 1):
            events.publish("test.progress", {"i": index})
            await asyncio.sleep(0)
        for _ in range(50):
            await asyncio.sleep(0)
            if any(m["type"] == "websocket.close" for m in messages):
                break
        task.cancel()
        return messages, events

    try:
        messages, events = asyncio.run(socket_scenario())
        closes = [m for m in messages if m["type"] == "websocket.close"]
        assert closes, f"no close reached the stalled socket: {messages[-3:]}"
        assert closes[0]["code"] == OVERFLOW_CLOSE_CODE
        assert events.subscriber_count == 0
    finally:
        conn.close()
