"""Pytest configuration for ai-smart-camera."""

import os

# Allow insecure local dev on loopback by default during test runs
# unless individual tests override these environment variables.
os.environ.setdefault("ALLOW_INSECURE_LOCAL_DEV", "true")
os.environ.setdefault("APP_HOST", "127.0.0.1")
