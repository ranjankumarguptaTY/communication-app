"""Turn stored exercises into client-safe payloads (answer keys removed)."""

import random
from typing import Any

from app.ai.heuristics import words
from app.domain.catalog import MODULES_BY_KEY
from app.modules.practice.schemas import ExerciseOut


def _strip_questions(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"id": q["id"], "prompt": q["prompt"], "options": q["options"]} for q in questions]


def _shuffled_tokens(key: str, sentence: str) -> list[str]:
    tokens = sentence.rstrip(".?!").split()
    rng = random.Random(key)  # deterministic per exercise, not security-sensitive
    shuffled = tokens[:]
    for _ in range(10):
        rng.shuffle(shuffled)
        if words(" ".join(shuffled)) != words(sentence):
            break
    return [t.lower() if i == 0 and t[0].isupper() and t != "I" else t for i, t in enumerate(shuffled)]


def sanitize(doc: dict[str, Any]) -> ExerciseOut:
    module = MODULES_BY_KEY[doc["module"]]
    data = dict(doc["data"])
    if module.kind == "mcq":
        data["questions"] = _strip_questions(data["questions"])
    elif module.kind == "ordering":
        data = {"tokens": _shuffled_tokens(doc["key"], data["answer"])}
    return ExerciseOut(
        id=str(doc["_id"]),
        module=doc["module"],
        kind=module.kind,
        difficulty=doc.get("difficulty", 1),
        data=data,
    )
