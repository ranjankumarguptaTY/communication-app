"""Admin performance analytics: overall, then by pass-out year, branch, batch or student.

The page starts grouped by any of the four (`group_by`) and drills down
Year -> Branch -> Batch -> Student. Each group rolls up its students: assigned
tests (how many attempted, average score, completion = tests submitted /
tests assigned that have opened), practice, interview prep, the IELTS band,
and how many are in each level group.

`course` narrows everything to one course: only its enrolled students and only
results recorded under it (every result carries the course it was done in).
Courses are data, so a new course appears here by itself.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError
from app.core.pagination import PageParams
from app.db.utils import to_object_id, utcnow
from app.domain.ielts import SECTIONS, overall_band, section_band
from app.modules.analytics import repository
from app.modules.courses import registry as courses_registry
from app.modules.ielts import repository as ielts_repo
from app.modules.analytics.schemas import (
    NONE_KEY,
    LevelCounts,
    PerformanceLevel,
    PerformanceNodeOut,
    PerformanceOut,
    StudentCoursesOut,
)


class Filters:
    """The path chosen so far. `none` selects students with no year / branch / batch."""

    def __init__(
        self, passout_year: str | None = None, branch: str | None = None, group_id: str | None = None,
        *, course: str | None = None, group_by: PerformanceLevel | None = None, user_id: str | None = None,
    ) -> None:
        self.passout_year, self.branch, self.group_id = passout_year, branch, group_id
        self.course, self.group_by, self.user_id = course, group_by, user_id

    @property
    def level(self) -> PerformanceLevel:
        if self.group_by is not None:
            return self.group_by
        if self.passout_year is None:
            return "year"
        if self.branch is None:
            return "branch"
        return "batch" if self.group_id is None else "student"

    def query(self) -> dict[str, Any]:
        q: dict[str, Any] = {}
        if self.passout_year is not None:
            q["passout_year"] = None if self.passout_year == NONE_KEY else int(self.passout_year)
        if self.branch is not None:
            q["branch"] = None if self.branch == NONE_KEY else self.branch
        if self.group_id is not None:
            q["group_ids"] = {"$size": 0} if self.group_id == NONE_KEY else to_object_id(self.group_id, "Batch")
        if self.user_id is not None:
            q["_id"] = to_object_id(self.user_id, "Student")
        return q


def is_assigned(student: dict[str, Any], test: dict[str, Any]) -> bool:
    """Same rule as a student's test list (tests.attempts._visible_query)."""
    a = test.get("assign") or {}
    return bool(
        a.get("all_students")
        or set(a.get("group_ids", [])) & set(student.get("group_ids", []))
        or (student.get("passout_year") is not None and student.get("passout_year") in a.get("passout_years", []))
        or (student.get("branch") and student["branch"] in a.get("branches", []))
    )


class _Stats:
    def __init__(self) -> None:
        self.students = self.attempted = self.assigned = self.done = self.taken = 0
        self.total = 0.0
        self.levels = LevelCounts()
        self.pillars: dict[str, list[float]] = {"practice": [], "interview": [], "ielts": []}

    def add(
        self, student: dict[str, Any], tests: list[dict[str, Any]], attempts: dict[str, Any] | None,
        other: dict[str, float] | None = None,
    ) -> None:
        self.students += 1
        for pillar, value in (other or {}).items():
            self.pillars[pillar].append(value)
        level = student.get("level") or "beginner"
        if level in LevelCounts.model_fields:
            setattr(self.levels, level, getattr(self.levels, level) + 1)
        assigned = {t["_id"] for t in tests if is_assigned(student, t)}
        self.assigned += len(assigned)
        if attempts:
            self.attempted += 1
            self.taken += attempts["count"]
            self.total += attempts["total"]
            self.done += len(assigned & set(attempts["tests"]))

    def out(self, key: str, label: str, **extra: Any) -> PerformanceNodeOut:
        return PerformanceNodeOut(
            key=key, label=label, students=self.students, attempted=self.attempted,
            average=round(self.total / self.taken, 1) if self.taken else None,
            completion=round(self.done / self.assigned * 100, 1) if self.assigned else None,
            tests_taken=self.taken, levels=self.levels,
            practice=self._mean("practice"), interview=self._mean("interview"),
            ielts_band=round(self._mean("ielts", 2) * 2) / 2 if self.pillars["ielts"] else None, **extra,
        )


    def _mean(self, pillar: str, digits: int = 1) -> float:
        values = self.pillars[pillar]
        return round(sum(values) / len(values), digits) if values else None  # type: ignore[return-value]


async def _other_pillars(user_ids: list[ObjectId], course: str | None) -> dict[ObjectId, dict[str, float]]:
    """Per student: practice and interview averages, and their overall IELTS band."""
    out = await repository.pillar_scores(user_ids, course)
    for uid, sections in (await ielts_repo.bands_for_users(user_ids, course)).items():
        band = overall_band([section_band(sections.get(s.key, [])) for s in SECTIONS])
        if band is not None:
            out.setdefault(uid, {})["ielts"] = band
    return out


def _keys(level: PerformanceLevel, s: dict[str, Any]) -> list[str]:
    if level == "year":
        return [str(s["passout_year"]) if s.get("passout_year") else NONE_KEY]
    if level == "branch":
        return [s.get("branch") or NONE_KEY]
    if level == "batch":
        return [str(g) for g in s.get("group_ids", [])] or [NONE_KEY]
    return [str(s["_id"])]


async def _students(org_id: ObjectId, filters: Filters) -> list[dict[str, Any]]:
    students = await repository.cohort(org_id, filters.query())
    if filters.course:
        enrolled = set(await repository.course_student_ids(org_id, filters.course))
        students = [s for s in students if s["_id"] in enrolled]
    return students


async def _results(org_id: ObjectId, students: list[dict[str, Any]], course: str | None) -> tuple[Any, Any, Any]:
    """Assigned tests, each student's submitted attempts and other pillars - for one course or all."""
    ids = [s["_id"] for s in students]
    tests = await repository.open_assigned_tests(org_id, utcnow(), course)
    return tests, await repository.assigned_attempts(ids, course), await _other_pillars(ids, course)


async def performance(org_id: ObjectId, filters: Filters, page: PageParams) -> PerformanceOut:
    level = filters.level
    students = await _students(org_id, filters)
    tests, attempts, other = await _results(org_id, students, filters.course)
    batches = await repository.group_names(org_id) if level in ("batch", "student") else {}

    scope = _Stats()
    nodes: dict[str, _Stats] = {}
    by_id = {str(s["_id"]): s for s in students}
    for s in students:
        stats = attempts.get(s["_id"])
        scope.add(s, tests, stats, other.get(s["_id"]))
        for key in _keys(level, s):
            if level == "batch" and key != NONE_KEY and ObjectId(key) not in batches:
                continue  # a deleted batch still on the student
            nodes.setdefault(key, _Stats()).add(s, tests, stats, other.get(s["_id"]))

    def label(key: str) -> str:
        if level == "student":
            return by_id[key]["full_name"]
        if key == NONE_KEY:
            return {"year": "No pass-out year", "branch": "No branch", "batch": "No batch"}[level]
        return batches.get(ObjectId(key), "Batch") if level == "batch" else key

    def order(key: str) -> tuple[int, Any]:
        if key == NONE_KEY:
            return (1, "")
        return (0, -int(key)) if level == "year" else (0, label(key).lower())

    keys = sorted(nodes, key=order)
    window = keys[page.skip : page.skip + page.size]
    out = []
    for key in window:
        extra: dict[str, Any] = {}
        if level == "student":
            s = by_id[key]
            extra = {"email": s.get("email"), "level": s.get("level"), "passout_year": s.get("passout_year"), "branch": s.get("branch")}
        out.append(nodes[key].out(key, label(key), **extra))
    total = len(keys)
    return PerformanceOut(
        level=level, scope=scope.out("scope", "Everyone in this view"), nodes=out, total=total,
        page=page.page, size=page.size, pages=max(1, -(-total // page.size)),
    )


async def student_courses(org_id: ObjectId, user_id: str) -> StudentCoursesOut:
    """One student's results: all courses together, then each course they are enrolled in."""
    students = await _students(org_id, Filters(user_id=user_id))
    if not students:
        raise NotFoundError("Student not found.")
    student = students[0]
    titles = {k: c.title for k, c in (await courses_registry.courses()).items()}

    async def node(course: str | None, key: str, label: str) -> PerformanceNodeOut:
        tests, attempts, other = await _results(org_id, [student], course)
        stats = _Stats()
        stats.add(student, tests, attempts.get(student["_id"]), other.get(student["_id"]))
        return stats.out(key, label)

    courses = await repository.student_courses(student["_id"])
    return StudentCoursesOut(
        user_id=str(student["_id"]), full_name=student.get("full_name", ""), email=student.get("email"),
        level=student.get("level"), passout_year=student.get("passout_year"), branch=student.get("branch"),
        overall=await node(None, "all", "All courses"),
        courses=[await node(c, c, titles.get(c, c)) for c in courses],
    )
