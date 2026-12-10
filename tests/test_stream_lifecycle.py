"""Synthetic integration coverage for health probes and stream slot recovery."""

import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api import dependencies
from app.api.app import create_app
from app.api.routes import system
from app.api.websockets import camera_stream
from app.config import settings
from app.services.stream_manager import StreamManager

STREAM_PATH = "/api/v1/stream"
SYSTEM_PATH = "/api/v1/system/info"
TEST_ORIGIN = "http://testserver"


@pytest.mark.parametrize("service", [None, SimpleNamespace(model=None)], ids=["no-service", "no-model"])
def test_health_probes_distinguish_liveness_from_readiness(monkeypatch, service):
    """A responsive API stays live while waiting for the model."""
    monkeypatch.setattr(dependencies, "_camera_service", service)
    # Drive the real routes without starting model loading through the lifespan.
    client = TestClient(create_app())

    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 503
    assert ready.json()["error"]["code"] == "NOT_READY"

    monkeypatch.setattr(dependencies, "_camera_service", SimpleNamespace(model=object()))
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_disconnect_releases_stream_slot_and_updates_system_telemetry(monkeypatch):
    """A browser-shaped connection can reuse the only slot after disconnecting."""
    monkeypatch.setattr(settings, "access_token", None)
    monkeypatch.setattr(settings, "cors_origins", [TEST_ORIGIN])
    monkeypatch.setattr(settings, "max_concurrent_streams", 1)
    monkeypatch.setattr(
        dependencies, "_camera_service", SimpleNamespace(model_name="synthetic-model", device="cpu")
    )
    monkeypatch.setattr(system.torch.cuda, "is_available", lambda: False)
    manager = StreamManager(max_concurrent=1)
    monkeypatch.setattr(camera_stream, "stream_manager", manager)
    monkeypatch.setattr(system, "stream_manager", manager)
    client = TestClient(create_app())
    headers = {"Origin": TEST_ORIGIN}

    def active_count():
        response = client.get(SYSTEM_PATH)
        assert response.status_code == 200
        return response.json()["active_stream_count"]

    assert active_count() == 0
    for _ in range(2):
        with client.websocket_connect(STREAM_PATH, headers=headers) as stream:
            stream.send_json({"type": "ping"})
            assert stream.receive_json()["type"] == "pong"
            assert active_count() == 1

            with pytest.raises(WebSocketDisconnect) as error:
                with client.websocket_connect(STREAM_PATH, headers=headers):
                    pytest.fail("A second connection occupied the only stream slot")
            assert error.value.code == 1013
            assert active_count() == 1

            # Let the server handle the disconnect before TestClient cancels its ASGI task.
            stream.close()
            deadline = time.monotonic() + 2
            count = active_count()
            while count != 0 and time.monotonic() < deadline:
                time.sleep(0.01)
                count = active_count()
            assert count == 0, "The disconnected stream still occupies a slot"
