"""Concurrency and non-blocking event loop tests."""

import asyncio
from io import BytesIO
from threading import Event, get_ident
from unittest.mock import MagicMock, patch

import httpx
import pytest
from PIL import Image

from app.api.app import app
from app.config import settings
from app.services.camera_service import CameraService
from app.services.rate_limiter import image_rate_limiter


@pytest.fixture(autouse=True)
def reset_limiters():
    image_rate_limiter.reset()


def test_health_check_remains_responsive_during_inference():
    """Health must complete on the same event loop while inference is still in flight."""
    frame = BytesIO()
    Image.new("RGB", (16, 16)).save(frame, format="PNG")

    async def exercise():
        loop = asyncio.get_running_loop()
        loop_thread = get_ident()
        inference_started = asyncio.Event()
        allow_inference_to_finish = Event()
        service = MagicMock(spec=CameraService)
        service.model_name = "fixture"
        service.device = "cpu"

        def pause_inference(**kwargs):
            assert get_ident() != loop_thread, "Inference ran on the event-loop thread"
            loop.call_soon_threadsafe(inference_started.set)
            assert allow_inference_to_finish.wait(timeout=15), "Health request did not complete"
            image = kwargs["image_input"]
            return image, image, [], {"total_count": 0, "class_counts": {}}, 0.0

        service.process_image_detailed.side_effect = pause_inference
        transport = httpx.ASGITransport(app=app)
        with (
            patch("app.api.dependencies._camera_service", service),
            patch.object(settings, "access_token", "synthetic-test-token"),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                inference = asyncio.create_task(
                    client.post(
                        "/api/v1/detect/image",
                        files={"file": ("fixture.png", frame.getvalue(), "image/png")},
                        headers={"X-Access-Token": "synthetic-test-token"},
                    )
                )
                try:
                    # Timeouts are only deadlock watchdogs, not latency benchmarks.
                    await asyncio.wait_for(inference_started.wait(), timeout=5)
                    health = await asyncio.wait_for(client.get("/api/v1/health/live"), timeout=5)
                    assert health.status_code == 200
                    assert not inference.done(), "Health completed only after inference ended"
                finally:
                    allow_inference_to_finish.set()
                    detection = await asyncio.wait_for(inference, timeout=5)

        assert detection.status_code == 200, detection.text
        assert detection.json()["model_name"] == "fixture"
        service.process_image_detailed.assert_called_once()

    asyncio.run(exercise())
