"""Application configuration using Pydantic Settings."""

from pathlib import Path
from typing import Any, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Central configuration for AI Smart Camera application."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server Configuration
    app_host: str = "0.0.0.0"
    app_port: int = 7860
    gradio_share: bool = False
    cors_origins: list[str] = [
        "http://localhost:7860",
        "http://127.0.0.1:7860",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    allow_originless_ws: bool = False
    trusted_proxies: list[str] = ["127.0.0.1", "::1"]
    static_dir: Path = Path("./frontend/dist")

    # Security & Rate Limiting
    access_token: str | None = None
    allow_insecure_local_dev: bool = False
    enable_docs: bool = False
    max_concurrent_streams: int = 5
    max_upload_size_mb: int = 20
    max_ws_frame_size_mb: float = 2.0

    # Model Configuration
    model_name: str = "yolov8n"
    model_cache_dir: Path = Path("./models/weights")
    manifest_path: Path = Path("./models/manifest.yaml")
    device: str = "cpu"  # 'cpu', 'cuda', 'cuda:0', 'mps'

    # Inference Thresholds
    confidence_threshold: float = 0.25
    iou_threshold: float = 0.45
    image_max_size: int = 1280

    # Camera & Stream Settings
    camera_stream_fps: int = 10
    frame_skip_interval: int = 1  # 1 = process every frame, 2 = every 2nd frame
    stream_every_seconds: float = 0.1

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.upper()
        return v

    @model_validator(mode="after")
    def validate_auth_configuration(self) -> "AppSettings":
        """Enforce fail-closed auth unless explicit local-only dev mode is enabled."""
        if not self.access_token or not self.access_token.strip():
            if not self.allow_insecure_local_dev:
                raise ValueError(
                    "ACCESS_TOKEN must be set in production mode. "
                    "Set ALLOW_INSECURE_LOCAL_DEV=true (with APP_HOST=127.0.0.1) for local development."
                )
            if self.app_host not in ("127.0.0.1", "localhost", "::1"):
                raise ValueError(
                    "ALLOW_INSECURE_LOCAL_DEV=true is only permitted when APP_HOST is bound to "
                    "127.0.0.1, localhost, or ::1."
                )
        return self


# Global singleton instance
settings = AppSettings()
