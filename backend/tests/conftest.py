"""Test configuration: settings that never touch a real database."""

import os

os.environ.setdefault("JWT_SECRET", "t" * 64)
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
# Never call the real agent servers from tests, whatever backend/.env says.
for _name in ("AGENT_PLATFORM_EXAM_URL", "AGENT_PLATFORM_AGENTS_URL", "AGENT_PLATFORM_API_KEY",
              "RHETORA_AGENTS_URL", "RHETORA_AGENTS_API_KEY"):
    os.environ[_name] = ""


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_rhetora_agents(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never call the real HR / GD agents; a test fakes `rhetora_agents.run` when it needs them."""
    from app.ai import rhetora_agents

    monkeypatch.setattr(rhetora_agents, "configured", lambda: False)
