"""Branches: the list on the registration form, and how a student's choice is checked."""

from typing import Any

from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id
from app.domain import branches as rules
from app.modules.branches import repository
from app.modules.branches.schemas import BranchIn, BranchOut, BranchUpdateIn

NOT_OTHER = '"Other" is always offered on the form; it cannot be a branch of its own.'


def _out(doc: dict[str, Any]) -> BranchOut:
    return BranchOut(id=str(doc["_id"]), name=doc["name"], active=doc.get("active", True), created_at=doc["created_at"])


async def options() -> list[str]:
    """Public: the branches a student can pick (the form adds "Other")."""
    return await repository.active_names()


async def resolve(branch: str, other: bool) -> str:
    """The branch to store for a registering student.

    A listed branch is stored under its listed spelling, however it was typed.
    Otherwise the student must have chosen "Other" and typed a real name.
    """
    name = rules.clean(branch)
    listed = await repository.find_by_key(rules.key(name)) if name else None
    if listed is not None and listed.get("active", True):
        return str(listed["name"])
    if not other:
        raise ValidationAppError("Choose your branch from the list, or pick Other and type it.")
    if not name or rules.key(name) == rules.OTHER:
        raise ValidationAppError("Type the name of your branch.")
    if not rules.is_valid(name):
        raise ValidationAppError(
            "Use letters, numbers, spaces and & ( ) . , ' / + - in your branch, up to 60 characters."
        )
    return name


async def list_page(search: str | None, page: PageParams) -> Page[BranchOut]:
    items, total = await repository.page(search, page)
    return Page[BranchOut].build([_out(d) for d in items], total, page)


async def create(body: BranchIn) -> BranchOut:
    name = rules.clean(body.name)
    if rules.key(name) == rules.OTHER:
        raise ValidationAppError(NOT_OTHER)
    return _out(await repository.create(name, rules.key(name)))


async def update(branch_id: str, body: BranchUpdateIn) -> BranchOut:
    oid = to_object_id(branch_id, "Branch")
    current = await repository.get(oid)
    if current is None:
        raise NotFoundError("Branch not found.")
    fields: dict[str, Any] = {}
    if body.active is not None:
        fields["active"] = body.active
    if body.name is not None and (name := rules.clean(body.name)) != current["name"]:
        if rules.key(name) == rules.OTHER:
            raise ValidationAppError(NOT_OTHER)
        fields.update(name=name, key=rules.key(name))
    if not fields:
        return _out(current)
    updated = await repository.update(oid, fields)
    if updated is None:
        raise NotFoundError("Branch not found.")
    if "name" in fields:
        await repository.rename_on_students(current["name"], fields["name"])
    return _out(updated)


async def delete(branch_id: str) -> None:
    """Takes it off the list; students already in it keep their branch."""
    if not await repository.delete(to_object_id(branch_id, "Branch")):
        raise NotFoundError("Branch not found.")


async def seed_defaults() -> int:
    return await repository.seed([(n, rules.key(n)) for n in rules.DEFAULT_BRANCHES])
