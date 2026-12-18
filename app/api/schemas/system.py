"""Schemas for health, system status, and model metadata."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator

from app.config import settings


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str = Field(..., example="ok")
    version: str = Field(..., example="0.2.0")
    timestamp: float = Field(..., description="UNIX epoch timestamp")


class SystemInfoResponse(BaseModel):
    """Hardware and environment telemetry."""

    platform: str
    python_version: str
    torch_version: str
    cuda_available: bool
    device: str
    active_model: str
    cpu_count: int
    memory_total_gb: float | None = None
    memory_available_gb: float | None = None
    active_stream_count: int


class ModelInfo(BaseModel):
    """Metadata for an available YOLO model."""

    name: str
    framework: str
    task: str
    license: str
    description: str
    size_mb: float
    checksum_sha256: str
    is_active: bool


class ModelListResponse(BaseModel):
    """List of supported models and active state."""

    models: list[ModelInfo]
    active_model: str


def _get_allowed_models() -> set[str]:
    """Load approved model names from the manifest file."""
    manifest_path = Path(settings.manifest_path)
    if manifest_path.exists():
        with manifest_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        models = data.get("models")
        if isinstance(models, dict) and models:
            return set(models.keys())
    return {"yolov8n", "yolo11n"}


class ModelSwitchRequest(BaseModel):
    """Payload to request an active model swap."""

    model_name: str = Field(..., example="yolo11n")
    device: str | None = Field(default=None, example="cpu")

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, v: str) -> str:
        """Reject path traversal, URLs, and any model not in the manifest allowlist."""
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("model_name must not be empty.")
        if ".." in cleaned or "/" in cleaned or "\\" in cleaned or "://" in cleaned:
            raise ValueError("model_name must not contain path traversal or URL schemes.")
        allowed = _get_allowed_models()
        if cleaned not in allowed:
            raise ValueError(
                f"Model '{cleaned}' is not in the approved allowlist: {sorted(allowed)}"
            )
        return cleaned


class ModelSwitchResponse(BaseModel):
    """Result of model switch operation."""

    status: str
    active_model: str
    device: str
    classes_count: int


class VersionResponse(BaseModel):
    """Application version and git commit metadata."""

    version: str = Field(..., example="0.2.2")
    commit_sha: str = Field(..., example="a46c046")

