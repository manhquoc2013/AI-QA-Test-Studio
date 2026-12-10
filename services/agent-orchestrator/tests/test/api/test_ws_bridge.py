"""F-026 oracle — HTTP/WS bridge (module M-008).

Pins the public seam of ``app/api/server.py`` with the real ASGI app:
``GET /healthz`` is 200+JSON, a published ``EventBus`` event reaches every
connected socket, all 7 ``WS_EVENT_NAMES`` round-trip, an unknown name is
refused at publish time, and ``QA_ORCH_TOKEN`` auth closes with 1008.

No uvicorn here: ``fastapi.testclient.TestClient`` drives the app in-process,
so the loopback bind in ``server.run`` is never exercised by the suite.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.events import WS_EVENT_NAMES, EventBus, UnknownEventError
from app.api.server import BIND_HOST, create_app
from app.storage import migrations, open_connection

#: The UI contract these names must equal (sop.ts WS_EVENT_NAMES).
SOP_TS = Path(__file__).resolve().parents[5] / "apps/desktop-ui/src/types/sop.ts"


def _wait_for(predicate, timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condition not reached before the deadline")


@pytest.fixture
def app_client(tmp_path):
    conn = open_connection(tmp_path / "bridge.db")
    app = create_app(connection=conn)
    with TestClient(app) as client:
        yield client, app
    conn.close()


def test_healthz_is_200_json(app_client):
    client, app = app_client
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["event_names"] == list(WS_EVENT_NAMES)
    assert body["schema_version"] == migrations.SCHEMA_VERSION, (
        "healthz must report the ladder head, not a pinned literal"
    )
    assert app.state.schema_version == migrations.SCHEMA_VERSION
    assert (
        migrations.current_version(app.state.connection) == migrations.SCHEMA_VERSION
    ), "the bridge reports the version the ladder actually reached"
    assert BIND_HOST == "127.0.0.1", "the bridge must bind loopback only"


def test_websocket_receives_a_published_event(app_client):
    client, app = app_client
    with client.websocket_connect("/ws") as ws:
        _wait_for(lambda: app.state.events.subscriber_count == 1)
        assert app.state.events.publish("session.started", {"run_id": "R-1"}) == 1
        assert ws.receive_json() == {
            "event": "session.started",
            "payload": {"run_id": "R-1"},
        }


def test_all_seven_event_names_round_trip(app_client):
    client, app = app_client
    with client.websocket_connect("/ws") as ws:
        _wait_for(lambda: app.state.events.subscriber_count == 1)
        for index, name in enumerate(WS_EVENT_NAMES):
            app.state.events.publish(name, {"n": index})
        received = [ws.receive_json() for _ in WS_EVENT_NAMES]
    assert [frame["event"] for frame in received] == list(WS_EVENT_NAMES)
    assert [frame["payload"]["n"] for frame in received] == list(range(len(WS_EVENT_NAMES)))


def test_unknown_event_name_is_refused():
    bus = EventBus()
    with pytest.raises(UnknownEventError):
        bus.publish("session.exploded", {})
    assert bus.publish("session.error", {"reason": "ok"}) == 0  # no client, no error


def test_event_names_match_the_desktop_contract():
    if not SOP_TS.exists():  # monorepo split: the UI file is not in this checkout
        pytest.skip(f"UI contract not found at {SOP_TS}")
    source = SOP_TS.read_text(encoding="utf-8")
    block = re.search(
        r"WS_EVENT_NAMES\s*=\s*\[(.*?)\]\s*as\s+const", source, re.DOTALL
    )
    assert block, "sop.ts must declare WS_EVENT_NAMES as const"
    names = re.findall(r'"([^"]+)"', block.group(1))
    assert names == list(WS_EVENT_NAMES)


def test_missing_token_closes_with_1008(tmp_path):
    conn = open_connection(tmp_path / "auth.db")
    app = create_app(connection=conn, token="s3cret", auth_timeout=0.05)
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                with pytest.raises(WebSocketDisconnect) as refusal:
                    ws.receive_json()
            assert refusal.value.code == 1008
    finally:
        conn.close()


def test_wrong_token_message_closes_with_1008(tmp_path):
    conn = open_connection(tmp_path / "auth2.db")
    app = create_app(connection=conn, token="s3cret", auth_timeout=0.5)
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                ws.send_json({"token": "not-it"})
                with pytest.raises(WebSocketDisconnect) as refusal:
                    ws.receive_json()
            assert refusal.value.code == 1008
    finally:
        conn.close()


def test_query_param_token_is_accepted_and_delivers(tmp_path):
    conn = open_connection(tmp_path / "auth3.db")
    app = create_app(connection=conn, token="s3cret")
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/ws?token=s3cret") as ws:
                _wait_for(lambda: app.state.events.subscriber_count == 1)
                app.state.events.publish("session.completed", {"run_id": "R-2"})
                frame = ws.receive_json()
        assert frame == {"event": "session.completed", "payload": {"run_id": "R-2"}}
    finally:
        conn.close()


def test_token_from_environment_is_honoured(tmp_path, monkeypatch):
    monkeypatch.setenv("QA_ORCH_TOKEN", "env-token")
    conn = open_connection(tmp_path / "auth4.db")
    app = create_app(connection=conn, auth_timeout=0.05)
    try:
        assert app.state.auth_token == "env-token"
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                with pytest.raises(WebSocketDisconnect):
                    ws.receive_json()
    finally:
        conn.close()


def test_default_db_path_is_a_file_not_memory(monkeypatch, tmp_path):
    monkeypatch.delenv("QA_DB_PATH", raising=False)
    from app.api.server import default_db_path

    home_default = default_db_path()
    assert str(home_default) != ":memory:"
    assert home_default.name == "studio.db"
    monkeypatch.setenv("QA_DB_PATH", str(tmp_path / "custom.db"))
    assert default_db_path() == tmp_path / "custom.db"
