"""Test endpoints.

Staff (feature `tests`, scoped to their organisation) build and assign tests.
Every signed-in user can take the tests assigned to them and make their own
practice tests; scoring AI calls happen on submit, so that is rate-limited.
"""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Path, Query, Request, Response, status

from app.api.deps import ActiveSubscriber, CurrentUser, in_course, require, within_limit
from app.modules.enrollments.service import CourseContext
from app.core.pagination import Page, Pagination, SearchQuery
from app.core.rate_limit import limiter
from app.domain.questions import Difficulty, QuestionType
from app.modules.questions import service as questions_service
from app.modules.questions.schemas import QuestionRowOut
from app.modules.tests import attempts, service
from app.modules.tests.schemas import (
    AssignOptionsOut,
    AttemptOut,
    AttemptRowOut,
    AvailableOut,
    DifficultyCounts,
    MyTestOut,
    ResultOut,
    SaveItemIn,
    SectionRules,
    SelfTestIn,
    TestIn,
    TestOut,
    TestSettingsIn,
)

router = APIRouter(tags=["tests"])

User = dict[str, Any]
Read = Annotated[User, Depends(require("tests", "read"))]
Write = Annotated[User, Depends(require("tests", "write"))]
Full = Annotated[User, Depends(require("tests", "full"))]
Key = Annotated[str | None, Query(pattern=r"^[a-z][a-z0-9_]{1,39}$")]
SUBMIT_LIMIT = "20/minute"

# ---------- staff ----------


@router.get("/tests", response_model=Page[TestOut])
async def list_tests(actor: Read, page: Pagination, search: SearchQuery = None) -> Page[TestOut]:
    return await service.list_tests(actor, search, page)


@router.post("/tests", response_model=TestOut, status_code=status.HTTP_201_CREATED)
async def create_test(body: TestIn, actor: Write) -> TestOut:
    return await service.create(actor, body)


@router.get("/tests/assign-options", response_model=AssignOptionsOut)
async def assign_options(actor: Read) -> AssignOptionsOut:
    """Batches, branches and years a test can go to; the platform team sees every organisation's."""
    return await service.assign_options(actor)


@router.get("/tests/question-picker", response_model=Page[QuestionRowOut])
async def question_picker(
    _: Write,
    page: Pagination,
    search: SearchQuery = None,
    type: QuestionType | None = None,  # noqa: A002
    component: Key = None,
    module: Key = None,
    difficulty: Difficulty | None = None,
    course: Key = None,
) -> Page[QuestionRowOut]:
    """Approved questions of the test's course, for picking by hand (no answer keys)."""
    query = questions_service.build_filter(
        search=search, qtype=type.value if type else None, component=component, module=module,
        difficulty=difficulty, status="approved", application=await service.course_pools(course or ""),
    )
    return await questions_service.list_rows(query, page)


@router.get("/tests/available", response_model=AvailableOut)
async def available(
    actor: Write,
    component: Key = None,
    module: Key = None,
    area: Key = None,
    topic: Key = None,
    type: QuestionType | None = None,  # noqa: A002
    course: Key = None,
) -> AvailableOut:
    """How many approved questions of the course match, per difficulty - before an automatic section is saved."""
    rules = SectionRules(component=component, module=module, area=area, topic=topic, type=type, counts=DifficultyCounts())
    return await service.available(actor, rules, course or "")


# ---------- student ----------

Practice = Annotated[CourseContext, Depends(within_limit("tests"))]  # own and module tests count
AnyCourse = Annotated[CourseContext, Depends(in_course("tests"))]  # assigned tests: never limited


@router.get("/tests/mine", response_model=Page[MyTestOut])
async def my_tests(
    user: CurrentUser,
    page: Pagination,
    tab: Literal["assigned", "practice", "history"] = "assigned",
    x_course: Annotated[str | None, Header(pattern=r"^[a-z][a-z0-9_]{1,39}$")] = None,
) -> Page[MyTestOut]:
    """Assigned tests are those of the course the student is working in (`X-Course`)."""
    if tab == "history":
        return await attempts.history(user, page)
    return await attempts.my_tests(user, tab, page, x_course)


@router.post("/tests/self", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def create_self_test(request: Request, body: SelfTestIn, user: ActiveSubscriber, course: Practice) -> AttemptOut:
    return await attempts.start_self_test(user, body, course.pools, course.key)


@router.post("/tests/module/{module_key}", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
async def start_module_test(
    module_key: Annotated[str, Path(pattern=r"^[a-z][a-z0-9_]{1,39}$")], user: ActiveSubscriber, course: Practice
) -> AttemptOut:
    return await attempts.start_module_test(user, module_key, course.pools, course.key)


@router.post("/tests/{test_id}/start", response_model=AttemptOut)
async def start_test(test_id: str, user: ActiveSubscriber, course: AnyCourse) -> AttemptOut:
    return await attempts.start(user, test_id, course.key)


@router.get("/attempts/{attempt_id}", response_model=AttemptOut)
async def get_attempt(attempt_id: str, user: CurrentUser) -> AttemptOut:
    return await attempts.get_attempt(user, attempt_id)


@router.put("/attempts/{attempt_id}/items/{index}", status_code=status.HTTP_204_NO_CONTENT)
async def save_item(
    attempt_id: str, index: Annotated[int, Path(ge=0, le=199)], body: SaveItemIn, user: CurrentUser
) -> Response:
    await attempts.save_item(user, attempt_id, index, body)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/attempts/{attempt_id}/submit", response_model=ResultOut)
@limiter.limit(SUBMIT_LIMIT)
async def submit(request: Request, attempt_id: str, user: CurrentUser) -> ResultOut:
    return await attempts.submit(user, attempt_id)


@router.get("/attempts/{attempt_id}/result", response_model=ResultOut)
async def result(attempt_id: str, user: CurrentUser) -> ResultOut:
    return await attempts.result(user, attempt_id)


# ---------- staff: one test (after the fixed paths above) ----------


@router.get("/tests/{test_id}", response_model=TestOut)
async def get_test(test_id: str, actor: Read) -> TestOut:
    return await service.get(actor, test_id)


@router.put("/tests/{test_id}", response_model=TestOut)
async def update_test(test_id: str, body: TestIn, actor: Write) -> TestOut:
    return await service.update(actor, test_id, body)


@router.patch("/tests/{test_id}/settings", response_model=TestOut)
async def update_settings(test_id: str, body: TestSettingsIn, actor: Write) -> TestOut:
    return await service.update_settings(actor, test_id, body)


@router.delete("/tests/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test(test_id: str, actor: Full) -> Response:
    await service.delete(actor, test_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/tests/{test_id}/attempts", response_model=Page[AttemptRowOut])
async def test_attempts(test_id: str, actor: Read, page: Pagination) -> Page[AttemptRowOut]:
    return await service.attempts(actor, test_id, page)
