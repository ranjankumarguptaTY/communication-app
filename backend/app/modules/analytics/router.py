"""Analytics endpoints.

Students read their own test tree. Staff (feature `analytics`, read) read
the performance tree and the test tree for their organisation, narrowed to a
pass-out year, branch, batch or one student.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, require
from app.core.pagination import Page, Pagination
from app.db.utils import to_object_id
from app.modules.analytics import performance as perf
from app.modules.analytics import repository, tree
from app.modules.analytics.schemas import (
    PerformanceLevel,
    PerformanceOut,
    Pillar,
    StudentCoursesOut,
    TreeLevel,
    TreeNodeOut,
)
from app.modules.institutions.service import org_of

router = APIRouter(prefix="/analytics", tags=["analytics"])

Staff = Annotated[dict[str, Any], Depends(require("analytics", "read"))]
Key = Annotated[str | None, Query(pattern=r"^[a-z][a-z0-9_]{1,39}$")]
Id = Annotated[str | None, Query(pattern=r"^([0-9a-f]{24}|none)$")]
Year = Annotated[str | None, Query(pattern=r"^(20\d{2}|none)$")]
Branch = Annotated[str | None, Query(min_length=1, max_length=60)]


def _path(test_id: str | None, component: str | None, module: str | None, area: str | None) -> tree.Path:
    return tree.Path(test_id=test_id, component=component, module=module, area=area)


@router.get("/me/tree", response_model=Page[TreeNodeOut])
async def my_tree(
    user: CurrentUser,
    page: Pagination,
    level: TreeLevel = "test",
    test_id: Annotated[str | None, Query(pattern=r"^[0-9a-f]{24}$")] = None,
    component: Key = None,
    module: Key = None,
    area: Key = None,
    pillar: Pillar = "tests",
) -> Page[TreeNodeOut]:
    """The student's own results in one pillar: tests, practice, IELTS prep or interview prep."""
    return await tree.tree(
        tree.student_scope(user, pillar), level, _path(test_id, component, module, area), page, single_student=True
    )


@router.get("/tree", response_model=Page[TreeNodeOut])
async def staff_tree(
    actor: Staff,
    page: Pagination,
    level: TreeLevel = "test",
    test_id: Annotated[str | None, Query(pattern=r"^[0-9a-f]{24}$")] = None,
    component: Key = None,
    module: Key = None,
    area: Key = None,
    passout_year: Year = None,
    branch: Branch = None,
    group_id: Id = None,
    user_id: Annotated[str | None, Query(pattern=r"^[0-9a-f]{24}$")] = None,
    pillar: Pillar = "tests",
    course: Key = None,
) -> Page[TreeNodeOut]:
    """One pillar's tree (assigned tests by default), for the whole organisation or part of it; `course` narrows to one."""
    org_id = await org_of(actor)
    filters = perf.Filters(passout_year, branch, group_id).query()
    if user_id:
        filters["_id"] = to_object_id(user_id, "Student")
    students = await repository.cohort(org_id, filters)
    ids = [s["_id"] for s in students] if filters else None
    scope = tree.staff_scope(org_id, ids, pillar)
    if course:
        scope["course"] = course
    return await tree.tree(
        scope, level, _path(test_id, component, module, area), page,
        single_student=bool(user_id), cohort=students,
    )


@router.get("/performance", response_model=PerformanceOut)
async def performance(
    actor: Staff,
    page: Pagination,
    passout_year: Year = None,
    branch: Branch = None,
    group_id: Id = None,
    course: Key = None,
    group_by: PerformanceLevel | None = None,
) -> PerformanceOut:
    """Everyone in the filter, grouped by year, branch, batch or student; `course` narrows to one course."""
    org_id = await org_of(actor)
    filters = perf.Filters(passout_year, branch, group_id, course=course, group_by=group_by)
    return await perf.performance(org_id, filters, page)


@router.get("/performance/students/{user_id}", response_model=StudentCoursesOut)
async def student_courses(actor: Staff, user_id: Annotated[str, Path(pattern=r"^[0-9a-f]{24}$")]) -> StudentCoursesOut:
    """One student's results over all their courses, and for each course."""
    return await perf.student_courses(await org_of(actor), user_id)
