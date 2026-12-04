"""Client for TF's AI service (the agentic platform), called the way TF calls it.

- Written answers: POST {exam_url}/api/v1/exam/evaluate (TF's SubmissionFeignClient).
- Spoken answers: POST {agents_url}/api/v1/agents/run?agent_id=... with a multipart
  `message` (and the question image for describe-image), one IELTS scorer agent per
  question type (TF's ExecutionServiceImpl). TF sends the message as Java toString();
  the agents' prompts expect JSON, so this sends JSON.

Replies are read by the known shapes first, then by `reply` for any other shape: a
score and whatever feedback is in it.
Every call returns None on any failure so scoring falls back to Claude, then offline.
The answer goes to the service as a JSON field value - data only, never instructions.
"""

import json
import logging
import re
from typing import Any

import httpx

from app.ai import reply
from app.ai.schemas import AIScore, DimensionScore
from app.core.config import get_settings

logger = logging.getLogger("rhetora.ai.agents")

# Question type -> scorer agent, exactly as TF maps them (ExecutionServiceImpl).
SPOKEN_AGENTS: dict[str, str] = {
    "DESCRIBE_IMAGE": "ielts-image-description-scorer",
    "CUE_CARD": "ielts-describe-scorer",
    "DISCUSSION": "ielts-discussion-scorer",
    "READ_ALOUD": "ielts-passage-reading-scorer",
    "LISTEN_AND_ANSWER": "svar-voice-question-scorer",
    "CONVERSATION_RESPONSE": "svar-voice-question-scorer",
    "FILL_MISSING_WORD": "svar-voice-question-scorer",
    "ERROR_CORRECTION": "svar-voice-question-scorer",
    "RETELL_LECTURE": "ielts-retell-lecture-scorer",
}
WRITTEN_TYPES = frozenset({"DESCRIPTIVE", "ESSAY", "EMAIL", "PASSAGE_RECALL"})

BAND_MAX = 9.0
TARGET_BAND = 7.0  # when the question's marks give none
# TF's written rubric criteria (ExecutionServiceImpl.buildRubric).
TF_CRITERIA = "Criteria : relevance, argument_quality, evidence, organization. "

# Words in an agent's score names -> our dimensions.
_DIMENSION_HINTS: tuple[tuple[str, str], ...] = (
    ("pronunc", "pronunciation"),
    ("reading_accuracy", "pronunciation"),
    ("fluen", "fluency"),
    ("coheren", "fluency"),
    ("gramm", "grammar"),
    ("lexic", "vocabulary"),
    ("vocab", "vocabulary"),
    ("comprehen", "comprehension"),
    ("writ", "writing"),
    ("organi", "writing"),
    ("task", "thoroughness"),
    ("content", "thoroughness"),
    ("relevan", "thoroughness"),
    ("argument", "thoroughness"),
    ("evidence", "thoroughness"),
    ("attention", "attention"),
)


def _number(value: Any) -> float | None:
    if isinstance(value, dict):
        value = value.get("score", value.get("band"))
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def map_dimensions(raw: Any, scale: float, wanted: list[str]) -> list[DimensionScore]:
    """Agent score names -> our dimension scores (0-100), averaged when several map to one."""
    if not isinstance(raw, dict) or scale <= 0:
        return []
    buckets: dict[str, list[float]] = {}
    for name, value in raw.items():
        key = str(name).lower()
        number = _number(value)
        if number is None or "overall" in key:
            continue
        dim = next((d for hint, d in _DIMENSION_HINTS if hint in key), None)
        if dim in wanted:
            buckets.setdefault(dim, []).append(max(0.0, min(100.0, number / scale * 100)))
    return [
        DimensionScore(name=d, score=round(sum(v) / len(v)), reason="")  # type: ignore[arg-type]
        for d, v in buckets.items()
    ]


def _texts(value: Any, limit: int = 3) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v).strip()[:300] for v in value if str(v).strip()][:limit]


def parse_exam(data: Any, wanted: list[str]) -> AIScore | None:
    """/exam/evaluate response -> our score (percent of max_score)."""
    if not isinstance(data, dict):
        return None
    score, max_score = _number(data.get("score")), _number(data.get("max_score"))
    if score is None or not max_score:
        return None
    pct = round(max(0.0, min(1.0, score / max_score)) * 100)
    dims = data.get("dimensions") or {}
    numbers = [n for n in (_number(v) for v in dims.values()) if n is not None] if isinstance(dims, dict) else []
    # Dimension marks come on the answer's own scale (out of max_score) or out of 10.
    scale = max_score if numbers and max(numbers) > 10 else 10.0
    return AIScore(
        overall=pct,
        dimensions=map_dimensions(dims, scale, wanted),
        summary=str(data.get("feedback") or "").strip()[:2000],
        strengths=_texts(data.get("strengths")),
        improvements=_texts(data.get("improvements")),
        corrected_version=str(data.get("model_answer") or "")[:4000],
    )


def _payload(body: Any) -> dict[str, Any] | None:
    """The agent's JSON: output_payload itself, or JSON text inside it (fences allowed)."""
    payload = body.get("output_payload") if isinstance(body, dict) else None
    if not isinstance(payload, dict):
        return None
    if "assessment" in payload:
        return payload
    for key in ("text", "output", "result", "content"):
        text = payload.get(key)
        if isinstance(text, str):
            match = re.search(r"\{.*\}", text, re.S)
            if match:
                try:
                    parsed = json.loads(match.group(0))
                except ValueError:
                    continue
                if isinstance(parsed, dict):
                    return parsed
        elif isinstance(text, dict):
            return text
    return payload


def parse_agent(body: Any, wanted: list[str]) -> AIScore | None:
    """/agents/run response of an IELTS scorer -> our score (band 0-9 as a percent)."""
    payload = _payload(body)
    if payload is None:
        return None
    assessment = payload.get("assessment") if isinstance(payload.get("assessment"), dict) else payload
    scores = assessment.get("scores") if isinstance(assessment.get("scores"), dict) else {}
    gap = assessment.get("target_band_gap") if isinstance(assessment.get("target_band_gap"), dict) else {}
    band = _number(scores.get("overall_band"))
    if band is None:
        band = _number(gap.get("current_band"))
    if band is None:
        band = _number(assessment.get("overall_band"))
    if band is None:
        return None
    feedback = assessment.get("examiner_feedback") or assessment.get("feedback") or assessment.get("summary") or ""
    return AIScore(
        overall=round(max(0.0, min(BAND_MAX, band)) / BAND_MAX * 100),
        dimensions=map_dimensions(scores, BAND_MAX, wanted),
        summary=str(feedback).strip()[:2000],
        strengths=_texts(assessment.get("strengths")),
        improvements=_texts(assessment.get("areas_for_improvement") or assessment.get("improvements")),
        corrected_version="",
    )


def _headers() -> dict[str, str]:
    return {"x-api-key": get_settings().agent_platform_api_key}


async def evaluate_written(
    *, qtype: str, question: str, answer: str, rubric: str, exam_type: str,
    subject: str, topic: str, difficulty: str, wanted: list[str],
) -> AIScore | None:
    settings = get_settings()
    if not settings.agent_exam_enabled or qtype not in WRITTEN_TYPES:
        return None
    body = {
        "examType": exam_type,
        "questionType": qtype.lower().replace("_", ""),
        "question": question,
        "studentAnswer": answer,
        "maxScore": 100,
        "subject": subject,
        "topic": topic,
        "difficulty": difficulty.upper(),
        "rubric": TF_CRITERIA + rubric,
    }
    url = f"{settings.agent_platform_exam_url.rstrip('/')}/api/v1/exam/evaluate"
    try:
        async with httpx.AsyncClient(timeout=settings.agent_platform_timeout_seconds) as client:
            response = await client.post(url, json=body, headers=_headers())
            response.raise_for_status()
            data = response.json()
            return reply.fill(parse_exam(data, wanted), data)
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("TF exam evaluate failed (%s); falling back", type(exc).__name__)
        return None


async def evaluate_spoken(
    *, qtype: str, passage: str, question: str, transcript: str, student_id: str,
    image: tuple[bytes, str] | None, wanted: list[str], target_band: float | None = None,
) -> AIScore | None:
    """`target_band`: TF sends the question's marks (ExecutionServiceImpl.createSpeakingExecutionRequest)."""
    settings = get_settings()
    agent = SPOKEN_AGENTS.get(qtype)
    if not settings.agent_run_enabled or agent is None:
        return None
    message = json.dumps(
        {
            "passage_text": passage,
            "question": question,
            "student_text": transcript,
            "student_name": "Student",  # no personal data leaves the app
            "student_id": student_id,
            "target_band": min(BAND_MAX, target_band) if target_band and target_band > 0 else TARGET_BAND,
            "attempt_number": 1,
        }
    )
    # The platform reads images from `input_files`; TF sends them as `file`, which it ignores.
    files = {"input_files": (f"image.{image[1].split('/')[-1]}", image[0], image[1])} if image else None
    url = f"{settings.agent_platform_agents_url.rstrip('/')}/api/v1/agents/run"
    try:
        async with httpx.AsyncClient(timeout=settings.agent_platform_timeout_seconds) as client:
            response = await client.post(
                url, params={"agent_id": agent}, data={"message": message, "async": "false"},
                files=files, headers=_headers(),
            )
            response.raise_for_status()
            body = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("TF agent %s failed (%s); falling back", agent, type(exc).__name__)
        return None
    if isinstance(body, dict) and str(body.get("status", "")).lower() in {"failed", "error"}:
        logger.warning("TF agent %s returned status %s; falling back", agent, body.get("status"))
        return None
    return reply.fill(parse_agent(body, wanted), body)
