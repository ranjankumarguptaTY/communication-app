"""Batch rules: new students join the batch their branch and pass-out year point to.

The matching itself is `app/domain/batch_rules.py`. This module stores rules,
places a new student, lists the students waiting for staff to choose between
sections, and adds students already in no batch when staff ask.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import serialize
from app.domain import batch_rules
from app.domain import branches as branch_rules
from app.modules.institutions import repository
from app.modules.institutions.schemas import (
    AppliedRuleOut,
    BatchChoiceOut,
    GroupOut,
    GroupRuleIn,
    WaitingStudentOut,
)
from app.modules.users import repository as users_repo


def rule_doc(rule: GroupRuleIn | None) -> dict[str, Any] | None:
    """What is stored on the batch; a rule needs a branch, a year, or both."""
    if rule is None:
        return None
    if rule.branch is None and rule.passout_year is None:
        raise ValidationAppError("Choose a branch, a pass-out year, or both - or remove the rule.")
    branch = branch_rules.clean(rule.branch) if rule.branch else None
    return {
        "branch": branch,
        "branch_key": branch_rules.key(branch) if branch else None,
        "passout_year": rule.passout_year,
    }


def group_out(doc: dict[str, Any], member_count: int = 0) -> GroupOut:
    return GroupOut.model_validate({**(serialize(doc) or {}), "member_count": member_count})


async def place(user: dict[str, Any], groups: list[dict[str, Any]] | None = None) -> batch_rules.Placement:
    """Put a new student in the batch the rules point to, or leave the choice to staff.

    `groups` lets a caller placing many students load the rules once.
    """
    org_id = user.get("institution_id")
    if org_id is None or user.get("role") != "learner":
        return batch_rules.Placement()
    rules = groups if groups is not None else await repository.rule_groups(org_id)
    placement = batch_rules.place(rules, user.get("branch"), user.get("passout_year"))
    if placement.join is not None:
        await users_repo.add_to_group([user["_id"]], placement.join)
    elif placement.choices:
        await repository.set_batch_choices(user["_id"], placement.choices)
    return placement


async def set_rule(org_id: ObjectId, group_id: ObjectId, rule: GroupRuleIn | None) -> GroupOut:
    updated = await repository.set_group_rule(group_id, org_id, rule_doc(rule))
    if updated is None:
        raise NotFoundError("Group not found.")
    counts = await repository.group_member_counts([group_id])
    return group_out(updated, counts.get(group_id, 0))


async def apply_rule(org_id: ObjectId, group_id: ObjectId) -> AppliedRuleOut:
    """Adds the organisation's students who are in no batch and fit this batch's rule."""
    group = await repository.get_group(group_id, org_id)
    if group is None:
        raise NotFoundError("Group not found.")
    rule = batch_rules.rule_of(group)
    if rule is None:
        raise ValidationAppError("This batch has no rule. Set a branch or pass-out year first.")
    ids = await repository.unbatched_matching(org_id, rule)
    if ids:
        await users_repo.add_to_group(ids, group_id)
        await repository.clear_batch_choices(ids)
    return AppliedRuleOut(added=len(ids))


async def waiting(org_id: ObjectId, page: PageParams) -> Page[WaitingStudentOut]:
    docs, total = await repository.waiting_page(org_id, page)
    names = await repository.group_names_by_id(list({g for d in docs for g in d.get("batch_choices", [])}))
    items = [
        WaitingStudentOut(
            id=str(d["_id"]), full_name=d["full_name"], email=d["email"],
            branch=d.get("branch"), passout_year=d.get("passout_year"),
            choices=[BatchChoiceOut(id=str(g), name=names[g]) for g in d.get("batch_choices", []) if g in names],
        )
        for d in docs
    ]
    return Page[WaitingStudentOut].build(items, total, page)
