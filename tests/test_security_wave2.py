"""Security Wave 2 regression tests for ai-smart-camera."""

import sys
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

for _mod in ("ultralytics", "supervision", "cv2"):
    if _mod not in sys.modules:
        sys.modules[_mod] = MagicMock()

from app.api.schemas.system import ModelSwitchRequest  # noqa: E402
from app.config import AppSettings  # noqa: E402
from app.services.ticket_manager import TicketManager  # noqa: E402


def test_fail_closed_auth_without_access_token() -> None:
    """AppSettings must fail closed in production when ACCESS_TOKEN is unset."""
    with pytest.raises(ValueError, match="ACCESS_TOKEN must be set"):
        AppSettings(_env_file=None, access_token=None, allow_insecure_local_dev=False)


def test_insecure_local_dev_requires_loopback_host() -> None:
    """ALLOW_INSECURE_LOCAL_DEV=true must be rejected if app_host is not loopback."""
    with pytest.raises(ValueError, match="127.0.0.1"):
        AppSettings(
            _env_file=None,
            access_token=None,
            allow_insecure_local_dev=True,
            app_host="0.0.0.0",
        )


def test_model_switch_rejects_path_traversal_and_urls() -> None:
    """ModelSwitchRequest must reject path traversal, URLs, and unapproved models."""
    for bad_name in [
        "../evil.pt",
        "/etc/passwd",
        "C:\\evil\\model.pt",
        "https://evil.com/model.pt",
        "http://evil.com/model.pt",
        "yolov8x-custom",
        "",
    ]:
        with pytest.raises(ValidationError):
            ModelSwitchRequest(model_name=bad_name)

    # Approved model from manifest should pass
    req = ModelSwitchRequest(model_name="yolo11n")
    assert req.model_name == "yolo11n"


def test_ws_ticket_client_id_binding() -> None:
    """consume_ticket must reject a ticket when client_id does not match."""
    tm = TicketManager(ttl_seconds=30.0)
    ticket = tm.create_ticket(client_id="192.168.1.10")
    assert tm.consume_ticket(ticket, client_id="192.168.1.99") is False

    # Valid matching client_id succeeds once and cannot be reused
    ticket2 = tm.create_ticket(client_id="192.168.1.10")
    assert tm.consume_ticket(ticket2, client_id="192.168.1.10") is True
    assert tm.consume_ticket(ticket2, client_id="192.168.1.10") is False
