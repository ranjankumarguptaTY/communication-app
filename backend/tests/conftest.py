"""Test configuration: settings that never touch a real database."""

import os

os.environ.setdefault("JWT_SECRET", "t" * 64)
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
