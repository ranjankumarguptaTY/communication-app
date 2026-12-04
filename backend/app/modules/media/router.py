"""Media endpoints: authors upload audio/images; anyone with the link can play them.

Links carry a random 24-character token, so they cannot be guessed. Media are
question prompts (what a student must hear or see), never answers.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from pydantic import BaseModel

from app.api.deps import require
from app.core.errors import ValidationAppError
from app.core.rate_limit import limiter
from app.modules.media import service
from app.modules.questions.view import media_url

router = APIRouter(prefix="/media", tags=["media"])

QuestionsWrite = Annotated[dict[str, Any], Depends(require("questions", "write"))]


class MediaOut(BaseModel):
    token: str
    kind: str
    url: str


@router.post("", response_model=MediaOut, status_code=201)
@limiter.limit("60/minute")
async def upload(request: Request, actor: QuestionsWrite, file: Annotated[UploadFile, File()]) -> MediaOut:
    data = await file.read(service.MAX_AUDIO_BYTES + 1)
    if len(data) > service.MAX_AUDIO_BYTES:
        raise ValidationAppError("Files can be at most 10 MB.")
    token, kind = await service.upload(data, file.filename or "upload", actor["_id"])
    return MediaOut(token=token, kind=kind, url=media_url(token))


@router.get("/{token}")
async def get_media(token: str) -> Response:
    if not 16 <= len(token) <= 64 or not all(c.isalnum() or c in "-_" for c in token):
        raise ValidationAppError("Invalid media link.")
    data, content_type = await service.download(token)
    return Response(
        content=data,
        media_type=content_type,
        headers={
            "Cache-Control": "private, max-age=86400, immutable",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )
