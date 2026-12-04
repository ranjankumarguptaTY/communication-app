"""Course requests, approvals, and the course check every student request goes through.

A student belongs to an organisation (for now everyone who registers joins the
application organisation). Each course they ask for is an enrollment in that
organisation, approved or rejected by its staff. Later, joining another
organisation creates enrollments there, approved by that organisation's admins:
nothing here assumes a single organisation.
"""

from dataclasses import asdict, dataclass, field
from typing import Any

from bson import ObjectId

from app.core.errors import ForbiddenError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams, search_filter
from app.db.utils import to_object_id
from app.domain.courses import FEATURE_KEYS, FEATURES_BY_KEY, CourseDef, FeatureGrant
from app.modules.access import service as access
from app.modules.courses import registry
from app.modules.enrollments import repository
from app.modules.enrollments.schemas import DecideIn, DecideOut, EnrollmentOut, GrantOut, StaffEnrollmentOut


class CoursePendingError(ForbiddenError):
    code = "course_pending"


class CourseChoiceError(ValidationAppError):
    code = "course_required"


# ---------- the course check ----------


@dataclass(frozen=True, slots=True)
class CourseContext:
    """The course a student request runs under, or full access for staff."""

    course: CourseDef | None
    pools: tuple[str, ...]
    # feature -> its grant (limit and period). Staff get every feature, unlimited.
    features: dict[str, FeatureGrant] = field(default_factory=dict)

    def has(self, feature: str) -> bool:
        return feature in self.features

    @property
    def key(self) -> str | None:
        """The course's key, or None for staff (no course)."""
        return self.course.key if self.course else None


def _staff_context(courses: dict[str, CourseDef]) -> CourseContext:
    return CourseContext(course=None, pools=tuple(courses), features={k: FeatureGrant(k) for k in FEATURE_KEYS})


def require_feature(course: CourseContext, feature: str) -> None:
    if not course.has(feature):
        title = course.course.title if course.course else "Your"
        label = FEATURES_BY_KEY[feature].label if feature in FEATURES_BY_KEY else feature
        raise ForbiddenError(f"The {title} course does not include {label}.")


def pick(enrollments: list[dict[str, Any]], courses: dict[str, CourseDef], requested: str | None) -> CourseDef:
    """The course a student works in: the one they chose, or their only approved one."""
    live = [e for e in enrollments if (c := courses.get(e["course"])) is not None and c.active]
    if requested:
        chosen = next((e for e in live if e["course"] == requested), None)
        if chosen is None:
            raise ForbiddenError("You are not enrolled in this course.")
        if chosen["status"] == "pending":
            raise CoursePendingError(f"Your {courses[requested].title} course is waiting for approval.")
        if chosen["status"] != "approved":
            raise ForbiddenError(f"Your request for the {courses[requested].title} course was not approved.")
        return courses[requested]
    approved = [e for e in live if e["status"] == "approved"]
    if len(approved) == 1:
        return courses[approved[0]["course"]]
    if approved:
        raise CourseChoiceError("Choose which course to open first.")
    if any(e["status"] == "pending" for e in live):
        raise CoursePendingError("Your course is waiting for approval.")
    raise ForbiddenError("You are not enrolled in an approved course.")


async def context(user: dict[str, Any], requested: str | None, feature: str | None) -> CourseContext:
    """Check that the student may use `feature` in the course they are working in."""
    courses = await registry.courses()
    if user.get("role") != "learner":
        return _staff_context(courses)
    course = pick(await repository.for_user(user["_id"]), courses, requested)
    ctx = CourseContext(course=course, pools=course.question_pools, features={g.feature: g for g in course.features})
    if feature is not None:
        require_feature(ctx, feature)
    return ctx


# ---------- the student's own courses ----------


def _out(doc: dict[str, Any], courses: dict[str, CourseDef]) -> EnrollmentOut:
    course = courses.get(doc["course"])
    return EnrollmentOut(
        course=doc["course"], course_title=course.title if course else doc["course"], status=doc["status"],
        features=[GrantOut(**asdict(g)) for g in course.features] if course else [],
        requested_at=doc.get("requested_at"),
        decided_at=doc.get("decided_at"), note=doc.get("note", ""),
    )


async def mine(user: dict[str, Any]) -> list[EnrollmentOut]:
    if user.get("role") != "learner":
        return []
    courses = await registry.courses()
    docs = [d for d in await repository.for_user(user["_id"]) if d["course"] in courses]
    return [_out(d, courses) for d in sorted(docs, key=lambda d: (courses[d["course"]].order, d["course"]))]


async def _org_for_requests(user: dict[str, Any]) -> ObjectId:
    return user.get("institution_id") or await access.global_org_id()


async def open_keys(keys: list[str]) -> list[str]:
    """`keys` without duplicates, every one an active course open for registration."""
    courses = await registry.courses()
    wanted = list(dict.fromkeys(keys))
    closed = [k for k in wanted if not ((c := courses.get(k)) and c.active and c.open_for_registration)]
    if closed:
        raise ValidationAppError(f"These courses are not open: {', '.join(closed)}.")
    return wanted


async def request(user: dict[str, Any], keys: list[str]) -> list[EnrollmentOut]:
    """A student asks for (more) courses; each waits for their organisation's approval."""
    if user.get("role") != "learner":
        raise ForbiddenError("Only students take courses.")
    await repository.request(user, await _org_for_requests(user), await open_keys(keys))
    return await mine(user)


# ---------- staff: the approval screen ----------


async def _scope(actor: dict[str, Any]) -> dict[str, Any]:
    """Super admin: every organisation. Staff: their own organisation's students only."""
    if actor.get("role") == "super_admin":
        return {}
    org = actor.get("institution_id")
    if org is None:
        raise ForbiddenError("You are not part of an organisation.")
    return {"org_id": org}


async def staff_page(
    actor: dict[str, Any], status: str | None, course: str | None, search: str | None, params: PageParams
) -> Page[StaffEnrollmentOut]:
    query: dict[str, Any] = {**await _scope(actor), **search_filter(search, ("full_name", "email"))}
    if status:
        query["status"] = status
    if course:
        query["course"] = course
    docs, total = await repository.page(query, params)
    courses = await registry.courses()
    items = [
        StaffEnrollmentOut(
            id=str(d["_id"]), user_id=str(d["user_id"]), full_name=d.get("full_name", ""), email=d.get("email", ""),
            passout_year=d.get("passout_year"), branch=d.get("branch"), course=d["course"],
            course_title=courses[d["course"]].title if d["course"] in courses else d["course"],
            status=d["status"], requested_at=d.get("requested_at"), decided_at=d.get("decided_at"),
            note=d.get("note", ""),
        )
        for d in docs
    ]
    return Page[StaffEnrollmentOut].build(items, total, params)


async def decide(actor: dict[str, Any], body: DecideIn) -> DecideOut:
    ids = [to_object_id(i, "Request") for i in dict.fromkeys(body.ids)]
    updated = await repository.decide(ids, await _scope(actor), body.status, actor["_id"], body.note.strip())
    if updated == 0:
        raise NotFoundError("No matching requests in your organisation.")
    return DecideOut(updated=updated)


# ---------- staff enrol students directly ----------


async def enrol_by_staff(user: dict[str, Any], org_id: ObjectId, keys: list[str], by: ObjectId | None) -> None:
    """Onboarding and profile edits by staff: the courses are approved at once; others removed."""
    courses = await registry.courses()
    unknown = [k for k in keys if k not in courses]
    if unknown:
        raise ValidationAppError(f"Unknown course: {', '.join(unknown)}.")
    keep = list(dict.fromkeys(keys))
    await repository.set_approved(user, org_id, keep, by)
    await repository.remove_other_courses(user["_id"], keep)


async def courses_for_users(user_ids: list[ObjectId]) -> dict[ObjectId, list[str]]:
    """Approved course keys per student, for staff lists."""
    rows = await repository.courses_for_users(user_ids)
    return {uid: [d["course"] for d in docs if d["status"] == "approved"] for uid, docs in rows.items()}
