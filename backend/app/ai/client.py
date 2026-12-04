"""Thin async wrapper over the Anthropic SDK with structured (Pydantic) outputs.

Every call returns `None` on failure so callers can fall back to the offline heuristic
scorer; the learner always gets a result.
"""

import logging
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from app.ai.prompts import PLAIN_WRITING
from app.core.config import get_settings

logger = logging.getLogger("rhetora.ai")

T = TypeVar("T", bound=BaseModel)

_client: anthropic.AsyncAnthropic | None = None

# Server-side fallback: if the primary model declines, the API retries on a suitable model.
_FALLBACK_BETA = "server-side-fallback-2026-07-01"


def _get_client() -> anthropic.AsyncAnthropic | None:
    global _client
    settings = get_settings()
    if not settings.ai_enabled:
        return None
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key, timeout=90.0)
    return _client


async def structured(system: str, prompt: str, output: type[T], max_tokens: int = 4000) -> T | None:
    client = _get_client()
    if client is None:
        return None
    settings = get_settings()
    try:
        message = await client.beta.messages.parse(
            model=settings.ai_model,
            max_tokens=max_tokens,
            system=f"{system}\n\n{PLAIN_WRITING}",
            messages=[{"role": "user", "content": prompt}],
            output_format=output,
            output_config={"effort": settings.ai_effort},
            betas=[_FALLBACK_BETA],
            fallbacks="default",
        )
    except anthropic.RateLimitError:
        logger.warning("AI rate limited; using heuristic scorer")
        return None
    except anthropic.APIStatusError as exc:
        logger.error("AI API error status=%s", exc.status_code)
        return None
    except anthropic.APIConnectionError:
        logger.error("AI connection error")
        return None

    if message.stop_reason == "refusal":
        logger.warning("AI declined to score this response")
        return None
    if message.stop_reason == "max_tokens":
        logger.warning("AI output truncated at max_tokens")
        return None
    return message.parsed_output
