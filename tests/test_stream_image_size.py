"""Integration coverage for the streaming model input-size setting."""

import io
import struct
from threading import Lock
from types import SimpleNamespace
from unittest.mock import Mock

from fastapi.testclient import TestClient
from PIL import Image

from app.api import dependencies
from app.api.app import create_app
from app.api.websockets import camera_stream
from app.config import settings
from app.services.stream_manager import StreamManager


def test_websocket_image_size_reaches_inference(monkeypatch):
    origin = "http://testserver"
    monkeypatch.setattr(settings, "access_token", None)
    monkeypatch.setattr(settings, "cors_origins", [origin])
    monkeypatch.setattr(camera_stream, "stream_manager", StreamManager())
    predict = Mock(return_value=([], 0.0))
    service = SimpleNamespace(
        _lock=Lock(),
        inference_engine=SimpleNamespace(predict=predict),
        detector=SimpleNamespace(class_names={}, process_results=Mock(return_value=[])),
        counter=SimpleNamespace(count=Mock(return_value={})),
        annotator=SimpleNamespace(annotate=lambda *, scene, **kwargs: scene),
        _extract_boxes=Mock(return_value=[]),
    )
    monkeypatch.setattr(dependencies, "_camera_service", service)

    jpeg = io.BytesIO()
    Image.new("RGB", (32, 32), color="green").save(jpeg, format="JPEG")
    jpeg_bytes = jpeg.getvalue()

    # Use the ASGI app without starting the model-loading lifespan.
    client = TestClient(create_app())
    with client.websocket_connect("/api/v1/stream", headers={"Origin": origin}) as stream:
        stream.send_json({"type": "config", "enable_tracking": False, "return_annotated_frame": False})
        assert stream.receive_json() == {"type": "config_ack", "status": "ok"}
        stream.send_bytes(struct.pack("!I", 101) + jpeg_bytes)
        metadata = stream.receive_json()
        assert (metadata["type"], metadata["frame_id"]) == ("detection", 101)
        assert predict.call_args.kwargs["image_size"] == 416

        stream.send_json({"type": "config", "image_size": 640})
        assert stream.receive_json() == {"type": "config_ack", "status": "ok"}
        stream.send_bytes(struct.pack("!I", 102) + jpeg_bytes)
        metadata = stream.receive_json()
        assert (metadata["type"], metadata["frame_id"]) == ("detection", 102)
        image_sizes = [call.kwargs["image_size"] for call in predict.call_args_list]
        assert image_sizes == [416, 640]
