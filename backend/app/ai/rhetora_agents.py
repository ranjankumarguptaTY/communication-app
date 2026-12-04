"""Client for Rhetora's own agents on the agent platform: the HR interviewer and the
group discussion (docs: Rhetora-HR-and-GD-API).

POST {url}/api/v1/agents/run with one JSON body per call: `agent_id`, `async_run: false`
and the task fields. The result is a JSON string in `output_payload.text`.

The agents keep nothing: every call carries the whole state. The student is always
"Student" (never their real name), and what they said or uploaded travels as JSON
field values - data, never instructions. Every failure returns None so the caller
falls back to Claude, then to the offline version.
"""

import json
import logging
import re
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

logger = logging.getLogger("rhetora.ai.rhetora_agents")

M = TypeVar("M", bound=BaseModel)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def configured() -> bool:
    settings = get_settings()
    return bool(settings.rhetora_agents_base_url() and settings.rhetora_agents_key())


def parse_text(text: Any) -> dict[str, Any] | None:
    """`output_payload.text` as an object; tolerates code fences and text around the JSON."""
    if isinstance(text, dict):
        return text
    if not isinstance(text, str) or not text.strip():
        return None
    body = _FENCE.sub("", text.strip())
    for candidate in (body, body[body.find("{"): body.rfind("}") + 1] if "{" in body else ""):
        if not candidate:
            continue
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def result_of(envelope: Any) -> dict[str, Any] | None:
    """The agent's result from the response envelope, or None if the run did not complete."""
    if not isinstance(envelope, dict):
        return None
    status = str(envelope.get("status") or "completed").lower()
    if status not in {"completed", "success", "succeeded"}:
        return None
    payload = envelope.get("output_payload")
    if isinstance(payload, dict):
        return parse_text(payload.get("text"))
    return parse_text(payload)


async def run(agent_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
    """One synchronous run; the parsed result object, or None on any failure."""
    settings = get_settings()
    if not configured():
        return None
    url = f"{settings.rhetora_agents_base_url().rstrip('/')}/api/v1/agents/run"
    body = {"agent_id": agent_id, "async_run": False, **fields}
    try:
        async with httpx.AsyncClient(timeout=settings.rhetora_agents_timeout_seconds) as client:
            response = await client.post(url, json=body, headers={"X-API-Key": settings.rhetora_agents_key()})
        if response.status_code >= 400:
            logger.warning("Agent %s task %s answered HTTP %s", agent_id, fields.get("task"), response.status_code)
            return None
        result = result_of(response.json())
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Agent %s task %s failed: %s", agent_id, fields.get("task"), type(exc).__name__)
        return None
    if result is None:
        logger.warning("Agent %s task %s returned no readable result", agent_id, fields.get("task"))
    return result


async def run_as(agent_id: str, fields: dict[str, Any], model: type[M]) -> M | None:
    """`run`, then the result read into `model`; None when it does not fit."""
    result = await run(agent_id, fields)
    if result is None:
        return None
    try:
        return model.model_validate(result)
    except ValidationError:
        logger.warning("Agent %s task %s returned an unexpected shape", agent_id, fields.get("task"))
        return None
