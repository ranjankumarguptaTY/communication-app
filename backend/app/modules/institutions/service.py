"""Organisation management: organisations, groups and bulk onboarding.

Permission checks happen in the router (`require(feature, level)`); this layer
adds the scoping rule that organisation features only ever touch the caller's
own organisation.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.core.security import generate_temp_password, hash_password
from app.db.utils import serialize, to_object_id
from app.modules.enrollments import repository as enrollments_repo
from app.modules.enrollments import service as enrollments
from app.modules.access import service as access
from app.modules.institutions import batch_rules, repository
from app.modules.institutions.schemas import (
    AppliedRuleOut,
    BulkOnboardIn,
    BulkOnboardOut,
    CreatedInstitutionOut,
    CreateGroupIn,
    CreateInstitutionIn,
    FacetsOut,
    GroupOut,
    GroupRuleUpdateIn,
    InstitutionOut,
    LearnerProfileIn,
    OnboardedLearnerOut,
    WaitingStudentOut,
)
from app.modules.subscriptions import service as subscriptions
from app.modules.users import repository as users_repo


async def org_of(actor: dict[str, Any]) -> ObjectId:
    """The organisation the actor manages: their own, or (super admin) the application's.

    The application organisation manages the students who registered themselves.
    """
    org_id = actor.get("institution_id")
    if org_id is None and actor.get("role") == "super_admin":
        return await access.global_org_id()
    if org_id is None:
        raise ForbiddenError("This area is for staff of an organisation.")
    return org_id


def _to_institution_out(doc: dict[str, Any]) -> InstitutionOut:
    return InstitutionOut.model_validate(serialize(doc))


# ---------- organisations (platform) ----------


async def create_institution(body: CreateInstitutionIn) -> CreatedInstitutionOut:
    if await users_repo.find_by_email(body.contact_email) is not None:
        raise ConflictError("An account with this email already exists.")
    institution = await repository.create_institution(body.name, body.contact_email, body.seats)
    password = generate_temp_password()
    await users_repo.create(
        email=body.contact_email,
        full_name=body.admin_full_name,
        password_hash=hash_password(password),
        role="admin",
        institution_id=institution["_id"],
        must_change_password=True,
    )
    return CreatedInstitutionOut(
        institution=_to_institution_out(institution),
        admin_email=body.contact_email,
        temporary_password=password,
    )


async def list_institutions(search: str | None, page: PageParams) -> Page[InstitutionOut]:
    docs, total = await repository.list_institutions(search, page)
    return Page[InstitutionOut].build([_to_institution_out(d) for d in docs], total, page)


async def my_institution(actor: dict[str, Any]) -> InstitutionOut:
    doc = await repository.get_institution(await org_of(actor))
    if doc is None:
        raise NotFoundError("Organisation not found.")
    return _to_institution_out(doc)


# ---------- groups ----------


async def list_groups(actor: dict[str, Any], search: str | None, page: PageParams) -> Page[GroupOut]:
    docs, total = await repository.list_groups(await org_of(actor), search, page)
    counts = await repository.group_member_counts([d["_id"] for d in docs]) if docs else {}
    items = [
        GroupOut.model_validate({**(serialize(doc) or {}), "member_count": counts.get(doc["_id"], 0)})
        for doc in docs
    ]
    return Page[GroupOut].build(items, total, page)


async def create_group(actor: dict[str, Any], body: CreateGroupIn) -> GroupOut:
    doc = await repository.create_group(await org_of(actor), body.name, batch_rules.rule_doc(body.rule))
    return batch_rules.group_out(doc)


async def delete_group(actor: dict[str, Any], group_id: str) -> None:
    if not await repository.delete_group(to_object_id(group_id, "Group"), await org_of(actor)):
        raise NotFoundError("Group not found.")


async def _require_group(org_id: ObjectId, group_id: str) -> ObjectId:
    oid = to_object_id(group_id, "Group")
    if await repository.get_group(oid, org_id) is None:
        raise NotFoundError("Group not found.")
    return oid


async def _org_learner_ids(org_id: ObjectId, user_ids: list[str]) -> list[ObjectId]:
    oids = [to_object_id(uid, "User") for uid in user_ids]
    users = await users_repo.find_many_by_ids(oids)
    valid = [u["_id"] for u in users if u.get("institution_id") == org_id and u.get("role") == "learner"]
    if len(valid) != len(set(oids)):
        raise ForbiddenError("Some learners do not belong to your organisation.")
    return valid


async def add_members(actor: dict[str, Any], group_id: str, user_ids: list[str]) -> None:
    org_id = await org_of(actor)
    oid = await _require_group(org_id, group_id)
    learners = await _org_learner_ids(org_id, user_ids)
    await users_repo.add_to_group(learners, oid)
    await repository.clear_batch_choices(learners)  # placed: no longer waiting for a batch


async def remove_members(actor: dict[str, Any], group_id: str, user_ids: list[str]) -> None:
    org_id = await org_of(actor)
    oid = await _require_group(org_id, group_id)
    await users_repo.remove_from_group(await _org_learner_ids(org_id, user_ids), oid)


async def set_group_rule(actor: dict[str, Any], group_id: str, body: GroupRuleUpdateIn) -> GroupOut:
    org_id = await org_of(actor)
    return await batch_rules.set_rule(org_id, to_object_id(group_id, "Group"), body.rule)


async def apply_group_rule(actor: dict[str, Any], group_id: str) -> AppliedRuleOut:
    org_id = await org_of(actor)
    return await batch_rules.apply_rule(org_id, to_object_id(group_id, "Group"))


async def waiting_for_batch(actor: dict[str, Any], page: PageParams) -> Page[WaitingStudentOut]:
    return await batch_rules.waiting(await org_of(actor), page)


# ---------- bulk onboarding ----------


async def bulk_onboard(actor: dict[str, Any], body: BulkOnboardIn) -> BulkOnboardOut:
    org_id = await org_of(actor)
    institution = await repository.get_institution(org_id)
    if institution is None:
        raise NotFoundError("Organisation not found.")

    group_oid = await _require_group(org_id, body.group_id) if body.group_id else None
    # The application organisation has no licence limit; customer organisations do.
    unlimited = bool(institution.get("is_global"))
    remaining = 0 if unlimited else institution.get("seats", 0) - await repository.count_members(org_id)
    if not unlimited and remaining < len(body.learners):
        raise ConflictError(
            f"Not enough licences: {remaining} seat(s) left for {len(body.learners)} learner(s)."
        )

    # One query for every email instead of one per learner.
    taken = await users_repo.existing_emails([learner.email for learner in body.learners])
    # Without a chosen batch, each student goes where the batch rules point (loaded once).
    rule_groups = None if group_oid else await repository.rule_groups(org_id)
    results: list[OnboardedLearnerOut] = []
    created = 0
    for learner in body.learners:
        email = learner.email.lower()
        if email in taken:
            results.append(
                OnboardedLearnerOut(
                    email=learner.email, status="existing",
                    message="An account with this email already exists.",
                )
            )
            continue
        taken.add(email)  # the same address twice in one roster
        password = generate_temp_password()
        user = await users_repo.create(
            email=learner.email,
            full_name=learner.full_name,
            password_hash=hash_password(password),
            institution_id=org_id,
            group_ids=[group_oid] if group_oid else None,
            must_change_password=True,
            profile={"passout_year": learner.passout_year, "branch": learner.branch},
        )
        if rule_groups:
            await batch_rules.place(user, rule_groups)
        await enrollments.enrol_by_staff(user, org_id, body.courses, actor["_id"])
        await subscriptions.activate(user["_id"], plan_id=body.plan_id, source="licence")
        created += 1
        results.append(OnboardedLearnerOut(email=learner.email, status="created", temporary_password=password))

    return BulkOnboardOut(
        created=created,
        skipped=len(body.learners) - created,
        seats_remaining=0 if unlimited else remaining - created,
        learners=results,
    )


# ---------- student profile ----------


async def update_learner_profile(actor: dict[str, Any], user_id: str, body: LearnerProfileIn) -> None:
    org_id = await org_of(actor)
    oid = to_object_id(user_id, "Learner")
    learner = await users_repo.find_by_id(oid)
    if learner is None or learner.get("role") != "learner" or learner.get("institution_id") != org_id:
        raise NotFoundError("Learner not found.")
    fields = body.model_dump(exclude_none=True, exclude={"group_ids", "level", "courses"})
    if body.group_ids is not None:
        fields["group_ids"] = [await _require_group(org_id, g) for g in body.group_ids]
    if not fields and body.level is None and body.courses is None:
        raise ValidationAppError("Nothing to update.")
    if fields:
        updated = await users_repo.update(oid, fields)
        await enrollments_repo.sync_student(updated or learner)
    if body.courses is not None:
        await enrollments.enrol_by_staff(learner, org_id, body.courses, actor["_id"])
    if body.level is not None and body.level != learner.get("level"):
        await users_repo.set_level(oid, body.level, source="staff", by=actor["_id"])


async def facets(actor: dict[str, Any]) -> FacetsOut:
    years, branches = await repository.learner_facets(await org_of(actor))
    return FacetsOut(passout_years=years, branches=branches)
