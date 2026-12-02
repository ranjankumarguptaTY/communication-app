"""Helpers for ObjectId conversion and document serialisation."""

from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.core.errors import NotFoundError


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_object_id(value: str, label: str = "Resource") -> ObjectId:
    """Parse a path/body id. Invalid ids are reported as 'not found' (no info leak)."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise NotFoundError(f"{label} not found.") from exc


def serialize(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert `_id` and nested ObjectIds to strings for Pydantic response models."""
    if doc is None:
        return None
    return {("id" if key == "_id" else key): _convert(value) for key, value in doc.items()}


def _convert(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, list):
        return [_convert(item) for item in value]
    if isinstance(value, dict):
        return {key: _convert(item) for key, item in value.items()}
    return value
