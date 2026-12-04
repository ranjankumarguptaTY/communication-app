"""Courses: the public list for registration, and admin management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from app.api.deps import CurrentUser, require
from app.domain.courses import COURSE_KEY_PATTERN
from app.modules.courses import service
from app.modules.courses.schemas import CourseIn, CourseOut, CoursesOut, CourseUpdateIn, OpenCourseOut

router = APIRouter(prefix="/courses", tags=["courses"])


@router.get("/open", response_model=list[OpenCourseOut])
async def open_courses() -> list[OpenCourseOut]:
    """Public: the courses a student can pick on the registration form."""
    return await service.open_courses()


@router.get("/options", response_model=list[OpenCourseOut])
async def course_options(user: CurrentUser) -> list[OpenCourseOut]:
    """Signed in: active courses to pick from (staff enrolling students, course filters)."""
    return await service.open_courses(include_closed=user.get("role") != "learner")


@router.get("", response_model=CoursesOut, dependencies=[Depends(require("courses", "read"))])
async def list_courses() -> CoursesOut:
    return await service.list_all()


@router.post(
    "", response_model=CourseOut, status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require("courses", "write"))],
)
async def create_course(body: CourseIn) -> CourseOut:
    return await service.create(body)


@router.patch("/{key}", response_model=CourseOut, dependencies=[Depends(require("courses", "write"))])
async def update_course(key: Annotated[str, Path(pattern=COURSE_KEY_PATTERN)], body: CourseUpdateIn) -> CourseOut:
    return await service.update(key, body)
