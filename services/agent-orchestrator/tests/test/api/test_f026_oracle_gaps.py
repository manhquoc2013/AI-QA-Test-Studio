"""F-026 gap oracle — the AC lines ``tests/api/test_ws_bridge.py`` leaves implicit.

The main bridge oracle pins the 7 event names, fan-out, the token gate and the
1008 close code. Three Then-lines of the lean spec are not observed there, so
they are pinned here against the same real ASGI app:

* AC-1 — the ``/healthz`` body names the service and carries the schema version
  the storage layer reached (the main test checks ``app.state``, not the body);
* AC-2/AC-4 — a refused event name produces **no** frame for a connected
  subscriber: after the refused publish, the socket's very next frame is the
  valid event, so nothing was queued for the bad name;
* AC-5 — a 1008 close leaves ``subscriber_count`` at 0 (no subscription leak).
"""
from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.events import UnknownEventError
from app.api.server import create_app
from app.storage import open_connection
from app.storage.migrations import SCHEMA_VERSION


def _wait_for(predicate, timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condition not reached before the deadline")


@pytest.fixture
def app_client(tmp_path):
    conn = open_connection(tmp_path / "bridge-gaps.db")
    app = create_app(connection=conn)
    with TestClient(app) as client:
        yield client, app
    conn.close()


def test_healthz_body_names_the_service_and_pins_the_schema_version(app_client):
    client, app = app_client
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "agent-orchestrator"
    assert body["schema_version"] == SCHEMA_VERSION == app.state.schema_version


def test_refused_event_name_delivers_no_frame_to_a_connected_subscriber(app_client):
    client, app = app_client
    with client.websocket_connect("/ws") as ws:
        _wait_for(lambda: app.state.events.subscriber_count == 1)
        with pytest.raises(UnknownEventError):
            app.state.events.publish("sop.exploded", {"id": "SOP-9"})
        assert app.state.events.publish("test.progress", {"percent": 42}) == 1
        # If the refused name had been forwarded, this would be that frame.
        assert ws.receive_json() == {"event": "test.progress", "payload": {"percent": 42}}


def test_refused_token_leaves_no_subscription_behind(tmp_path):
    conn = open_connection(tmp_path / "auth-count.db")
    app = create_app(connection=conn, token="s3cret", auth_timeout=0.05)
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                with pytest.raises(WebSocketDisconnect) as refusal:
                    ws.receive_json()
            assert refusal.value.code == 1008
            assert app.state.events.subscriber_count == 0
    finally:
        conn.close()
