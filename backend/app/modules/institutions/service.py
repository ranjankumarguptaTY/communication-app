"""Institution management: groups, bulk onboarding, mocks."""

from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.security import generate_temp_password, hash_password
from app.db.utils import serialize, to_object_id
from app.domain.catalog import get_module
from app.modules.assessments import repository as assess_repo
from app.modules.assessments import service as assessments
from app.modules.assessments.schemas import SessionOut
from app.modules.institutions import repository
from app.modules.institutions.schemas import (
    BulkOnboardIn,
    BulkOnboardOut,
    CreatedInstitutionOut,
    CreateInstitutionIn,
    CreateMockIn,
    GroupOut,
    InstitutionOut,
    MockOut,
    MockSectionIn,
    OnboardedLearnerOut,
)
from app.modules.subscriptions import service as subscriptions
from app.modules.users import repository as users_repo


def institution_of(admin: dict[str, Any]) -> ObjectId:
    institution_id = admin.get("institution_id")
    if institution_id is None:
        raise ForbiddenError("Your account is not linked to an institution.")
    return institution_id


def _to_institution_out(doc: dict[str, Any]) -> InstitutionOut:
    return InstitutionOut.model_validate(serialize(doc))


async def create_institution(body: CreateInstitutionIn) -> CreatedInstitutionOut:
    institution = await repository.create_institution(body.name, body.contact_email, body.seats)
    password = generate_temp_password()
    await users_repo.create(
        email=body.contact_email,
        full_name=body.admin_full_name,
        password_hash=hash_password(password),
        role="institution_admin",
        institution_id=institution["_id"],
        must_change_password=True,
    )
    return CreatedInstitutionOut(
        institution=_to_institution_out(institution),
        admin_email=body.contact_email,
        temporary_password=password,
    )


async def list_institutions() -> list[InstitutionOut]:
    return [_to_institution_out(doc) for doc in await repository.list_institutions()]


async def my_institution(admin: dict[str, Any]) -> InstitutionOut:
    doc = await repository.get_institution(institution_of(admin))
    if doc is None:
        raise NotFoundError("Institution not found.")
    return _to_institution_out(doc)


# ---------- groups ----------


async def list_groups(admin: dict[str, Any]) -> list[GroupOut]:
    docs = await repository.list_groups(institution_of(admin))
    counts = await repository.group_member_counts([d["_id"] for d in docs]) if docs else {}
    return [
        GroupOut.model_validate({**(serialize(doc) or {}), "member_count": counts.get(doc["_id"], 0)})
        for doc in docs
    ]


async def create_group(admin: dict[str, Any], name: str) -> GroupOut:
    doc = await repository.create_group(institution_of(admin), name)
    return GroupOut.model_validate({**(serialize(doc) or {}), "member_count": 0})


async def delete_group(admin: dict[str, Any], group_id: str) -> None:
    if not await repository.delete_group(to_object_id(group_id, "Group"), institution_of(admin)):
        raise NotFoundError("Group not found.")


async def _require_group(admin: dict[str, Any], group_id: str) -> ObjectId:
    oid = to_object_id(group_id, "Group")
    if await repository.get_group(oid, institution_of(admin)) is None:
        raise NotFoundError("Group not found.")
    return oid


async def _institution_user_ids(admin: dict[str, Any], user_ids: list[str]) -> list[ObjectId]:
    oids = [to_object_id(uid, "User") for uid in user_ids]
    users = await users_repo.find_many_by_ids(oids)
    institution_id = institution_of(admin)
    valid = [u["_id"] for u in users if u.get("institution_id") == institution_id]
    if len(valid) != len(oids):
        raise ForbiddenError("Some learners do not belong to your institution.")
    return valid


async def add_members(admin: dict[str, Any], group_id: str, user_ids: list[str]) -> None:
    oid = await _require_group(admin, group_id)
    await users_repo.add_to_group(await _institution_user_ids(admin, user_ids), oid)


async def remove_members(admin: dict[str, Any], group_id: str, user_ids: list[str]) -> None:
    oid = await _require_group(admin, group_id)
    await users_repo.remove_from_group(await _institution_user_ids(admin, user_ids), oid)


# ---------- bulk onboarding ----------


async def bulk_onboard(admin: dict[str, Any], body: BulkOnboardIn) -> BulkOnboardOut:
    institution_id = institution_of(admin)
    institution = await repository.get_institution(institution_id)
    if institution is None:
        raise NotFoundError("Institution not found.")

    group_oid = await _require_group(admin, body.group_id) if body.group_id else None
    used = await repository.count_members(institution_id)
    remaining = institution["seats"] - used
    if remaining < len(body.learners):
        raise ConflictError(
            f"Not enough licences: {remaining} seat(s) left for {len(body.learners)} learner(s)."
        )

    results: list[OnboardedLearnerOut] = []
    created = 0
    for learner in body.learners:
        if await users_repo.find_by_email(learner.email) is not None:
            results.append(
                OnboardedLearnerOut(
                    email=learner.email, status="existing",
                    message="An account with this email already exists.",
                )
            )
            continue
        password = generate_temp_password()
        user = await users_repo.create(
            email=learner.email,
            full_name=learner.full_name,
            password_hash=hash_password(password),
            institution_id=institution_id,
            group_ids=[group_oid] if group_oid else None,
            must_change_password=True,
        )
        await subscriptions.activate(user["_id"], plan_id=body.plan_id, source="licence")
        created += 1
        results.append(
            OnboardedLearnerOut(email=learner.email, status="created", temporary_password=password)
        )

    return BulkOnboardOut(
        created=created,
        skipped=len(body.learners) - created,
        seats_remaining=remaining - created,
        learners=results,
    )


# ---------- mocks ----------


def _to_mock_out(doc: dict[str, Any]) -> MockOut:
    return MockOut(
        id=str(doc["_id"]),
        title=doc["title"],
        minutes=doc["minutes"],
        sections=[MockSectionIn(**s) for s in doc["sections"]],
        group_ids=[str(g) for g in doc.get("assigned_group_ids", [])],
        emails=doc.get("assigned_emails", []),
        item_count=sum(s["count"] for s in doc["sections"]),
        attempt_count=doc.get("attempt_count", 0),
        created_at=doc["created_at"],
    )


async def create_mock(admin: dict[str, Any], body: CreateMockIn) -> MockOut:
    institution_id = institution_of(admin)
    for section in body.sections:
        if get_module(section.module) is None:
            raise ValidationAppError(f"Unknown module: {section.module}")
    group_oids = [await _require_group(admin, gid) for gid in body.group_ids]
    if not group_oids and not body.emails:
        raise ValidationAppError("Assign the paper to at least one group or email.")
    doc = await repository.create_mock(
        {
            "institution_id": institution_id,
            "created_by": admin["_id"],
            "title": body.title.strip(),
            "minutes": body.minutes,
            "sections": [s.model_dump() for s in body.sections],
            "assigned_group_ids": group_oids,
            "assigned_emails": [email.lower() for email in body.emails],
        }
    )
    return _to_mock_out(doc)


async def list_mocks(admin: dict[str, Any]) -> list[MockOut]:
    docs = await repository.list_mocks(institution_of(admin))
    out = []
    for doc in docs:
        sessions = await assess_repo.completed_for_mock(doc["_id"])
        out.append(_to_mock_out({**doc, "attempt_count": len(sessions)}))
    return out


async def available_mocks(user: dict[str, Any]) -> list[MockOut]:
    docs = await repository.mocks_for_learner(user.get("group_ids", []), user["email"])
    return [_to_mock_out(doc) for doc in docs]


async def start_mock(user: dict[str, Any], mock_id: str) -> SessionOut:
    oid = to_object_id(mock_id, "Mock test")
    mock = await repository.get_mock(oid)
    if mock is None:
        raise NotFoundError("Mock test not found.")
    assigned = set(mock.get("assigned_group_ids", [])) & set(user.get("group_ids", []))
    if not assigned and user["email"] not in mock.get("assigned_emails", []):
        raise ForbiddenError("This mock test has not been assigned to you.")
    return await assessments.start_session(
        user,
        kind="mock",
        title=mock["title"],
        plan=[(s["module"], s["count"]) for s in mock["sections"]],
        minutes=mock["minutes"],
        ref={"mock_id": oid},
    )
