"""Question media (audio clips, images) in MongoDB GridFS, bucket `media`."""

from typing import Any

from gridfs import AsyncGridFSBucket
from gridfs.errors import NoFile

from app.db.mongo import get_db
from app.db.utils import utcnow


def _bucket() -> AsyncGridFSBucket:
    return AsyncGridFSBucket(get_db(), bucket_name="media")


async def store(data: bytes, *, token: str, filename: str, content_type: str, kind: str, owner: Any) -> None:
    await _bucket().upload_from_stream(
        filename,
        data,
        metadata={"token": token, "content_type": content_type, "kind": kind, "owner": owner, "uploaded_at": utcnow()},
    )


async def find(token: str) -> dict[str, Any] | None:
    return await get_db()["media.files"].find_one({"metadata.token": token})


async def read(file_id: Any) -> bytes | None:
    try:
        stream = await _bucket().open_download_stream(file_id)
    except NoFile:
        return None
    return await stream.read()


async def existing_tokens(tokens: list[str]) -> set[str]:
    if not tokens:
        return set()
    cursor = get_db()["media.files"].find({"metadata.token": {"$in": tokens}}, {"metadata.token": 1})
    return {doc["metadata"]["token"] async for doc in cursor}
