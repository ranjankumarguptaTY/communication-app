"""Speech to text for spoken answers, and text to speech for listening questions."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile

from app.api.deps import ActiveSubscriber, in_course
from app.modules.enrollments.service import CourseContext
from app.core.rate_limit import limiter
from app.core.errors import NotFoundError
from app.core.security import decode_listen_token
from app.modules.questions import service as questions_service
from app.modules.speech import service, tts
from app.modules.speech.schemas import TranscriptOut

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post("/transcribe", response_model=TranscriptOut)
@limiter.limit("30/minute")
async def transcribe(request: Request, user: ActiveSubscriber, _course: Annotated[CourseContext, Depends(in_course())], audio: Annotated[UploadFile, File()]) -> TranscriptOut:
    """Whisper (English). The recording is not stored."""
    data = await audio.read(service.MAX_AUDIO_BYTES + 1)
    return await service.transcribe(data)


@router.get("/listen/{token}", response_class=Response)
@limiter.limit("60/minute")
async def listen(request: Request, token: str) -> Response:
    """A listening question's text, read aloud (MP3). The link is signed and expires; the text never leaves."""
    question_id = decode_listen_token(token) if len(token) <= 1000 else None
    if question_id is None:
        raise NotFoundError("This audio link has expired. Reload the question.")
    audio = await tts.speak(await questions_service.listen_script(question_id))
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})
