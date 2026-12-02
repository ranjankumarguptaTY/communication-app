"""Seed exercise bank for all 11 modules."""

from typing import Any

from app.content import grammar, reading, speaking, writing


def all_exercises() -> list[dict[str, Any]]:
    return speaking.build() + reading.build() + grammar.build() + writing.build()
