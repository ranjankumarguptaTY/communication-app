"""The student's own resume: upload a file or paste text, view, delete."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile

from app.api.deps import ActiveSubscriber, CurrentUser, in_course
from app.modules.enrollments.service import CourseContext
from app.core.rate_limit import limiter
from app.modules.resumes import extract, service
from app.modules.resumes.schemas import ResumeOut, ResumeTextIn

router = APIRouter(prefix="/resumes", tags=["resumes"])
InterviewPrep = Annotated[CourseContext, Depends(in_course("hr_interview"))]


@router.get("/me", response_model=ResumeOut | None)
async def mine(user: CurrentUser) -> ResumeOut | None:
    return await service.mine(user)


@router.post("/me", response_model=ResumeOut)
@limiter.limit("10/minute")
async def upload(request: Request, user: ActiveSubscriber, _course: InterviewPrep, file: Annotated[UploadFile, File()]) -> ResumeOut:
    data = await file.read(extract.MAX_FILE_BYTES + 1)
    return await service.upload(user, data, file.filename)


@router.put("/me/text", response_model=ResumeOut)
@limiter.limit("10/minute")
async def paste(request: Request, body: ResumeTextIn, user: ActiveSubscriber, _course: InterviewPrep) -> ResumeOut:
    return await service.paste(user, body.text)


@router.delete("/me", status_code=204)
async def remove(user: CurrentUser) -> Response:
    await service.remove(user)
    return Response(status_code=204)
