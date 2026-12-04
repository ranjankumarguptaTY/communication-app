"""The test tree: Test -> Question -> Component -> Module -> Area -> Topic.

Every level is the same grouping of `item_results`, narrowed by the choices
made above it. A student sees their own results (all their tests); staff see
assigned tests for their organisation, a pass-out year, branch, batch or one
student.
"""

from typing import Any

from bson import ObjectId

from app.core.errors import NotFoundError, ValidationAppError
from app.core.pagination import Page, PageParams
from app.db.utils import to_object_id
from app.domain.questions import TYPE_LABELS, QuestionType
from app.modules.analytics import repository
from app.modules.analytics.performance import is_assigned
from app.modules.analytics.schemas import NONE_KEY, LevelCounts, Pillar, TreeLevel, TreeNodeOut
from app.modules.catalog import registry

FIELD: dict[TreeLevel, str] = {
    "test": "test_id", "question": "question_id", "component": "component",
    "module": "module", "area": "area", "topic": "topic",
}


class Path:
    """Choices made above the requested level (all optional)."""

    def __init__(
        self, test_id: str | None = None, component: str | None = None,
        module: str | None = None, area: str | None = None,
    ) -> None:
        self.test_id, self.component, self.module, self.area = test_id, component, module, area

    def query(self) -> dict[str, Any]:
        q: dict[str, Any] = {}
        if self.test_id:
            q["test_id"] = to_object_id(self.test_id, "Test")
        for field in ("component", "module", "area"):
            value = getattr(self, field)
            if value:
                q[field] = None if value == NONE_KEY else value
        return q


async def _labels() -> dict[str, dict[str, str]]:
    snap = await registry.snapshot()
    areas: dict[str, str] = {}
    topics: dict[str, str] = {}
    for m in snap.modules:
        for a in m.areas:
            areas.setdefault(a.key, a.title)
            for t in a.topics:
                topics.setdefault(t.key, t.title)
    return {
        "component": {s.key: s.title for s in snap.skills},
        "module": {m.key: m.title for m in snap.modules},
        "area": areas,
        "topic": topics,
    }


def _label(level: TreeLevel, row: dict[str, Any], labels: dict[str, dict[str, str]]) -> str:
    if level == "test":
        return row.get("test_title") or "Test"
    if level == "question":
        return row.get("question_title") or "Question"
    key = row["_id"]
    if key is None:
        return "Not set"
    return labels[level].get(key, str(key).replace("_", " ").capitalize())


def _levels(users: list[ObjectId], levels: dict[ObjectId, str]) -> LevelCounts:
    counts = LevelCounts()
    for uid in users:
        level = levels.get(uid, "beginner")
        if level in LevelCounts.model_fields:
            setattr(counts, level, getattr(counts, level) + 1)
    return counts


async def tree(
    scope: dict[str, Any], level: TreeLevel, path: Path, page: PageParams, single_student: bool,
    cohort: list[dict[str, Any]] | None = None,
) -> Page[TreeNodeOut]:
    """One level of the tree for the students in `scope`.

    `cohort` (staff views) adds level-group counts, and completion for assigned tests.
    """
    if level == "question" and not path.test_id:
        raise ValidationAppError("Choose a test to see its questions.")
    sort = {"submitted_at": -1} if level == "test" else {"_id": 1}
    rows, total = await repository.tree_page({**scope, **path.query()}, FIELD[level], sort, page)
    labels = await _labels()
    levels = await repository.levels_of(list({u for r in rows for u in r["users"]})) if cohort is not None else {}
    tests = (
        await repository.tests_assign([r["_id"] for r in rows if r["_id"] is not None])
        if cohort is not None and level == "test" else {}
    )
    nodes = []
    for row in rows:
        max_score = row["max_score"]
        key = row["_id"]
        node = TreeNodeOut(
            key=NONE_KEY if key is None else str(key),
            label=_label(level, row, labels),
            percent=round(row["score"] / max_score * 100, 1) if max_score else 0.0,
            answers=row["answers"], students=row["students"],
            correct=row["correct"], partly=row["partly"], wrong=row["wrong"], unanswered=row["unanswered"],
            submitted_at=row.get("submitted_at") if level == "test" else None,
        )
        if cohort is not None:
            node.levels = _levels(row["users"], levels)
            test = tests.get(key)
            if test is not None:
                assigned = sum(1 for s in cohort if is_assigned(s, test))
                node.completion = round(min(100.0, row["students"] / assigned * 100), 1) if assigned else None
        if level == "question":
            qtype = row.get("type")
            node.type = TYPE_LABELS.get(QuestionType(qtype), qtype) if qtype in QuestionType else qtype
            node.component, node.module, node.area, node.topic = (row.get(f) for f in ("component", "module", "area", "topic"))
            if single_student:
                node.verdict, node.reason = row.get("verdict"), row.get("reason")
        nodes.append(node)
    return Page[TreeNodeOut].build(nodes, total, page)


def student_scope(user: dict[str, Any], pillar: Pillar) -> dict[str, Any]:
    return {"user_id": user["_id"], "pillar": pillar}


def staff_scope(org_id: ObjectId, user_ids: list[ObjectId] | None, pillar: Pillar) -> dict[str, Any]:
    """Staff see assigned tests (not students' own practice tests) and every other pillar."""
    scope: dict[str, Any] = {"org_id": org_id, "pillar": pillar}
    if pillar == "tests":
        scope["kind"] = "assigned"
    if user_ids is not None:
        if not user_ids:
            raise NotFoundError("No students match these filters.")
        scope["user_id"] = {"$in": user_ids}
    return scope
